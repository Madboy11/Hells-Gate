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
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import AppPaths, load_settings, save_settings, windows_no_window_kwargs
from .db import Database, utc_iso
from .terminal import spawn_terminal

SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,47}$")
VALID_AGY_FAILOVER_MODES = ("auto", "manual")
VALID_AGY_STRATEGIES = ("balanced", "highest-short", "round-robin", "consume-first", "soonest-reset")


def _parse_iso_utc(raw: Any) -> datetime | None:
    if not isinstance(raw, str):
        return None
    txt = raw.strip()
    if not txt:
        return None
    try:
        dt = datetime.fromisoformat(txt.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _is_secret_service_lock_error(text: str) -> bool:
    low = (text or "").lower()
    return any(
        needle in low
        for needle in (
            "secret service",
            "refusing to switch",
            "while agy is running",
            "manager lock is busy",
            "close independent or unverified agy",
        )
    )


def _plan_priority_rank(plan_type: Any) -> int:
    low = str(plan_type or "").strip().lower()
    if "ultra" in low:
        return 4
    if "pro" in low:
        return 3
    if "paygo" in low:
        return 2
    if "standard" in low:
        return 1
    return 0


def _extract_short_quota_val(acct: dict[str, Any]) -> float | None:
    uf = acct.get("usage_families") if isinstance(acct.get("usage_families"), dict) else {}
    for fam in ("gemini", "other"):
        short_w = (uf.get(fam) or {}).get("short") if isinstance(uf.get(fam), dict) else None
        if isinstance(short_w, dict) and isinstance(short_w.get("value"), (int, float)):
            return float(short_w["value"])
    if isinstance(acct.get("usage_value"), (int, float)):
        return float(acct["usage_value"])
    return None


def _extract_account_resets(acct: dict[str, Any]) -> list[tuple[datetime, str]]:
    out: list[tuple[datetime, str]] = []
    seen: set[str] = set()

    def add_ts(raw: Any) -> None:
        if not isinstance(raw, str):
            return
        clean = raw.strip()
        if not clean or clean in seen:
            return
        dt = _parse_iso_utc(clean)
        if dt is not None:
            seen.add(clean)
            out.append((dt, clean))

    add_ts(acct.get("cooldown_until"))
    add_ts(acct.get("reset_at"))
    uf = acct.get("usage_families") if isinstance(acct.get("usage_families"), dict) else {}
    for fam in ("gemini", "other"):
        fobj = uf.get(fam) if isinstance(uf.get(fam), dict) else {}
        for win in ("short", "weekly"):
            wobj = fobj.get(win) if isinstance(fobj.get(win), dict) else {}
            add_ts(wobj.get("reset_at"))
    return out


def _summarize_agy_pool(accounts: list[dict[str, Any]], *, short_thresh: float = 10.0) -> dict[str, Any]:
    now = datetime.now(UTC)
    exhausted_count = 0
    ready_count = 0
    exhausted_resets: list[tuple[datetime, str, str]] = []
    any_resets: list[tuple[datetime, str, str]] = []

    for acct in accounts:
        name = str(acct.get("name") or "")
        if not acct.get("enabled", True):
            continue
        st_val = str(acct.get("status") or "standby").strip().lower()
        health = str(acct.get("health_status") or st_val).strip().lower()
        if st_val == "disabled" or health == "disabled":
            continue

        auth_bad = st_val in ("auth_missing", "auth_expired") or health in ("auth_missing", "auth_expired")
        cd_dt = _parse_iso_utc(acct.get("cooldown_until"))
        in_cooldown = (cd_dt is not None and cd_dt > now) or st_val == "cooldown" or health == "cooldown"
        q_val = _extract_short_quota_val(acct)
        low_quota = q_val is not None and q_val <= short_thresh
        is_exhausted = (not auth_bad) and (in_cooldown or low_quota or health in ("exhausted", "quota_exhausted"))

        if auth_bad or health == "refresh_failed":
            if in_cooldown:
                exhausted_count += 1
        elif is_exhausted:
            exhausted_count += 1
        else:
            ready_count += 1

        for dt, raw_iso in _extract_account_resets(acct):
            if dt > now:
                any_resets.append((dt, raw_iso, name))
                if is_exhausted:
                    exhausted_resets.append((dt, raw_iso, name))

    chosen = min(exhausted_resets, key=lambda x: x[0]) if exhausted_resets else (min(any_resets, key=lambda x: x[0]) if any_resets else None)
    return {
        "nextResetAt": chosen[1] if chosen else None,
        "nextResetAccount": chosen[2] if chosen else None,
        "exhaustedCount": exhausted_count,
        "readyCount": ready_count,
    }


def _run_mgr_cmd(argv: list[str], *, label: str, timeout: int = 25) -> subprocess.CompletedProcess[str]:
    """Run an agy-cli-manager command and turn timeouts / OS launch errors into RuntimeError."""
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False, **windows_no_window_kwargs())
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"agy-cli-manager {label} timed out after {timeout}s — check for keyring prompts or active locks and retry."
        ) from exc
    except OSError as exc:
        raise RuntimeError(f"Failed to run agy-cli-manager {label}: {exc}") from exc


def _run_mgr_json(argv: list[str], *, timeout: int = 12) -> dict[str, Any] | None:
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False, **windows_no_window_kwargs())
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            return data if isinstance(data, dict) else None
    except Exception:
        return None
    return None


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
        settings = load_settings(self.paths)
        reclaim_on_reset = bool(settings.get("autoQuotaReclaimOnReset", True))
        check_interval_sec = int(settings.get("autoQuotaCheckIntervalSec", 90) or 90)
        base_unavailable: dict[str, Any] = {
            "available": False,
            "active": None,
            "accounts": [],
            "instances": [],
            "doctor": {"ok": True, "problems": 0, "checks": []},
            "switchMode": "manual",
            "switchPolicy": {},
            "candidateStrategy": "balanced",
            "shortThreshold": 10.0,
            "reclaimOnReset": reclaim_on_reset,
            "checkIntervalSec": check_interval_sec,
            "nextResetAt": None,
            "nextResetAccount": None,
            "exhaustedCount": 0,
            "readyCount": 0,
        }
        mgr = self.agy_manager_bin()
        if not mgr:
            return base_unavailable
        try:
            args = [mgr, "list", "--usage"]
            if refresh:
                args.append("--refresh")
            args.append("--json")
            proc = subprocess.run(args, capture_output=True, text=True, timeout=45 if refresh else 12, check=False, **windows_no_window_kwargs())
            if proc.returncode != 0:
                return {**base_unavailable, "error": (proc.stderr or proc.stdout).strip()}
            listing = json.loads(proc.stdout)
            if not isinstance(listing, dict):
                return {**base_unavailable, "error": "Invalid JSON returned by agy-cli-manager list"}
        except Exception as exc:
            return {**base_unavailable, "error": str(exc)}

        switch_mode_data = _run_mgr_json([mgr, "switch-mode", "--json"], timeout=8) or {}
        switch_policy_data = _run_mgr_json([mgr, "switch-policy", "--json"], timeout=8) or {}
        status_data = _run_mgr_json([mgr, "status", "--json"], timeout=10) or {}

        switch_mode = str(switch_mode_data.get("switch_mode") or status_data.get("switch_mode") or "auto").strip().lower()
        if switch_mode not in VALID_AGY_FAILOVER_MODES:
            switch_mode = "auto"
        switch_policy = switch_policy_data or (status_data.get("switch_policy") if isinstance(status_data.get("switch_policy"), dict) else {})
        raw_thresh = switch_policy.get("short_usage_threshold_percent")
        short_thresh = float(raw_thresh) if isinstance(raw_thresh, (int, float)) else 10.0
        candidate_strategy = str(switch_policy.get("candidate_strategy") or "balanced").strip().lower()

        raw_st_accounts = status_data.get("accounts")
        status_accounts: dict[str, dict[str, Any]] = {}
        if isinstance(raw_st_accounts, dict):
            status_accounts = {str(k): v for k, v in raw_st_accounts.items() if isinstance(v, dict)}
        elif isinstance(raw_st_accounts, list):
            status_accounts = {str(v.get("name")): v for v in raw_st_accounts if isinstance(v, dict) and v.get("name")}

        raw_accounts = [dict(a) for a in (listing.get("accounts") or []) if isinstance(a, dict)]
        if not raw_accounts and status_accounts:
            raw_accounts = [{"name": k, **v} for k, v in status_accounts.items()]

        accounts: list[dict[str, Any]] = []
        for acct in raw_accounts:
            name = str(acct.get("name") or "")
            st_meta = status_accounts.get(name, {})
            if st_meta:
                for key in ("cooldown_until", "reset_at", "health_status", "last_error", "plan_type"):
                    if st_meta.get(key) is not None:
                        acct[key] = st_meta.get(key)
                if not acct.get("usage_families") and isinstance(st_meta.get("usage_families"), dict):
                    acct["usage_families"] = st_meta["usage_families"]
                if "enabled" not in acct and "enabled" in st_meta:
                    acct["enabled"] = bool(st_meta["enabled"])
                if not acct.get("status") and st_meta.get("status"):
                    acct["status"] = st_meta["status"]
            if not acct.get("health_status"):
                acct["health_status"] = acct.get("status") or "unknown"
            if not acct.get("reset_at"):
                uf = acct.get("usage_families") if isinstance(acct.get("usage_families"), dict) else {}
                for fam in ("gemini", "other"):
                    short_r = ((uf.get(fam) or {}).get("short") or {}).get("reset_at") if isinstance(uf.get(fam), dict) else None
                    if short_r:
                        acct["reset_at"] = short_r
                        break
            accounts.append(acct)

        doctor = (_run_mgr_json([mgr, "doctor", "--json"], timeout=12) or {"ok": True, "problems": 0, "checks": []}) if include_doctor else {"ok": True, "problems": 0, "checks": []}
        shared_history: dict[str, Any] = {"enabled": False, "directory": "", "linksNeeded": 0, "chatsToCopy": 0}
        try:
            st_file = Path.home() / ".agy-cli-manager" / "state.json"
            if st_file.is_file():
                st_data = json.loads(st_file.read_text(encoding="utf-8"))
                shared_history["enabled"] = bool(st_data.get("shared_conversations"))
                shared_history["directory"] = str(st_data.get("shared_conversations") or "")
            sh_info = _run_mgr_json([mgr, "share-history", "--json"], timeout=8)
            if sh_info:
                shared_history["linksNeeded"] = int(sh_info.get("links_needed") or 0)
                shared_history["chatsToCopy"] = int(sh_info.get("chats_to_copy") or 0)
                shared_history["directory"] = str(sh_info.get("directory") or shared_history["directory"])
                if not shared_history["enabled"] and shared_history["linksNeeded"] == 0 and accounts:
                    shared_history["enabled"] = True
        except Exception:
            pass

        pool_summary = _summarize_agy_pool(accounts, short_thresh=short_thresh)
        active = listing.get("active") if listing.get("active") is not None else status_data.get("active")
        instances = listing.get("running_instances") or status_data.get("running_instances") or []
        return {
            "available": True,
            "active": active,
            "accounts": accounts,
            "instances": instances,
            "doctor": doctor,
            "sharedHistory": shared_history,
            "switchMode": switch_mode,
            "switchPolicy": switch_policy,
            "candidateStrategy": candidate_strategy,
            "shortThreshold": short_thresh,
            "reclaimOnReset": reclaim_on_reset,
            "checkIntervalSec": check_interval_sec,
            **pool_summary,
        }

    def set_agy_failover(
        self,
        mode: str = "",
        strategy: str = "",
        short_threshold: float | None = None,
        reclaim_on_reset: bool | None = None,
    ) -> dict[str, Any]:
        """Configure AGY auto-failover switch mode, candidate strategy, threshold, and reset reclaim preference."""
        clean_mode = (mode or "").strip().lower()
        clean_strategy = (strategy or "").strip().lower()
        if clean_mode and clean_mode not in VALID_AGY_FAILOVER_MODES:
            raise ValueError("Failover mode must be 'auto' or 'manual'.")
        if clean_strategy and clean_strategy not in VALID_AGY_STRATEGIES:
            raise ValueError(f"Candidate strategy must be one of: {', '.join(VALID_AGY_STRATEGIES)}.")
        clean_thresh: float | None = None
        if short_threshold is not None:
            if isinstance(short_threshold, bool):
                raise ValueError("shortThreshold must be a number between 0 and 100.")
            clean_thresh = float(short_threshold)
            if not (0.0 <= clean_thresh <= 100.0):
                raise ValueError("shortThreshold must be between 0 and 100.")

        if reclaim_on_reset is not None:
            save_settings(self.paths, {"autoQuotaReclaimOnReset": bool(reclaim_on_reset)})

        mgr = self.agy_manager_bin()
        if (clean_mode or clean_strategy or clean_thresh is not None) and not mgr:
            raise RuntimeError("agy-cli-manager was not found on PATH.")

        if clean_mode:
            proc = _run_mgr_cmd([mgr, "switch-mode", clean_mode, "--json"], label="switch-mode", timeout=25)
            if proc.returncode != 0:
                raise RuntimeError((proc.stderr or proc.stdout or f"switch-mode exited {proc.returncode}").strip())

        if clean_strategy or clean_thresh is not None:
            cmd = [mgr, "switch-policy"]
            if clean_strategy:
                cmd += ["--candidate-strategy", clean_strategy]
            if clean_thresh is not None:
                cmd += ["--short-threshold", str(clean_thresh)]
            cmd.append("--json")
            proc = _run_mgr_cmd(cmd, label="switch-policy", timeout=25)
            if proc.returncode != 0:
                raise RuntimeError((proc.stderr or proc.stdout or f"switch-policy exited {proc.returncode}").strip())

        return {
            "ok": True,
            "agy": self.agy_manager_status(include_doctor=False),
            "settings": load_settings(self.paths),
        }

    def _is_agy_account_eligible_for_reclaim(
        self,
        acct: dict[str, Any],
        *,
        short_thresh: float,
        now: datetime,
    ) -> tuple[bool, bool]:
        """Return (is_ready, expired_reset_needs_refresh) for a candidate AGY account."""
        if not acct.get("enabled", True):
            return False, False
        st_val = str(acct.get("status") or "standby").strip().lower()
        health = str(acct.get("health_status") or st_val).strip().lower()
        if st_val in ("disabled", "auth_missing", "auth_expired") or health in ("disabled", "auth_missing", "auth_expired", "refresh_failed"):
            return False, False
        cd_dt = _parse_iso_utc(acct.get("cooldown_until"))
        if cd_dt is not None and cd_dt > now:
            return False, False
        if cd_dt is None and (st_val == "cooldown" or health == "cooldown"):
            return False, False
        rs_dt = _parse_iso_utc(acct.get("reset_at"))
        expired_due = (cd_dt is not None and cd_dt <= now) or (rs_dt is not None and rs_dt <= now)
        q_val = _extract_short_quota_val(acct)
        if q_val is not None and q_val <= short_thresh:
            return False, expired_due
        if q_val is None and health not in ("healthy", "ready", "active", "standby"):
            return False, expired_due
        return True, False

    def reconcile_agy_failover(self, force_refresh: bool = False) -> dict[str, Any]:
        """Check expired cooldowns/resets via `agy-cli-manager auto --once`, optionally reclaim preferred account, and handle Secret Service locks safely."""
        mgr = self.agy_manager_bin()
        if not mgr:
            return {
                "ok": False,
                "available": False,
                "action": "unavailable",
                "switched": False,
                "reclaimed": False,
                "secretServiceLocked": False,
                "reason": "agy-cli-manager not installed",
            }

        settings = load_settings(self.paths)
        reclaim_on_reset = bool(settings.get("autoQuotaReclaimOnReset", True))
        status_before = self.agy_manager_status(refresh=False, include_doctor=False)
        if not status_before.get("available"):
            return {
                "ok": False,
                "available": False,
                "action": "unavailable",
                "switched": False,
                "reclaimed": False,
                "secretServiceLocked": False,
                "reason": str(status_before.get("error") or "agy-cli-manager unavailable"),
                "agy": status_before,
            }

        if not force_refresh and status_before.get("switchMode") == "manual":
            return {
                "ok": True,
                "available": True,
                "action": "manual_mode",
                "switched": False,
                "reclaimed": False,
                "secretServiceLocked": False,
                "reason": "Switch mode is manual",
                "agy": status_before,
            }

        now = datetime.now(UTC)
        short_thresh = float(status_before.get("shortThreshold") or 10.0)
        active_before = status_before.get("active")
        has_expired_reset = False
        active_needs_check = not bool(active_before)

        for acct in status_before.get("accounts") or []:
            if not acct.get("enabled", True):
                continue
            st_val = str(acct.get("status") or "standby").strip().lower()
            health = str(acct.get("health_status") or st_val).strip().lower()
            q_val = _extract_short_quota_val(acct)
            cd_dt = _parse_iso_utc(acct.get("cooldown_until"))
            rs_dt = _parse_iso_utc(acct.get("reset_at"))
            if acct.get("name") == active_before and (
                st_val in ("cooldown", "auth_missing", "auth_expired")
                or health in ("cooldown", "stale", "refresh_failed", "exhausted", "quota_exhausted")
                or (q_val is not None and q_val <= short_thresh)
            ):
                active_needs_check = True
            if ((cd_dt is not None and cd_dt <= now) or (rs_dt is not None and rs_dt <= now)) and (
                st_val == "cooldown" or health in ("cooldown", "exhausted", "quota_exhausted", "stale") or (q_val is not None and q_val <= short_thresh)
            ):
                has_expired_reset = True

        auto_args = [mgr, "auto", "--once"]
        if not (force_refresh or has_expired_reset or active_needs_check):
            auto_args.append("--no-refresh")
        auto_args.append("--json")

        try:
            proc = subprocess.run(auto_args, capture_output=True, text=True, timeout=60, check=False, **windows_no_window_kwargs())
        except Exception as exc:
            return {
                "ok": False,
                "available": True,
                "action": "error",
                "switched": False,
                "reclaimed": False,
                "secretServiceLocked": False,
                "reason": str(exc),
                "agy": status_before,
            }

        events: list[dict[str, Any]] = []
        for line in (proc.stdout or "").splitlines():
            clean_ln = line.strip()
            if clean_ln.startswith("{"):
                with contextlib.suppress(ValueError):
                    ev = json.loads(clean_ln)
                    if isinstance(ev, dict):
                        events.append(ev)

        combined_msg = "\n".join(
            part
            for part in (
                proc.stderr,
                proc.stdout if not events else "",
                *[str(ev.get("message") or "") for ev in events if ev.get("event") == "error"],
            )
            if part
        )
        if _is_secret_service_lock_error(combined_msg):
            return {
                "ok": True,
                "available": True,
                "action": "deferred_secret_service_lock",
                "deferred": True,
                "switched": False,
                "reclaimed": False,
                "secretServiceLocked": True,
                "reason": combined_msg.strip(),
                "events": events,
                "agy": status_before,
            }

        if proc.returncode not in (0, 2, 3):
            return {
                "ok": False,
                "available": True,
                "action": "error",
                "switched": False,
                "reclaimed": False,
                "secretServiceLocked": False,
                "reason": (proc.stderr or proc.stdout or f"auto --once exited {proc.returncode}").strip(),
                "events": events,
                "agy": status_before,
            }

        switch_ev = next((ev for ev in events if ev.get("event") == "switch"), None)
        status_after = self.agy_manager_status(refresh=False, include_doctor=False)
        short_thresh = float(status_after.get("shortThreshold") or short_thresh)

        if reclaim_on_reset and status_after.get("accounts"):
            with self.db.connect() as conn:
                def_row = conn.execute(
                    "SELECT name FROM agent_profiles WHERE platform_id = 'agy' AND is_default = 1 LIMIT 1"
                ).fetchone()
            default_name = str(def_row["name"]) if def_row else ""
            active_name = status_after.get("active")
            active_acct = next((a for a in status_after["accounts"] if a.get("name") == active_name), None)
            active_rank = (
                1 if active_name and active_name == default_name else 0,
                _plan_priority_rank(active_acct.get("plan_type") if active_acct else None),
            )

            def rank_tuple(acct: dict[str, Any]) -> tuple[int, int, float]:
                nm = str(acct.get("name") or "")
                q_val = _extract_short_quota_val(acct)
                return (
                    1 if default_name and nm == default_name else 0,
                    _plan_priority_rank(acct.get("plan_type")),
                    float(q_val if q_val is not None else -1.0),
                )

            preferred_cands: list[dict[str, Any]] = []
            for acct in status_after["accounts"]:
                nm = str(acct.get("name") or "")
                if not nm or nm == active_name:
                    continue
                if rank_tuple(acct)[:2] > active_rank:
                    preferred_cands.append(acct)

            preferred_cands.sort(key=rank_tuple, reverse=True)
            for cand in preferred_cands:
                ready, needs_refresh = self._is_agy_account_eligible_for_reclaim(cand, short_thresh=short_thresh, now=datetime.now(UTC))
                if not ready and needs_refresh:
                    try:
                        subprocess.run([mgr, "refresh-usage", str(cand["name"]), "--json"], capture_output=True, text=True, timeout=20, check=False, **windows_no_window_kwargs())
                    except (subprocess.TimeoutExpired, OSError):
                        continue
                    status_after = self.agy_manager_status(refresh=False, include_doctor=False)
                    refreshed = next((a for a in status_after.get("accounts") or [] if a.get("name") == cand["name"]), None)
                    if refreshed:
                        ready, _ = self._is_agy_account_eligible_for_reclaim(refreshed, short_thresh=short_thresh, now=datetime.now(UTC))
                if not ready:
                    continue
                try:
                    sw_proc = subprocess.run([mgr, "switch", str(cand["name"])], capture_output=True, text=True, timeout=20, check=False, **windows_no_window_kwargs())
                except (subprocess.TimeoutExpired, OSError):
                    continue
                if sw_proc.returncode == 0:
                    status_final = self.agy_manager_status(refresh=False, include_doctor=False)
                    return {
                        "ok": True,
                        "available": True,
                        "action": "reclaimed",
                        "switched": True,
                        "reclaimed": True,
                        "from": active_name,
                        "to": cand["name"],
                        "secretServiceLocked": False,
                        "events": events,
                        "agy": status_final,
                    }
                sw_err = (sw_proc.stderr or sw_proc.stdout or f"switch exited {sw_proc.returncode}").strip()
                if _is_secret_service_lock_error(sw_err):
                    return {
                        "ok": True,
                        "available": True,
                        "action": "deferred_secret_service_lock",
                        "deferred": True,
                        "switched": False,
                        "reclaimed": False,
                        "target": cand["name"],
                        "secretServiceLocked": True,
                        "reason": sw_err,
                        "events": events,
                        "agy": status_after,
                    }
                return {
                    "ok": False,
                    "available": True,
                    "action": "reclaim_failed",
                    "switched": False,
                    "reclaimed": False,
                    "target": cand["name"],
                    "secretServiceLocked": False,
                    "reason": sw_err,
                    "events": events,
                    "agy": status_after,
                }

        if switch_ev:
            return {
                "ok": True,
                "available": True,
                "action": "switched",
                "switched": True,
                "reclaimed": False,
                "from": switch_ev.get("from"),
                "to": switch_ev.get("to"),
                "reason": str(switch_ev.get("reason") or "quota_failover"),
                "secretServiceLocked": False,
                "events": events,
                "agy": status_after,
            }

        last_ev = events[-1] if events else {}
        action_name = "all_exhausted" if proc.returncode == 3 or last_ev.get("event") == "all-exhausted" else "no_switch"
        return {
            "ok": True,
            "available": True,
            "action": action_name,
            "switched": False,
            "reclaimed": False,
            "secretServiceLocked": False,
            "reason": str(last_ev.get("reason") or "No rotation needed"),
            "events": events,
            "agy": status_after,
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
            proc = _run_mgr_cmd([mgr, "share-history", flag, "--json"], label=f"share-history {flag}", timeout=60)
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

    def list_platforms(self, *, include_agy_live: bool = False, agy_live: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            p_rows = conn.execute("SELECT * FROM platforms ORDER BY is_custom ASC, id ASC").fetchall()
            prof_rows = conn.execute("SELECT * FROM agent_profiles ORDER BY platform_id ASC, is_default DESC, name ASC").fetchall()

        if agy_live is None and include_agy_live:
            agy_live = self.agy_manager_status(include_doctor=False)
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
            proc = _run_mgr_cmd([mgr, "remove", "--yes", pname], label="remove", timeout=25)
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
            try:
                rm_proc = _run_mgr_cmd([mgr, "remove", "--yes", pname], label="remove", timeout=25)
            except RuntimeError as exc:
                return False, str(exc)
            if rm_proc.returncode != 0:
                return False, (rm_proc.stderr or rm_proc.stdout or f"Could not overwrite active AGY account '{pname}'").strip()
        try:
            proc = _run_mgr_cmd([mgr, "add", pname, str(profile_dir)], label="add", timeout=25)
        except RuntimeError as exc:
            return False, str(exc)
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
            proc = subprocess.run([mgr, "import-current", pname], capture_output=True, text=True, timeout=25, check=False, **windows_no_window_kwargs())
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
            st = subprocess.run([argv[0], "login", "--status"], cwd=str(profile_dir), env=env, capture_output=True, text=True, check=False, **windows_no_window_kwargs())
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
        clean_req_acct = (account_name or "").strip()
        if not clean_req_acct and not (platform_id == "agy" and mgr):
            default_prof = next((p for p in plat["profiles"] if p.get("isDefault") and p.get("source") == "hellgate"), None)
            if default_prof:
                clean_req_acct = default_prof["name"]

        if platform_id == "agy" and clean_req_acct.lower() == "auto":
            if mgr and mode == "headless":
                return [mgr, "exec", "--", "-p", prompt], env
            clean_req_acct = ""

        # Prefer agy-cli-manager when running agy accounts managed there.
        if platform_id == "agy" and clean_req_acct and mgr:
            clean_acct = _validate_id(clean_req_acct, "Account name")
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

        if clean_req_acct:
            clean_acct = _validate_id(clean_req_acct, "Account name")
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
            **windows_no_window_kwargs(),
        )
        out = (proc.stdout or "").strip()
        if proc.returncode != 0:
            err = (proc.stderr or out or f"{platform_id} exited with code {proc.returncode}").strip()
            raise RuntimeError(err[:400])
        if not out:
            raise RuntimeError(f"{platform_id} produced empty output.")
        return out
