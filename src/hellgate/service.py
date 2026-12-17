"""Cross-platform user background service installer (systemd, LaunchAgent, Task Scheduler)."""
from __future__ import annotations

import contextlib
import os
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import DEFAULT_HOST, DEFAULT_PORT
from .skills import install_bundled_skills


def _hellgate_exec_argv(host: str, port: int) -> list[str]:
    exe = shutil.which("hellgate")
    if exe:
        return [exe, "serve", "--host", host, "--port", str(port)]
    return [sys.executable, "-m", "hellgate", "serve", "--host", host, "--port", str(port)]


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
