"""Cross-platform user background service installer (systemd, LaunchAgent, Task Scheduler)."""
from __future__ import annotations

import base64
import contextlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

from .config import (
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_WINDOWS_HOTKEY,
    load_settings,
    normalize_windows_hotkey,
    resolve_paths,
    save_settings,
    windows_no_window_kwargs,
)
from .skills import install_bundled_skills

WINDOWS_SHORTCUT_NAME = "Hell'sGate.lnk"


def _is_windows() -> bool:
    return os.name == "nt"


def _client_host(host: str) -> str:
    h = (host or "").strip()
    if h in ("", "0.0.0.0", "::"):
        return "127.0.0.1"
    return h


def _hellgate_exec_argv(host: str, port: int, *, root: str | None = None, gui_python: bool = False) -> list[str]:
    win_gui = bool(gui_python and _is_windows())
    # Never invoke hellsgate.exe / hellgate.exe when spawning the background daemon on Windows:
    # console-script shims are CUI executables that launch python.exe and open a visible cmd window.
    if not win_gui and root is None:
        exe = shutil.which("hellsgate") or shutil.which("hellgate")
        if exe:
            return [exe, "serve", "--host", host, "--port", str(port)]
    py = _windows_pythonw_bin() if win_gui else sys.executable
    argv = [py, "-m", "hellgate"]
    if root is not None:
        argv.extend(["--root", str(root)])
    argv.extend(["serve", "--host", host, "--port", str(port)])
    return argv


def is_service_healthy(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, *, timeout: float = 1.0) -> bool:
    """Return True when a Hell'sGate instance responds cleanly on /api/health."""
    client_h = _client_host(host)
    url_host = f"[{client_h}]" if ":" in client_h and not client_h.startswith("[") else client_h
    url = f"http://{url_host}:{int(port)}/api/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if getattr(resp, "status", 200) != 200:
                return False
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            return isinstance(data, dict) and data.get("ok") is True and data.get("app") in (None, "Hell'sGate")
    except Exception:
        return False


def _spawn_detached_server(host: str, port: int, *, root: str | None = None) -> subprocess.Popen[bytes]:
    argv = _hellgate_exec_argv(host, port, root=root, gui_python=True)
    kwargs: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if _is_windows():
        kwargs.update(windows_no_window_kwargs(new_process_group=True, enabled=True))
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(argv, **kwargs)


def ensure_service_running(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    *,
    root: str | None = None,
    allow_install_service: bool = True,
    timeout: float = 8.0,
) -> dict[str, Any]:
    """Ensure the Hell'sGate HTTP server is reachable, auto-installing or spawning it if needed."""
    if not re.fullmatch(r"[A-Za-z0-9._:-]+", host):
        raise ValueError("Invalid bind host.")
    port_num = int(port)
    if port_num < 1 or port_num > 65535:
        raise ValueError("Port must be between 1 and 65535.")

    if is_service_healthy(host, port_num, timeout=0.8):
        return {"ok": True, "status": "already-running", "method": "existing"}

    deadline = time.monotonic() + max(0.5, float(timeout))
    method = "detached"
    need_detached = not (allow_install_service and root is None)

    if allow_install_service and root is None:
        try:
            install_service(host=host, port=port_num)
            method = "service"
            if sys.platform.startswith("linux") and not shutil.which("systemctl"):
                if is_service_healthy(host, port_num, timeout=0.6):
                    return {"ok": True, "status": "started", "method": "service"}
                need_detached = True
            else:
                service_deadline = min(deadline, time.monotonic() + min(3.5, max(0.5, float(timeout) * 0.45)))
                while True:
                    if is_service_healthy(host, port_num, timeout=0.6):
                        return {"ok": True, "status": "started", "method": "service"}
                    if time.monotonic() >= service_deadline:
                        break
                    time.sleep(0.25)
                need_detached = True
        except Exception:
            need_detached = True

    if need_detached:
        method = "detached"
        _spawn_detached_server(host, port_num, root=root)

    while True:
        if is_service_healthy(host, port_num, timeout=0.8):
            return {"ok": True, "status": "started", "method": method}
        if time.monotonic() >= deadline:
            break
        time.sleep(0.25)

    return {"ok": False, "status": "timeout", "method": method}


def linux_unit_path() -> Path:
    return Path.home() / ".config" / "systemd" / "user" / "hellgate.service"


def macos_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / "io.madboy.hellgate.plist"


def windows_task_name() -> str:
    return "HellGateDashboard"


def _windows_appdata_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    return Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"


def _windows_programs_dir() -> Path:
    return _windows_appdata_dir() / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def windows_startup_shortcut_path() -> Path:
    return _windows_programs_dir() / "Startup" / WINDOWS_SHORTCUT_NAME


def windows_start_menu_shortcut_path() -> Path:
    return _windows_programs_dir() / WINDOWS_SHORTCUT_NAME


def _windows_powershell_bin() -> str | None:
    return shutil.which("pwsh.exe") or shutil.which("powershell.exe") or shutil.which("powershell")


def _ps_lit(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _encode_ps_script(script: str) -> str:
    return base64.b64encode(script.encode("utf-16le")).decode("ascii")


def _windows_desktop_dir() -> Path:
    if _is_windows():
        ps = _windows_powershell_bin()
        if ps:
            try:
                script = "[Environment]::GetFolderPath('Desktop')"
                res = subprocess.run(
                    [ps, "-NoProfile", "-NonInteractive", "-EncodedCommand", _encode_ps_script(script)],
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                    check=False,
                    **windows_no_window_kwargs(enabled=True),
                )
                out = (res.stdout or "").strip()
                if res.returncode == 0 and out:
                    return Path(out)
            except Exception:
                pass
    return Path.home() / "Desktop"


def windows_desktop_shortcut_path() -> Path:
    return _windows_desktop_dir() / WINDOWS_SHORTCUT_NAME


def _windows_pythonw_bin() -> str:
    exe = Path(sys.executable)
    candidates = [exe.with_name("pythonw.exe")]
    stem = exe.stem.lower()
    if stem.startswith("python") and not stem.startswith("pythonw"):
        ver_name = f"pythonw{exe.stem[len('python'):]}{exe.suffix or '.exe'}"
        cand = exe.with_name(ver_name)
        if cand not in candidates:
            candidates.append(cand)
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return str(exe)


def _windows_icon_path() -> str:
    src = Path(__file__).resolve().parent / "static" / "brand" / "favicon.ico"
    if not src.is_file():
        return ""
    try:
        paths = resolve_paths()
        paths.data_dir.mkdir(parents=True, exist_ok=True)
        dst = paths.data_dir / "hellsgate.ico"
        if not dst.is_file() or src.stat().st_mtime > dst.stat().st_mtime or src.stat().st_size != dst.stat().st_size:
            shutil.copy2(src, dst)
        return str(dst)
    except OSError:
        return str(src)


def _build_windows_shortcut_ps(
    link_path: Path,
    *,
    target: str,
    arguments: str,
    working_dir: str,
    description: str,
    icon_path: str = "",
    hotkey: str = "",
) -> str:
    norm_hotkey = normalize_windows_hotkey(hotkey)
    lines = [
        "$ErrorActionPreference = 'Stop'",
        "$ws = New-Object -ComObject WScript.Shell",
        f"$s = $ws.CreateShortcut({_ps_lit(str(link_path))})",
        f"$s.TargetPath = {_ps_lit(target)}",
        f"$s.Arguments = {_ps_lit(arguments)}",
        f"$s.WorkingDirectory = {_ps_lit(working_dir)}",
        f"$s.Description = {_ps_lit(description)}",
        "$s.WindowStyle = 7",
    ]
    if icon_path:
        lines.append(f"$s.IconLocation = {_ps_lit(f'{icon_path},0')}")
    lines.append(f"$s.Hotkey = {_ps_lit(norm_hotkey)}")
    lines.append("$s.Save()")
    return "\n".join(lines)


def _create_windows_shortcut(
    link_path: Path,
    *,
    target: str,
    arguments: str,
    working_dir: str,
    description: str,
    icon_path: str = "",
    hotkey: str = "",
) -> None:
    ps = _windows_powershell_bin()
    if not ps:
        raise RuntimeError("PowerShell (powershell.exe or pwsh.exe) is required to create Windows shortcuts.")
    link_path.parent.mkdir(parents=True, exist_ok=True)
    script = _build_windows_shortcut_ps(
        link_path,
        target=target,
        arguments=arguments,
        working_dir=working_dir,
        description=description,
        icon_path=icon_path,
        hotkey=hotkey,
    )
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "timeout": 15.0,
        "check": True,
        **windows_no_window_kwargs(enabled=_is_windows()),
    }
    subprocess.run([ps, "-NoProfile", "-NonInteractive", "-EncodedCommand", _encode_ps_script(script)], **kwargs)


def _remove_legacy_windows_task() -> None:
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "check": False,
        **windows_no_window_kwargs(enabled=_is_windows()),
    }
    subprocess.run(["schtasks", "/End", "/TN", windows_task_name()], **kwargs)
    subprocess.run(["schtasks", "/Delete", "/TN", windows_task_name(), "/F"], **kwargs)


def _windows_toggle_args(host: str, port: int) -> str:
    return f"-m hellgate toggle --no-install-service --host {host} --port {int(port)}"


def _windows_startup_args(host: str, port: int) -> str:
    return f"-m hellgate open --no-install-service --startup --host {host} --port {int(port)}"


def sync_windows_shortcuts(
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    hotkey: str | None = None,
    desktop_shortcut: bool = False,
    create_startup: bool = False,
    only_if_installed: bool = False,
) -> dict[str, Any]:
    """Create or refresh Windows Start Menu, Startup app, and optional Desktop shortcuts."""
    if not re.fullmatch(r"[A-Za-z0-9._:-]+", host):
        raise ValueError("Invalid bind host.")
    port_num = int(port)
    if port_num < 1 or port_num > 65535:
        raise ValueError("Port must be between 1 and 65535.")

    startup_p = windows_startup_shortcut_path()
    menu_p = windows_start_menu_shortcut_path()
    if only_if_installed and not menu_p.is_file() and not startup_p.is_file():
        return {"synced": False, "reason": "not-installed", "hotkey": ""}

    paths = resolve_paths()
    settings = load_settings(paths)
    raw_hotkey = settings.get("windowsHotkey", DEFAULT_WINDOWS_HOTKEY) if hotkey is None else hotkey
    norm_hotkey = normalize_windows_hotkey(raw_hotkey)
    py_bin = _windows_pythonw_bin()
    icon_path = _windows_icon_path()
    home_dir = str(Path.home())

    created: list[str] = []
    if create_startup or (only_if_installed and startup_p.is_file() and not menu_p.is_file()):
        _create_windows_shortcut(
            startup_p,
            target=py_bin,
            arguments=_windows_startup_args(host, port_num),
            working_dir=home_dir,
            description="Start Hell'sGate command & study dashboard at Windows logon",
            icon_path=icon_path,
            hotkey="",
        )
        created.append(str(startup_p))

    _create_windows_shortcut(
        menu_p,
        target=py_bin,
        arguments=_windows_toggle_args(host, port_num),
        working_dir=home_dir,
        description="Open or toggle Hell'sGate command & study dashboard",
        icon_path=icon_path,
        hotkey=norm_hotkey,
    )
    created.append(str(menu_p))

    if desktop_shortcut:
        desk_p = windows_desktop_shortcut_path()
        with contextlib.suppress(Exception):
            _create_windows_shortcut(
                desk_p,
                target=py_bin,
                arguments=_windows_toggle_args(host, port_num),
                working_dir=home_dir,
                description="Open or toggle Hell'sGate command & study dashboard",
                icon_path=icon_path,
                hotkey="",
            )
            created.append(str(desk_p))

    return {
        "synced": True,
        "hotkey": norm_hotkey,
        "startupPath": str(startup_p),
        "startMenuPath": str(menu_p),
        "created": created,
    }


def windows_startup_status() -> dict[str, Any]:
    """Return current Windows Startup app, Start Menu shortcut, and hotkey registration state."""
    paths = resolve_paths()
    settings = load_settings(paths)
    startup_p = windows_startup_shortcut_path()
    menu_p = windows_start_menu_shortcut_path()
    desk_p = windows_desktop_shortcut_path()
    return {
        "startupExists": startup_p.is_file(),
        "startupPath": str(startup_p),
        "startMenuExists": menu_p.is_file(),
        "startMenuPath": str(menu_p),
        "desktopExists": desk_p.is_file(),
        "desktopPath": str(desk_p),
        "hotkey": str(settings.get("windowsHotkey") or ""),
        "openOnLogon": bool(settings.get("windowsOpenOnLogon", True)),
    }


def install_service(
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    hotkey: str | None = None,
    open_on_logon: bool | None = None,
    desktop_shortcut: bool = True,
) -> str:
    """Install and start user background service on Linux, macOS, or Windows."""
    if not re.fullmatch(r"[A-Za-z0-9._:-]+", host):
        raise ValueError("Invalid bind host.")
    port_num = int(port)
    if port_num < 1 or port_num > 65535:
        raise ValueError("Port must be between 1 and 65535.")
    validated_hotkey = normalize_windows_hotkey(hotkey) if hotkey is not None else None
    with contextlib.suppress(Exception):
        install_bundled_skills(target="auto", force=False)

    if sys.platform.startswith("linux"):
        argv = _hellgate_exec_argv(host, port_num)
        unit = linux_unit_path()
        unit.parent.mkdir(parents=True, exist_ok=True)
        exec_line = " ".join(f'"{a}"' if " " in a else a for a in argv)
        content = (
            "[Unit]\n"
            "Description=Hell'sGate Local Command, Study & Multi-Agent Studio\n"
            "After=graphical-session.target\n\n"
            "[Service]\n"
            "Type=simple\n"
            "KillMode=process\n"
            f"ExecStart={exec_line}\n"
            "Restart=on-failure\n"
            "RestartSec=3\n\n"
            "[Install]\n"
            "WantedBy=default.target\n"
        )
        unit.write_text(content, encoding="utf-8")
        if shutil.which("systemctl"):
            subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
            subprocess.run(["systemctl", "--user", "enable", "hellgate.service"], check=True)
            subprocess.run(["systemctl", "--user", "restart", "hellgate.service"], check=True)
        return f"Installed and started systemd user service: {unit}"

    if sys.platform == "darwin":
        argv = _hellgate_exec_argv(host, port_num)
        plist_p = macos_plist_path()
        plist_p.parent.mkdir(parents=True, exist_ok=True)
        log_dir = Path.home() / "Library" / "Logs" / "HellGate"
        log_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "Label": "io.madboy.hellgate",
            "ProgramArguments": argv,
            "RunAtLoad": True,
            "KeepAlive": True,
            "EnvironmentVariables": {
                "PATH": f"/opt/homebrew/bin:/usr/local/bin:{Path.home() / '.local' / 'bin'}:/usr/bin:/bin:/usr/sbin:/sbin",
            },
            "StandardOutPath": str(log_dir / "stdout.log"),
            "StandardErrorPath": str(log_dir / "stderr.log"),
        }
        with open(plist_p, "wb") as handle:
            plistlib.dump(payload, handle)
        subprocess.run(["launchctl", "unload", str(plist_p)], capture_output=True, check=False)
        subprocess.run(["launchctl", "load", "-w", str(plist_p)], check=True)
        return f"Installed and loaded macOS LaunchAgent: {plist_p}"

    if _is_windows():
        paths = resolve_paths()
        updates: dict[str, Any] = {}
        if validated_hotkey is not None:
            updates["windowsHotkey"] = validated_hotkey
        if open_on_logon is not None:
            updates["windowsOpenOnLogon"] = bool(open_on_logon)
        if updates:
            save_settings(paths, updates)
        settings = load_settings(paths)
        eff_hotkey = str(settings.get("windowsHotkey") or "")
        eff_open = bool(settings.get("windowsOpenOnLogon", True))
        _remove_legacy_windows_task()
        res = sync_windows_shortcuts(
            host=host,
            port=port_num,
            hotkey=eff_hotkey,
            desktop_shortcut=desktop_shortcut,
            create_startup=True,
            only_if_installed=False,
        )
        if not is_service_healthy(host, port_num, timeout=0.6):
            _spawn_detached_server(host, port_num)
        hk_label = res["hotkey"] or "disabled"
        logon_label = "auto-open window" if eff_open else "server only"
        return (
            f"Installed Windows Startup app ({res['startupPath']}; {logon_label}), "
            f"Start Menu shortcut ({res['startMenuPath']}; hotkey: {hk_label})"
        )

    raise RuntimeError(f"Unsupported platform for service install: {sys.platform}")


def uninstall_service() -> str:
    """Stop and remove the background user service on the current OS."""
    if sys.platform.startswith("linux"):
        unit = linux_unit_path()
        if shutil.which("systemctl"):
            subprocess.run(["systemctl", "--user", "disable", "--now", "hellgate.service"], capture_output=True, check=False)
        unit.unlink(missing_ok=True)
        if shutil.which("systemctl"):
            subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True, check=False)
        return f"Removed systemd user service: {unit}"

    if sys.platform == "darwin":
        plist_p = macos_plist_path()
        subprocess.run(["launchctl", "unload", str(plist_p)], capture_output=True, check=False)
        plist_p.unlink(missing_ok=True)
        return f"Removed macOS LaunchAgent: {plist_p}"

    if _is_windows():
        _remove_legacy_windows_task()
        removed: list[str] = []
        candidates = [
            windows_startup_shortcut_path(),
            windows_start_menu_shortcut_path(),
            windows_desktop_shortcut_path(),
            Path.home() / "Desktop" / WINDOWS_SHORTCUT_NAME,
        ]
        seen: set[str] = set()
        for p in candidates:
            key = str(p).lower()
            if key in seen:
                continue
            seen.add(key)
            if p.exists():
                p.unlink(missing_ok=True)
                removed.append(str(p))
        suffix = f" and shortcuts ({', '.join(removed)})" if removed else ""
        return f"Removed Windows Startup entry, legacy task {windows_task_name()}{suffix}"

    return "No service removed."
