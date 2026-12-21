"""Hell'sGate HTTP server & application container dispatching Study, Agents, Keys, Routine & Workspaces."""
from __future__ import annotations

import base64
import contextlib
import importlib.resources
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import threading
import urllib.parse
import uuid
from collections.abc import Callable
from datetime import date, datetime
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import __version__
from .commands import CommandDictionaryManager
from .config import (
    TERMS_VERSION,
    AppPaths,
    accept_terms,
    discover_suggested_cwds,
    load_settings,
    record_recent_launch_cwd,
    resolve_paths,
    save_settings,
    windows_no_window_kwargs,
)
from .db import Database
from .graph import build_knowledge_and_agent_graph
from .keys import PROVIDERS, ExternalKeyManager
from .linux_ryoku import FocusTracker
from .media import MediaExtractor
from .platforms import PlatformManager
from .plugins import PluginManager, scaffold_plugin, validate_plugin_dir
from .router import TaskRouter
from .schedule import ScheduleStore
from .secrets import SecretStore
from .skills import install_bundled_skills, list_bundled_skills
from .study import StudyManager
from .telemetry import (
    CrashReporter,
    build_anonymous_diagnostics,
    install_exception_hooks,
    load_terms_text,
)
from .terminal import build_gui_env, spawn_terminal
from .vaults import WorkspaceManager

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


class JobRunner:
    """In-memory background job queue streaming stdout logs cleanly."""

    def __init__(self) -> None:
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(reversed(list(self._jobs.values())))

    def _register(self, title: str, header: str) -> dict[str, Any]:
        jid = uuid.uuid4().hex[:8]
        job = {
            "id": jid,
            "title": title,
            "status": "running",
            "startedAt": datetime.now().strftime("%H:%M:%S"),
            "log": header,
        }
        with self._lock:
            if len(self._jobs) > 25:
                for k in list(self._jobs.keys())[:-25]:
                    self._jobs.pop(k, None)
            self._jobs[jid] = job
        return job

    def start_cmd(self, title: str, cmd: list[str], *, cwd: Path | str | None = None, env: dict[str, str] | None = None) -> dict[str, Any]:
        preview = " ".join(shlex.quote(c) for c in cmd[:4])
        job = self._register(title, f"$ {preview} ...\n")

        def run() -> None:
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(cwd) if cwd else str(Path.home()),
                    env=env or build_gui_env(),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    **windows_no_window_kwargs(),
                )
                assert proc.stdout is not None
                for ln in proc.stdout:
                    with self._lock:
                        job["log"] = (job["log"] + ln)[-14000:]
                rc = proc.wait()
                with self._lock:
                    job["status"] = "done" if rc == 0 else f"failed (exit {rc})"
            except Exception as exc:
                with self._lock:
                    job["log"] += f"\n[Error] {exc}\n"
                    job["status"] = "failed"

        threading.Thread(target=run, daemon=True).start()
        return job

    def start_fn(self, title: str, fn: Callable[[], str]) -> dict[str, Any]:
        job = self._register(title, f"Running {title}...\n")

        def run() -> None:
            try:
                msg = fn()
                with self._lock:
                    job["log"] = (job["log"] + "\n" + msg)[-14000:]
                    job["status"] = "done"
            except Exception as exc:
                with self._lock:
                    job["log"] += f"\n[Error] {exc}\n"
                    job["status"] = "failed"

        threading.Thread(target=run, daemon=True).start()
        return job


def _safe_int(raw: Any, default: int, *, minimum: int | None = None, maximum: int | None = None) -> int:
    if raw is None or isinstance(raw, bool):
        raise ValueError("Expected an integer value.")
    try:
        val = int(default if raw == "" else raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid integer: {raw!r}") from exc
    if minimum is not None:
        val = max(minimum, val)
    if maximum is not None:
        val = min(maximum, val)
    return val


class HellGateApp:
    """Core dependency container coordinating storage, Study, Agents, Keys, Schedule & HTTP API."""

    def __init__(
        self,
        paths: AppPaths | None = None,
        *,
        allow_os_keyring: bool | None = None,
        enable_failover_loop: bool = False,
    ) -> None:
        self.paths = paths or resolve_paths()
        self.db = Database(self.paths)
        self.secrets = SecretStore(self.paths, allow_os_keyring=allow_os_keyring)
        self.keys = ExternalKeyManager(self.db, self.secrets)
        self.platforms = PlatformManager(self.paths, self.db)
        self.router = TaskRouter(self.platforms, self.keys)
        self.study = StudyManager(self.db, self.router)
        self.schedule = ScheduleStore(self.paths.schedule_path)
        self.workspaces = WorkspaceManager(self.db)
        self.media = MediaExtractor()
        self.focus = FocusTracker(self.paths, self.schedule)
        self.commands = CommandDictionaryManager(self.db)
        self.plugins = PluginManager(self.paths, self.db)
        self.crashes = CrashReporter(self.paths, self.db)
        self.jobs = JobRunner()
        self._failover_stop = threading.Event()
        self._failover_lock = threading.Lock()
        self._failover_thread: threading.Thread | None = None
        self._crash_sync_stop = threading.Event()
        self._crash_sync_thread: threading.Thread | None = None
        self._update_stop = threading.Event()
        self._update_thread: threading.Thread | None = None
        self.last_failover_check: dict[str, Any] | None = None
        if enable_failover_loop:
            self.start_failover_loop(force_enable=True)

    def run_failover_tick(self, *, force_refresh: bool = False) -> dict[str, Any]:
        """Run one AGY cooldown/reset failover & reclaim check without overlapping."""
        if force_refresh:
            with self._failover_lock:
                res = self.platforms.reconcile_agy_failover(force_refresh=True)
                self.last_failover_check = res
                return res
        if not self._failover_lock.acquire(blocking=False):
            return {"ok": True, "available": True, "action": "busy", "switched": False, "reclaimed": False, "secretServiceLocked": False, "reason": "Failover check already running"}
        try:
            res = self.platforms.reconcile_agy_failover(force_refresh=False)
            self.last_failover_check = res
            return res
        finally:
            self._failover_lock.release()

    def start_failover_loop(self, *, interval_sec: int | None = None, force_enable: bool = False) -> bool:
        """Start lightweight background cooldown/reset watcher (skipped in tests unless requested)."""
        if self._failover_thread is not None and self._failover_thread.is_alive():
            return False
        if not force_enable and (
            os.environ.get("HELLGATE_DISABLE_FAILOVER_LOOP") == "1"
            or "pytest" in sys.modules
            or "unittest" in sys.modules
        ):
            return False

        self._failover_stop.clear()

        def loop() -> None:
            while not self._failover_stop.is_set():
                cfg = load_settings(self.paths)
                wait_s = max(30, int(interval_sec or cfg.get("autoQuotaCheckIntervalSec") or 90))
                if self._failover_stop.wait(timeout=wait_s):
                    break
                with contextlib.suppress(Exception):
                    self.run_failover_tick(force_refresh=False)

        t = threading.Thread(target=loop, name="hellgate-agy-failover", daemon=True)
        self._failover_thread = t
        t.start()
        return True

    def stop_failover_loop(self) -> None:
        self._failover_stop.set()
        if self._failover_thread is not None and self._failover_thread.is_alive():
            self._failover_thread.join(timeout=1.0)
        self._failover_thread = None

    def start_crash_sync_loop(
        self,
        *,
        interval_sec: int = 900,
        initial_delay_sec: float = 4.0,
        force_enable: bool = False,
    ) -> bool:
        """Periodically flush queued scrubbed crash reports to GitHub without user interaction."""
        if self._crash_sync_thread is not None and self._crash_sync_thread.is_alive():
            return False
        if not force_enable and (
            os.environ.get("HELLGATE_DISABLE_AUTO_CRASH_SUBMIT") == "1"
            or os.environ.get("PYTEST_CURRENT_TEST")
            or "pytest" in sys.modules
            or "unittest" in sys.modules
        ):
            return False

        self._crash_sync_stop.clear()

        def loop() -> None:
            if initial_delay_sec > 0 and self._crash_sync_stop.wait(timeout=initial_delay_sec):
                return
            while not self._crash_sync_stop.is_set():
                if self.crashes.is_auto_submit_enabled():
                    with contextlib.suppress(Exception):
                        self.crashes.retry_pending_crashes(installed_cli_ids=self.installed_cli_ids())
                if self._crash_sync_stop.wait(timeout=max(60, int(interval_sec))):
                    break

        t = threading.Thread(target=loop, name="hellgate-crash-sync", daemon=True)
        self._crash_sync_thread = t
        t.start()
        return True

    def stop_crash_sync_loop(self) -> None:
        self._crash_sync_stop.set()
        if self._crash_sync_thread is not None and self._crash_sync_thread.is_alive():
            self._crash_sync_thread.join(timeout=1.0)
        self._crash_sync_thread = None

    def start_update_loop(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 8765,
        initial_delay_sec: float = 10.0,
        force_enable: bool = False,
    ) -> bool:
        """Check for Hell'sGate updates on startup and periodically, applying safely via detached swap."""
        if self._update_thread is not None and self._update_thread.is_alive():
            return False
        if not force_enable and (
            os.environ.get("HELLGATE_NO_AUTO_UPDATE") == "1"
            or os.environ.get("PYTEST_CURRENT_TEST")
            or "pytest" in sys.modules
            or "unittest" in sys.modules
        ):
            return False

        self._update_stop.clear()

        def loop() -> None:
            from .updater import apply_update_detached, check_for_update

            if initial_delay_sec > 0 and self._update_stop.wait(timeout=initial_delay_sec):
                return
            while not self._update_stop.is_set():
                settings = load_settings(self.paths)
                interval_sec = max(3600, int(settings.get("updateCheckIntervalHours") or 6) * 3600)
                if settings.get("autoUpdateEnabled", True):
                    with contextlib.suppress(Exception):
                        info = check_for_update(self.paths)
                        if info.get("updateAvailable") and not info.get("isEditable"):
                            apply_update_detached(self.paths, info, host=host, port=port)
                if self._update_stop.wait(timeout=interval_sec):
                    break

        t = threading.Thread(target=loop, name="hellgate-auto-update", daemon=True)
        self._update_thread = t
        t.start()
        return True

    def stop_update_loop(self) -> None:
        self._update_stop.set()
        if self._update_thread is not None and self._update_thread.is_alive():
            self._update_thread.join(timeout=1.0)
        self._update_thread = None

    def schedule_pending_crash_sync(self, *, allow_in_tests: bool = False) -> bool:
        """Flush queued local/terms-pending crash reports on a background daemon thread."""
        if not self.crashes.is_auto_submit_enabled():
            return False
        if not allow_in_tests and (
            os.environ.get("HELLGATE_DISABLE_AUTO_CRASH_SUBMIT") == "1"
            or os.environ.get("PYTEST_CURRENT_TEST")
            or "pytest" in sys.modules
            or "unittest" in sys.modules
        ):
            return False

        def _worker() -> None:
            with contextlib.suppress(Exception):
                self.crashes.retry_pending_crashes(installed_cli_ids=self.installed_cli_ids())

        t = threading.Thread(target=_worker, name="hellgate-crash-flush", daemon=True)
        t.start()
        return True

    def installed_cli_ids(self) -> list[str]:
        """Return installed CLI platform IDs without spawning live quota subprocesses."""
        try:
            return [p["id"] for p in self.platforms.list_platforms(include_agy_live=False, agy_live={}) if p.get("installed")]
        except Exception:
            return []

    def _gemini_fallback_key(self) -> str:
        route = self.keys.get_route("yt_fallback")
        if route and route["targetType"] == "key":
            meta = self.keys.get_key_meta(route["targetId"])
            if meta and meta.get("provider") == "gemini" and meta.get("enabled"):
                sec = self.secrets.get_secret(meta["id"])
                if sec:
                    return sec
        for k in self.keys.list_keys():
            if k["provider"] == "gemini" and k["enabled"]:
                sec = self.secrets.get_secret(k["id"])
                if sec:
                    return sec
        env_path = Path(load_settings(self.paths).get("legacyIngestEnv") or "").expanduser()
        if env_path.is_file():
            for ln in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    k_n, v_n = ln.split("=", 1)
                    if k_n.strip() in ("OBSIDIAN_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY") and v_n.strip():
                        return v_n.strip().strip('"').strip("'")
        return ""

    def gather_state(self) -> dict[str, Any]:
        settings = load_settings(self.paths)
        pathways = self.study.list_pathways(include_topics=True)
        workspaces = self.workspaces.list_workspaces()
        catalog = self.workspaces.scan_catalog()
        agy_live = self.platforms.agy_manager_status(include_doctor=False)
        platforms = self.platforms.list_platforms(include_agy_live=True, agy_live=agy_live)
        keys = self.keys.list_keys()
        routes = self.keys.list_routes()
        focus = self.focus.read_live()
        sched = self.schedule.get_compact_summary()
        gate_p = next((p for p in pathways if p["id"] == "gate-cs-2027"), pathways[0] if pathways else None)
        installed_clis = [p["id"] for p in platforms if p.get("installed")]
        theme_mode = self.plugins.get_theme_mode()
        plugin_cmds = self.plugins.collect_contributed_commands()
        plugin_widgets = self.plugins.collect_widgets(
            {
                "pathwayCount": len(pathways),
                "connectedPlatforms": len([p for p in platforms if p.get("connected")]),
                "keyCount": len(keys),
                "themeMode": theme_mode,
            }
        )
        active_theme = self.plugins.collect_active_theme(mode=theme_mode)
        return {
            "appName": "Hell'sGate",
            "version": __version__,
            "system": {
                "os": platform.system(),
                "platform": os.name,
                "python": platform.python_version(),
                "host": settings["host"],
                "port": settings["port"],
            },
            "settings": settings,
            "focus": focus,
            "schedule": sched,
            "pathways": pathways,
            "gate": gate_p,
            "platforms": platforms,
            "agy": agy_live,
            "providers": PROVIDERS,
            "keys": keys,
            "routes": routes,
            "workspaces": workspaces,
            "suggestedCwds": discover_suggested_cwds(workspaces, settings),
            "recentLaunches": self.platforms.list_recent_launches(limit=15),
            "rawInbox": catalog["rawInbox"],
            "totalRaw": catalog["totalRaw"],
            "draftNotes": catalog["draftNotes"],
            "canvasFiles": catalog["canvasFiles"],
            "recentNotes": catalog["recentNotes"],
            "vaultCatalog": catalog["vaultCatalog"],
            "commands": self.commands.list_commands(os_filter="all", plugin_commands=plugin_cmds),
            "plugins": self.plugins.list_plugins(),
            "pluginStore": self.plugins.list_store_catalog(refresh=False, registry_url=str(settings.get("pluginRegistryUrl") or "")),
            "pluginsDir": str(self.paths.plugins_dir),
            "pluginWidgets": plugin_widgets,
            "pluginThemeMode": theme_mode,
            "activeTheme": active_theme,
            "skills": list_bundled_skills(),
            "crashes": self.crashes.list_crashes(limit=20),
            "crashCapabilities": self.crashes.delivery_capabilities(),
            "terms": {
                "accepted": bool(settings.get("termsAccepted", False)),
                "acceptedAt": str(settings.get("termsAcceptedAt") or ""),
                "version": str(settings.get("termsVersion") or TERMS_VERSION),
                "currentVersion": TERMS_VERSION,
                "text": load_terms_text(),
            },
            "diagnostics": build_anonymous_diagnostics(installed_clis),
            "jobs": self.jobs.list_jobs(),
        }

    def _override_from_body(self, body: dict[str, Any]) -> dict[str, Any] | None:
        ov = body.get("routeOverride") or body.get("engineOverride")
        if isinstance(ov, dict) and ov.get("targetType") and ov.get("targetId"):
            return ov
        eng = str(body.get("engine") or body.get("engineOverride") or "").strip()
        if eng in ("agy", "opencode", "claude", "codex"):
            return {"targetType": "agent", "targetId": eng, "accountName": str(body.get("accountName") or "")}
        if eng.startswith("key:"):
            return {"targetType": "key", "targetId": eng[4:], "model": str(body.get("model") or "")}
        if eng.startswith("agent:"):
            parts = eng.split(":", 2)
            return {"targetType": "agent", "targetId": parts[1], "accountName": parts[2] if len(parts) > 2 else ""}
        return None


class HellGateRequestHandler(BaseHTTPRequestHandler):
    """REST JSON & static asset handler backed cleanly by HellGateApp."""

    app: HellGateApp

    def __init__(self, app: HellGateApp, *args: Any, **kwargs: Any) -> None:
        self.app = app
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        return

    _CLIPPER_PATHS = ("/api/yt-transcript", "/api/clip-youtube")

    def _is_loopback_origin(self, origin: str) -> bool:
        try:
            u = urllib.parse.urlparse(origin)
            return u.scheme in ("http", "https") and (u.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")
        except Exception:
            return False

    def _is_extension_origin(self, origin: str) -> bool:
        return origin.startswith(("chrome-extension://", "moz-extension://")) and "/" not in origin.split("://", 1)[1]

    def _cors_origin(self, path: str = "") -> str:
        origin = (self.headers.get("Origin") or "").strip()
        if not origin:
            return ""
        if self._is_loopback_origin(origin):
            return origin
        if path in self._CLIPPER_PATHS and self._is_extension_origin(origin):
            return origin
        return ""

    def _send_cors(self, path: str = "") -> None:
        orig = self._cors_origin(path)
        if orig:
            self.send_header("Access-Control-Allow-Origin", orig)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'",
        )

    def _send_json(self, code: int, payload: Any, *, path: str = "") -> None:
        body = json.dumps(payload).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._send_security_headers()
            self._send_cors(path or urllib.parse.urlparse(self.path).path)
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def _send_static(self, rel_name: str) -> None:
        clean = rel_name.lstrip("/") or "index.html"
        parts = [p for p in clean.split("/") if p]
        if (
            not parts
            or "\\" in clean
            or any(seg in (".", "..") or seg.startswith(".") for seg in parts)
            or len(parts) > 2
            or (len(parts) == 2 and parts[0] not in ("brand", "fonts"))
        ):
            self._send_json(404, {"error": "Not found"})
            return
        try:
            res = importlib.resources.files("hellgate").joinpath("static", *parts)
            data = res.read_bytes()
        except (FileNotFoundError, IsADirectoryError, ModuleNotFoundError, OSError):
            self._send_json(404, {"error": "Static asset not found"})
            return
        ext = Path(parts[-1]).suffix.lower()
        try:
            self.send_response(200)
            self.send_header("Content-Type", CONTENT_TYPES.get(ext, "application/octet-stream"))
            self.send_header("Content-Length", str(len(data)))
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def _read_json(self) -> dict[str, Any]:
        length = _safe_int(self.headers.get("Content-Length", "0") or 0, 0, minimum=0)
        if length > 20 * 1024 * 1024:
            raise ValueError("Payload exceeds 20 MB limit.")
        ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if length > 0 and ctype != "application/json":
            raise PermissionError("Content-Type must be application/json.")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        if not raw.strip():
            return {}
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Request JSON must be an object.")
        return data

    def do_OPTIONS(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        self.send_response(204)
        self._send_cors(path)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        try:
            self._dispatch_get(path, qs)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except Exception as exc:
            rec = self.app.crashes.record_exception("http-get", exc)
            self._schedule_crash_submit(rec)
            self._send_json(500, {"ok": False, "error": str(exc)}, path=path)

    def _dispatch_get(self, path: str, qs: dict[str, list[str]]) -> None:

        if path == "/" or path == "/index.html":
            self._send_static("index.html")
            return
        if path.startswith("/static/"):
            self._send_static(path[len("/static/") :])
            return
        if path == "/favicon.ico":
            self._send_static("brand/favicon.ico")
            return
        if path == "/site.webmanifest":
            self._send_static("brand/site.webmanifest")
            return

        if path == "/api/health":
            self._send_json(200, {"ok": True, "app": "Hell'sGate", "version": __version__})
            return
        if path == "/api/state":
            self._send_json(200, self.app.gather_state())
            return
        if path == "/api/focus":
            self._send_json(200, self.app.focus.read_live())
            return
        if path == "/api/schedule":
            day = (qs.get("day") or [None])[0]
            dt = (qs.get("date") or [None])[0]
            self._send_json(200, self.app.schedule.get_day_snapshot(day, dt))
            return
        if path == "/api/schedule/export":
            self._send_json(200, self.app.schedule.export_backup())
            return
        if path == "/api/study/pathways":
            self._send_json(200, {"pathways": self.app.study.list_pathways()})
            return
        if path == "/api/platforms":
            self._send_json(200, {"platforms": self.app.platforms.list_platforms(include_agy_live=True)})
            return
        if path == "/api/agy":
            refresh = (qs.get("refresh") or ["0"])[0] == "1"
            self._send_json(200, self.app.platforms.agy_manager_status(refresh=refresh, include_doctor=True))
            return
        if path == "/api/keys":
            self._send_json(200, {"keys": self.app.keys.list_keys(), "providers": PROVIDERS})
            return
        if path == "/api/routing":
            self._send_json(200, {"routes": self.app.keys.list_routes()})
            return
        if path == "/api/workspaces":
            self._send_json(200, {"workspaces": self.app.workspaces.list_workspaces()})
            return
        if path == "/api/settings":
            self._send_json(200, {"settings": load_settings(self.app.paths), "isWindows": os.name == "nt"})
            return
        if path == "/api/update":
            from .updater import detect_install_info, load_update_state

            info = detect_install_info()
            state = load_update_state(self.app.paths)
            settings = load_settings(self.app.paths)
            self._send_json(
                200,
                {
                    "ok": True,
                    "state": state,
                    "channel": str(settings.get("updateChannel") or "stable"),
                    "autoUpdateEnabled": bool(settings.get("autoUpdateEnabled", True)),
                    "installMethod": info["method"],
                    "isEditable": info["isEditable"],
                    "currentVersion": info["currentVersion"],
                },
            )
            return
        if path == "/api/fs/dirs":
            raw_p = (qs.get("path") or [""])[0]
            show_h = (qs.get("hidden") or ["0"])[0] == "1"
            self._send_json(200, self._list_fs_dirs(raw_p, show_hidden=show_h))
            return
        if path == "/api/graph":
            hours = _safe_int((qs.get("hours") or ["72"])[0], 72, minimum=1, maximum=720)
            self._send_json(200, build_knowledge_and_agent_graph(self.app, hours=hours))
            return
        if path == "/api/note":
            rel = (qs.get("path") or [""])[0]
            note = self.app.workspaces.read_note(rel)
            if not note:
                self._send_json(404, {"error": "Note not found"})
                return
            self._send_json(200, note)
            return
        if path == "/api/commands":
            q = (qs.get("q") or [""])[0]
            cat = (qs.get("cat") or [""])[0]
            osf = (qs.get("os") or ["auto"])[0]
            fav = (qs.get("fav") or ["0"])[0] == "1"
            res = self.app.commands.list_commands(
                query=q,
                category=cat,
                os_filter=osf,
                favorites_only=fav,
                plugin_commands=self.app.plugins.collect_contributed_commands(),
            )
            self._send_json(200, res)
            return
        if path == "/api/plugins":
            plats = self.app.platforms.list_platforms()
            pws = self.app.study.list_pathways()
            settings = load_settings(self.app.paths)
            reg_u = str(settings.get("pluginRegistryUrl") or "")
            theme_mode = self.app.plugins.get_theme_mode()
            self._send_json(
                200,
                {
                    "plugins": self.app.plugins.list_plugins(),
                    "pluginStore": self.app.plugins.list_store_catalog(refresh=False, registry_url=reg_u),
                    "pluginsDir": str(self.app.paths.plugins_dir),
                    "pluginThemeMode": theme_mode,
                    "activeTheme": self.app.plugins.collect_active_theme(mode=theme_mode),
                    "widgets": self.app.plugins.collect_widgets(
                        {
                            "pathwayCount": len(pws),
                            "connectedPlatforms": len([p for p in plats if p.get("connected")]),
                            "themeMode": theme_mode,
                        }
                    ),
                },
            )
            return
        if path == "/api/plugins/store":
            refresh = (qs.get("refresh") or ["0"])[0] == "1"
            reg_u = str((qs.get("registryUrl") or [load_settings(self.app.paths).get("pluginRegistryUrl") or ""])[0] or "")
            self._send_json(200, {"ok": True, **self.app.plugins.list_store_catalog(refresh=refresh, registry_url=reg_u)})
            return
        if path == "/api/skills":
            self._send_json(200, list_bundled_skills())
            return
        if path == "/api/support/crashes":
            installed_clis = self.app.installed_cli_ids()
            self._send_json(
                200,
                {
                    "crashes": self.app.crashes.list_crashes(limit=25),
                    "enabled": self.app.crashes.is_enabled(),
                    "capabilities": self.app.crashes.delivery_capabilities(),
                    "diagnostics": build_anonymous_diagnostics(installed_clis),
                },
            )
            return
        if path == "/api/terms":
            s = load_settings(self.app.paths)
            self._send_json(
                200,
                {
                    "ok": True,
                    "accepted": bool(s.get("termsAccepted", False)),
                    "acceptedAt": str(s.get("termsAcceptedAt") or ""),
                    "version": str(s.get("termsVersion") or TERMS_VERSION),
                    "currentVersion": TERMS_VERSION,
                    "crashCollectionEnabled": bool(s.get("crashCollectionEnabled", True)),
                    "autoSubmitCrashReports": bool(s.get("autoSubmitCrashReports", True)),
                    "text": load_terms_text(),
                },
            )
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        origin = (self.headers.get("Origin") or "").strip()
        sec_fetch = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if origin and not self._cors_origin(path):
            self._send_json(403, {"ok": False, "error": "Disallowed Origin for Hell'sGate API."}, path=path)
            return
        if sec_fetch == "cross-site" and path not in self._CLIPPER_PATHS:
            self._send_json(403, {"ok": False, "error": "Cross-site mutation blocked."}, path=path)
            return
        try:
            body = self._read_json()
        except PermissionError as exc:
            self._send_json(415, {"ok": False, "error": str(exc)}, path=path)
            return
        except ValueError as exc:
            self._send_json(400, {"ok": False, "error": str(exc)}, path=path)
            return

        try:
            self._dispatch_post(path, body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except ValueError as exc:
            self._send_json(400, {"ok": False, "error": str(exc)}, path=path)
        except RuntimeError as exc:
            self._send_json(409, {"ok": False, "error": str(exc)}, path=path)
        except Exception as exc:
            rec = self.app.crashes.record_exception("http-post", exc)
            self._schedule_crash_submit(rec)
            self._send_json(500, {"ok": False, "error": str(exc)}, path=path)

    def _dispatch_post(self, path: str, body: dict[str, Any]) -> None:
        # ── Focus & Routine ────────────────────────────────────────────────
        if path == "/api/focus":
            err = self.app.focus.send_command(str(body.get("action") or "").strip())
            if err:
                self._send_json(429, {"ok": False, "error": err})
                return
            self._send_json(200, {"ok": True, "focus": self.app.focus.read_live()})
            return

        if path == "/api/schedule/task":
            act = str(body.get("action") or "").strip()
            day = str(body.get("day") or "")
            dt = str(body.get("date") or "")
            tid = str(body.get("taskId") or "")
            if act == "add":
                item = self.app.schedule.add_task(day, dt, body)
                self._send_json(200, {"ok": True, "task": item})
            elif act == "toggleDone":
                done = self.app.schedule.toggle_task_done(dt, tid)
                self._send_json(200, {"ok": True, "completed": done})
            elif act == "logTime":
                delta = _safe_int(body.get("deltaMinutes", 15), 15)
                mins = self.app.schedule.log_task_time(dt, tid, delta)
                self._send_json(200, {"ok": True, "timeSpentMinutes": mins})
            elif act in ("park", "restore", "delete"):
                scope = "all" if body.get("scope") == "all" else "today"
                self.app.schedule.scope_task_action(act, scope, day, tid)
                self._send_json(200, {"ok": True})
            else:
                raise ValueError("Unknown task action")
            return

        if path == "/api/schedule/bulk":
            raw_txt = str(body.get("text") or "")
            day = str(body.get("defaultDay") or "")
            if body.get("action") == "commit":
                cnt = self.app.schedule.bulk_commit(raw_txt, day)
                self._send_json(200, {"ok": True, "added": cnt})
            else:
                from .schedule import DAY_KEYS, day_key_for_date, parse_bulk_text

                dk = day if day in DAY_KEYS else day_key_for_date()
                self._send_json(200, {"drafts": parse_bulk_text(raw_txt, dk)})
            return

        if path == "/api/schedule/day":
            act = "restoreAll" if body.get("action") == "restoreAll" else "parkAll"
            self.app.schedule.day_park_restore(str(body.get("day") or ""), act)
            self._send_json(200, {"ok": True})
            return

        if path == "/api/schedule/template":
            name = "clean_slate" if body.get("name") == "clean_slate" else "study_sprint"
            self.app.schedule.apply_template(name)
            self._send_json(200, {"ok": True, "template": name})
            return

        if path == "/api/schedule/history-edit":
            self.app.schedule.edit_history_task(
                str(body.get("date") or ""),
                str(body.get("taskId") or ""),
                _safe_int(body.get("deltaMinutes", 0), 0),
                bool(body.get("toggleDone", False)),
            )
            self._send_json(200, {"ok": True})
            return

        if path == "/api/schedule/stopwatch":
            act = "stop" if body.get("action") == "stop" else "start"
            res = self.app.schedule.stopwatch_action(act, str(body.get("taskId") or ""))
            self._send_json(200, {"ok": True, **res})
            return

        if path == "/api/schedule/import":
            raw = body.get("data") if isinstance(body.get("data"), dict) else body
            self.app.schedule.import_backup(raw)
            self._send_json(200, {"ok": True})
            return

        if path == "/api/todos":
            act = str(body.get("action") or "")
            if act == "toTutor":
                title = str(body.get("title") or "").strip()
                ws = self.app.workspaces.get_default_workspace()
                res = self.app.router.launch_interactive(
                    "tutor",
                    f"Help me complete this study/project To-Do item and write clear notes/examples: '{title}'.",
                    title=f"To-Do: {title[:28]}",
                    cwd=ws["rootPath"],
                    override=self.app._override_from_body(body),
                )
                self._send_json(200, {"ok": True, **res})
                return
            self._send_json(200, {"ok": True, "todos": self.app.schedule.todo_action(act, body)})
            return

        if path == "/api/habits":
            self._send_json(200, self.app.schedule.habit_action(str(body.get("action") or ""), body))
            return

        # ── Study Pathways & Learning Tools ────────────────────────────────
        if path in ("/api/study/topic/toggle", "/api/syllabus/toggle"):
            res = self.app.study.toggle_topic(str(body.get("id") or ""), bool(body.get("done", False)))
            self._sync_pathway_markdown(res["pathwayId"])
            self._send_json(200, res)
            return

        if path in ("/api/study/pathway/reset", "/api/syllabus/reset"):
            pid = str(body.get("pathwayId") or "gate-cs-2027")
            self.app.study.reset_pathway(pid)
            self._sync_pathway_markdown(pid)
            self._send_json(200, {"ok": True, "pathwayId": pid})
            return

        if path == "/api/study/pathway/delete":
            self.app.study.delete_pathway(str(body.get("pathwayId") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/study/pathways/generate":
            draft = self.app.study.generate_structured_draft(
                title=str(body.get("title") or ""),
                raw_input=str(body.get("rawInput") or ""),
                category=str(body.get("category") or "custom"),
                target_date=str(body.get("targetDate") or ""),
                details=str(body.get("details") or ""),
                mode=str(body.get("mode") or "ai"),
                override=self.app._override_from_body(body),
            )
            if body.get("saveImmediately"):
                ws = self._resolve_workspace_root(str(body.get("workspaceId") or ""))
                settings = load_settings(self.app.paths)
                saved = self.app.study.save_pathway(
                    {**draft, "workspaceId": str(body.get("workspaceId") or "")},
                    workspace_root=ws if settings.get("syncPathwaysToMarkdown", True) else None,
                )
                self._send_json(200, {"ok": True, "draft": draft, "pathway": saved})
                return
            self._send_json(200, {"ok": True, "draft": draft})
            return

        if path == "/api/study/pathways/save":
            ws = self._resolve_workspace_root(str(body.get("workspaceId") or ""))
            settings = load_settings(self.app.paths)
            saved = self.app.study.save_pathway(
                body,
                workspace_root=ws if settings.get("syncPathwaysToMarkdown", True) else None,
            )
            self._send_json(200, {"ok": True, "pathway": saved})
            return

        if path == "/api/tutor":
            self._handle_tutor(body)
            return

        if path == "/api/check-solution":
            self._handle_check_solution(body)
            return

        if path == "/api/generate-pyq":
            self._handle_generate_pyq(body)
            return

        if path == "/api/log-study":
            topic = str(body.get("topic") or "").strip()
            if not topic:
                raise ValueError("Enter a topic to log.")
            mins = _safe_int(body.get("minutes", 50), 50, minimum=5, maximum=600)
            self._handle_log_study(topic, mins)
            return

        # ── Agentic Platforms, Accounts, Keys & Routing ────────────────────
        if path == "/api/platforms/toggle":
            plat = self.app.platforms.toggle_platform(str(body.get("platformId") or ""), bool(body.get("connected", True)))
            self._send_json(200, {"ok": True, "platform": plat})
            return

        if path == "/api/platforms/config":
            plat = self.app.platforms.update_binary_path(str(body.get("platformId") or ""), str(body.get("binaryPath") or ""))
            self._send_json(200, {"ok": True, "platform": plat})
            return

        if path == "/api/platforms/custom":
            plat = self.app.platforms.add_or_update_custom_platform(
                platform_id=str(body.get("id") or body.get("label") or ""),
                label=str(body.get("label") or ""),
                binary_name=str(body.get("binaryName") or ""),
                binary_path=str(body.get("binaryPath") or ""),
                interactive_args=body.get("interactiveArgs"),
                headless_args=body.get("headlessArgs"),
                description=str(body.get("description") or ""),
            )
            self._send_json(200, {"ok": True, "platform": plat})
            return

        if path == "/api/platforms/custom/delete":
            self.app.platforms.delete_custom_platform(str(body.get("platformId") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/platforms/profile":
            pid = str(body.get("platformId") or "")
            name = str(body.get("name") or "")
            label = str(body.get("label") or "")
            email = str(body.get("accountEmail") or "")
            is_def = bool(body.get("isDefault", False))
            mode = str(body.get("mode") or "create").strip().lower()
            if mode == "auth":
                cwd = self._resolve_launch_cwd(str(body.get("cwd") or ""))
                res = self.app.platforms.launch_account_auth(
                    pid,
                    name,
                    label=label,
                    account_email=email,
                    no_browser=bool(body.get("noBrowser", False)),
                    is_default=is_def,
                    cwd=cwd,
                )
                self._send_json(200, res)
            elif mode == "import":
                prof = self.app.platforms.import_current_account(
                    pid,
                    name,
                    label=label,
                    account_email=email,
                    is_default=is_def,
                )
                self._send_json(200, {"ok": True, "profile": prof, "imported": True})
            else:
                prof = self.app.platforms.create_profile(
                    platform_id=pid,
                    name=name,
                    label=label,
                    account_email=email,
                    is_default=is_def,
                )
                self._send_json(200, {"ok": True, "profile": prof})
            return

        if path == "/api/platforms/profile/auth":
            cwd = self._resolve_launch_cwd(str(body.get("cwd") or ""))
            res = self.app.platforms.launch_account_auth(
                str(body.get("platformId") or ""),
                str(body.get("name") or ""),
                label=str(body.get("label") or ""),
                account_email=str(body.get("accountEmail") or ""),
                no_browser=bool(body.get("noBrowser", False)),
                cwd=cwd,
            )
            self._send_json(200, res)
            return

        if path == "/api/platforms/profile/import":
            prof = self.app.platforms.import_current_account(
                str(body.get("platformId") or ""),
                str(body.get("name") or ""),
                label=str(body.get("label") or ""),
                account_email=str(body.get("accountEmail") or ""),
            )
            self._send_json(200, {"ok": True, "profile": prof, "imported": True})
            return

        if path == "/api/platforms/profile/delete":
            self.app.platforms.delete_profile(
                str(body.get("platformId") or ""),
                str(body.get("name") or ""),
                source=str(body.get("source") or ""),
            )
            self._send_json(200, {"ok": True})
            return

        if path == "/api/platforms/profile/default":
            prof = self.app.platforms.set_default_profile(str(body.get("platformId") or ""), str(body.get("name") or ""))
            self._send_json(200, {"ok": True, "profile": prof})
            return

        if path == "/api/platforms/share-history":
            res = self.app.platforms.toggle_shared_history(bool(body.get("enabled", True)))
            self._send_json(200, res)
            return

        if path == "/api/platforms/launch":
            cwd = self._resolve_launch_cwd(str(body.get("cwd") or ""))
            res = self.app.platforms.launch_terminal_session(
                str(body.get("platformId") or ""),
                account_name=str(body.get("accountName") or ""),
                prompt=str(body.get("prompt") or ""),
                cwd=cwd,
                title=str(body.get("title") or ""),
            )
            updated_settings = record_recent_launch_cwd(self.app.paths, cwd)
            self._send_json(200, {**res, "settings": updated_settings})
            return

        if path == "/api/agy":
            self._handle_agy(body)
            return

        if path == "/api/agents/failover":
            self._handle_agents_failover(body)
            return

        if path == "/api/keys":
            saved = self.app.keys.save_key(
                key_id=str(body.get("id") or ""),
                label=str(body.get("label") or ""),
                provider=str(body.get("provider") or ""),
                secret=str(body.get("secret") or ""),
                base_url=str(body.get("baseUrl") or ""),
                default_model=str(body.get("defaultModel") or ""),
                enabled=bool(body.get("enabled", True)),
            )
            self._send_json(200, {"ok": True, "key": saved})
            return

        if path == "/api/keys/toggle":
            updated = self.app.keys.toggle_key(str(body.get("keyId") or ""), bool(body.get("enabled", True)))
            self._send_json(200, {"ok": True, "key": updated})
            return

        if path == "/api/keys/delete":
            self.app.keys.delete_key(str(body.get("keyId") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/keys/test":
            res = self.app.keys.test_key(str(body.get("keyId") or ""))
            self._send_json(200, res)
            return

        if path == "/api/routing":
            updated = self.app.keys.set_route(
                task_key=str(body.get("taskKey") or ""),
                target_type=str(body.get("targetType") or ""),
                target_id=str(body.get("targetId") or ""),
                account_name=str(body.get("accountName") or ""),
                model=str(body.get("model") or ""),
            )
            self._send_json(200, {"ok": True, "route": updated})
            return

        # ── Workspaces, Raw Inbox & Web Clipper ───────────────────────────
        if path == "/api/workspaces":
            ws = self.app.workspaces.add_workspace(
                name=str(body.get("name") or ""),
                root_path=str(body.get("rootPath") or ""),
                kind=str(body.get("kind") or "markdown"),
                is_default=bool(body.get("isDefault", False)),
            )
            self._send_json(200, {"ok": True, "workspace": ws})
            return

        if path == "/api/workspaces/delete":
            self.app.workspaces.remove_workspace(str(body.get("id") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/open-obsidian":
            self.app.workspaces.open_note_or_app(str(body.get("path") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/yt-transcript":
            settings = load_settings(self.app.paths)
            res = self.app.media.extract_transcript(
                str(body.get("url") or ""),
                title=str(body.get("title") or ""),
                author=str(body.get("author") or ""),
                language=str(body.get("language") or ""),
                allow_gemini=bool(body.get("allowGemini", False)),
                local_transcribe_bin=str(settings.get("localTranscribeBin") or ""),
                gemini_api_key=self.app._gemini_fallback_key(),
            )
            self._send_json(200, res)
            return

        if path == "/api/clip-youtube":
            self._handle_clip_youtube(body)
            return

        if path == "/api/convert-raw":
            self._handle_convert_raw(body)
            return

        if path == "/api/polish-drafts":
            ws = self.app.workspaces.get_default_workspace()
            raw_dir = self.app.workspaces.raw_inbox_dir()
            prompt = (
                f"Review items inside '{raw_dir}' and notes tagged `status: draft-by-gemini` across workspaces. "
                "Refine them with clear explanations, traps, callouts, change `status: draft-by-gemini` to `status: reviewed`, and summarize updates."
            )
            res = self.app.router.launch_interactive(
                "raw_ingest" if self.app.keys.get_route("raw_ingest")["targetType"] == "agent" else "general_chat",
                prompt,
                title="Hell'sGate Note Polish",
                cwd=ws["rootPath"],
                override=self.app._override_from_body(body),
            )
            self._send_json(200, res)
            return

        if path == "/api/settings":
            prev = load_settings(self.app.paths)
            updated = save_settings(self.app.paths, body)
            resp: dict[str, Any] = {"ok": True, "settings": updated}
            if os.name == "nt" and updated.get("windowsHotkey") != prev.get("windowsHotkey"):
                try:
                    from .service import sync_windows_shortcuts

                    sync_res = sync_windows_shortcuts(
                        host=str(updated.get("host") or "127.0.0.1"),
                        port=int(updated.get("port") or 8765),
                        hotkey=str(updated.get("windowsHotkey") or ""),
                        desktop_shortcut=False,
                        create_startup=False,
                        only_if_installed=True,
                    )
                    resp["windowsShortcutSynced"] = bool(sync_res.get("synced"))
                except Exception as exc:
                    resp["windowsShortcutSynced"] = False
                    resp["windowsShortcutWarning"] = str(exc)
            self._send_json(200, resp)
            return

        if path == "/api/update/check":
            from .updater import check_for_update

            ch = str(body.get("channel") or "").strip().lower() or None
            if ch is not None and ch not in ("stable", "main"):
                self._send_json(400, {"error": "Invalid update channel. Use 'stable' or 'main'."})
                return
            info = check_for_update(self.app.paths, channel=ch, force=True)
            self._send_json(200, info)
            return

        if path == "/api/update/apply":
            from .updater import apply_update_detached, check_for_update

            settings = load_settings(self.app.paths)
            ch = str(body.get("channel") or "").strip().lower() or str(settings.get("updateChannel") or "stable")
            if ch not in ("stable", "main"):
                self._send_json(400, {"error": "Invalid update channel. Use 'stable' or 'main'."})
                return
            info = check_for_update(self.app.paths, channel=ch, force=True)
            if not info.get("ok"):
                self._send_json(502, info)
                return
            if info.get("isEditable"):
                self._send_json(409, {"ok": False, "status": "skipped-dev", "error": "Auto-update is disabled on editable source checkouts."})
                return
            if not info.get("updateAvailable") and not bool(body.get("force", False)):
                self._send_json(200, {"ok": True, "started": False, "status": "up-to-date", "info": info})
                return
            res = apply_update_detached(
                self.app.paths,
                info,
                host=str(settings.get("host") or "127.0.0.1"),
                port=int(settings.get("port") or 8765),
            )
            self._send_json(200 if res.get("ok") else 409, res)
            return

        # ── Cross-OS Command Dictionary ────────────────────────────────────
        if path == "/api/commands":
            created = self.app.commands.add_custom_command(
                title=str(body.get("title") or ""),
                category=str(body.get("category") or "Custom"),
                summary=str(body.get("summary") or ""),
                linux=str(body.get("linux") or ""),
                macos=str(body.get("macos") or ""),
                windows_ps=str(body.get("windowsPs") or ""),
                windows_cmd=str(body.get("windowsCmd") or ""),
                risk=str(body.get("risk") or "safe"),
                tags=body.get("tags"),
                notes=str(body.get("notes") or ""),
            )
            self._send_json(200, {"ok": True, "command": created})
            return

        if path == "/api/commands/delete":
            self.app.commands.delete_custom_command(str(body.get("id") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/commands/favorite":
            fav_val = body.get("favorite")
            state = self.app.commands.toggle_favorite(
                str(body.get("id") or ""),
                None if fav_val is None else bool(fav_val),
            )
            self._send_json(200, {"ok": True, "favorite": state})
            return

        # ── Community Plugin SDK & Security Controls ───────────────────────
        if path == "/api/plugins/toggle":
            updated = self.app.plugins.set_plugin_enabled(
                str(body.get("pluginId") or ""),
                bool(body.get("enabled", True)),
            )
            self._send_json(
                200,
                {
                    "ok": True,
                    "plugin": updated,
                    "activeTheme": self.app.plugins.collect_active_theme(),
                },
            )
            return

        if path == "/api/plugins/theme-mode":
            mode = self.app.plugins.set_theme_mode(str(body.get("mode") or ""))
            self._send_json(
                200,
                {
                    "ok": True,
                    "mode": mode,
                    "pluginThemeMode": mode,
                    "activeTheme": self.app.plugins.collect_active_theme(mode=mode),
                },
            )
            return

        if path == "/api/plugins/theme-refresh":
            mode = self.app.plugins.get_theme_mode()
            self._send_json(
                200,
                {
                    "ok": True,
                    "mode": mode,
                    "pluginThemeMode": mode,
                    "activeTheme": self.app.plugins.collect_active_theme(mode=mode),
                },
            )
            return

        if path == "/api/plugins/validate":
            raw_p = str(body.get("path") or "").strip()
            pid = str(body.get("pluginId") or "").strip()
            target = Path(raw_p).expanduser() if raw_p else (self.app.paths.plugins_dir / pid)
            report = validate_plugin_dir(target, run_probe=True)
            self._send_json(200, {"ok": report["ok"], "report": report})
            return

        if path == "/api/plugins/init":
            pid = str(body.get("pluginId") or "").strip()
            created = scaffold_plugin(
                self.app.paths.plugins_dir,
                pid,
                name=str(body.get("name") or ""),
                author=str(body.get("author") or "Community Developer"),
            )
            self._send_json(200, {"ok": True, "path": str(created), "plugins": self.app.plugins.list_plugins()})
            return

        if path == "/api/plugins/install":
            settings = load_settings(self.app.paths)
            reg_u = str(body.get("registryUrl") or settings.get("pluginRegistryUrl") or "")
            installed = self.app.plugins.install_plugin_from_source(
                str(body.get("source") or ""),
                subdir=str(body.get("subdir") or ""),
                overwrite=bool(body.get("overwrite", False)),
                registry_url=reg_u,
            )
            self._send_json(
                200,
                {
                    "ok": True,
                    "plugin": installed,
                    "plugins": self.app.plugins.list_plugins(),
                    "pluginStore": self.app.plugins.list_store_catalog(refresh=False, registry_url=reg_u),
                },
            )
            return

        if path == "/api/plugins/remove":
            self.app.plugins.remove_plugin(str(body.get("pluginId") or ""))
            reg_u = str(load_settings(self.app.paths).get("pluginRegistryUrl") or "")
            self._send_json(
                200,
                {
                    "ok": True,
                    "plugins": self.app.plugins.list_plugins(),
                    "pluginStore": self.app.plugins.list_store_catalog(refresh=False, registry_url=reg_u),
                    "activeTheme": self.app.plugins.collect_active_theme(),
                },
            )
            return

        if path == "/api/skills/install":
            res = install_bundled_skills(
                target=str(body.get("target") or "auto"),
                force=bool(body.get("force", False)),
            )
            res["skills"] = list_bundled_skills()
            self._send_json(200, res)
            return

        if path == "/api/terms/accept":
            crash_collect = bool(body.get("crashCollectionEnabled", True))
            auto_sub = bool(body.get("autoSubmitCrashReports", True))
            updated = accept_terms(
                self.app.paths,
                crash_collection_enabled=crash_collect,
                auto_submit_enabled=auto_sub,
            )
            sync_queued = self.app.schedule_pending_crash_sync()
            self._send_json(
                200,
                {
                    "ok": True,
                    "settings": updated,
                    "terms": {
                        "accepted": bool(updated.get("termsAccepted", False)),
                        "acceptedAt": str(updated.get("termsAcceptedAt") or ""),
                        "version": str(updated.get("termsVersion") or TERMS_VERSION),
                        "currentVersion": TERMS_VERSION,
                        "text": load_terms_text(),
                    },
                    "syncScheduled": sync_queued,
                },
            )
            return

        # ── Privacy-Safe Crash Reports & GitHub Feedback ───────────────────
        if path == "/api/support/crashes":
            rec = self.app.crashes.record_crash(
                source=str(body.get("source") or "frontend"),
                error_type=str(body.get("errorType") or "ClientError"),
                message=str(body.get("message") or ""),
                stack=str(body.get("stack") or ""),
                app_tab=str(body.get("tab") or ""),
                force=bool(body.get("force", False)),
            )
            queued = self._schedule_crash_submit(rec)
            self._send_json(
                200,
                {
                    "ok": True,
                    "crash": rec,
                    "autoSubmitScheduled": queued,
                    "crashes": self.app.crashes.list_crashes(limit=20),
                },
            )
            return

        if path == "/api/support/crashes/retry":
            res = self.app.crashes.retry_pending_crashes(
                installed_cli_ids=self._installed_cli_ids(),
                crash_id=str(body.get("id") or ""),
                force=bool(body.get("force", True)),
            )
            self._send_json(200, {"ok": True, "result": res, "crashes": self.app.crashes.list_crashes(limit=20)})
            return

        if path == "/api/support/crashes/delete":
            self.app.crashes.delete_crash(str(body.get("id") or ""))
            self._send_json(200, {"ok": True})
            return

        if path == "/api/support/crashes/clear":
            removed = self.app.crashes.clear_crashes()
            self._send_json(200, {"ok": True, "cleared": removed})
            return

        if path == "/api/support/feedback/preview":
            bundle = self.app.crashes.build_feedback_bundle(
                kind=str(body.get("kind") or "bug"),
                title=str(body.get("title") or ""),
                description=str(body.get("description") or ""),
                crash_id=str(body.get("crashId") or ""),
                include_diagnostics=bool(body.get("includeDiagnostics", True)),
                installed_cli_ids=self._installed_cli_ids(),
            )
            self._send_json(200, {"ok": True, "bundle": bundle})
            return

        if path == "/api/support/feedback/submit":
            res = self.app.crashes.submit_via_gh_cli(
                kind=str(body.get("kind") or "bug"),
                title=str(body.get("title") or ""),
                description=str(body.get("description") or ""),
                crash_id=str(body.get("crashId") or ""),
                include_diagnostics=bool(body.get("includeDiagnostics", True)),
                installed_cli_ids=self._installed_cli_ids(),
            )
            self._send_json(200, res)
            return

        self._send_json(404, {"ok": False, "error": "Not found"})

    # ── Dedicated Handler Helpers ──────────────────────────────────────────

    def _installed_cli_ids(self) -> list[str]:
        return self.app.installed_cli_ids()

    def _schedule_crash_submit(self, rec: dict[str, Any] | None) -> bool:
        if not rec or not rec.get("id"):
            return False
        return self.app.crashes.schedule_auto_submit(
            str(rec["id"]),
            installed_cli_ids=self._installed_cli_ids(),
        )

    def _resolve_launch_cwd(self, raw_cwd: str) -> str:
        txt = (raw_cwd or "").strip()
        if not txt:
            saved = str(load_settings(self.app.paths).get("launchCwd") or "").strip()
            txt = saved or "~"
        if txt == "~":
            return str(Path.home().resolve())
        p = Path(txt).expanduser()
        if not p.is_dir():
            raise ValueError(f"Launch directory does not exist: {p}")
        return str(p.resolve())

    def _list_fs_dirs(self, raw_path: str, *, show_hidden: bool = False) -> dict[str, Any]:
        settings = load_settings(self.app.paths)
        target_str = (raw_path or "").strip() or str(settings.get("launchCwd") or "").strip() or str(Path.home())
        target = Path(target_str).expanduser()
        if not target.is_dir():
            raise ValueError(f"Directory does not exist: {target}")
        resolved = target.resolve()
        parent = str(resolved.parent) if resolved.parent != resolved else ""

        dirs: list[dict[str, str]] = []
        try:
            for entry in sorted(resolved.iterdir(), key=lambda e: e.name.lower()):
                if not show_hidden and entry.name.startswith("."):
                    continue
                try:
                    if entry.is_dir():
                        dirs.append({"name": entry.name, "path": str(entry)})
                except OSError:
                    continue
                if len(dirs) >= 250:
                    break
        except OSError as exc:
            raise ValueError(f"Cannot list directory '{resolved}': {exc}") from exc

        roots: list[dict[str, str]] = []
        home = Path.home().resolve()
        roots.append({"label": "Home (~)", "path": str(home)})
        for pname in ("Projects", "projects", "Code", "code"):
            pd = home / pname
            if pd.is_dir():
                roots.append({"label": pd.name, "path": str(pd.resolve())})
        for w in self.app.workspaces.list_workspaces():
            if w.get("exists") and w.get("rootPath"):
                roots.append({"label": f"Vault: {w['name']}", "path": str(Path(w["rootPath"]).resolve())})
        if os.name == "nt":
            import string

            for ch in string.ascii_uppercase:
                drv = f"{ch}:\\"
                if os.path.isdir(drv):
                    roots.append({"label": drv, "path": drv})
        else:
            roots.append({"label": "Root (/)", "path": "/"})

        return {
            "ok": True,
            "path": str(resolved),
            "parent": parent,
            "dirs": dirs,
            "roots": roots,
            "suggested": discover_suggested_cwds(self.app.workspaces.list_workspaces(), settings),
        }

    def _resolve_workspace_root(self, workspace_id: str = "") -> Path:
        if workspace_id:
            for w in self.app.workspaces.list_workspaces():
                if w["id"] == workspace_id and w["exists"]:
                    return Path(w["rootPath"])
        return Path(self.app.workspaces.get_default_workspace()["rootPath"])

    def _sync_pathway_markdown(self, pathway_id: str) -> None:
        settings = load_settings(self.app.paths)
        if not settings.get("syncPathwaysToMarkdown", True):
            return
        try:
            pw = self.app.study.get_pathway(pathway_id)
            if not pw["isBuiltin"]:
                ws_root = self._resolve_workspace_root("")
                self.app.study.export_pathway_markdown(pw, ws_root)
        except Exception:
            pass

    def _handle_tutor(self, body: dict[str, Any]) -> None:
        topics = str(body.get("topics") or "").strip()
        if not topics:
            raise ValueError("Please enter at least one topic.")
        pathway_id = str(body.get("pathwayId") or "general-study").strip()
        unit_title = str(body.get("subject") or "General").strip()
        mode = str(body.get("mode") or "interactive")
        save_note = bool(body.get("saveNote", True))
        make_canvas = bool(body.get("makeCanvas", True))
        with_practice = bool(body.get("withPractice", True))

        ws = Path(self.app.workspaces.get_default_workspace()["rootPath"])
        dest_dir = ws / "notes" / pathway_id
        prompt = (
            f"Teach and explain these topic(s) for pathway '{pathway_id}' ({unit_title}): {topics}.\n"
            "Start with core intuition, exact principles/formulas, common traps, and worked examples."
        )
        if save_note:
            prompt += f" Save a clean Markdown note into '{dest_dir}'."
        if make_canvas:
            prompt += f" Update or create a related .canvas diagram in '{ws / 'whiteboards'}'."
        if with_practice:
            prompt += " Finish with 1-2 targeted practice checks."

        ov = self.app._override_from_body(body)
        target = self.app.router.resolve_target("tutor", ov)
        if mode == "interactive" and target["targetType"] == "agent":
            res = self.app.router.launch_interactive("tutor", prompt, title=f"Tutor · {topics[:28]}", cwd=ws, override=ov)
            self._send_json(200, {"ok": True, **res})
            return

        def bg_fn() -> str:
            reply, used = self.app.router.execute_text("tutor", prompt, override=ov, cwd=ws)
            dest_dir.mkdir(parents=True, exist_ok=True)
            slug = re.sub(r"[^A-Za-z0-9]+", "-", topics)[:40].strip("-") or "note"
            out = dest_dir / f"{slug}-{date.today().isoformat()}.md"
            out.write_text(f"# {topics}\n\n{reply}\n", encoding="utf-8")
            return f"Saved via {used['targetType']}:{used['targetId']} -> {out}"

        job = self.app.jobs.start_fn(f"Tutor Notes: {topics[:32]}", bg_fn)
        self._send_json(200, {"ok": True, "job": job})

    def _handle_check_solution(self, body: dict[str, Any]) -> None:
        topic = str(body.get("topic") or "Practice Question").strip()
        pathway_id = str(body.get("pathwayId") or "general-study").strip()
        subject = str(body.get("subject") or "General").strip()
        question = str(body.get("question") or "").strip()
        sol_text = str(body.get("solutionText") or "").strip()
        file_name = str(body.get("fileName") or "").strip()
        file_b64 = str(body.get("fileBase64") or "").strip()
        mode = str(body.get("mode") or "interactive")
        if not sol_text and not file_b64:
            raise ValueError("Upload a solution file or paste your solution text.")

        ws = Path(self.app.workspaces.get_default_workspace()["rootPath"])
        sub_dir = ws / "submissions" / pathway_id
        sub_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        if file_b64:
            if "," in file_b64 and file_b64.startswith("data:"):
                file_b64 = file_b64.split(",", 1)[1]
            raw_bytes = base64.b64decode(file_b64)
            if len(raw_bytes) > 15 * 1024 * 1024:
                raise ValueError("Uploaded file exceeds 15 MB limit.")
            safe_fn = re.sub(r"[^A-Za-z0-9._-]+", "-", file_name or "solution.png").strip(".-") or "solution.bin"
            saved_file = sub_dir / f"{ts}-{safe_fn}"
            saved_file.write_bytes(raw_bytes)
        else:
            safe_t = re.sub(r"[^A-Za-z0-9._-]+", "-", topic)[:36].strip("-") or "attempt"
            saved_file = sub_dir / f"{ts}-{safe_t}.md"
            saved_file.write_text(f"# Submission ({topic})\n\n## Question\n{question}\n\n## Attempt\n{sol_text}\n", encoding="utf-8")

        mistakes_file = ws / "Mistakes-and-Improvements.md"
        prompt = (
            f"Review and grade submitted solution for '{subject}' — '{topic}'.\n"
            f"Submission file: '{saved_file}'.\n"
            + (f"Question: {question}\n" if question else "")
            + (f"Attempt:\n{sol_text}\n" if sol_text else "")
            + f"Point out conceptual/calculation gaps, give the exact fix, and append a concise improvement log to '{mistakes_file}'."
        )
        ov = self.app._override_from_body(body)
        target = self.app.router.resolve_target("solution_grader", ov)
        if mode == "interactive" and target["targetType"] == "agent":
            res = self.app.router.launch_interactive("solution_grader", prompt, title=f"Check · {topic[:26]}", cwd=ws, override=ov)
            self._send_json(200, {"ok": True, "savedFile": str(saved_file), **res})
            return

        def bg_fn() -> str:
            reply, used = self.app.router.execute_text("solution_grader", prompt, override=ov, cwd=ws)
            with open(mistakes_file, "a", encoding="utf-8") as fh:
                fh.write(f"\n## {date.today().isoformat()} — {topic}\n\n{reply}\n")
            return f"Graded via {used['targetType']}:{used['targetId']} -> appended {mistakes_file}"

        job = self.app.jobs.start_fn(f"Check Solution: {topic[:30]}", bg_fn)
        self._send_json(200, {"ok": True, "job": job, "savedFile": str(saved_file)})

    def _handle_generate_pyq(self, body: dict[str, Any]) -> None:
        topics = str(body.get("topics") or "").strip()
        if not topics:
            raise ValueError("Please enter topic(s) for question generation.")
        pathway_id = str(body.get("pathwayId") or "general-study").strip()
        subject = str(body.get("subject") or "General").strip()
        hard = _safe_int(body.get("hard", 4), 4, minimum=0, maximum=30)
        medium = _safe_int(body.get("medium", 4), 4, minimum=0, maximum=30)
        low = _safe_int(body.get("low", 2), 2, minimum=0, maximum=30)
        if hard + medium + low == 0:
            raise ValueError("Total questions must be at least 1.")
        mode = str(body.get("mode") or "interactive")
        ws = Path(self.app.workspaces.get_default_workspace()["rootPath"])
        pyq_dir = ws / "quizzes" / pathway_id
        pyq_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^A-Za-z0-9]+", "-", topics)[:36].strip("-") or subject
        out_file = pyq_dir / f"{slug}-{date.today().isoformat()}.md"
        prompt = (
            f"Generate a practice quiz / PYQ mix for '{pathway_id}' on '{topics}' ({subject}): {hard} Hard, {medium} Medium, {low} Low difficulty.\n"
            f"Include clear questions + collapsible answers (`> [!tip]- Answer & Solution`). Save to '{out_file}'."
        )
        ov = self.app._override_from_body(body)
        target = self.app.router.resolve_target("quiz_pyq", ov)
        if mode == "interactive" and target["targetType"] == "agent":
            res = self.app.router.launch_interactive("quiz_pyq", prompt, title=f"Quiz · {topics[:26]}", cwd=ws, override=ov)
            self._send_json(200, {"ok": True, "outFile": str(out_file), **res})
            return

        def bg_fn() -> str:
            reply, used = self.app.router.execute_text("quiz_pyq", prompt, override=ov, cwd=ws)
            out_file.write_text(f"# Quiz: {topics}\n\n{reply}\n", encoding="utf-8")
            return f"Generated via {used['targetType']}:{used['targetId']} -> {out_file}"

        job = self.app.jobs.start_fn(f"Quiz Mix ({hard}H/{medium}M/{low}L): {topics[:26]}", bg_fn)
        self._send_json(200, {"ok": True, "job": job, "outFile": str(out_file)})

    def _handle_log_study(self, topic: str, mins: int) -> None:
        ws = Path(self.app.workspaces.get_default_workspace()["rootPath"])
        daily_dir = ws / "daily"
        daily_dir.mkdir(parents=True, exist_ok=True)
        daily_file = daily_dir / f"{date.today().isoformat()}.md"
        ts = datetime.now().strftime("%H:%M")
        with open(daily_file, "a", encoding="utf-8") as fh:
            if daily_file.stat().st_size == 0:
                fh.write(f"# Daily Log — {date.today().isoformat()}\n\n## Study Log\n")
            fh.write(f"- [{ts}] **{mins}m** — {topic}\n")
        self._send_json(200, {"ok": True, "file": str(daily_file)})

    def _handle_clip_youtube(self, body: dict[str, Any]) -> None:
        title = str(body.get("title") or "YouTube Video").strip()
        url = str(body.get("url") or "").strip()
        vid, clean_url = self.app.media.normalize_youtube_url(url)
        if not vid:
            raise ValueError("Invalid YouTube URL")
        raw_dir = self.app.workspaces.raw_inbox_dir()
        safe_title = re.sub(r'[\\/:*?"<>|]+', "-", title).strip(" .-")[:120] or f"youtube-{vid}"
        out_path = raw_dir / f"{safe_title}.md"
        if out_path.exists():
            out_path = raw_dir / f"{safe_title}-{vid}.md"
        transcript = str(body.get("transcript") or "").strip()
        has_tr = bool(body.get("hasTranscript", bool(transcript)))
        tr_src = str(body.get("transcriptSource") or ("youtube" if has_tr else "gemini-api")).strip()
        author = str(body.get("author") or "").strip()
        published = str(body.get("published") or "").strip()
        description = str(body.get("description") or "").strip()
        tr_heading = "## Transcript (Local Whisper Turbo)" if tr_src == "local-whisper" else "## Transcript"
        tr_section = f"\n{tr_heading}\n\n{transcript}\n" if transcript else ""
        md = (
            "---\n"
            f'title: "{title.replace(chr(34), chr(92) + chr(34))}"\n'
            f'source: "{clean_url}"\n'
            + (f'author:\n  - "[[{author}]]"\n' if author else "")
            + (f"published: {published}\n" if published else "")
            + f"created: {date.today().isoformat()}\n"
            f"has_transcript: {'true' if has_tr else 'false'}\n"
            f"transcript_source: {tr_src}\n"
            "tags:\n  - clippings\n  - youtube\n---\n"
            f"![]({clean_url})\n\n{description}\n{tr_section}"
        )
        out_path.write_text(md, encoding="utf-8")
        self._send_json(200, {"ok": True, "path": str(out_path)})

    def _handle_convert_raw(self, body: dict[str, Any]) -> None:
        settings = load_settings(self.app.paths)
        ingest_bin = Path(str(settings.get("obsidianIngestBin") or "")).expanduser()
        route = self.app.keys.get_route("raw_ingest")
        if route and route["targetType"] == "local" and ingest_bin.is_file():
            vault = str(body.get("vault") or "all").strip()
            job = self.app.jobs.start_cmd("Convert Raw Inbox (obsidian-ingest)", [str(ingest_bin), vault])
            self._send_json(200, {"ok": True, "job": job})
            return

        raw_dir = self.app.workspaces.raw_inbox_dir()
        files = sorted(raw_dir.glob("*.md"))
        if not files:
            raise ValueError("Raw inbox is empty.")
        ws = Path(self.app.workspaces.get_default_workspace()["rootPath"])

        def run_ingest() -> str:
            processed_dir = raw_dir / "_processed"
            processed_dir.mkdir(parents=True, exist_ok=True)
            notes_dir = ws / "notes"
            notes_dir.mkdir(parents=True, exist_ok=True)
            done_cnt = 0
            for fp in files[:5]:
                content = fp.read_text(encoding="utf-8", errors="ignore")[:16000]
                prompt = f"Convert this clipped raw note into clean structured Obsidian/Markdown notes with key takeaways:\n\n{content}"
                reply, _ = self.app.router.execute_text("raw_ingest", prompt, cwd=ws)
                out = notes_dir / fp.name
                out.write_text(f"---\ncreated: {date.today().isoformat()}\nstatus: reviewed\n---\n{reply}\n", encoding="utf-8")
                shutil.move(str(fp), str(processed_dir / fp.name))
                done_cnt += 1
            return f"Converted {done_cnt} raw note(s) into {notes_dir}"

        job = self.app.jobs.start_fn("Convert Raw Inbox", run_ingest)
        self._send_json(200, {"ok": True, "job": job})

    def _handle_agy(self, body: dict[str, Any]) -> None:
        act = str(body.get("action") or "").strip()
        account = str(body.get("account") or "").strip()
        mgr = self.app.platforms.agy_manager_bin()

        if act == "refresh":
            self._send_json(200, {"ok": True, "agy": self.app.platforms.agy_manager_status(refresh=True, include_doctor=True)})
            return
        if act in ("share-history", "detach-history"):
            res = self.app.platforms.toggle_shared_history(act == "share-history")
            self._send_json(200, res)
            return
        cwd = self._resolve_launch_cwd(str(body.get("cwd") or ""))
        if act == "run":
            res = self.app.platforms.launch_terminal_session("agy", account_name=account, cwd=cwd, title=f"AGY · {account or 'default'}")
            updated_settings = record_recent_launch_cwd(self.app.paths, cwd)
            self._send_json(200, {**res, "settings": updated_settings})
            return
        if not mgr:
            raise RuntimeError("agy-cli-manager was not found on PATH; use Run Parallel with Hell'sGate profiles instead.")
        settings = load_settings(self.app.paths)
        pref = str(settings.get("preferredTerminal") or "auto")
        if act == "relay":
            spawn_terminal([mgr, "relay", "run"], title="AGY Relay (Auto-Failover)", cwd=cwd, preferred_terminal=pref)
            self.app.platforms.record_session_launch("agy", "relay", cwd, "AGY Relay (Auto-Failover)")
            updated_settings = record_recent_launch_cwd(self.app.paths, cwd)
            self._send_json(200, {"ok": True, "launched": "relay", "cwd": cwd, "settings": updated_settings})
            return
        if act == "dashboard":
            spawn_terminal([mgr, "dashboard"], title="AGY Manager TUI", cwd=cwd, preferred_terminal=pref)
            self.app.platforms.record_session_launch("agy", "dashboard", cwd, "AGY Manager TUI")
            updated_settings = record_recent_launch_cwd(self.app.paths, cwd)
            self._send_json(200, {"ok": True, "launched": "dashboard", "cwd": cwd, "settings": updated_settings})
            return
        if act == "switch":
            if not re.fullmatch(r"[A-Za-z0-9._-]{1,48}", account):
                raise ValueError("Valid account name is required.")
            proc = subprocess.run([mgr, "switch", account], capture_output=True, text=True, timeout=20, check=False, **windows_no_window_kwargs())
            if proc.returncode != 0:
                raise RuntimeError((proc.stderr or proc.stdout or f"switch exited {proc.returncode}").strip())
            self._send_json(200, {"ok": True, "agy": self.app.platforms.agy_manager_status(include_doctor=True)})
            return
        raise ValueError("Unknown AGY action.")

    def _handle_agents_failover(self, body: dict[str, Any]) -> None:
        mode = str(body.get("mode") or "").strip().lower()
        strategy = str(body.get("strategy") or "").strip().lower()
        raw_thresh = body.get("shortThreshold")
        short_thresh: float | None = None
        if raw_thresh is not None and raw_thresh != "":
            if isinstance(raw_thresh, bool):
                raise ValueError("shortThreshold must be a number between 0 and 100.")
            try:
                short_thresh = float(raw_thresh)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid shortThreshold: {raw_thresh!r}") from exc
        reclaim_on_reset = None if body.get("reclaimOnReset") is None else bool(body.get("reclaimOnReset"))
        if body.get("checkIntervalSec") is not None and body.get("checkIntervalSec") != "":
            interval_sec = _safe_int(body.get("checkIntervalSec"), 90, minimum=30, maximum=3600)
            save_settings(self.app.paths, {"autoQuotaCheckIntervalSec": interval_sec})
        check_now = bool(body.get("checkNow", False))

        res: dict[str, Any] = {}
        if mode or strategy or short_thresh is not None or reclaim_on_reset is not None:
            res = self.app.platforms.set_agy_failover(
                mode=mode,
                strategy=strategy,
                short_threshold=short_thresh,
                reclaim_on_reset=reclaim_on_reset,
            )

        if check_now:
            reconcile_res = self.app.run_failover_tick(force_refresh=True)
            agy_status = reconcile_res.get("agy") or self.app.platforms.agy_manager_status(include_doctor=False)
            self._send_json(
                200,
                {
                    "ok": True,
                    "reconcile": reconcile_res,
                    "agy": agy_status,
                    "settings": load_settings(self.app.paths),
                },
            )
            return

        if not res:
            res = {
                "ok": True,
                "agy": self.app.platforms.agy_manager_status(include_doctor=False),
                "settings": load_settings(self.app.paths),
            }
        self._send_json(200, res)


def create_server(host: str = "127.0.0.1", port: int = 8765, app: HellGateApp | None = None) -> tuple[ThreadingHTTPServer, HellGateApp]:
    hg_app = app or HellGateApp()
    handler = partial(HellGateRequestHandler, hg_app)
    srv = ThreadingHTTPServer((host, port), handler)
    return srv, hg_app


def serve(host: str | None = None, port: int | None = None, *, root: str | None = None) -> None:
    paths = resolve_paths(root)
    settings = load_settings(paths)
    bind_host = host or str(settings["host"])
    bind_port = int(port or settings["port"])
    app = HellGateApp(paths=paths)
    install_exception_hooks(
        lambda: (app.crashes, app.installed_cli_ids()),
        source="server",
    )
    app.focus.start_background_loop()
    app.start_failover_loop()
    app.start_crash_sync_loop()
    if root is None:
        app.start_update_loop(host=bind_host, port=bind_port)
    srv, _ = create_server(bind_host, bind_port, app=app)
    print(f"Hell'sGate listening at http://{bind_host}:{bind_port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.stop_update_loop()
        app.stop_crash_sync_loop()
        app.stop_failover_loop()
        srv.server_close()
