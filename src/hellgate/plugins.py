"""Community Plugin Registry, SHA-256 trust pinning, isolated subprocess runner, and SDK scaffolder/validator."""
from __future__ import annotations

import ast
import hashlib
import importlib.resources
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from .config import AppPaths, windows_no_window_kwargs
from .db import Database, utc_iso

DEFAULT_PLUGIN_REGISTRY_URL = "https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/registry/community-plugins.json"
MAX_ARCHIVE_BYTES = 12 * 1024 * 1024
MAX_ARCHIVE_FILES = 250
GITHUB_SHORTHAND_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
PLUGIN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
VALID_PERMISSIONS = (
    "commands:contribute",
    "ui:widget",
    "ui:theme",
    "hooks:readonly",
    "agent:adapter",
)

ALLOWED_THEME_ACCENT_TOKENS = (
    "--accent",
    "--accent-ink",
    "--accent-text",
    "--accent-soft",
    "--border-accent",
)
ALLOWED_THEME_SURFACE_TOKENS = (
    "--bg-deep",
    "--bg",
    "--surface",
    "--surface-2",
    "--surface-3",
    "--border",
    "--border-strong",
    "--text",
    "--text-2",
    "--muted",
)
ALLOWED_THEME_TOKENS = ALLOWED_THEME_ACCENT_TOKENS + ALLOWED_THEME_SURFACE_TOKENS
_HEX_COLOR_RE = re.compile(r"\A#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\Z")
_RGBA_COLOR_RE = re.compile(
    r"\Argba\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*((?:0(?:\.\d+)?|1(?:\.0+)?|\.\d+))\s*\)\Z",
    re.IGNORECASE,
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


def _parse_semver(raw: str) -> tuple[int, ...]:
    core = str(raw or "").strip().split("-", 1)[0].split("+", 1)[0]
    nums: list[int] = []
    for part in core.split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:4])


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


def _sanitize_css_color(value: Any) -> str | None:
    """Strictly validate hex (#RGB/#RRGGBB/#RRGGBBAA) or rgba(r, g, b, a) color tokens."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s or len(s) > 48 or any(ch in s for ch in ("\n", "\r", ";", "{", "}", "/*")):
        return None
    if _HEX_COLOR_RE.fullmatch(s):
        return s.lower()
    m = _RGBA_COLOR_RE.fullmatch(s)
    if m:
        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
        alpha = float(m.group(4))
        if 0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255 and 0.0 <= alpha <= 1.0:
            alpha_str = f"{alpha:.3f}".rstrip("0").rstrip(".") or "0"
            return f"rgba({r}, {g}, {b}, {alpha_str})"
    return None


def _sanitize_theme_token_map(raw_map: Any, *, allowlist: tuple[str, ...]) -> dict[str, str]:
    if not isinstance(raw_map, dict):
        return {}
    allowed = set(allowlist)
    clean: dict[str, str] = {}
    for k, v in raw_map.items():
        if not isinstance(k, str):
            continue
        key = k.strip()
        if key not in allowed:
            continue
        color = _sanitize_css_color(v)
        if color is not None:
            clean[key] = color
    return clean


def _sanitize_theme_spec(raw: Any, *, plugin_id: str, plugin_name: str) -> dict[str, Any] | None:
    """Validate and sanitize plugin theme tokens against the strict CSS custom-property allowlist."""
    if not isinstance(raw, dict):
        return None
    tokens_full = _sanitize_theme_token_map(raw.get("tokensFull"), allowlist=ALLOWED_THEME_TOKENS)
    if not tokens_full and isinstance(raw.get("tokens"), dict):
        tokens_full = _sanitize_theme_token_map(raw.get("tokens"), allowlist=ALLOWED_THEME_TOKENS)

    tokens_accent = _sanitize_theme_token_map(raw.get("tokensAccent"), allowlist=ALLOWED_THEME_ACCENT_TOKENS)
    if not tokens_accent and tokens_full:
        tokens_accent = {k: v for k, v in tokens_full.items() if k in ALLOWED_THEME_ACCENT_TOKENS}
    if not tokens_full and tokens_accent:
        tokens_full = dict(tokens_accent)

    if not tokens_full and not tokens_accent:
        return None

    return {
        "pluginId": plugin_id,
        "pluginName": plugin_name,
        "name": str(raw.get("name") or raw.get("title") or plugin_name).strip()[:80],
        "source": str(raw.get("source") or "").strip()[:140],
        "scheme": "dark",
        "accent": tokens_accent.get("--accent") or tokens_full.get("--accent") or "",
        "tokensFull": tokens_full,
        "tokensAccent": tokens_accent,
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

    for key in ("python", "commands", "panel", "theme"):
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
                elif key == "theme":
                    try:
                        thm_data = json.loads(target.read_text(encoding="utf-8"))
                        if not isinstance(thm_data, dict):
                            errors.append(f"{rel} must contain a JSON object")
                        elif _sanitize_theme_spec(thm_data, plugin_id=pid or base.name, plugin_name=name or base.name) is None:
                            errors.append(f"{rel} must declare valid allowlisted theme color tokens")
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
        "HELLGATE_TARGET_PLATFORM": sys.platform,
    }
    for env_k in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "DBUS_SESSION_BUS_ADDRESS", "USERPROFILE"):
        if env_k in os.environ:
            clean_env[env_k] = os.environ[env_k]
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
        **windows_no_window_kwargs(),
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
                        "command": "hellsgate plugin validate ~/.local/share/hellgate/plugins/{pid}",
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

Starter Hell'sGate community plugin scaffolded with `hellsgate plugin init`.

## Validate & Install
```bash
hellsgate plugin validate .
```

Copy this folder into Hell'sGate's plugin directory (`~/.local/share/hellgate/plugins/{pid}` on Linux, `%LOCALAPPDATA%\\HellGate\\plugins\\{pid}` on Windows, `~/Library/Application Support/HellGate/plugins/{pid}` on macOS), then review its permissions & SHA-256 hash inside **Plugins & Store** (`#plugins`) before enabling.
"""

    (target / "hellgate-plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (target / "commands.json").write_text(json.dumps(commands, indent=2) + "\n", encoding="utf-8")
    (target / "plugin.py").write_text(plugin_py, encoding="utf-8")
    (target / "test_plugin.py").write_text(test_py, encoding="utf-8")
    (target / "README.md").write_text(readme, encoding="utf-8")
    return target


def _load_builtin_store_registry() -> dict[str, Any]:
    raw = importlib.resources.files("hellgate").joinpath("data", "plugin_registry.json").read_text(encoding="utf-8")
    parsed = json.loads(raw)
    return parsed if isinstance(parsed, dict) else {"schemaVersion": 1, "plugins": []}


def _fetch_remote_store_registry(url: str) -> dict[str, Any]:
    clean_url = (url or "").strip()
    parsed_u = urllib.parse.urlparse(clean_url)
    if parsed_u.scheme != "https" or not parsed_u.netloc:
        raise ValueError("Remote plugin registry URL must use https://")
    req = urllib.request.Request(clean_url, headers={"Accept": "application/json", "User-Agent": "HellsGate-PluginStore/0.1"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw = resp.read(1024 * 1024)
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), list):
        raise ValueError("Remote registry JSON must contain a 'plugins' array.")
    return data


def _copy_traversable_tree(src: Any, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    for child in src.iterdir():
        name = child.name
        if not name or name.startswith(".") or name == "__pycache__":
            continue
        out = dest_dir / name
        if child.is_dir():
            _copy_traversable_tree(child, out)
        else:
            out.write_bytes(child.read_bytes())


def _copy_local_tree_safe(src_dir: Path, dest_dir: Path) -> None:
    base = src_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    total_bytes = 0
    for root, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
        rpath = Path(root)
        for fn in sorted(files):
            if fn.startswith("."):
                continue
            fp = rpath / fn
            if fp.is_symlink():
                res = fp.resolve()
                if res != base and base not in res.parents:
                    raise ValueError(f"Rejected external symlink inside plugin source: {fp.name}")
            if not fp.is_file():
                continue
            count += 1
            total_bytes += fp.stat().st_size
            if count > MAX_ARCHIVE_FILES or total_bytes > MAX_ARCHIVE_BYTES:
                raise ValueError("Plugin exceeds safe size/file count limit (250 files / 12 MiB).")
            rel = fp.relative_to(base)
            target = (dest_dir / rel).resolve()
            if target != dest_dir.resolve() and dest_dir.resolve() not in target.parents:
                raise ValueError(f"Path traversal blocked: {rel}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp, target)


def _safe_rel_member(name: str) -> Path:
    clean = (name or "").strip().lstrip("./")
    if not clean or "\\" in clean or clean.startswith("/"):
        raise ValueError(f"Unsafe archive entry path: {name!r}")
    p = Path(clean)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"Archive path traversal rejected: {name!r}")
    return p


def _extract_zip_safe(raw_bytes: bytes, dest_dir: Path) -> None:
    dest_root = dest_dir.resolve()
    total_bytes = 0
    count = 0
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        for info in zf.infolist():
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise ValueError(f"Symlink entries in zip archives are blocked: {info.filename}")
            if info.is_dir():
                continue
            rel = _safe_rel_member(info.filename)
            if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
                continue
            count += 1
            if count > MAX_ARCHIVE_FILES:
                raise ValueError("Archive exceeds 250-file plugin limit.")
            target = (dest_root / rel).resolve()
            if target != dest_root and dest_root not in target.parents:
                raise ValueError(f"Zip path escape rejected: {info.filename}")
            data = zf.read(info)
            total_bytes += len(data)
            if total_bytes > MAX_ARCHIVE_BYTES:
                raise ValueError("Extracted plugin archive exceeds 12 MiB limit.")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


def _extract_tar_safe(raw_bytes: bytes, dest_dir: Path) -> None:
    dest_root = dest_dir.resolve()
    total_bytes = 0
    count = 0
    with tarfile.open(fileobj=io.BytesIO(raw_bytes), mode="r:*") as tf:
        for member in tf.getmembers():
            if member.issym() or member.islnk() or member.isdev() or member.ischr() or member.isblk() or member.isfifo():
                raise ValueError(f"Unsafe link/device entry in tar archive: {member.name}")
            if member.isdir():
                continue
            if not member.isfile():
                continue
            rel = _safe_rel_member(member.name)
            if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
                continue
            count += 1
            if count > MAX_ARCHIVE_FILES:
                raise ValueError("Archive exceeds 250-file plugin limit.")
            target = (dest_root / rel).resolve()
            if target != dest_root and dest_root not in target.parents:
                raise ValueError(f"Tar path escape rejected: {member.name}")
            fh = tf.extractfile(member)
            data = fh.read() if fh is not None else b""
            total_bytes += len(data)
            if total_bytes > MAX_ARCHIVE_BYTES:
                raise ValueError("Extracted plugin archive exceeds 12 MiB limit.")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


def _locate_plugin_manifest_root(stage_dir: Path, subdir: str = "") -> Path:
    sub = (subdir or "").strip().strip("/\\")
    if sub:
        cand = _resolve_inside(stage_dir, sub)
        if (cand / "hellgate-plugin.json").is_file():
            return cand
        top_dirs = [d for d in stage_dir.iterdir() if d.is_dir() and not d.name.startswith(".")]
        if len(top_dirs) == 1:
            wrapped = _resolve_inside(top_dirs[0], sub)
            if (wrapped / "hellgate-plugin.json").is_file():
                return wrapped
        raise ValueError(f"No hellgate-plugin.json found inside subdir '{sub}'.")

    if (stage_dir / "hellgate-plugin.json").is_file():
        return stage_dir
    top_dirs = [d for d in stage_dir.iterdir() if d.is_dir() and not d.name.startswith(".")]
    if len(top_dirs) == 1 and (top_dirs[0] / "hellgate-plugin.json").is_file():
        return top_dirs[0]
    raise ValueError("Source does not contain hellgate-plugin.json at its root (or single top-level directory).")


def _download_https_bytes(url: str) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Plugin URL downloads must use https://")
    req = urllib.request.Request(url, headers={"User-Agent": "HellsGate-PluginInstaller/0.1"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read(MAX_ARCHIVE_BYTES + 1)
    if len(data) > MAX_ARCHIVE_BYTES:
        raise ValueError("Remote plugin download exceeds 12 MiB limit.")
    return data


def _extract_github_or_archive(url: str, stage_dir: Path) -> None:
    clean = url.strip().rstrip("/")
    parsed = urllib.parse.urlparse(clean)
    low_path = parsed.path.lower()
    if low_path.endswith(".zip"):
        _extract_zip_safe(_download_https_bytes(clean), stage_dir)
        return
    if low_path.endswith((".tar.gz", ".tgz")):
        _extract_tar_safe(_download_https_bytes(clean), stage_dir)
        return

    if parsed.netloc.lower() in ("github.com", "www.github.com"):
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2:
            owner, repo = parts[0], parts[1].removesuffix(".git")
            # Direct GitHub tree URL (e.g. /owner/repo/tree/branch/subdir) is supported too.
            explicit_branch = parts[3] if len(parts) >= 4 and parts[2] == "tree" else ""
            branches = [explicit_branch] if explicit_branch else ["main", "master"]
            for br in branches:
                archive_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{br}.zip"
                try:
                    _extract_zip_safe(_download_https_bytes(archive_url), stage_dir)
                    return
                except Exception:
                    continue
            repo_git = f"https://github.com/{owner}/{repo}.git"
            git_bin = shutil.which("git")
            if git_bin:
                proc = subprocess.run(
                    [git_bin, "clone", "--depth=1", repo_git, str(stage_dir / repo)],
                    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
                    capture_output=True,
                    text=True,
                    timeout=25,
                    check=False,
                    **windows_no_window_kwargs(),
                )
                if proc.returncode == 0 and (stage_dir / repo).is_dir():
                    return
            raise ValueError(f"Could not download GitHub repository '{owner}/{repo}' archive or clone.")

    raw = _download_https_bytes(clean)
    try:
        _extract_zip_safe(raw, stage_dir)
    except Exception:
        _extract_tar_safe(raw, stage_dir)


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

    def list_store_catalog(self, *, refresh: bool = False, registry_url: str = "") -> dict[str, Any]:
        """Return curated + optional remote community plugin store catalog annotated with local install state."""
        reg_url = (registry_url or "").strip() or DEFAULT_PLUGIN_REGISTRY_URL
        base_reg = _load_builtin_store_registry()
        entries: dict[str, dict[str, Any]] = {}
        for item in base_reg.get("plugins") or []:
            if isinstance(item, dict) and item.get("id"):
                entries[str(item["id"])] = {**item, "bundled": bool(item.get("bundledPack"))}

        refreshed = False
        warning = ""
        cache_key = "plugin_store_remote_cache"
        if refresh:
            try:
                remote = _fetch_remote_store_registry(reg_url)
                refreshed = True
                with self.db.connect() as conn:
                    conn.execute(
                        "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                        (cache_key, json.dumps(remote)),
                    )
            except Exception as exc:
                warning = f"Could not refresh remote registry ({exc}); showing curated offline store."

        with self.db.connect() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = ?", (cache_key,)).fetchone()
        if row and row["value"]:
            try:
                cached = json.loads(row["value"])
                for item in cached.get("plugins") or []:
                    if isinstance(item, dict) and item.get("id"):
                        pid = str(item["id"])
                        merged = {**(entries.get(pid) or {}), **item}
                        if entries.get(pid, {}).get("bundledPack"):
                            merged["bundledPack"] = entries[pid]["bundledPack"]
                            merged["bundled"] = True
                        entries[pid] = merged
            except (ValueError, TypeError):
                pass

        installed_map = {p["id"]: p for p in self.list_plugins()}
        items_out: list[dict[str, Any]] = []
        for pid, entry in entries.items():
            inst = installed_map.get(pid)
            store_ver = str(entry.get("version") or "0.1.0")
            inst_ver = inst["version"] if inst else ""
            update_avail = bool(inst and _parse_semver(store_ver) > _parse_semver(inst_ver))
            items_out.append(
                {
                    "id": pid,
                    "name": str(entry.get("name") or pid),
                    "version": store_ver,
                    "author": str(entry.get("author") or "Community"),
                    "license": str(entry.get("license") or "MIT"),
                    "category": str(entry.get("category") or "Community"),
                    "description": str(entry.get("description") or ""),
                    "permissions": list(entry.get("permissions") or []),
                    "tags": list(entry.get("tags") or []),
                    "bundled": bool(entry.get("bundledPack")),
                    "bundledPack": str(entry.get("bundledPack") or ""),
                    "sourceUrl": str(entry.get("sourceUrl") or ""),
                    "subdir": str(entry.get("subdir") or ""),
                    "repoUrl": str(entry.get("repoUrl") or entry.get("sourceUrl") or ""),
                    "installed": bool(inst),
                    "installedVersion": inst_ver,
                    "updateAvailable": update_avail,
                    "trustStatus": inst["trustStatus"] if inst else "not_installed",
                }
            )
        return {
            "registryName": str(base_reg.get("registryName") or "Hell'sGate Community Plugin Store"),
            "registryUrl": reg_url,
            "submitGuideUrl": str(base_reg.get("submitGuideUrl") or ""),
            "refreshed": refreshed,
            "warning": warning,
            "items": items_out,
        }

    def install_plugin_from_source(
        self,
        source: str,
        *,
        subdir: str = "",
        overwrite: bool = False,
        registry_url: str = "",
    ) -> dict[str, Any]:
        """Safely install a plugin from Store ID, GitHub repo/URL, archive (.zip/.tar.gz), or local folder."""
        src = (source or "").strip()
        if not src:
            raise ValueError("Specify a Store plugin ID, GitHub repo URL, owner/repo, or local folder path.")

        sub_override = (subdir or "").strip()
        self.paths.plugins_dir.mkdir(parents=True, exist_ok=True)
        catalog = self.list_store_catalog(refresh=False, registry_url=registry_url)
        store_key = src[6:] if src.startswith("store:") else src
        store_match = next((it for it in catalog["items"] if it["id"] == store_key), None)

        with tempfile.TemporaryDirectory(prefix="hg-plg-stage-") as td:
            stage = Path(td)
            cand_dir: Path | None = None

            if store_match and store_match.get("bundledPack") and not Path(src).expanduser().exists():
                pack_id = str(store_match["bundledPack"])
                pack_res = importlib.resources.files("hellgate").joinpath("data", "plugin_packs", pack_id)
                cand_dir = stage / pack_id
                _copy_traversable_tree(pack_res, cand_dir)
            elif store_match and store_match.get("sourceUrl") and src.startswith("store:"):
                _extract_github_or_archive(str(store_match["sourceUrl"]), stage)
                cand_dir = _locate_plugin_manifest_root(stage, sub_override or str(store_match.get("subdir") or ""))
            else:
                local_path = Path(src).expanduser()
                if local_path.is_dir():
                    raw_src = _resolve_inside(local_path, sub_override) if sub_override else local_path.resolve()
                    _copy_local_tree_safe(raw_src, stage / "copied")
                    cand_dir = _locate_plugin_manifest_root(stage / "copied", "")
                elif local_path.is_file():
                    raw_bytes = local_path.read_bytes()
                    if len(raw_bytes) > MAX_ARCHIVE_BYTES:
                        raise ValueError("Local plugin archive exceeds 12 MiB limit.")
                    low_name = local_path.name.lower()
                    if low_name.endswith(".zip"):
                        _extract_zip_safe(raw_bytes, stage)
                    elif low_name.endswith((".tar.gz", ".tgz")):
                        _extract_tar_safe(raw_bytes, stage)
                    else:
                        raise ValueError("Local archive file must be .zip, .tar.gz, or .tgz.")
                    cand_dir = _locate_plugin_manifest_root(stage, sub_override)
                elif GITHUB_SHORTHAND_RE.fullmatch(src):
                    gh_url = f"https://github.com/{src}"
                    _extract_github_or_archive(gh_url, stage)
                    cand_dir = _locate_plugin_manifest_root(stage, sub_override)
                elif src.startswith("https://"):
                    # Parse optional `/tree/<branch>/<subdir>` cleanly if no explicit subdir passed.
                    parsed_u = urllib.parse.urlparse(src)
                    inferred_sub = sub_override
                    if not inferred_sub and parsed_u.netloc.lower() in ("github.com", "www.github.com"):
                        parts = [p for p in parsed_u.path.split("/") if p]
                        if len(parts) > 4 and parts[2] == "tree":
                            inferred_sub = "/".join(parts[4:])
                    _extract_github_or_archive(src, stage)
                    cand_dir = _locate_plugin_manifest_root(stage, inferred_sub)
                else:
                    raise ValueError(
                        "Unsupported plugin source. Enter a Store ID, owner/repo, https:// URL, .zip/.tar.gz file, or local directory."
                    )

            val = validate_plugin_dir(cand_dir, run_probe=True)
            if not val["ok"]:
                raise ValueError(f"Installed plugin failed SDK security/validation: {'; '.join(val['errors'])}")
            pid = str(val["manifest"].get("id") or "").strip()
            if not PLUGIN_ID_RE.fullmatch(pid):
                raise ValueError(f"Invalid plugin ID inside manifest: {pid!r}")

            dest = (self.paths.plugins_dir / pid).resolve()
            if dest.parent != self.paths.plugins_dir.resolve():
                raise ValueError("Invalid target plugin destination.")
            if dest.exists():
                if not overwrite:
                    raise ValueError(f"Plugin '{pid}' is already installed. Remove it first or pass overwrite.")
                shutil.rmtree(dest)
            _copy_local_tree_safe(cand_dir, dest)

        # Explicitly reset enabled state so newly installed plugins always require trust review first.
        with self.db.connect() as conn:
            conn.execute("DELETE FROM plugins_state WHERE id = ?", (pid,))

        installed_item = next(p for p in self.list_plugins() if p["id"] == pid)
        return installed_item

    def remove_plugin(self, plugin_id: str) -> None:
        clean_id = (plugin_id or "").strip()
        if not PLUGIN_ID_RE.fullmatch(clean_id):
            raise ValueError(f"Invalid plugin ID: {plugin_id!r}")
        base = self.paths.plugins_dir.resolve()
        target = (base / clean_id).resolve()
        if target.parent != base:
            raise ValueError("Plugin path escapes plugins directory.")
        if target.is_symlink():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)
        elif not target.exists():
            raise ValueError(f"Plugin '{clean_id}' is not installed.")
        with self.db.connect() as conn:
            conn.execute("DELETE FROM plugins_state WHERE id = ?", (clean_id,))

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

    def get_theme_mode(self) -> str:
        with self.db.connect() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = ?", ("plugin_theme_mode",)).fetchone()
        val = str(row["value"]).strip().lower() if row and row["value"] else "full"
        return val if val in ("full", "accent") else "full"

    def set_theme_mode(self, mode: str) -> str:
        clean = (mode or "").strip().lower()
        if clean not in ("full", "accent"):
            raise ValueError("Theme mode must be 'full' or 'accent'.")
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                ("plugin_theme_mode", clean),
            )
        return clean

    def collect_active_theme(self, mode: str | None = None) -> dict[str, Any] | None:
        if mode is None:
            active_mode = self.get_theme_mode()
        else:
            active_mode = (mode or "").strip().lower()
            if active_mode not in ("full", "accent"):
                raise ValueError("Theme mode must be 'full' or 'accent'.")

        for p in self.list_plugins():
            if not p["enabled"] or "ui:theme" not in p["permissions"]:
                continue
            eps = p["entrypoints"]
            base = Path(p["path"])
            cleaned: dict[str, Any] | None = None

            if eps.get("python"):
                try:
                    sp = _resolve_inside(base, str(eps["python"]))
                    res = _exec_isolated_plugin_python(
                        sp,
                        plugin_id=p["id"],
                        action="theme",
                        context={"mode": active_mode},
                        plugin_data_dir=self.paths.data_dir / "plugin_data" / p["id"],
                    )
                    if res.get("ok"):
                        raw_thm = res.get("theme") if isinstance(res.get("theme"), dict) else res
                        cleaned = _sanitize_theme_spec(raw_thm, plugin_id=p["id"], plugin_name=p["name"])
                except Exception:
                    cleaned = None

            if cleaned is None and eps.get("theme"):
                try:
                    fp = _resolve_inside(base, str(eps["theme"]))
                    raw_thm = json.loads(fp.read_text(encoding="utf-8"))
                    cleaned = _sanitize_theme_spec(raw_thm, plugin_id=p["id"], plugin_name=p["name"])
                except Exception:
                    cleaned = None

            if cleaned is not None:
                tokens = dict(cleaned["tokensAccent"] if active_mode == "accent" else cleaned["tokensFull"])
                return {
                    **cleaned,
                    "mode": active_mode,
                    "tokens": tokens,
                }
        return None
