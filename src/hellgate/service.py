"""Cross-platform user background service installer (systemd, LaunchAgent, Task Scheduler)."""
from __future__ import annotations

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

from .config import DEFAULT_HOST, DEFAULT_PORT
from .skills import install_bundled_skills


def _is_windows() -> bool:
    return os.name == "nt"


def _client_host(host: str) -> str:
    h = (host or "").strip()
    if h in ("", "0.0.0.0", "::"):
        return "127.0.0.1"
    return h


def _hellgate_exec_argv(host: str, port: int, *, root: str | None = None, gui_python: bool = False) -> list[str]:
    if root is None:
        exe = shutil.which("hellsgate") or shutil.which("hellgate")
        if exe:
            return [exe, "serve", "--host", host, "--port", str(port)]
    py = sys.executable
    if gui_python and _is_windows():
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        if pythonw.is_file():
            py = str(pythonw)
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
        kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        )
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


def install_service(*, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> str:
    """Install and start user background service on Linux, macOS, or Windows."""
    if not re.fullmatch(r"[A-Za-z0-9._:-]+", host):
        raise ValueError("Invalid bind host.")
    with contextlib.suppress(Exception):
        install_bundled_skills(target="auto", force=False)
    argv = _hellgate_exec_argv(host, port)

    if sys.platform.startswith("linux"):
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

    if os.name == "nt":
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        py_bin = str(pythonw if pythonw.is_file() else sys.executable)
        cmd_str = f'"{py_bin}" -m hellgate serve --host {host} --port {port}'
        subprocess.run(
            ["schtasks", "/Create", "/TN", windows_task_name(), "/TR", cmd_str, "/SC", "ONLOGON", "/F"],
            check=True,
        )
        subprocess.run(["schtasks", "/Run", "/TN", windows_task_name()], check=False)
        return f"Installed and started Windows Scheduled Task: {windows_task_name()}"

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

    if os.name == "nt":
        subprocess.run(["schtasks", "/End", "/TN", windows_task_name()], capture_output=True, check=False)
        subprocess.run(["schtasks", "/Delete", "/TN", windows_task_name(), "/F"], capture_output=True, check=False)
        return f"Removed Windows Scheduled Task: {windows_task_name()}"

    return "No service removed."
