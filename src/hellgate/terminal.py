"""Cross-platform interactive terminal launcher for Linux, macOS, and Windows."""
from __future__ import annotations

import base64
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _is_windows() -> bool:
    return os.name == "nt"


def _decode_systemd_env_value(raw: str) -> str:
    if raw.startswith("$'") and raw.endswith("'"):
        return bytes(raw[2:-1], "utf-8").decode("unicode_escape")
    if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
        return raw[1:-1]
    return raw


def build_gui_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    """Ensure Wayland/X11/Hyprland/PATH variables exist when started from background services."""
    env = dict(base_env or os.environ)
    if sys.platform.startswith("linux") and shutil.which("systemctl"):
        try:
            res = subprocess.run(
                ["systemctl", "--user", "show-environment"],
                capture_output=True,
                text=True,
                timeout=2.0,
                check=False,
            )
            if res.returncode == 0:
                wanted = {
                    "PATH", "WAYLAND_DISPLAY", "DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE",
                    "XDG_RUNTIME_DIR", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE",
                    "XDG_SESSION_DESKTOP", "DBUS_SESSION_BUS_ADDRESS", "XDG_DATA_DIRS",
                }
                for line in res.stdout.splitlines():
                    if "=" in line:
                        k, v = line.split("=", 1)
                        if k in wanted and k not in env:
                            env[k] = _decode_systemd_env_value(v)
        except Exception:
            pass

    if sys.platform.startswith("linux"):
        runtime_dir = env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
        env["XDG_RUNTIME_DIR"] = runtime_dir
        if not env.get("WAYLAND_DISPLAY") and os.path.isdir(runtime_dir):
            socks = sorted(f for f in os.listdir(runtime_dir) if f.startswith("wayland-") and not f.endswith(".lock"))
            if socks:
                env["WAYLAND_DISPLAY"] = socks[-1]
        if not env.get("DISPLAY") and os.path.isdir("/tmp/.X11-unix"):
            xs = sorted(f for f in os.listdir("/tmp/.X11-unix") if f.startswith("X"))
            if xs:
                env["DISPLAY"] = ":" + xs[0][1:]
    return env


def detect_terminal(preferred: str = "auto", path_env: str | None = None) -> str | None:
    """Detect an available terminal emulator on the current OS."""
    if preferred and preferred != "auto":
        found = shutil.which(preferred, path=path_env)
        if found:
            return found
    if _is_windows():
        for cand in ("wt.exe", "pwsh.exe", "powershell.exe", "cmd.exe"):
            found = shutil.which(cand, path=path_env)
            if found:
                return found
        return None
    if sys.platform == "darwin":
        if Path("/Applications/iTerm.app").exists():
            return "iTerm.app"
        return "Terminal.app" if Path("/System/Applications/Utilities/Terminal.app").exists() else None
    for cand in ("kitty", "wezterm", "alacritty", "ghostty", "gnome-terminal", "konsole", "xfce4-terminal", "xterm"):
        found = shutil.which(cand, path=path_env)
        if found:
            return found
    return None


def spawn_terminal(
    argv: list[str],
    *,
    title: str = "HellGate Session",
    cwd: Path | str | None = None,
    env: dict[str, str] | None = None,
    preferred_terminal: str = "auto",
) -> str:
    """Spawn an interactive command in an OS-native terminal window cleanly with shell=False."""
    if not argv:
        raise ValueError("Command argv cannot be empty.")
    run_env = build_gui_env(env)
    workdir = str(cwd) if cwd and Path(cwd).is_dir() else str(Path.home())
    term = detect_terminal(preferred_terminal, run_env.get("PATH"))
    if not term:
        raise RuntimeError("No supported terminal emulator found on PATH.")

    if _is_windows():
        name = Path(term).name.lower()
        if name == "wt.exe":
            cmd = [term, "--title", title, "-d", workdir, "--", *argv]
        elif name in ("pwsh.exe", "powershell.exe"):
            # Encode PowerShell script in UTF-16LE base64 so prompt strings cannot inject PowerShell tokens.
            def ps_lit(s: str) -> str:
                return "'" + s.replace("'", "''") + "'"

            ps_cmd = "& " + " ".join(ps_lit(a) for a in argv)
            encoded = base64.b64encode(ps_cmd.encode("utf-16le")).decode("ascii")
            cmd = [term, "-NoExit", "-EncodedCommand", encoded]
        else:
            fd, bat_path = tempfile.mkstemp(prefix="hellgate-", suffix=".cmd")
            quoted_args = " ".join('"' + a.replace('"', '""') + '"' for a in argv)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(f"@echo off\ncd /d \"{workdir}\"\n{quoted_args}\n")
            cmd = [term, "/k", bat_path]
        subprocess.Popen(cmd, cwd=workdir, env=run_env, start_new_session=True)
        return name

    if sys.platform == "darwin":
        fd, script_path = tempfile.mkstemp(prefix="hellgate-", suffix=".command")
        exports = "\n".join(
            f"export {k}={shlex.quote(v)}"
            for k, v in run_env.items()
            if k in {"HOME", "PATH", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "OPENCODE_CONFIG_DIR", "AGY_CLI_FORCE_FILE_TOKEN_STORAGE"}
        )
        body = (
            "#!/bin/sh\n"
            f"cd {shlex.quote(workdir)} || exit 1\n"
            f"{exports}\n"
            f"{' '.join(shlex.quote(a) for a in argv)}\n"
            'rm -f "$0"\n'
        )
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(body)
        os.chmod(script_path, 0o700)
        app_name = "iTerm" if term == "iTerm.app" else "Terminal"
        subprocess.Popen(["open", "-a", app_name, script_path], start_new_session=True)
        return term

    # Linux / POSIX terminals
    shell_wrap = [
        "/bin/sh",
        "-c",
        '"$@" ; rc=$?; if [ "$rc" -ne 0 ]; then printf "\\n[%s exited with code %s — press Enter to close]\\n" "$1" "$rc"; read -r _; fi',
        "_",
        *argv,
    ]
    tname = Path(term).name
    if tname == "kitty":
        cmd = [term, "--title", title, "--directory", workdir, *shell_wrap]
    elif tname == "wezterm":
        cmd = [term, "start", "--cwd", workdir, "--", *shell_wrap]
    elif tname == "alacritty":
        cmd = [term, "--title", title, "--working-directory", workdir, "-e", *shell_wrap]
    elif tname == "ghostty":
        cmd = [term, f"--working-directory={workdir}", "-e", *shell_wrap]
    elif tname in ("gnome-terminal", "konsole"):
        flag = "--workdir" if tname == "konsole" else f"--working-directory={workdir}"
        cmd = [term, flag, workdir, "-e", *shell_wrap] if tname == "konsole" else [term, flag, "--", *shell_wrap]
    elif tname == "xfce4-terminal":
        cmd = [term, f"--working-directory={workdir}", "-x", *shell_wrap]
    else:
        cmd = [term, "-e", *shell_wrap]

    subprocess.Popen(
        cmd,
        cwd=workdir,
        env=run_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return tname
