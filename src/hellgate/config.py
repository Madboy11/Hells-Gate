"""Cross-platform path resolution, settings persistence, and atomic file helpers."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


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
        default_notes_dir=data / "notes",
        legacy_gate_studio_state=legacy_dir,
    )


def ensure_app_dirs(paths: AppPaths) -> None:
    """Create required application directories cleanly."""
    for d in (paths.config_dir, paths.data_dir, paths.cache_dir, paths.profiles_dir, paths.default_notes_dir):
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


def default_settings() -> dict[str, Any]:
    """Return baseline cross-platform application settings."""
    return {
        "host": os.environ.get("HELLGATE_HOST") or DEFAULT_HOST,
        "port": int(os.environ.get("HELLGATE_PORT") or DEFAULT_PORT),
        "browserProfile": "Profile 1" if sys.platform.startswith("linux") else "",
        "preferredTerminal": "auto",
        "obsidianMode": False,
        "syncPathwaysToMarkdown": True,
        "localTranscribeBin": str(Path.home() / ".local" / "bin" / "local-transcribe"),
        "obsidianIngestBin": str(Path.home() / ".local" / "bin" / "obsidian-ingest"),
        "legacyIngestEnv": str(Path.home() / ".config" / "obsidian-ingest" / "env"),
    }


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
    return base


def save_settings(paths: AppPaths, updates: dict[str, Any]) -> dict[str, Any]:
    """Persist validated settings updates cleanly."""
    ensure_app_dirs(paths)
    cur = load_settings(paths)
    allowed = set(default_settings().keys())
    for k, v in updates.items():
        if k in allowed:
            if k == "port":
                cur[k] = max(1024, min(65535, int(v)))
            else:
                cur[k] = v
    atomic_write_text(paths.settings_path, json.dumps(cur, indent=2) + "\n")
    return cur
