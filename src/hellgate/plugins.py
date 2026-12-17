"""Community Plugin Registry, SHA-256 trust pinning, isolated subprocess runner, and SDK scaffolder/validator."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .config import AppPaths
from .db import Database, utc_iso

PLUGIN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
VALID_PERMISSIONS = (
    "commands:contribute",
    "ui:widget",
    "hooks:readonly",
    "agent:adapter",
)

_SENSITIVE_AST_STRINGS = (
    "secrets.json",
    ".agy-cli-manager",
    "antigravity-oauth",
    ".ssh",
    ".aws",
    "secret-tool",
    "keyring",
    "HELLGATE_CONFIG_DIR",
    "HELLGATE_DATA_DIR",
    "HELLGATE_LEGACY_GATE_STUDIO",
)
_RISKY_CALLS = {
    ("builtins", "eval"),
    ("builtins", "exec"),
    ("os", "system"),
}


def _resolve_inside(base_dir: Path, rel_path: str) -> Path:
    clean = (rel_path or "").strip()
    if not clean or Path(clean).is_absolute() or "\\" in clean or ".." in Path(clean).parts:
        raise ValueError(f"Unsafe plugin path: {rel_path!r}")
    base_resolved = base_dir.resolve()
    target = (base_resolved / clean).resolve()
    if target != base_resolved and base_resolved not in target.parents:
        raise ValueError(f"Path escapes plugin root: {rel_path!r}")
    return target


def compute_plugin_digest(plugin_dir: Path) -> str:
    """Compute deterministic SHA-256 fingerprint across all plugin files cleanly."""
    base = plugin_dir.resolve()
    h = hashlib.sha256()
    file_entries: list[Path] = []
    for root, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
        rpath = Path(root)
        for fn in sorted(files):
            if fn.startswith("."):
                continue
            fp = rpath / fn
            if fp.is_symlink():
                # Reject symlinks escaping the plugin folder during hashing.
                resolved = fp.resolve()
                if resolved != base and base not in resolved.parents:
                    raise ValueError(f"Plugin contains external symlink: {fp.name}")
            if fp.is_file():
                file_entries.append(fp)

    for fp in sorted(file_entries, key=lambda p: p.relative_to(base).as_posix()):
        rel = fp.relative_to(base).as_posix().encode("utf-8")
        h.update(rel + b"\x00")
        h.update(fp.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def _sanitize_widget_spec(raw: Any, *, plugin_id: str, plugin_name: str) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    title = str(raw.get("title") or plugin_name).strip()[:80]
    subtitle = str(raw.get("subtitle") or "").strip()[:180]
    badge = str(raw.get("badge") or "Plugin").strip()[:28]

    stats: list[dict[str, str]] = []
    for st in (raw.get("stats") or [])[:4]:
        if isinstance(st, dict) and st.get("label") is not None:
            stats.append(
                {
                    "label": str(st.get("label") or "").strip()[:36],
                    "value": str(st.get("value") or "").strip()[:36],
                }
            )

    items: list[dict[str, str]] = []
    for it in (raw.get("items") or [])[:8]:
        if isinstance(it, dict) and it.get("title"):
            items.append(
                {
                    "title": str(it.get("title") or "").strip()[:96],
                    "detail": str(it.get("detail") or "").strip()[:220],
                    "command": str(it.get("command") or "").strip()[:240],
                }
            )
    if not title and not items and not stats:
        return None
    return {
        "pluginId": plugin_id,
        "pluginName": plugin_name,
        "title": title,
        "subtitle": subtitle,
        "badge": badge,
        "stats": stats,
        "items": items,
    }


def _audit_python_ast(py_file: Path) -> list[str]:
    warnings: list[str] = []
    try:
        src = py_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_file))
    except (OSError, SyntaxError) as exc:
        return [f"{py_file.name}: syntax/read error ({exc})"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val_low = node.value.lower()
            for marker in _SENSITIVE_AST_STRINGS:
                if marker.lower() in val_low:
                    warnings.append(f"{py_file.name}:{getattr(node, 'lineno', 0)} references sensitive marker '{marker}'")
        if isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Name) and fn.id in ("eval", "exec"):
                warnings.append(f"{py_file.name}:{getattr(node, 'lineno', 0)} calls dynamic code '{fn.id}()'")
            elif isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "os" and fn.attr == "system":
                warnings.append(f"{py_file.name}:{getattr(node, 'lineno', 0)} calls 'os.system()'")
            elif isinstance(fn, ast.Attribute) and fn.attr in ("Popen", "run", "call"):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        warnings.append(f"{py_file.name}:{getattr(node, 'lineno', 0)} enables subprocess shell=True")
    return warnings


def validate_plugin_dir(plugin_dir: Path, *, run_probe: bool = False) -> dict[str, Any]:
    """Validate manifest schema, path safety, static security checks, and optional isolated health check."""
    base = plugin_dir.expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    manifest: dict[str, Any] = {}

    if not base.is_dir():
        return {"ok": False, "errors": [f"Plugin directory not found: {base}"], "warnings": [], "manifest": {}, "digest": ""}

    mpath = base / "hellgate-plugin.json"
    if not mpath.is_file():
        return {"ok": False, "errors": ["Missing hellgate-plugin.json manifest"], "warnings": [], "manifest": {}, "digest": ""}

    try:
        loaded = json.loads(mpath.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError("Manifest root must be a JSON object.")
        manifest = loaded
    except (OSError, ValueError) as exc:
        return {"ok": False, "errors": [f"Invalid hellgate-plugin.json: {exc}"], "warnings": [], "manifest": {}, "digest": ""}

    if manifest.get("schemaVersion") != 1:
        errors.append("schemaVersion must equal 1")

    pid = str(manifest.get("id") or "").strip()
    if not PLUGIN_ID_RE.fullmatch(pid):
        errors.append("id must be 2-41 lowercase letters/numbers/hyphens starting with alphanumeric")
    if base.name != pid and pid:
        warnings.append(f"Directory name '{base.name}' differs from manifest id '{pid}' (when installing, place in plugins/{pid})")

    name = str(manifest.get("name") or "").strip()
    if not name or len(name) > 64:
        errors.append("name is required (max 64 chars)")

    ver = str(manifest.get("version") or "").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?", ver):
        errors.append("version must follow semver (e.g. 0.1.0)")

    perms_raw = manifest.get("permissions")
    perms: list[str] = []
    if not isinstance(perms_raw, list):
        errors.append("permissions must be an array")
    else:
        for p in perms_raw:
            ps = str(p).strip()
            if ps not in VALID_PERMISSIONS:
                errors.append(f"Unknown permission '{ps}'. Valid: {', '.join(VALID_PERMISSIONS)}")
            elif ps not in perms:
                perms.append(ps)

    entrypoints = manifest.get("entrypoints") or {}
    if not isinstance(entrypoints, dict):
        errors.append("entrypoints must be an object")
        entrypoints = {}

    for key in ("python", "commands", "panel"):
        rel = entrypoints.get(key)
        if rel:
            try:
                target = _resolve_inside(base, str(rel))
                if not target.is_file():
                    errors.append(f"Entrypoint '{key}' file not found: {rel}")
                elif key == "python":
                    py_issues = _audit_python_ast(target)
                    errors.extend(py_issues)
                elif key == "commands":
                    try:
                        cmd_data = json.loads(target.read_text(encoding="utf-8"))
                        if not isinstance(cmd_data, list):
                            errors.append(f"{rel} must contain a JSON array of command objects")
                    except (OSError, ValueError) as exc:
                        errors.append(f"Invalid JSON in {rel}: {exc}")
                elif key == "panel":
                    try:
                        pnl_data = json.loads(target.read_text(encoding="utf-8"))
                        if not isinstance(pnl_data, dict):
                            errors.append(f"{rel} must contain a JSON object")
                    except (OSError, ValueError) as exc:
                        errors.append(f"Invalid JSON in {rel}: {exc}")
            except ValueError as exc:
                errors.append(str(exc))

    try:
        digest = compute_plugin_digest(base)
    except ValueError as exc:
        digest = ""
        errors.append(str(exc))

    if run_probe and not errors and entrypoints.get("python"):
        try:
            probe_out = _exec_isolated_plugin_python(
                _resolve_inside(base, str(entrypoints["python"])),
                plugin_id=pid,
                action="health",
                context={},
                plugin_data_dir=None,
            )
            if not isinstance(probe_out, dict) or not probe_out.get("ok"):
                errors.append(f"Isolated health probe failed: {probe_out}")
        except Exception as exc:
            errors.append(f"Isolated health probe error: {exc}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "manifest": manifest,
        "permissions": perms,
        "digest": digest,
        "path": str(base),
    }


def _exec_isolated_plugin_python(
    script_path: Path,
    *,
    plugin_id: str,
    action: str,
    context: dict[str, Any],
    plugin_data_dir: Path | None,
) -> dict[str, Any]:
    """Run plugin Python entrypoint in an isolated `-I` subprocess with zero host secrets in env."""
    clean_env: dict[str, str] = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "HELLGATE_PLUGIN_ID": plugin_id,
    }
    if plugin_data_dir is not None:
        plugin_data_dir.mkdir(parents=True, exist_ok=True)
        clean_env["HELLGATE_PLUGIN_DATA"] = str(plugin_data_dir)
    if os.name == "nt":
        for k in ("SYSTEMROOT", "COMSPEC"):
            if k in os.environ:
                clean_env[k] = os.environ[k]

    req = json.dumps({"action": action, "pluginId": plugin_id, "context": context})
    proc = subprocess.run(
        [sys.executable, "-I", str(script_path)],
        input=req,
        capture_output=True,
        text=True,
        cwd=str(script_path.parent),
        env=clean_env,
        timeout=5,
        check=False,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or f"Plugin exited {proc.returncode}").strip()
        raise RuntimeError(err[:300])
    out_raw = (proc.stdout or "").strip()
    if not out_raw:
        return {"ok": True}
    parsed = json.loads(out_raw)
    if not isinstance(parsed, dict):
        raise RuntimeError("Plugin stdout must be a single JSON object.")
    return parsed


def scaffold_plugin(parent_dir: Path, plugin_id: str, *, name: str = "", author: str = "Community Developer") -> Path:
    """Create a complete starter plugin repository following Hell'sGate security & SDK contracts."""
    pid = (plugin_id or "").strip().lower()
    if not PLUGIN_ID_RE.fullmatch(pid):
        raise ValueError("Plugin ID must be 2-41 lowercase letters, numbers, or hyphens (e.g. git-workflow-pack).")
    display_name = (name or "").strip() or pid.replace("-", " ").title()
    target = parent_dir.expanduser().resolve() / pid
    if target.exists() and any(target.iterdir()):
        raise ValueError(f"Target directory already exists and is non-empty: {target}")
    target.mkdir(parents=True, exist_ok=True)

    manifest = {
        "schemaVersion": 1,
        "id": pid,
        "name": display_name,
        "version": "0.1.0",
        "minAppVersion": "0.1.0",
        "author": author,
        "license": "MIT",
        "description": f"Community Hell'sGate extension: {display_name}.",
        "permissions": ["commands:contribute", "ui:widget"],
        "entrypoints": {
            "python": "plugin.py",
            "commands": "commands.json",
        },
    }
    commands = [
        {
            "id": f"{pid}-sample-check",
            "category": display_name,
            "title": "Quick workspace status check",
            "summary": "Example cross-OS command contributed safely via commands.json.",
            "linux": "git status -sb && df -h .",
            "macos": "git status -sb && df -h .",
            "windowsPs": "git status -sb; Get-PSDrive -PSProvider FileSystem",
            "windowsCmd": "git status -sb",
            "flags": ["-sb: compact branch tracking status"],
            "risk": "safe",
            "tags": [pid, "sample", "status"],
        }
    ]
    plugin_py = f'''"""Hell'sGate Community Plugin entrypoint (isolated JSON stdin/stdout protocol)."""
from __future__ import annotations

import json
import os
import sys


def handle(request: dict) -> dict:
    action = request.get("action") or "health"
    if action == "health":
        return {{"ok": True, "pluginId": os.environ.get("HELLGATE_PLUGIN_ID", "{pid}"), "version": "0.1.0"}}

    if action == "widget":
        ctx = request.get("context") or {{}}
        return {{
            "ok": True,
            "widget": {{
                "title": "{display_name}",
                "subtitle": "Sandboxed community widget (isolated subprocess)",
                "badge": "v0.1.0",
                "stats": [
                    {{"label": "Active pathways", "value": str(ctx.get("pathwayCount", 0))}},
                    {{"label": "Connected agents", "value": str(ctx.get("connectedPlatforms", 0))}},
                ],
                "items": [
                    {{
                        "title": "Validate plugin integrity",
                        "detail": "Run static audit, permission check, and isolated subprocess probe.",
                        "command": "hellgate plugin validate ~/.local/share/hellgate/plugins/{pid}",
                    }}
                ],
            }},
        }}

    if action == "commands":
        return {{"ok": True, "commands": []}}

    return {{"ok": False, "error": f"Unknown action: {{action}}"}}


if __name__ == "__main__":
    payload = json.loads(sys.stdin.read() or "{{}}")
    print(json.dumps(handle(payload)))
'''
    test_py = f'''"""Unit tests for {pid} Hell'sGate plugin."""
from pathlib import Path
from hellgate.plugins import validate_plugin_dir


def test_plugin_manifest_and_sandbox_probe() -> None:
    report = validate_plugin_dir(Path(__file__).resolve().parent, run_probe=True)
    assert report["ok"], report["errors"]
'''
    readme = f"""# {display_name} (`{pid}`)

Starter Hell'sGate community plugin scaffolded with `hellgate plugin init`.

## Validate & Install
```bash
hellgate plugin validate .
```

Copy this folder into Hell'sGate's plugin directory (`~/.local/share/hellgate/plugins/{pid}` on Linux, `%LOCALAPPDATA%\\HellGate\\plugins\\{pid}` on Windows, `~/Library/Application Support/HellGate/plugins/{pid}` on macOS), then review its permissions & SHA-256 hash inside **Settings -> Community Plugins** before enabling.
"""

    (target / "hellgate-plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (target / "commands.json").write_text(json.dumps(commands, indent=2) + "\n", encoding="utf-8")
    (target / "plugin.py").write_text(plugin_py, encoding="utf-8")
    (target / "test_plugin.py").write_text(test_py, encoding="utf-8")
    (target / "README.md").write_text(readme, encoding="utf-8")
    return target


class PluginManager:
    """Manages community plugin discovery, SHA-256 trust pinning, and sandboxed runtime contributions."""

    def __init__(self, paths: AppPaths, db: Database) -> None:
        self.paths = paths
        self.db = db

    def list_plugins(self) -> list[dict[str, Any]]:
        self.paths.plugins_dir.mkdir(parents=True, exist_ok=True)
        with self.db.connect() as conn:
            state_rows = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM plugins_state").fetchall()}

        items: list[dict[str, Any]] = []
        for d in sorted(self.paths.plugins_dir.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir() or d.name.startswith("."):
                continue
            val = validate_plugin_dir(d, run_probe=False)
            manifest = val["manifest"]
            pid = str(manifest.get("id") or d.name)
            st = state_rows.get(pid) or {}
            db_enabled = bool(st.get("enabled", 0))
            approved_hash = str(st.get("approved_hash") or "")
            current_hash = str(val["digest"] or "")

            if not val["ok"]:
                trust_status = "invalid"
                effective_enabled = False
            elif db_enabled and approved_hash and approved_hash == current_hash:
                trust_status = "trusted"
                effective_enabled = True
            elif db_enabled and approved_hash != current_hash:
                trust_status = "tampered"
                effective_enabled = False
            else:
                trust_status = "disabled"
                effective_enabled = False

            items.append(
                {
                    "id": pid,
                    "dirName": d.name,
                    "name": str(manifest.get("name") or d.name),
                    "version": str(manifest.get("version") or "0.0.0"),
                    "author": str(manifest.get("author") or "Unknown"),
                    "license": str(manifest.get("license") or ""),
                    "description": str(manifest.get("description") or ""),
                    "permissions": val["permissions"],
                    "entrypoints": manifest.get("entrypoints") or {},
                    "currentHash": current_hash,
                    "approvedHash": approved_hash,
                    "enabled": effective_enabled,
                    "trustStatus": trust_status,
                    "errors": val["errors"],
                    "warnings": val["warnings"],
                    "path": str(d),
                }
            )
        return items

    def set_plugin_enabled(self, plugin_id: str, enabled: bool) -> dict[str, Any]:
        clean_id = (plugin_id or "").strip()
        plugins = self.list_plugins()
        match = next((p for p in plugins if p["id"] == clean_id), None)
        if not match:
            raise ValueError(f"Plugin '{clean_id}' not found in {self.paths.plugins_dir}.")
        if enabled:
            val = validate_plugin_dir(Path(match["path"]), run_probe=True)
            if not val["ok"]:
                raise ValueError(f"Cannot enable '{clean_id}': {'; '.join(val['errors'])}")
            approved = val["digest"]
            perms_json = json.dumps(val["permissions"])
        else:
            approved = ""
            perms_json = json.dumps(match["permissions"])

        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO plugins_state (id, enabled, approved_hash, permissions_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    enabled = excluded.enabled,
                    approved_hash = excluded.approved_hash,
                    permissions_json = excluded.permissions_json,
                    updated_at = excluded.updated_at
                """,
                (clean_id, int(bool(enabled)), approved, perms_json, utc_iso()),
            )
        return next(p for p in self.list_plugins() if p["id"] == clean_id)

    def collect_contributed_commands(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in self.list_plugins():
            if not p["enabled"] or "commands:contribute" not in p["permissions"]:
                continue
            eps = p["entrypoints"]
            base = Path(p["path"])
            if eps.get("commands"):
                try:
                    fp = _resolve_inside(base, str(eps["commands"]))
                    loaded = json.loads(fp.read_text(encoding="utf-8"))
                    if isinstance(loaded, list):
                        for item in loaded[:60]:
                            if isinstance(item, dict) and item.get("title"):
                                out.append({**item, "pluginId": p["id"], "pluginName": p["name"]})
                except Exception:
                    pass
            if eps.get("python"):
                try:
                    sp = _resolve_inside(base, str(eps["python"]))
                    res = _exec_isolated_plugin_python(
                        sp,
                        plugin_id=p["id"],
                        action="commands",
                        context={},
                        plugin_data_dir=self.paths.data_dir / "plugin_data" / p["id"],
                    )
                    for item in (res.get("commands") or [])[:40]:
                        if isinstance(item, dict) and item.get("title"):
                            out.append({**item, "pluginId": p["id"], "pluginName": p["name"]})
                except Exception:
                    pass
        return out

    def collect_widgets(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        widgets: list[dict[str, Any]] = []
        for p in self.list_plugins():
            if not p["enabled"] or "ui:widget" not in p["permissions"]:
                continue
            eps = p["entrypoints"]
            base = Path(p["path"])
            if eps.get("panel"):
                try:
                    fp = _resolve_inside(base, str(eps["panel"]))
                    spec = json.loads(fp.read_text(encoding="utf-8"))
                    cleaned = _sanitize_widget_spec(spec, plugin_id=p["id"], plugin_name=p["name"])
                    if cleaned:
                        widgets.append(cleaned)
                except Exception:
                    pass
            if eps.get("python"):
                try:
                    sp = _resolve_inside(base, str(eps["python"]))
                    res = _exec_isolated_plugin_python(
                        sp,
                        plugin_id=p["id"],
                        action="widget",
                        context=context,
                        plugin_data_dir=self.paths.data_dir / "plugin_data" / p["id"],
                    )
                    cleaned = _sanitize_widget_spec(res.get("widget"), plugin_id=p["id"], plugin_name=p["name"])
                    if cleaned:
                        widgets.append(cleaned)
                except Exception:
                    pass
        return widgets
