"""Agentic platform registry, connect/disconnect state, multi-account profile isolation & runners."""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

from .config import AppPaths, load_settings, save_settings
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


def _symlink_dir_merge(src: Path, dst: Path) -> None:
    """Link a shared directory cleanly, preserving any local files first via backup/copy before linking."""
    if not src.is_dir():
        return
    if dst.is_symlink():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_dir():
        # Copy unique files not yet present in main dir before linking so no chat DB is ever lost.
        for item in dst.iterdir():
            target_item = src / item.name
            if not target_item.exists():
                with contextlib.suppress(OSError):
                    if item.is_dir():
                        shutil.copytree(item, target_item, dirs_exist_ok=True)
                    elif item.is_file():
                        shutil.copy2(item, target_item)
        shutil.rmtree(dst, ignore_errors=True)
    if not dst.exists():
        _link_or_copy(src, dst)


def _unlink_history_symlinks(profile_dir: Path, rel_paths: tuple[Path, ...]) -> None:
    """Detach history symlinks safely leaving shared main data untouched."""
    for rel in rel_paths:
        p = profile_dir / rel
        if p.is_symlink():
            p.unlink(missing_ok=True)
            p.mkdir(parents=True, exist_ok=True)


def sync_platform_profile_assets(platform_id: str, profile_dir: Path, *, share_history: bool = False) -> None:
    """Link/merge shared host skills, MCP definitions, and optionally main conversation history into an isolated profile."""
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
            if share_history:
                for sub in ("conversations", "brain", "annotations"):
                    _symlink_dir_merge(gem_src / "antigravity-cli" / sub, gem_dst / "antigravity-cli" / sub)
    elif platform_id == "opencode":
        oc_src = home / ".config" / "opencode"
        oc_dst = profile_dir / ".config" / "opencode"
        if oc_src.is_dir():
            oc_dst.mkdir(parents=True, exist_ok=True)
            for name in ("AGENTS.md", "skills", "plugins"):
                _link_or_copy(oc_src / name, oc_dst / name)
            _merge_json_keys(oc_src / "opencode.json", oc_dst / "opencode.json")
        if share_history:
            _symlink_dir_merge(home / ".local" / "share" / "opencode" / "storage", profile_dir / ".local" / "share" / "opencode" / "storage")
    elif platform_id == "claude":
        cl_src = home / ".claude"
        cl_dst = profile_dir / ".claude"
        if cl_src.is_dir():
            cl_dst.mkdir(parents=True, exist_ok=True)
            for name in ("skills", "commands", "agents", "CLAUDE.md", "settings.json"):
                _link_or_copy(cl_src / name, cl_dst / name)
            if share_history:
                _symlink_dir_merge(cl_src / "projects", cl_dst / "projects")
    elif platform_id == "codex":
        cx_src = home / ".codex"
        cx_dst = profile_dir / ".codex"
        if cx_src.is_dir():
            cx_dst.mkdir(parents=True, exist_ok=True)
            for name in ("skills", "AGENTS.md", "config.toml"):
                _link_or_copy(cx_src / name, cx_dst / name)
            if share_history:
                _symlink_dir_merge(cx_src / "sessions", cx_dst / "sessions")


def _safe_remove_profile_dir(profile_dir: Path) -> None:
    """Delete an isolated profile directory safely without following symlinks into shared host assets."""
    if not profile_dir.exists() and not profile_dir.is_symlink():
        return
    if profile_dir.is_symlink():
        profile_dir.unlink(missing_ok=True)
        return
    for root, dirs, files in os.walk(profile_dir, topdown=False, followlinks=False):
        rpath = Path(root)
        for fn in files:
            fp = rpath / fn
            fp.unlink(missing_ok=True)
        for dn in dirs:
            dp = rpath / dn
            if dp.is_symlink():
                dp.unlink(missing_ok=True)
            else:
                with contextlib.suppress(OSError):
                    dp.rmdir()
    try:
        profile_dir.rmdir()
    except OSError:
        shutil.rmtree(profile_dir, ignore_errors=True)


def _read_agy_email(base_dir: Path) -> str:
    ga = base_dir / ".gemini" / "google_accounts.json"
    if ga.is_file():
        try:
            data = json.loads(ga.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("active"), str):
                return data["active"].strip()
        except (OSError, ValueError):
            pass
    return ""


def _inspect_profile_auth(
    platform_id: str,
    profile_dir: Path,
    *,
    mgr_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Inspect whether an isolated profile or managed account holds valid login credentials."""
    if mgr_info is not None:
        st = str(mgr_info.get("status") or "standby")
        ident = mgr_info.get("identity") or {}
        email = str(ident.get("email") or ident.get("account_name") or "").strip()
        if st in ("auth_missing", "auth_expired"):
            return {
                "authenticated": False,
                "authStatus": st,
                "authDetail": "Sign-in expired or missing — click Sign in to re-authenticate.",
                "detectedEmail": email,
            }
        if st == "cooldown":
            return {
                "authenticated": True,
                "authStatus": "cooldown",
                "authDetail": "Authenticated (rate-limit cooldown active)",
                "detectedEmail": email,
            }
        return {
            "authenticated": True,
            "authStatus": "authenticated",
            "authDetail": f"Authenticated ({st})",
            "detectedEmail": email,
        }

    detected_email = _read_agy_email(profile_dir) if platform_id == "agy" else ""
    if platform_id == "agy":
        cands = (
            profile_dir / ".gemini" / "antigravity-cli" / "antigravity-oauth-token-unified",
            profile_dir / ".gemini" / "oauth_creds.json",
            profile_dir / ".gemini" / "antigravity-cli" / "credentials.json",
        )
        ok = any(p.is_file() and p.stat().st_size > 12 for p in cands)
        return {
            "authenticated": ok,
            "authStatus": "authenticated" if ok else "needs_login",
            "authDetail": "Authenticated isolated AGY profile" if ok else "Not signed in yet — click Sign in",
            "detectedEmail": detected_email,
        }
    if platform_id == "opencode":
        auth_f = profile_dir / ".local" / "share" / "opencode" / "auth.json"
        ok = (auth_f.is_file() and auth_f.stat().st_size > 4) or (profile_dir / ".hellgate_auth_ready").is_file()
        return {
            "authenticated": ok,
            "authStatus": "authenticated" if ok else "needs_login",
            "authDetail": "OpenCode credentials saved" if ok else "Run Sign in to authorize OpenCode",
            "detectedEmail": "",
        }
    if platform_id == "claude":
        ok = any(
            (p.is_file() and p.stat().st_size > 8)
            for p in (
                profile_dir / ".claude" / ".credentials.json",
                profile_dir / ".claude.json",
                profile_dir / ".hellgate_auth_ready",
            )
        )
        return {
            "authenticated": ok,
            "authStatus": "authenticated" if ok else "needs_login",
            "authDetail": "Claude session active" if ok else "Needs sign-in",
            "detectedEmail": "",
        }
    if platform_id == "codex":
        ok = any(
            (p.is_file() and p.stat().st_size > 8)
            for p in (profile_dir / ".codex" / "auth.json", profile_dir / ".hellgate_auth_ready")
        )
        return {
            "authenticated": ok,
            "authStatus": "authenticated" if ok else "needs_login",
            "authDetail": "Codex credentials ready" if ok else "Needs sign-in",
            "detectedEmail": "",
        }
    ok = (profile_dir / ".hellgate_auth_ready").is_file()
    return {
        "authenticated": ok,
        "authStatus": "authenticated" if ok else "needs_login",
        "authDetail": "Ready" if ok else "Profile created (click Sign in if login required)",
        "detectedEmail": "",
    }


def _clone_host_auth_artifacts(platform_id: str, profile_dir: Path) -> int:
    """Copy non-symlink credential files from the user's host home into an isolated profile directory."""
    home = Path.home()
    copied = 0
    if platform_id == "agy":
        pairs = [
            (home / ".gemini" / "antigravity-cli" / "antigravity-oauth-token-unified", profile_dir / ".gemini" / "antigravity-cli" / "antigravity-oauth-token-unified"),
            (home / ".gemini" / "oauth_creds.json", profile_dir / ".gemini" / "oauth_creds.json"),
            (home / ".gemini" / "google_accounts.json", profile_dir / ".gemini" / "google_accounts.json"),
        ]
    elif platform_id == "opencode":
        pairs = [
            (home / ".local" / "share" / "opencode" / "auth.json", profile_dir / ".local" / "share" / "opencode" / "auth.json"),
        ]
    elif platform_id == "claude":
        pairs = [
            (home / ".claude" / ".credentials.json", profile_dir / ".claude" / ".credentials.json"),
            (home / ".claude.json", profile_dir / ".claude.json"),
        ]
    elif platform_id == "codex":
        pairs = [
            (home / ".codex" / "auth.json", profile_dir / ".codex" / "auth.json"),
        ]
    else:
        pairs = []
    for src, dst in pairs:
        if src.is_file() and src.stat().st_size > 4:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            if os.name != "nt":
                with contextlib.suppress(OSError):
                    dst.chmod(0o600)
            copied += 1
    return copied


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
        shared_history: dict[str, Any] = {"enabled": False, "directory": "", "linksNeeded": 0, "chatsToCopy": 0}
        try:
            st_file = Path.home() / ".agy-cli-manager" / "state.json"
            if st_file.is_file():
                st_data = json.loads(st_file.read_text(encoding="utf-8"))
                shared_history["enabled"] = bool(st_data.get("shared_conversations"))
                shared_history["directory"] = str(st_data.get("shared_conversations") or "")
            sh_proc = subprocess.run([mgr, "share-history", "--json"], capture_output=True, text=True, timeout=8, check=False)
            if sh_proc.returncode == 0 and sh_proc.stdout.strip():
                sh_info = json.loads(sh_proc.stdout)
                shared_history["linksNeeded"] = int(sh_info.get("links_needed") or 0)
                shared_history["chatsToCopy"] = int(sh_info.get("chats_to_copy") or 0)
                shared_history["directory"] = str(sh_info.get("directory") or shared_history["directory"])
                if not shared_history["enabled"] and shared_history["linksNeeded"] == 0 and listing.get("accounts"):
                    shared_history["enabled"] = True
        except Exception:
            pass

        return {
            "available": True,
            "active": listing.get("active"),
            "accounts": listing.get("accounts") or [],
            "instances": listing.get("running_instances") or [],
            "doctor": doctor,
            "sharedHistory": shared_history,
        }

    def toggle_shared_history(self, enable: bool) -> dict[str, Any]:
        """Link or detach main conversation history across isolated parallel agent profiles safely."""
        want = bool(enable)
        save_settings(self.paths, {"shareAgentHistory": want})

        # Propagate across Hell'sGate managed isolated profiles
        with self.db.connect() as conn:
            prof_rows = conn.execute("SELECT platform_id, profile_dir FROM agent_profiles").fetchall()
        for pr in prof_rows:
            pid = pr["platform_id"]
            pdir = Path(pr["profile_dir"])
            if want:
                sync_platform_profile_assets(pid, pdir, share_history=True)
            else:
                rel_map = {
                    "agy": (Path(".gemini/antigravity-cli/conversations"), Path(".gemini/antigravity-cli/brain"), Path(".gemini/antigravity-cli/annotations")),
                    "opencode": (Path(".local/share/opencode/storage"),),
                    "claude": (Path(".claude/projects"),),
                    "codex": (Path(".codex/sessions"),),
                }
                _unlink_history_symlinks(pdir, rel_map.get(pid, ()))

        mgr = self.agy_manager_bin()
        mgr_result: dict[str, Any] = {}
        if mgr:
            flag = "--apply" if want else "--detach"
            proc = subprocess.run([mgr, "share-history", flag, "--json"], capture_output=True, text=True, timeout=60, check=False)
            if proc.returncode != 0:
                err_txt = (proc.stderr or proc.stdout or f"share-history {flag} failed").strip()
                if "Close AGY" in err_txt or "idle" in err_txt.lower():
                    st = self.agy_manager_status(include_doctor=False)
                    running = ", ".join(f"{i.get('account')} (pid {i.get('pid')})" for i in (st.get("instances") or []))
                    raise RuntimeError(
                        f"Close active parallel AGY sessions first ({running or 'running instance'}), then retry — "
                        "agy-cli-manager locks history symlinks while an account home is open."
                    )
                raise RuntimeError(err_txt)
            with contextlib.suppress(ValueError):
                mgr_result = json.loads(proc.stdout or "{}")

            # When sharing is enabled via agy-cli-manager, also link brain/annotations where absent so /resume artifacts appear.
            if want:
                live_cli = Path.home() / ".gemini" / "antigravity-cli"
                accts_dir = Path.home() / ".agy-cli-manager" / "accounts"
                if accts_dir.is_dir():
                    for acc in accts_dir.iterdir():
                        if acc.is_dir():
                            for sub in ("brain", "annotations"):
                                _symlink_dir_merge(live_cli / sub, acc / ".gemini" / "antigravity-cli" / sub)

        return {"ok": True, "enabled": want, "manager": mgr_result, "agy": self.agy_manager_status(include_doctor=False)}

    def list_platforms(self, *, include_agy_live: bool = False) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            p_rows = conn.execute("SELECT * FROM platforms ORDER BY is_custom ASC, id ASC").fetchall()
            prof_rows = conn.execute("SELECT * FROM agent_profiles ORDER BY platform_id ASC, is_default DESC, name ASC").fetchall()

        agy_live = self.agy_manager_status(include_doctor=False) if include_agy_live else None
        mgr_accounts = {a["name"]: a for a in ((agy_live or {}).get("accounts") or [])}

        profiles_by_platform: dict[str, list[dict[str, Any]]] = {}
        for pr in prof_rows:
            pid_row = pr["platform_id"]
            pdir = Path(pr["profile_dir"])
            auth_info = _inspect_profile_auth(pid_row, pdir)
            acct_email = pr["account_email"] or auth_info["detectedEmail"]
            mgr_match = mgr_accounts.get(pr["name"]) if pid_row == "agy" else None
            if mgr_match:
                mgr_auth = _inspect_profile_auth("agy", Path.home() / ".agy-cli-manager" / "accounts" / pr["name"], mgr_info=mgr_match)
                if mgr_auth["authenticated"]:
                    auth_info = mgr_auth
                    acct_email = acct_email or mgr_auth["detectedEmail"]
            profiles_by_platform.setdefault(pid_row, []).append(
                {
                    "id": pr["id"],
                    "platformId": pid_row,
                    "name": pr["name"],
                    "label": pr["label"] or pr["name"],
                    "accountEmail": acct_email,
                    "profileDir": pr["profile_dir"],
                    "isDefault": bool(pr["is_default"]),
                    "source": "hellgate",
                    "authenticated": auth_info["authenticated"],
                    "authStatus": auth_info["authStatus"],
                    "authDetail": auth_info["authDetail"],
                }
            )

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
                            mgr_dir = Path.home() / ".agy-cli-manager" / "accounts" / a["name"]
                            auth_info = _inspect_profile_auth("agy", mgr_dir, mgr_info=a)
                            profs.append(
                                {
                                    "id": f"agy::{a['name']}",
                                    "platformId": "agy",
                                    "name": a["name"],
                                    "label": a.get("alias") or a["name"],
                                    "accountEmail": ident.get("email") or ident.get("account_name") or "",
                                    "profileDir": str(mgr_dir),
                                    "isDefault": a["name"] == live_data.get("active"),
                                    "source": "agy-cli-manager",
                                    "quota5h": gem.get("value"),
                                    "status": a.get("status", "standby"),
                                    "authenticated": auth_info["authenticated"],
                                    "authStatus": auth_info["authStatus"],
                                    "authDetail": auth_info["authDetail"],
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
        share_hist = bool(load_settings(self.paths).get("shareAgentHistory", False))
        sync_platform_profile_assets(pid, profile_dir, share_history=share_hist)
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

    def delete_profile(self, platform_id: str, name: str, *, source: str = "") -> None:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        mgr = self.agy_manager_bin() if pid == "agy" else ""
        with self.db.connect() as conn:
            conn.execute("DELETE FROM agent_profiles WHERE platform_id = ? AND name = ?", (pid, pname))
        if source == "agy-cli-manager" or (pid == "agy" and mgr and (Path.home() / ".agy-cli-manager" / "accounts" / pname).exists()):
            proc = subprocess.run([mgr, "remove", "--yes", pname], capture_output=True, text=True, timeout=20, check=False)
            if proc.returncode != 0 and source == "agy-cli-manager":
                raise RuntimeError((proc.stderr or proc.stdout or f"Could not remove AGY account '{pname}'").strip())
        _safe_remove_profile_dir(self.paths.profiles_dir / pid / pname)

    def sync_agy_profile_to_manager(self, name: str, profile_dir: Path, *, overwrite: bool = False) -> tuple[bool, str]:
        pname = _validate_id(name, "Account name")
        mgr = self.agy_manager_bin()
        if not mgr:
            return False, "agy-cli-manager not installed"
        if not _inspect_profile_auth("agy", profile_dir)["authenticated"]:
            return False, "Profile does not have saved AGY login credentials yet"
        mgr_acct_dir = Path.home() / ".agy-cli-manager" / "accounts" / pname
        if mgr_acct_dir.exists():
            if not overwrite:
                return True, f"Account '{pname}' already registered in agy-cli-manager"
            rm_proc = subprocess.run([mgr, "remove", "--yes", pname], capture_output=True, text=True, timeout=20, check=False)
            if rm_proc.returncode != 0:
                return False, (rm_proc.stderr or rm_proc.stdout or f"Could not overwrite active AGY account '{pname}'").strip()
        proc = subprocess.run([mgr, "add", pname, str(profile_dir)], capture_output=True, text=True, timeout=25, check=False)
        if proc.returncode != 0:
            return False, (proc.stderr or proc.stdout or f"agy-cli-manager add exited {proc.returncode}").strip()
        return True, f"Registered '{pname}' in agy-cli-manager"

    def import_current_account(
        self,
        platform_id: str,
        name: str,
        *,
        label: str = "",
        account_email: str = "",
        is_default: bool = False,
    ) -> dict[str, Any]:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        self.get_platform(pid)
        mgr = self.agy_manager_bin() if pid == "agy" else ""
        if pid == "agy" and mgr:
            proc = subprocess.run([mgr, "import-current", pname], capture_output=True, text=True, timeout=25, check=False)
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or "Failed to import current AGY login.").strip()
                raise RuntimeError(err)
            return next(p for p in self.get_platform(pid)["profiles"] if p["name"] == pname)

        profile_dir = self.paths.profiles_dir / pid / pname
        share_hist = bool(load_settings(self.paths).get("shareAgentHistory", False))
        sync_platform_profile_assets(pid, profile_dir, share_history=share_hist)
        copied = _clone_host_auth_artifacts(pid, profile_dir)
        if not copied and not _inspect_profile_auth(pid, profile_dir)["authenticated"]:
            raise RuntimeError(
                f"No signed-in host session found for '{pid}'. Use 'Sign in interactively' instead."
            )
        auth_info = _inspect_profile_auth(pid, profile_dir)
        prof = self.create_profile(
            platform_id=pid,
            name=pname,
            label=label or pname,
            account_email=account_email or auth_info["detectedEmail"],
            is_default=is_default,
        )
        return prof

    def build_auth_exec_spec(
        self,
        platform_id: str,
        name: str,
        *,
        no_browser: bool = False,
    ) -> tuple[list[str], dict[str, str], Path]:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        plat = self.get_platform(pid)
        if not plat["installed"]:
            raise RuntimeError(f"{plat['label']} is not installed (binary '{plat['binaryName']}' not found).")
        binary = plat["resolvedPath"]
        if not binary:
            raise RuntimeError(f"CLI binary '{plat['binaryName']}' not found.")
        profile_dir = self.paths.profiles_dir / pid / pname
        share_hist = bool(load_settings(self.paths).get("shareAgentHistory", False))
        sync_platform_profile_assets(pid, profile_dir, share_history=share_hist)
        env = dict(os.environ)
        self._apply_profile_env(pid, profile_dir, env)
        if pid == "agy":
            argv = [binary, "login", "--no-browser"] if no_browser else [binary, "login"]
        elif pid == "opencode":
            argv = [binary, "auth", "login"]
        elif pid == "claude":
            argv = [binary, "login"]
        elif pid == "codex":
            argv = [binary, "login", "--device-auth"] if no_browser else [binary, "login"]
        else:
            argv = [binary]
        return argv, env, profile_dir

    def run_account_auth_blocking(
        self,
        platform_id: str,
        name: str,
        *,
        no_browser: bool = False,
        interactive_pause: bool = True,
    ) -> int:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        argv, env, profile_dir = self.build_auth_exec_spec(pid, pname, no_browser=no_browser)
        print(f"Hell'sGate Account Sign-In · platform={pid} · account={pname}")
        print(f"Isolated profile: {profile_dir}")
        if pid == "agy":
            print("Complete Google sign-in in the browser (or paste auth code). After login succeeds, agy-cli-manager will sync automatically.")
        print()
        sys.stdout.flush()

        rc = subprocess.run(argv, cwd=str(profile_dir), env=env, check=False).returncode
        if pid == "agy":
            st = subprocess.run([argv[0], "login", "--status"], cwd=str(profile_dir), env=env, capture_output=True, text=True, check=False)
            auth = _inspect_profile_auth("agy", profile_dir)
            if st.returncode == 0 or auth["authenticated"]:
                self.create_profile(
                    platform_id="agy",
                    name=pname,
                    label=pname,
                    account_email=auth["detectedEmail"],
                    is_default=False,
                )
                synced, msg = self.sync_agy_profile_to_manager(pname, profile_dir, overwrite=True)
                print(f"\n[ok] Account '{pname}' signed in cleanly" + (f" ({auth['detectedEmail']})" if auth["detectedEmail"] else "") + ".")
                print(f"[info] {msg}")
                if interactive_pause:
                    with contextlib.suppress(EOFError):
                        input("\nPress Enter to close this window...")
                return 0
            print(f"\n[warn] Sign-in did not complete cleanly (exit={rc}): {(st.stderr or st.stdout).strip()}")
            if interactive_pause:
                with contextlib.suppress(EOFError):
                    input("\nPress Enter to close...")
            return rc or 1

        auth = _inspect_profile_auth(pid, profile_dir)
        if rc == 0:
            (profile_dir / ".hellgate_auth_ready").write_text(utc_iso() + "\n", encoding="utf-8")
            self.create_profile(
                platform_id=pid,
                name=pname,
                label=pname,
                account_email=auth["detectedEmail"],
                is_default=False,
            )
            print(f"\n[ok] '{pname}' on {pid} authenticated.")
        else:
            print(f"\n[warn] {pid} auth exited with code {rc}.")
        if interactive_pause:
            with contextlib.suppress(EOFError):
                input("\nPress Enter to close...")
        return rc

    def launch_account_auth(
        self,
        platform_id: str,
        name: str,
        *,
        label: str = "",
        account_email: str = "",
        no_browser: bool = False,
        is_default: bool = False,
        cwd: Path | str | None = None,
    ) -> dict[str, Any]:
        pid = _validate_id(platform_id, "Platform ID")
        pname = _validate_id(name, "Account name")
        plat = self.get_platform(pid)
        if not plat["installed"]:
            raise RuntimeError(f"{plat['label']} is not installed on this system.")
        prof = self.create_profile(
            platform_id=pid,
            name=pname,
            label=label or pname,
            account_email=account_email,
            is_default=is_default,
        )
        cmd = [sys.executable, "-m", "hellgate"]
        if self.paths.db_path == self.paths.root / "data" / "hellgate.db":
            cmd += ["--root", str(self.paths.root)]
        cmd += ["agent", "auth", pid, pname]
        if no_browser:
            cmd.append("--no-browser")
        settings = load_settings(self.paths)
        workdir = str(Path(cwd).expanduser().resolve()) if cwd and Path(cwd).expanduser().is_dir() else str(Path.home())
        term_used = spawn_terminal(
            cmd,
            title=f"Hell'sGate Sign-In · {pid} ({pname})",
            cwd=workdir,
            preferred_terminal=str(settings.get("preferredTerminal") or "auto"),
        )
        return {
            "ok": True,
            "platform": pid,
            "account": pname,
            "profile": prof,
            "authLaunched": True,
            "terminal": term_used,
        }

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
            share_hist = bool(load_settings(self.paths).get("shareAgentHistory", False))
            sync_platform_profile_assets(platform_id, profile_dir, share_history=share_hist)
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
