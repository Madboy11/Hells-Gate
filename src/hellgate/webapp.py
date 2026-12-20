"""Cross-platform standalone webapp (--app=) launcher & window toggle for Chromium browsers."""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any

from .terminal import spawn_detached


def _is_windows() -> bool:
    return os.name == "nt"


def find_chromium_browser() -> str | None:
    """Locate Brave, Chrome, Chromium, or Edge across Linux, macOS, and Windows."""
    if sys.platform.startswith("linux"):
        for cand in ("brave", "brave-browser", "google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
            found = shutil.which(cand)
            if found:
                return found
    elif sys.platform == "darwin":
        mac_apps = (
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        )
        for p in mac_apps:
            if Path(p).is_file():
                return p
    elif os.name == "nt":
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        win_cands = [
            Path(pf) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
            Path(local) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
            Path(pf) / "Google" / "Chrome" / "Application" / "chrome.exe",
            Path(pf86) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        ]
        for p in win_cands:
            if p.is_file():
                return str(p)
        for cand in ("brave", "chrome", "msedge"):
            found = shutil.which(cand)
            if found:
                return found
    return None


def _prepare_webapp_profile_dir(user_data_dir: Path | str) -> Path:
    """Create isolated webapp user-data-dir and clear Chromium crash-restore markers cleanly."""
    root = Path(user_data_dir).expanduser()
    default_dir = root / "Default"
    default_dir.mkdir(parents=True, exist_ok=True)
    pref_path = default_dir / "Preferences"
    data: dict[str, Any] = {}
    if pref_path.is_file():
        try:
            loaded = json.loads(pref_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            data = {}
    prof = data.setdefault("profile", {})
    if isinstance(prof, dict):
        prof["exit_type"] = "Normal"
        prof["exited_cleanly"] = True
    sess = data.setdefault("session", {})
    if isinstance(sess, dict):
        sess["restore_on_startup"] = 5
    br = data.setdefault("browser", {})
    if isinstance(br, dict):
        br["has_seen_welcome_page"] = True
        br["check_default_browser"] = False
    with contextlib.suppress(OSError):
        pref_path.write_text(json.dumps(data), encoding="utf-8")
    return root


def open_webapp(
    url: str,
    *,
    profile_directory: str = "",
    user_data_dir: Path | str | None = None,
    browser_fallback: bool = True,
) -> str:
    """Open URL as a frameless webapp window (--app=), falling back cleanly to default browser."""
    browser = find_chromium_browser()
    if browser:
        cmd = [
            browser,
            "--no-first-run",
            "--no-default-browser-check",
            "--hide-crash-restore-bubble",
            "--disable-session-crashed-bubble",
            "--simulate-outdated-no-au=Tue, 31 Dec 2099 23:59:59 GMT",
        ]
        if user_data_dir:
            isolated = _prepare_webapp_profile_dir(user_data_dir)
            cmd.append(f"--user-data-dir={isolated}")
        elif profile_directory.strip():
            cmd.append(f"--profile-directory={profile_directory.strip()}")
        cmd.append(f"--app={url}")
        spawn_detached(cmd, subprocess_mod=subprocess)
        return Path(browser).name
    if browser_fallback:
        webbrowser.open(url)
        return "webbrowser"
    raise RuntimeError("No Chromium/Brave/Edge browser found.")


def _hypr_query(kind: str) -> Any:
    raw = subprocess.check_output(["hyprctl", kind, "-j"], text=True, timeout=2.0)
    return json.loads(raw)


def _hypr_dispatch(expr: str) -> None:
    subprocess.run(["hyprctl", "dispatch", expr], capture_output=True, text=True, timeout=2.0, check=False)


def _matching_hypr_webapp_clients(clients: list[dict[str, Any]], host: str) -> list[dict[str, Any]]:
    host_l = (host or "127.0.0.1").lower()
    app_prefixes = ("brave-", "chromium-", "chrome-", "google-chrome-", "msedge-", "vivaldi-")
    matches: list[dict[str, Any]] = []
    for c in clients:
        cls = str(c.get("class") or c.get("initialClass") or "").lower()
        init_title = str(c.get("initialTitle") or "").lower()
        title = str(c.get("title") or "").lower()
        if not cls or not cls.startswith(app_prefixes) or cls.endswith("-browser"):
            continue
        if f"-{host_l}__" in cls or f"-{host_l}:" in cls or init_title.startswith(f"{host_l}_/") or title in ("hell'sgate", "hellgate"):
            matches.append(c)
    return matches


def _acquire_launch_cooldown(cooldown: float) -> bool:
    """Prevent rapid double shortcut presses from spawning duplicate browser processes during startup."""
    if cooldown <= 0:
        return True
    uid = getattr(os, "getuid", lambda: 0)()
    stamp = Path(tempfile.gettempdir()) / f"hellsgate-webapp-launch-{uid}.stamp"
    now = time.time()
    try:
        import fcntl

        lock_path = stamp.with_suffix(".lock")
        with open(lock_path, "a+", encoding="utf-8") as lf:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
            try:
                if stamp.is_file():
                    prev = float(stamp.read_text(encoding="utf-8").strip() or 0.0)
                    if (now - prev) < cooldown:
                        return False
                stamp.write_text(f"{now:.6f}", encoding="utf-8")
                return True
            finally:
                fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
    except (ImportError, OSError, ValueError):
        try:
            if stamp.is_file() and (now - float(stamp.read_text(encoding="utf-8").strip() or 0.0)) < cooldown:
                return False
            stamp.write_text(f"{now:.6f}", encoding="utf-8")
        except (OSError, ValueError):
            pass
        return True


def _toggle_hyprland_webapp(
    url: str,
    *,
    profile_directory: str,
    user_data_dir: Path | str | None,
    browser_fallback: bool,
    launch_cooldown: float,
    minimize_if_active: bool = True,
) -> str:
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    clients = _hypr_query("clients")
    active_ws_obj = _hypr_query("activeworkspace")
    monitors = _hypr_query("monitors")

    active_ws_id = int(active_ws_obj.get("id") or 0)
    focused_mon = next((m for m in monitors if m.get("focused")), monitors[0] if monitors else {})
    open_special = str(((focused_mon.get("specialWorkspace") or {}).get("name")) or "")

    matches = _matching_hypr_webapp_clients(clients, host)
    if matches:
        win = min(matches, key=lambda c: int(c.get("focusHistoryID", 999999)))
        addr = str(win.get("address") or "")
        win_ws = win.get("workspace") or {}
        win_ws_id = int(win_ws.get("id") or 0)
        win_ws_name = str(win_ws.get("name") or "")
        is_visible = (active_ws_id > 0 and win_ws_id == active_ws_id) or (bool(open_special) and win_ws_name == open_special)

        if is_visible:
            if not minimize_if_active:
                _hypr_dispatch(f'hl.dsp.focus({{ window = "address:{addr}" }})')
                return "reopened"
            _hypr_dispatch(f'hl.dsp.window.move({{ workspace = "special:hellsgate", window = "address:{addr}", silent = true }})')
            after_mons = _hypr_query("monitors")
            after_focused = next((m for m in after_mons if m.get("focused")), {})
            if str(((after_focused.get("specialWorkspace") or {}).get("name")) or "") == "special:hellsgate":
                _hypr_dispatch('hl.dsp.workspace.toggle_special("hellsgate")')
            remaining = [
                c
                for c in _hypr_query("clients")
                if str(c.get("address") or "") != addr and int(((c.get("workspace") or {}).get("id")) or 0) == active_ws_id
            ]
            if remaining:
                top = min(remaining, key=lambda c: int(c.get("focusHistoryID", 999999)))
                _hypr_dispatch(f'hl.dsp.focus({{ window = "address:{top["address"]}" }})')
            elif active_ws_id > 0:
                _hypr_dispatch(f"hl.dsp.focus({{ workspace = {active_ws_id} }})")
            return "minimized"

        if active_ws_id > 0:
            _hypr_dispatch(f'hl.dsp.window.move({{ workspace = {active_ws_id}, window = "address:{addr}" }})')
        _hypr_dispatch(f'hl.dsp.focus({{ window = "address:{addr}" }})')
        return "reopened"

    if not _acquire_launch_cooldown(launch_cooldown):
        return "debounced"
    launcher = open_webapp(
        url,
        profile_directory=profile_directory,
        user_data_dir=user_data_dir,
        browser_fallback=browser_fallback,
    )
    return f"launched:{launcher}"


_WIN_BROWSER_TAB_SUFFIXES = (
    " - google chrome",
    " - brave",
    " - microsoft\u200b edge",
    " - microsoft edge",
    " - chromium",
    " - vivaldi",
    " - mozilla firefox",
)


def _matching_windows_webapp_entries(windows: list[dict[str, Any]], host: str) -> list[dict[str, Any]]:
    """Filter top-level Windows handles down to standalone Chromium --app= Hell'sGate windows."""
    host_l = (host or "127.0.0.1").lower()
    matches: list[dict[str, Any]] = []
    for w in windows:
        cls = str(w.get("class") or "").lower()
        title = str(w.get("title") or "").strip().lower()
        if not cls.startswith("chrome_widgetwin_") or not title:
            continue
        if any(title.endswith(sfx) for sfx in _WIN_BROWSER_TAB_SUFFIXES):
            continue
        if title in ("hell'sgate", "hellgate") or title.startswith(f"{host_l}:") or title.startswith(f"{host_l}/"):
            matches.append(w)
    return matches


def _windows_query_webapp_windows() -> tuple[list[dict[str, Any]], int]:
    """Enumerate visible top-level Chromium windows and the current foreground HWND on Windows."""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND

    fg_hwnd = int(user32.GetForegroundWindow() or 0)
    results: list[dict[str, Any]] = []

    def _callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        cls_buf = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls_buf, 128)
        cls_name = cls_buf.value
        if not cls_name.lower().startswith("chrome_widgetwin_"):
            return True
        t_len = int(user32.GetWindowTextLengthW(hwnd))
        if t_len <= 0:
            return True
        title_buf = ctypes.create_unicode_buffer(t_len + 1)
        user32.GetWindowTextW(hwnd, title_buf, t_len + 1)
        results.append(
            {
                "hwnd": int(hwnd),
                "class": cls_name,
                "title": title_buf.value,
                "minimized": bool(user32.IsIconic(hwnd)),
            }
        )
        return True

    user32.EnumWindows(EnumWindowsProc(_callback), 0)
    return results, fg_hwnd


def _windows_window_action(hwnd: int, action: str) -> None:
    """Minimize or restore/focus a matched Windows HWND cleanly."""
    import ctypes
    from ctypes import wintypes

    SW_MINIMIZE = 6
    SW_RESTORE = 9

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.BringWindowToTop.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    user32.AttachThreadInput.restype = wintypes.BOOL
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    target = wintypes.HWND(int(hwnd))
    if action == "minimize":
        user32.ShowWindow(target, SW_MINIMIZE)
        return

    if user32.IsIconic(target):
        user32.ShowWindow(target, SW_RESTORE)
    fg = user32.GetForegroundWindow()
    cur_tid = kernel32.GetCurrentThreadId()
    fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    attached = False
    try:
        if fg_tid and fg_tid != cur_tid:
            attached = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
        user32.BringWindowToTop(target)
        user32.SetForegroundWindow(target)
    finally:
        if attached:
            user32.AttachThreadInput(cur_tid, fg_tid, False)


def _toggle_windows_webapp(
    url: str,
    *,
    profile_directory: str,
    user_data_dir: Path | str | None,
    browser_fallback: bool,
    launch_cooldown: float,
    minimize_if_active: bool = True,
) -> str:
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    windows, fg_hwnd = _windows_query_webapp_windows()
    matches = _matching_windows_webapp_entries(windows, host)
    if matches:
        win = next((w for w in matches if int(w.get("hwnd") or 0) == fg_hwnd), matches[0])
        hwnd = int(win.get("hwnd") or 0)
        is_min = bool(win.get("minimized"))
        is_fg = hwnd == fg_hwnd
        if minimize_if_active and is_fg and not is_min:
            _windows_window_action(hwnd, "minimize")
            return "minimized"
        _windows_window_action(hwnd, "focus")
        return "reopened"

    if not _acquire_launch_cooldown(launch_cooldown):
        return "debounced"
    launcher = open_webapp(
        url,
        profile_directory=profile_directory,
        user_data_dir=user_data_dir,
        browser_fallback=browser_fallback,
    )
    return f"launched:{launcher}"


def toggle_webapp(
    url: str,
    *,
    profile_directory: str = "",
    user_data_dir: Path | str | None = None,
    browser_fallback: bool = True,
    launch_cooldown: float = 3.0,
    minimize_if_active: bool = True,
) -> str:
    """Single-instance window toggle: minimize if active, restore/focus if hidden, else launch once."""
    if sys.platform.startswith("linux") and os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
        try:
            return _toggle_hyprland_webapp(
                url,
                profile_directory=profile_directory,
                user_data_dir=user_data_dir,
                browser_fallback=browser_fallback,
                launch_cooldown=launch_cooldown,
                minimize_if_active=minimize_if_active,
            )
        except Exception:
            pass

    if _is_windows():
        try:
            return _toggle_windows_webapp(
                url,
                profile_directory=profile_directory,
                user_data_dir=user_data_dir,
                browser_fallback=browser_fallback,
                launch_cooldown=launch_cooldown,
                minimize_if_active=minimize_if_active,
            )
        except Exception:
            pass

    if not _acquire_launch_cooldown(launch_cooldown):
        return "debounced"
    launcher = open_webapp(
        url,
        profile_directory=profile_directory,
        user_data_dir=user_data_dir,
        browser_fallback=browser_fallback,
    )
    return f"launched:{launcher}"
