"""Cross-platform path resolution, settings persistence, and atomic file helpers."""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
DEFAULT_WINDOWS_HOTKEY = "Ctrl+Alt+Shift+G"
TERMS_VERSION = "1.0"
_WIN_CREATE_NO_WINDOW = 0x08000000
_WIN_CREATE_NEW_PROCESS_GROUP = 0x00000200
_WIN_STARTF_USESHOWWINDOW = 0x00000001
_WIN_SW_HIDE = 0


def windows_no_window_kwargs(
    *,
    new_process_group: bool = False,
    enabled: bool | None = None,
) -> dict[str, Any]:
    """Return subprocess kwargs that keep console windows hidden on Windows.

    Uses CREATE_NO_WINDOW (never combined with DETACHED_PROCESS, which causes
    Windows to ignore CREATE_NO_WINDOW and pop up visible consoles for children).
    """
    active = _is_windows() if enabled is None else bool(enabled)
    if not active:
        return {}
    import subprocess

    flags = getattr(subprocess, "CREATE_NO_WINDOW", _WIN_CREATE_NO_WINDOW)
    if new_process_group:
        flags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", _WIN_CREATE_NEW_PROCESS_GROUP)
    kwargs: dict[str, Any] = {"creationflags": flags}
    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    if startupinfo_cls is not None:
        si = startupinfo_cls()
        si.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", _WIN_STARTF_USESHOWWINDOW)
        si.wShowWindow = getattr(subprocess, "SW_HIDE", _WIN_SW_HIDE)
        kwargs["startupinfo"] = si
    return kwargs


def normalize_windows_hotkey(raw: Any) -> str:
    """Validate and canonicalize a Windows .lnk global shortcut hotkey ('' disables it)."""
    txt = str(raw or "").strip()
    if not txt or txt.lower() in ("none", "off", "disabled"):
        return ""
    parts = [p.strip() for p in txt.split("+") if p.strip()]
    if len(parts) < 2:
        raise ValueError(
            "Windows shortcut hotkey must include Ctrl plus Alt or Shift and a key "
            "(for example Ctrl+Alt+Shift+G)."
        )
    mod_aliases = {
        "ctrl": "Ctrl",
        "control": "Ctrl",
        "alt": "Alt",
        "shift": "Shift",
    }
    mods: set[str] = set()
    for token in parts[:-1]:
        low = token.lower()
        if low in ("win", "windows", "super", "meta", "cmd"):
            raise ValueError(
                "Windows Start Menu shortcuts (.lnk) do not support the Win key; "
                "use Ctrl+Alt+Shift+G (recommended) or Ctrl+Alt+G."
            )
        mapped = mod_aliases.get(low)
        if not mapped:
            raise ValueError(f"Unsupported hotkey modifier '{token}'. Use Ctrl, Alt, and/or Shift.")
        mods.add(mapped)

    key_raw = parts[-1].upper()
    if key_raw == "SPACE":
        raise ValueError(
            "Alt+Space / Ctrl+Space are reserved on Windows (System Menu / IME); "
            "use Ctrl+Alt+Shift+G (recommended) or Ctrl+Alt+G."
        )
    if not re.fullmatch(r"(?:[A-Z0-9]|F(?:[1-9]|1[0-2]))", key_raw):
        raise ValueError(f"Unsupported hotkey key '{parts[-1]}'. Use A-Z, 0-9, or F1-F12.")
    if "Ctrl" not in mods or len(mods) < 2:
        raise ValueError(
            "Windows shortcut hotkey must include Ctrl plus Alt or Shift "
            "(for example Ctrl+Alt+Shift+G or Ctrl+Alt+G)."
        )
    ordered = [m for m in ("Ctrl", "Alt", "Shift") if m in mods]
    return "+".join([*ordered, key_raw])


@dataclass(frozen=True)
class AppPaths:
    """Resolved OS-native config, data, cache, and legacy migration paths."""

    root: Path
    config_dir: Path
    data_dir: Path
    cache_dir: Path
    db_path: Path
    settings_path: Path
    secrets_path: Path
    schedule_path: Path
    profiles_dir: Path
    plugins_dir: Path
    crashes_dir: Path
    default_notes_dir: Path
    legacy_gate_studio_state: Path


def _is_windows() -> bool:
    return os.name == "nt"


def _platform_base_dirs(*, pure: bool = False) -> tuple[PurePath, PurePath, PurePath]:
    if _is_windows():
        cls = PureWindowsPath if pure else Path
        home = Path.home() if not pure else PureWindowsPath("C:/Users/Default")
        appdata = os.environ.get("APPDATA")
        local = os.environ.get("LOCALAPPDATA")
        ap = cls(appdata) if appdata else home / "AppData" / "Roaming"
        lp = cls(local) if local else home / "AppData" / "Local"
        return ap / "HellGate", lp / "HellGate", lp / "HellGate" / "Cache"
    cls = PurePosixPath if pure else Path
    home = Path.home() if not pure else PurePosixPath("/home/user")
    if sys.platform == "darwin":
        support = home / "Library" / "Application Support" / "HellGate"
        cache = home / "Library" / "Caches" / "HellGate"
        return support, support, cache
    xdg_cfg = cls(os.environ["XDG_CONFIG_HOME"]) if os.environ.get("XDG_CONFIG_HOME") else home / ".config"
    xdg_data = cls(os.environ["XDG_DATA_HOME"]) if os.environ.get("XDG_DATA_HOME") else home / ".local" / "share"
    xdg_cache = cls(os.environ["XDG_CACHE_HOME"]) if os.environ.get("XDG_CACHE_HOME") else home / ".cache"
    return xdg_cfg / "hellgate", xdg_data / "hellgate", xdg_cache / "hellgate"


def resolve_paths(root_override: Path | str | None = None) -> AppPaths:
    """Resolve configuration and storage paths safely across Windows, macOS, and Linux."""
    if root_override is not None:
        base = Path(root_override).expanduser().resolve()
        cfg = base / "config"
        data = base / "data"
        cache = base / "cache"
        default_legacy = base / "legacy-gate-studio"
    else:
        default_cfg, default_data, default_cache = _platform_base_dirs()
        cfg = Path(os.environ.get("HELLGATE_CONFIG_DIR") or default_cfg).expanduser()
        data = Path(os.environ.get("HELLGATE_DATA_DIR") or default_data).expanduser()
        cache = Path(os.environ.get("HELLGATE_CACHE_DIR") or default_cache).expanduser()
        base = data
        default_legacy = Path.home() / ".local" / "state" / "gate-studio"

    legacy_dir = Path(
        os.environ.get("HELLGATE_LEGACY_GATE_STUDIO")
        or default_legacy
    ).expanduser()

    return AppPaths(
        root=base,
        config_dir=cfg,
        data_dir=data,
        cache_dir=cache,
        db_path=data / "hellgate.db",
        settings_path=cfg / "settings.json",
        secrets_path=cfg / "secrets.json",
        schedule_path=data / "schedule-store.json",
        profiles_dir=data / "profiles",
        plugins_dir=data / "plugins",
        crashes_dir=data / "crashes",
        default_notes_dir=data / "notes",
        legacy_gate_studio_state=legacy_dir,
    )


def ensure_app_dirs(paths: AppPaths) -> None:
    """Create required application directories cleanly."""
    for d in (
        paths.config_dir,
        paths.data_dir,
        paths.cache_dir,
        paths.profiles_dir,
        paths.plugins_dir,
        paths.crashes_dir,
        paths.default_notes_dir,
    ):
        d.mkdir(parents=True, exist_ok=True)


def atomic_write_text(path: Path, content: str, *, private: bool = False) -> None:
    """Atomically write UTF-8 text to disk, optionally restricting permissions to owner."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        if private and os.name != "nt":
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
        if private and os.name != "nt":
            path.chmod(0o600)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


DEFAULT_SETTINGS: dict[str, Any] = {
    "host": DEFAULT_HOST,
    "port": DEFAULT_PORT,
    "webappIsolatedProfile": True,
    "browserProfile": "",
    "preferredTerminal": "auto",
    "windowsOpenOnLogon": True,
    "windowsHotkey": DEFAULT_WINDOWS_HOTKEY,
    "autoUpdateEnabled": True,
    "updateChannel": "stable",
    "updateCheckIntervalHours": 6,
    "obsidianMode": False,
    "syncPathwaysToMarkdown": True,
    "askLaunchDirOnEveryLaunch": True,
    "shareAgentHistory": False,
    "gateIntroEnabled": True,
    "rememberLastTab": True,
    "crashCollectionEnabled": True,
    "autoSubmitCrashReports": True,
    "crashRelayUrl": "",
    "termsAccepted": False,
    "termsAcceptedAt": "",
    "termsVersion": "",
    "launchCwd": "",
    "recentLaunchCwds": [],
    "dismissedGuides": [],
    "pluginRegistryUrl": "",
    "autoQuotaReclaimOnReset": True,
    "autoQuotaCheckIntervalSec": 90,
}


def default_settings() -> dict[str, Any]:
    """Return baseline cross-platform application settings."""
    cfg = copy.deepcopy(DEFAULT_SETTINGS)
    cfg["host"] = os.environ.get("HELLGATE_HOST") or DEFAULT_HOST
    cfg["port"] = int(os.environ.get("HELLGATE_PORT") or DEFAULT_PORT)
    cfg["crashRelayUrl"] = os.environ.get("HELLGATE_CRASH_RELAY_URL", "").strip()
    cfg["localTranscribeBin"] = str(Path.home() / ".local" / "bin" / "local-transcribe")
    cfg["obsidianIngestBin"] = str(Path.home() / ".local" / "bin" / "obsidian-ingest")
    cfg["legacyIngestEnv"] = str(Path.home() / ".config" / "obsidian-ingest" / "env")
    return cfg


def load_settings(paths: AppPaths) -> dict[str, Any]:
    """Load persisted settings merged with defaults."""
    base = default_settings()
    if not paths.settings_path.is_file():
        return base
    try:
        loaded = json.loads(paths.settings_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            base.update(loaded)
    except (OSError, ValueError):
        pass
    base["webappIsolatedProfile"] = bool(base.get("webappIsolatedProfile", True))
    base["windowsOpenOnLogon"] = bool(base.get("windowsOpenOnLogon", True))
    base["autoUpdateEnabled"] = bool(base.get("autoUpdateEnabled", True))
    chan = str(base.get("updateChannel") or "stable").strip().lower()
    base["updateChannel"] = chan if chan in ("stable", "main") else "stable"
    try:
        raw_up_iv = base.get("updateCheckIntervalHours", 6)
        base["updateCheckIntervalHours"] = max(1, min(168, int(6 if raw_up_iv is None or isinstance(raw_up_iv, bool) else raw_up_iv)))
    except (TypeError, ValueError):
        base["updateCheckIntervalHours"] = 6
    try:
        base["windowsHotkey"] = normalize_windows_hotkey(base.get("windowsHotkey", DEFAULT_WINDOWS_HOTKEY))
    except ValueError:
        base["windowsHotkey"] = DEFAULT_WINDOWS_HOTKEY
    base["crashCollectionEnabled"] = bool(base.get("crashCollectionEnabled", True))
    base["autoSubmitCrashReports"] = bool(base.get("autoSubmitCrashReports", True))
    base["crashRelayUrl"] = str(base.get("crashRelayUrl") or os.environ.get("HELLGATE_CRASH_RELAY_URL", "")).strip()
    env_terms = os.environ.get("HELLGATE_ACCEPT_TERMS", "").strip().lower() in ("1", "true", "yes")
    base["termsAccepted"] = bool(base.get("termsAccepted", False) or env_terms)
    base["termsAcceptedAt"] = str(base.get("termsAcceptedAt") or "")
    base["termsVersion"] = str(base.get("termsVersion") or (TERMS_VERSION if env_terms else ""))
    base["autoQuotaReclaimOnReset"] = bool(base.get("autoQuotaReclaimOnReset", True))
    try:
        raw_iv = base.get("autoQuotaCheckIntervalSec", 90)
        base["autoQuotaCheckIntervalSec"] = max(30, min(3600, int(90 if raw_iv is None or isinstance(raw_iv, bool) else raw_iv)))
    except (TypeError, ValueError):
        base["autoQuotaCheckIntervalSec"] = 90
    return base


def _clean_cwd_string(raw: Any) -> str:
    txt = str(raw or "").strip()
    if not txt or txt == "~":
        return str(Path.home()) if txt == "~" else ""
    p = Path(txt).expanduser()
    try:
        return str(p.resolve()) if p.is_dir() else str(p)
    except OSError:
        return str(p)


def save_settings(paths: AppPaths, updates: dict[str, Any]) -> dict[str, Any]:
    """Persist validated settings updates cleanly."""
    ensure_app_dirs(paths)
    cur = load_settings(paths)
    allowed = set(default_settings().keys())
    for k, v in updates.items():
        if k not in allowed:
            continue
        if k == "port":
            cur[k] = max(1024, min(65535, int(v)))
        elif k == "launchCwd":
            raw_c = str(v or "").strip()
            if not raw_c or raw_c == "~":
                cur[k] = ""
            else:
                p = Path(raw_c).expanduser()
                if not p.is_dir():
                    raise ValueError(f"Launch directory does not exist: {p}")
                resolved = str(p.resolve())
                cur[k] = resolved
                recents = [r for r in (cur.get("recentLaunchCwds") or []) if isinstance(r, str) and r != resolved and Path(r).is_dir()]
                cur["recentLaunchCwds"] = [resolved, *recents][:8]
        elif k == "recentLaunchCwds" and isinstance(v, list):
            seen: list[str] = []
            for item in v:
                cleaned = _clean_cwd_string(item)
                if cleaned and cleaned not in seen and Path(cleaned).is_dir():
                    seen.append(cleaned)
            cur[k] = seen[:8]
        elif k == "dismissedGuides" and isinstance(v, list):
            valid_tabs = {"overview", "study", "routine", "vaults", "commands", "agents", "plugins", "settings"}
            cur[k] = sorted({str(x).strip() for x in v if str(x).strip() in valid_tabs})
        elif k in (
            "webappIsolatedProfile",
            "windowsOpenOnLogon",
            "autoUpdateEnabled",
            "crashCollectionEnabled",
            "autoSubmitCrashReports",
            "termsAccepted",
            "shareAgentHistory",
            "askLaunchDirOnEveryLaunch",
            "gateIntroEnabled",
            "rememberLastTab",
            "syncPathwaysToMarkdown",
            "obsidianMode",
            "autoQuotaReclaimOnReset",
        ):
            cur[k] = bool(v)
        elif k == "windowsHotkey":
            cur[k] = normalize_windows_hotkey(v)
        elif k == "updateChannel":
            chan = str(v or "stable").strip().lower()
            if chan not in ("stable", "main"):
                raise ValueError("updateChannel must be 'stable' or 'main'.")
            cur[k] = chan
        elif k == "updateCheckIntervalHours":
            if isinstance(v, bool):
                raise ValueError("updateCheckIntervalHours must be an integer.")
            cur[k] = max(1, min(168, int(v)))
        elif k in ("termsAcceptedAt", "termsVersion"):
            cur[k] = str(v or "").strip()[:48]
        elif k == "crashRelayUrl":
            u = str(v or "").strip()
            if u and not u.startswith("https://"):
                raise ValueError("Crash relay URL must start with https://")
            cur[k] = u
        elif k == "autoQuotaCheckIntervalSec":
            if isinstance(v, bool):
                raise ValueError("autoQuotaCheckIntervalSec must be an integer.")
            cur[k] = max(30, min(3600, int(v)))
        elif k == "pluginRegistryUrl":
            u = str(v or "").strip()
            if u and not u.startswith("https://"):
                raise ValueError("Custom plugin registry URL must start with https://")
            cur[k] = u
        else:
            cur[k] = v
    atomic_write_text(paths.settings_path, json.dumps(cur, indent=2) + "\n")
    return cur


def accept_terms(
    paths: AppPaths,
    *,
    crash_collection_enabled: bool = True,
    auto_submit_enabled: bool = True,
) -> dict[str, Any]:
    """Persist user acceptance of Terms & Conditions and anonymous crash reporting settings."""
    now = datetime.now(UTC).replace(microsecond=0).isoformat()
    return save_settings(
        paths,
        {
            "termsAccepted": True,
            "termsAcceptedAt": now,
            "termsVersion": TERMS_VERSION,
            "crashCollectionEnabled": bool(crash_collection_enabled),
            "autoSubmitCrashReports": bool(crash_collection_enabled and auto_submit_enabled),
        },
    )


def record_recent_launch_cwd(paths: AppPaths, cwd: str) -> dict[str, Any]:
    """Persist last used launch directory cleanly without raising if ephemeral."""
    try:
        return save_settings(paths, {"launchCwd": cwd})
    except ValueError:
        return load_settings(paths)


def discover_suggested_cwds(workspaces: list[dict[str, Any]], settings: dict[str, Any] | None = None) -> list[dict[str, str]]:
    """Collect Home, recent launch dirs, discovered local project dirs, and workspaces."""
    home = str(Path.home().resolve())
    items: list[dict[str, str]] = [{"path": home, "label": f"Home (~) · {home}", "group": "home"}]
    seen = {home}

    def add(p_raw: str, label: str, group: str) -> None:
        if not p_raw:
            return
        try:
            rp = str(Path(p_raw).expanduser().resolve())
        except OSError:
            return
        if rp in seen or not Path(rp).is_dir():
            return
        seen.add(rp)
        items.append({"path": rp, "label": label, "group": group})

    if settings:
        cur_cwd = str(settings.get("launchCwd") or "").strip()
        if cur_cwd:
            add(cur_cwd, f"Current · {Path(cur_cwd).name} ({cur_cwd})", "recent")
        for r in settings.get("recentLaunchCwds") or []:
            if isinstance(r, str):
                add(r, f"Recent · {Path(r).name} ({r})", "recent")

    for base_name in ("Projects", "projects", "Code", "code", "workspace", "src"):
        base_dir = Path.home() / base_name
        if base_dir.is_dir():
            add(str(base_dir), f"Projects root · {base_dir.name}", "project")
            try:
                children = sorted((d for d in base_dir.iterdir() if d.is_dir() and not d.name.startswith(".")), key=lambda d: d.name.lower())
                for child in children[:24]:
                    add(str(child), f"{base_dir.name}/{child.name}", "project")
            except OSError:
                pass

    for w in workspaces or []:
        if w.get("exists") and w.get("rootPath"):
            add(str(w["rootPath"]), f"Workspace · {w.get('name') or Path(str(w['rootPath'])).name}", "workspace")

    return items
