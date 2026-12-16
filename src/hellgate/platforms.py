"""Agentic platform registry, connect/disconnect state, multi-account profile isolation & runners."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

from .config import AppPaths, load_settings
from .db import Database, utc_iso
from .terminal import spawn_terminal

SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$")


def _validate_id(raw: str, label: str = "Identifier") -> str:
    clean = (raw or "").strip()
    if clean in (".", "..") or ".." in clean or not SAFE_ID_RE.fullmatch(clean):
        raise ValueError(f"{label} must start with alphanumeric and use letters, numbers, '.', '_' or '-' (max 48 chars).")
    return clean


def _link_or_copy(src: Path, dst: Path) -> None:
    if not src.exists() or dst.exists() or dst.is_symlink():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        dst.symlink_to(src, target_is_directory=src.is_dir())
    except OSError:
        # Windows without Developer Mode symlink rights falls back cleanly to copying.
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif src.is_file():
            shutil.copy2(src, dst)


def _merge_json_keys(src: Path, dst: Path) -> None:
    if not src.is_file():
        return
    try:
        src_data = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(src_data, dict):
            return
    except (OSError, ValueError):
        return
    dst_data: dict[str, Any] = {}
    if dst.is_file() and not dst.is_symlink():
        try:
            loaded = json.loads(dst.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                dst_data = loaded
        except (OSError, ValueError):
            pass
    elif dst.exists():
        return
    changed = False
    merged = dict(dst_data)
    for k, v in src_data.items():
        if k not in merged:
            merged[k] = v
            changed = True
        elif isinstance(v, dict) and isinstance(merged.get(k), dict):
            sub = dict(merged[k])
            sub_changed = False
            for sk, sv in v.items():
                if sk not in sub:
                    sub[sk] = sv
                    sub_changed = True
            if sub_changed:
                merged[k] = sub
                changed = True
    if not dst.exists() or changed:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")


def sync_platform_profile_assets(platform_id: str, profile_dir: Path) -> None:
    """Link/merge shared host skills and MCP definitions cleanly into an isolated profile directory."""
    home = Path.home()
    profile_dir.mkdir(parents=True, exist_ok=True)
    if (profile_dir.resolve() == home.resolve()):
        return

    # Universal `.agents/skills` (used by agy, opencode, claude, codex, etc.)
    _link_or_copy(home / ".agents", profile_dir / ".agents")

    if platform_id == "agy":
        gem_src = home / ".gemini"
        gem_dst = profile_dir / ".gemini"
        if gem_src.is_dir():
            for sub in ("skills", "rules", "plugins", "commands", "agents"):
                _link_or_copy(gem_src / "config" / sub, gem_dst / "config" / sub)
            _link_or_copy(gem_src / "config" / "mcp_config.json", gem_dst / "config" / "mcp_config.json")
            _merge_json_keys(gem_src / "config" / "config.json", gem_dst / "config" / "config.json")
            _merge_json_keys(gem_src / "settings.json", gem_dst / "settings.json")
            for sub in ("skills", "mcp", "plugin_data", "hooks"):
                _link_or_copy(gem_src / "antigravity-cli" / sub, gem_dst / "antigravity-cli" / sub)
            _merge_json_keys(
                gem_src / "antigravity-cli" / "mcp_oauth_tokens.json",
                gem_dst / "antigravity-cli" / "mcp_oauth_tokens.json",
            )
    elif platform_id == "opencode":
        oc_src = home / ".config" / "opencode"
        oc_dst = profile_dir / ".config" / "opencode"
        if oc_src.is_dir():
            oc_dst.mkdir(parents=True, exist_ok=True)
            for name in ("AGENTS.md", "skills", "plugins"):
                _link_or_copy(oc_src / name, oc_dst / name)
            _merge_json_keys(oc_src / "opencode.json", oc_dst / "opencode.json")
    elif platform_id == "claude":
        cl_src = home / ".claude"
        cl_dst = profile_dir / ".claude"
        if cl_src.is_dir():
            cl_dst.mkdir(parents=True, exist_ok=True)
            for name in ("skills", "commands", "agents", "CLAUDE.md", "settings.json"):
                _link_or_copy(cl_src / name, cl_dst / name)
    elif platform_id == "codex":
        cx_src = home / ".codex"
        cx_dst = profile_dir / ".codex"
        if cx_src.is_dir():
            cx_dst.mkdir(parents=True, exist_ok=True)
            for name in ("skills", "AGENTS.md", "config.toml"):
                _link_or_copy(cx_src / name, cx_dst / name)


class PlatformManager:
    """Handles platform connections, custom CLIs, multi-account isolation, and AGY manager bridge."""

    def __init__(self, paths: AppPaths, db: Database) -> None:
        self.paths = paths
        self.db = db

    def find_binary(self, binary_name: str, configured_path: str = "") -> str:
        if configured_path:
            p = Path(configured_path).expanduser()
            if p.is_file():
                return str(p)
        if binary_name:
            found = shutil.which(binary_name)
            if found:
                return found
            home = Path.home()
            extra_dirs = [
                home / ".local" / "bin",
                home / ".npm-global" / "bin",
                home / ".cargo" / "bin",
                Path("/opt/homebrew/bin"),
                Path("/usr/local/bin"),
            ]
            if os.name == "nt":
                appdata = os.environ.get("APPDATA")
                localappdata = os.environ.get("LOCALAPPDATA")
                if appdata:
                    extra_dirs.append(Path(appdata) / "npm")
                if localappdata:
                    extra_dirs.append(Path(localappdata) / "Microsoft" / "WinGet" / "Links")
            existing_dirs = [str(d) for d in extra_dirs if d.is_dir()]
            if existing_dirs:
                found_extra = shutil.which(binary_name, path=os.pathsep.join(existing_dirs))
                if found_extra:
                    return found_extra
        return ""

    def agy_manager_bin(self) -> str:
        return self.find_binary("agy-cli-manager")

    def agy_manager_status(self, *, refresh: bool = False, include_doctor: bool = True) -> dict[str, Any]:
        mgr = self.agy_manager_bin()
        if not mgr:
            return {"available": False, "active": None, "accounts": [], "instances": [], "doctor": {"ok": True, "problems": 0, "checks": []}}
        try:
            args = [mgr, "list", "--usage"]
            if refresh:
                args.append("--refresh")
            args.append("--json")
            proc = subprocess.run(args, capture_output=True, text=True, timeout=45 if refresh else 12, check=False)
            if proc.returncode != 0:
                return {"available": False, "error": (proc.stderr or proc.stdout).strip(), "accounts": [], "instances": []}
            listing = json.loads(proc.stdout)
        except Exception as exc:
            return {"available": False, "error": str(exc), "accounts": [], "instances": []}

        doctor = {"ok": True, "problems": 0, "checks": []}
        if include_doctor:
            try:
                dproc = subprocess.run([mgr, "doctor", "--json"], capture_output=True, text=True, timeout=12, check=False)
                if dproc.stdout.strip():
                    doctor = json.loads(dproc.stdout)
            except Exception:
                pass
        return {
            "available": True,
            "active": listing.get("active"),
            "accounts": listing.get("accounts") or [],
            "instances": listing.get("running_instances") or [],
            "doctor": doctor,
        }

    def list_platforms(self, *, include_agy_live: bool = False) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            p_rows = conn.execute("SELECT * FROM platforms ORDER BY is_custom ASC, id ASC").fetchall()
            prof_rows = conn.execute("SELECT * FROM agent_profiles ORDER BY platform_id ASC, is_default DESC, name ASC").fetchall()

        profiles_by_platform: dict[str, list[dict[str, Any]]] = {}
        for pr in prof_rows:
            profiles_by_platform.setdefault(pr["platform_id"], []).append(
                {
                    "id": pr["id"],
                    "platformId": pr["platform_id"],
                    "name": pr["name"],
                    "label": pr["label"] or pr["name"],
                    "accountEmail": pr["account_email"],
                    "profileDir": pr["profile_dir"],
                    "isDefault": bool(pr["is_default"]),
                    "source": "hellgate",
                }
            )

        agy_live = self.agy_manager_status(include_doctor=False) if include_agy_live else None
        out: list[dict[str, Any]] = []
        for r in p_rows:
            pid = r["id"]
            resolved = self.find_binary(r["binary_name"], r["binary_path"])
            cfg = {}
            try:
                cfg = json.loads(r["config_json"] or "{}")
            except ValueError:
                cfg = {}

            profs = list(profiles_by_platform.get(pid, []))
            if pid == "agy":
                live_data = agy_live if agy_live is not None else self.agy_manager_status(include_doctor=False)
                if live_data.get("available"):
                    existing_names = {p["name"] for p in profs}
                    for a in live_data.get("accounts") or []:
                        if a["name"] not in existing_names:
                            ident = a.get("identity") or {}
                            gem = ((a.get("usage_families") or {}).get("gemini") or {}).get("short") or {}
                            profs.append(
                                {
                                    "id": f"agy::{a['name']}",
                                    "platformId": "agy",
                                    "name": a["name"],
                                    "label": a.get("alias") or a["name"],
                                    "accountEmail": ident.get("email") or ident.get("account_name") or "",
                                    "profileDir": str(Path.home() / ".agy-cli-manager" / "accounts" / a["name"]),
                                    "isDefault": a["name"] == live_data.get("active"),
                                    "source": "agy-cli-manager",
                                    "quota5h": gem.get("value"),
                                    "status": a.get("status", "standby"),
                                }
                            )

            installed = bool(resolved)
            connected = bool(r["connected"]) and installed
            out.append(
                {
                    "id": pid,
                    "label": r["label"],
                    "kind": r["kind"],
                    "binaryName": r["binary_name"],
                    "binaryPath": r["binary_path"],
                    "resolvedPath": resolved,
                    "installed": installed,
                    "available": installed,
                    "connected": connected,
                    "isCustom": bool(r["is_custom"]),
                    "config": cfg,
                    "profiles": profs,
                    "updatedAt": r["updated_at"],
                }
            )
        return out

    def get_platform(self, platform_id: str) -> dict[str, Any]:
        for p in self.list_platforms():
            if p["id"] == platform_id:
                return p
        raise ValueError(f"Unknown agent platform: {platform_id}")

    def toggle_platform(self, platform_id: str, connected: bool) -> dict[str, Any]:
        pid = _validate_id(platform_id, "Platform ID")
        plat = self.get_platform(pid)
        want = bool(connected)
        if want and not plat["installed"]:
            raise ValueError(
                f"{plat['label']} is not installed on this system "
                f"(binary '{plat['binaryName']}' not found). Install it or set a valid binary path first."
            )
        with self.db.connect() as conn:
            cur = conn.execute(
                "UPDATE platforms SET connected = ?, updated_at = ? WHERE id = ?",
                (int(want), utc_iso(), pid),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Unknown agent platform: {pid}")
        return self.get_platform(pid)

    def add_or_update_custom_platform(
        self,
        *,
        platform_id: str,
        label: str,
        binary_name: str,
        binary_path: str = "",
        interactive_args: list[str] | None = None,
        headless_args: list[str] | None = None,
        description: str = "",
    ) -> dict[str, Any]:
        pid = _validate_id(platform_id.lower(), "Platform ID")
        clean_label = (label or "").strip() or pid
        clean_bin = (binary_name or "").strip()
        if not clean_bin and not binary_path.strip():
            raise ValueError("Provide a binary name or explicit binary path.")
        if interactive_args is not None and not (isinstance(interactive_args, list) and all(isinstance(x, str) for x in interactive_args)):
            raise ValueError("interactiveArgs must be a list of strings.")
        if headless_args is not None and not (isinstance(headless_args, list) and all(isinstance(x, str) for x in headless_args)):
            raise ValueError("headlessArgs must be a list of strings.")
        cfg = {
            "description": description.strip() or f"Custom CLI agent ({clean_label})",
            "supports_multi_account": True,
            "interactive_args": interactive_args or ["{prompt}"],
            "headless_args": headless_args or ["-p", "{prompt}"],
        }
        now = utc_iso()
        clean_bp = binary_path.strip()
        is_installed = bool(self.find_binary(clean_bin, clean_bp))
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO platforms (id, label, kind, binary_name, binary_path, connected, is_custom, config_json, updated_at)
                VALUES (?, ?, 'cli', ?, ?, ?, 1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    label = excluded.label,
                    binary_name = excluded.binary_name,
                    binary_path = excluded.binary_path,
                    connected = excluded.connected,
                    config_json = excluded.config_json,
                    updated_at = excluded.updated_at
                """,
                (pid, clean_label, clean_bin, clean_bp, int(is_installed), json.dumps(cfg), now),
            )
        return self.get_platform(pid)

    def update_binary_path(self, platform_id: str, binary_path: str) -> dict[str, Any]:
        pid = _validate_id(platform_id, "Platform ID")
        clean_path = binary_path.strip()
        if clean_path and not Path(clean_path).expanduser().is_file():
            raise ValueError(f"Binary file not found: {clean_path}")
        plat = self.get_platform(pid)
        resolved = self.find_binary(plat["binaryName"], clean_path)
        new_conn = 1 if resolved else 0
        with self.db.connect() as conn:
            cur = conn.execute(
                "UPDATE platforms SET binary_path = ?, connected = ?, updated_at = ? WHERE id = ?",
                (clean_path, new_conn, utc_iso(), pid),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Unknown agent platform: {pid}")
        return self.get_platform(pid)

    def delete_custom_platform(self, platform_id: str) -> None:
        pid = _validate_id(platform_id, "Platform ID")
        with self.db.connect() as conn:
            row = conn.execute("SELECT is_custom FROM platforms WHERE id = ?", (pid,)).fetchone()
            if not row:
                raise ValueError(f"Unknown agent platform: {pid}")
            if not row["is_custom"]:
                raise ValueError("Built-in platforms can be disconnected, not deleted.")
            conn.execute("DELETE FROM platforms WHERE id = ?", (pid,))
            conn.execute(
                "UPDATE task_routes SET target_id = 'agy', account_name = '', model = '', updated_at = ? WHERE target_type = 'agent' AND target_id = ?",
                (utc_iso(), pid),
            )

    def create_profile(
        self,
        *,
        platform_id: str,
        name: str,
        label: str = "",
        account_email: str = "",
        is_default: bool = False,
    ) -> dict[str, Any]:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        self.get_platform(pid)
        profile_dir = self.paths.profiles_dir / pid / pname
        sync_platform_profile_assets(pid, profile_dir)
        prof_id = f"{pid}::{pname}"
        now = utc_iso()
        with self.db.connect() as conn:
            if is_default:
                conn.execute("UPDATE agent_profiles SET is_default = 0 WHERE platform_id = ?", (pid,))
            conn.execute(
                """
                INSERT INTO agent_profiles
                (id, platform_id, name, label, account_email, profile_dir, is_default, meta_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, '{}', ?)
                ON CONFLICT(platform_id, name) DO UPDATE SET
                    label = excluded.label,
                    account_email = excluded.account_email,
                    is_default = excluded.is_default
                """,
                (prof_id, pid, pname, label.strip() or pname, account_email.strip(), str(profile_dir), int(bool(is_default)), now),
            )
        return next(p for p in self.get_platform(pid)["profiles"] if p["name"] == pname)

    def delete_profile(self, platform_id: str, name: str) -> None:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        with self.db.connect() as conn:
            conn.execute("DELETE FROM agent_profiles WHERE platform_id = ? AND name = ?", (pid, pname))

    def set_default_profile(self, platform_id: str, name: str) -> dict[str, Any]:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        with self.db.connect() as conn:
            conn.execute("UPDATE agent_profiles SET is_default = 0 WHERE platform_id = ?", (pid,))
            cur = conn.execute(
                "UPDATE agent_profiles SET is_default = 1 WHERE platform_id = ? AND name = ?",
                (pid, pname),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Profile '{pname}' not found on {pid}.")
        return next(p for p in self.get_platform(pid)["profiles"] if p["name"] == pname)

    def build_exec_spec(
        self,
        platform_id: str,
        *,
        account_name: str = "",
        mode: str = "interactive",
        prompt: str = "",
        cwd: Path | str | None = None,
    ) -> tuple[list[str], dict[str, str]]:
        """Build safe shell=False command argv and isolated environment for a connected platform."""
        plat = self.get_platform(platform_id)
        if not plat["installed"]:
            raise RuntimeError(f"{plat['label']} is not installed on this system (binary '{plat['binaryName']}' not found).")
        if not plat["connected"]:
            raise RuntimeError(f"Platform '{plat['label']}' is disconnected. Reconnect it in Agents & Keys first.")

        workdir = str(cwd) if cwd else str(Path.home())
        env = dict(os.environ)

        mgr = self.agy_manager_bin() if platform_id == "agy" else ""
        if not account_name and not (platform_id == "agy" and mgr):
            default_prof = next((p for p in plat["profiles"] if p.get("isDefault") and p.get("source") == "hellgate"), None)
            if default_prof:
                account_name = default_prof["name"]

        # Prefer agy-cli-manager when running agy accounts managed there.
        if platform_id == "agy" and account_name and mgr:
            clean_acct = _validate_id(account_name, "Account name")
            mgr_profiles = {p["name"] for p in plat["profiles"] if p.get("source") == "agy-cli-manager"}
            if clean_acct in mgr_profiles:
                if mode == "headless":
                    return [mgr, "run", clean_acct, "--", "-p", prompt], env
                extra: list[str] = []
                if Path(workdir).resolve() != Path.home().resolve() or prompt:
                    extra += ["--add-dir", workdir]
                if prompt:
                    extra += ["-i", prompt]
                cmd = [mgr, "run", clean_acct]
                if extra:
                    cmd += ["--", *extra]
                return cmd, env

        binary = plat["resolvedPath"]
        if not binary:
            raise RuntimeError(f"CLI binary '{plat['binaryName']}' for '{plat['label']}' was not found on PATH.")

        if account_name:
            clean_acct = _validate_id(account_name, "Account name")
            profile_dir = self.paths.profiles_dir / platform_id / clean_acct
            sync_platform_profile_assets(platform_id, profile_dir)
            self._apply_profile_env(platform_id, profile_dir, env)

        template = (
            plat["config"].get("headless_args")
            if mode == "headless"
            else plat["config"].get("interactive_args")
        ) or []
        argv: list[str] = [binary]
        for tok in template:
            s = str(tok)
            if not prompt and "{prompt}" in s:
                # Skip prompt flag pairs when opening a blank interactive session.
                if argv and argv[-1] in ("-i", "--prompt", "--prompt-interactive", "-p"):
                    argv.pop()
                continue
            rendered = s.replace("{prompt}", prompt).replace("{cwd}", workdir)
            argv.append(rendered)
        return argv, env

    def _apply_profile_env(self, platform_id: str, profile_dir: Path, env: dict[str, str]) -> None:
        env["HOME"] = str(profile_dir)
        if os.name == "nt":
            env["USERPROFILE"] = str(profile_dir)
            env["APPDATA"] = str(profile_dir / "AppData" / "Roaming")
            env["LOCALAPPDATA"] = str(profile_dir / "AppData" / "Local")
        env["XDG_CONFIG_HOME"] = str(profile_dir / ".config")
        env["XDG_DATA_HOME"] = str(profile_dir / ".local" / "share")
        env["XDG_CACHE_HOME"] = str(profile_dir / ".cache")
        env["XDG_STATE_HOME"] = str(profile_dir / ".local" / "state")
        if platform_id == "agy":
            env["AGY_CLI_FORCE_FILE_TOKEN_STORAGE"] = "1"
            if sys.platform.startswith("linux"):
                env["DBUS_SESSION_BUS_ADDRESS"] = "disabled:"
        elif platform_id == "opencode":
            env["OPENCODE_CONFIG_DIR"] = str(profile_dir / ".config" / "opencode")
        elif platform_id == "claude":
            env["CLAUDE_CONFIG_DIR"] = str(profile_dir / ".claude")
        elif platform_id == "codex":
            env["CODEX_HOME"] = str(profile_dir / ".codex")

    def record_session_launch(self, platform_id: str, account_name: str, cwd: str, title: str = "") -> None:
        with self.db.connect() as conn:
            conn.execute(
                "INSERT INTO agent_sessions (id, platform_id, account_name, cwd, title, launched_at) VALUES (?, ?, ?, ?, ?, ?)",
                (uuid.uuid4().hex[:12], platform_id, account_name or "", cwd or "", title or "", utc_iso()),
            )

    def list_recent_launches(self, limit: int = 40) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT id, platform_id, account_name, cwd, title, launched_at FROM agent_sessions ORDER BY launched_at DESC LIMIT ?",
                (max(1, min(200, int(limit))),),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "platform": r["platform_id"],
                "account": r["account_name"],
                "cwd": r["cwd"],
                "title": r["title"],
                "launchedAt": r["launched_at"],
            }
            for r in rows
        ]

    def launch_terminal_session(
        self,
        platform_id: str,
        *,
        account_name: str = "",
        prompt: str = "",
        cwd: Path | str | None = None,
        title: str = "",
    ) -> dict[str, Any]:
        argv, env = self.build_exec_spec(
            platform_id,
            account_name=account_name,
            mode="interactive",
            prompt=prompt,
            cwd=cwd,
        )
        settings = load_settings(self.paths)
        lbl = title or f"Hell'sGate · {platform_id}" + (f" ({account_name})" if account_name else "")
        workdir = str(Path(cwd).expanduser().resolve()) if cwd and Path(cwd).expanduser().is_dir() else str(Path.home())
        term_used = spawn_terminal(
            argv,
            title=lbl,
            cwd=workdir,
            env=env,
            preferred_terminal=str(settings.get("preferredTerminal") or "auto"),
        )
        self.record_session_launch(platform_id, account_name, workdir, lbl)
        return {"ok": True, "platform": platform_id, "account": account_name, "cwd": workdir, "terminal": term_used}

    def run_headless(
        self,
        platform_id: str,
        prompt: str,
        *,
        account_name: str = "",
        cwd: Path | str | None = None,
        timeout: int = 180,
    ) -> str:
        argv, env = self.build_exec_spec(
            platform_id,
            account_name=account_name,
            mode="headless",
            prompt=prompt,
            cwd=cwd,
        )
        workdir = str(cwd) if cwd and Path(cwd).is_dir() else str(Path.home())
        proc = subprocess.run(
            argv,
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = (proc.stdout or "").strip()
        if proc.returncode != 0:
            err = (proc.stderr or out or f"{platform_id} exited with code {proc.returncode}").strip()
            raise RuntimeError(err[:400])
        if not out:
            raise RuntimeError(f"{platform_id} produced empty output.")
        return out
