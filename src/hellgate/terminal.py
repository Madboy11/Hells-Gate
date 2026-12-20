"""Cross-platform interactive terminal launcher for Linux, macOS, and Windows."""
from __future__ import annotations

import base64
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

PROFILE_ENV_KEYS = {
    "HOME",
    "USERPROFILE",
    "APPDATA",
    "LOCALAPPDATA",
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "XDG_CACHE_HOME",
    "XDG_STATE_HOME",
    "CLAUDE_CONFIG_DIR",
    "CODEX_HOME",
    "OPENCODE_CONFIG_DIR",
    "AGY_CLI_FORCE_FILE_TOKEN_STORAGE",
    "DBUS_SESSION_BUS_ADDRESS",
}


def _is_windows() -> bool:
    return os.name == "nt"


def _decode_systemd_env_value(raw: str) -> str:
    if raw.startswith("$'") and raw.endswith("'"):
        return bytes(raw[2:-1], "utf-8").decode("unicode_escape")
    if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
        return raw[1:-1]
    return raw


def _linux_runtime_dir(env: dict[str, str]) -> str:
    runtime_dir = env.get("XDG_RUNTIME_DIR") or ""
    if runtime_dir:
        return runtime_dir
    getuid = getattr(os, "getuid", None)
    return f"/run/user/{getuid()}" if callable(getuid) else ""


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
        runtime_dir = _linux_runtime_dir(env)
        if runtime_dir:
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


def _detach_linux_scope_cmd(cmd: list[str], env: dict[str, str]) -> list[str]:
    """Place GUI apps/terminals into their own transient systemd user scope so service restarts never kill them."""
    if not sys.platform.startswith("linux"):
        return cmd
    sd_run = shutil.which("systemd-run", path=env.get("PATH"))
    runtime_dir = _linux_runtime_dir(env)
    if sd_run and runtime_dir and (Path(runtime_dir) / "systemd" / "private").exists():
        return [sd_run, "--user", "--scope", "--quiet", "--collect", "--", *cmd]
    return cmd


def _reap_later(proc: subprocess.Popen[bytes] | subprocess.Popen[str]) -> None:
    if hasattr(proc, "wait"):
        threading.Thread(target=proc.wait, daemon=True).start()


def spawn_detached(
    cmd: list[str],
    *,
    cwd: Path | str | None = None,
    env: dict[str, str] | None = None,
    subprocess_mod=subprocess,
) -> subprocess.Popen[bytes]:
    """Spawn a detached GUI/terminal child process cleanly with systemd scope isolation and zombie reaping."""
    run_env = build_gui_env(env)
    workdir = str(cwd) if cwd and Path(cwd).is_dir() else str(Path.home())
    launch_cmd = _detach_linux_scope_cmd(cmd, run_env)
    popen_kwargs: dict[str, object] = {
        "cwd": workdir,
        "env": run_env,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if _is_windows():
        popen_kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        )
    else:
        popen_kwargs["start_new_session"] = True
    proc = subprocess_mod.Popen(launch_cmd, **popen_kwargs)
    _reap_later(proc)
    return proc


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


def _extract_profile_overrides(env: dict[str, str] | None) -> dict[str, str]:
    if not env:
        return {}
    return {
        k: str(v)
        for k, v in env.items()
        if k in PROFILE_ENV_KEYS and v is not None and os.environ.get(k) != str(v)
    }


def _posix_interactive_script(*, workdir: str, overrides: dict[str, str]) -> str:
    exports = "\n".join(f"export {k}={shlex.quote(v)}" for k, v in sorted(overrides.items()))
    return (
        f"cd {shlex.quote(workdir)} || exit 1\n"
        + (f"{exports}\n" if exports else "")
        + "while true; do\n"
        + '  "$@"\n'
        + "  rc=$?\n"
        + '  if [ ! -t 0 ]; then exit "$rc"; fi\n'
        + '  printf "\\n[Hell\'sGate] session \'%s\' exited (code %s)\\n" "$1" "$rc"\n'
        + '  printf "Press [Enter] to close, [r] to relaunch, or [s] for interactive shell: "\n'
        + "  IFS= read -r ans || exit \"$rc\"\n"
        + '  case "$ans" in\n'
        + '    r|R) printf "\\n"; continue ;;\n'
        + '    s|S) exec "${SHELL:-/bin/sh}" -i ;;\n'
        + '    *) exit "$rc" ;;\n'
        + "  esac\n"
        + "done"
    )


def spawn_terminal(
    argv: list[str],
    *,
    title: str = "Hell'sGate Session",
    cwd: Path | str | None = None,
    env: dict[str, str] | None = None,
    preferred_terminal: str = "auto",
) -> str:
    """Spawn an interactive command in an OS-native terminal window cleanly with shell=False."""
    if not argv:
        raise ValueError("Command argv cannot be empty.")
    workdir = str(cwd) if cwd and Path(cwd).is_dir() else str(Path.home())

    if _is_windows():
        run_env = build_gui_env(env)
        term = detect_terminal(preferred_terminal, run_env.get("PATH"))
        if not term:
            raise RuntimeError("No supported terminal emulator found on PATH.")
        name = Path(term).name.lower()
        if name == "wt.exe":
            quoted = " ".join('"' + a.replace('"', '""') + '"' for a in argv)
            fd, bat_path = tempfile.mkstemp(prefix="hellgate-", suffix=".cmd")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(f'@echo off\r\ncd /d "{workdir}"\r\n{quoted}\r\necho.\r\necho [Hell\'sGate] exited (%errorlevel%).\r\npause\r\n')
            cmd = [term, "--title", title, "-d", workdir, "--", "cmd.exe", "/c", bat_path]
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
                handle.write(f'@echo off\r\ncd /d "{workdir}"\r\n{quoted_args}\r\necho.\r\npause\r\n')
            cmd = [term, "/k", bat_path]
        proc = subprocess.Popen(cmd, cwd=workdir, env=run_env, start_new_session=True)
        _reap_later(proc)
        return name

    # Keep GUI terminal env clean on host while isolating account overrides inside the spawned shell.
    gui_env = build_gui_env()
    overrides = _extract_profile_overrides(env)
    term = detect_terminal(preferred_terminal, gui_env.get("PATH"))
    if not term:
        raise RuntimeError("No supported terminal emulator found on PATH.")

    if sys.platform == "darwin":
        fd, script_path = tempfile.mkstemp(prefix="hellgate-", suffix=".command")
        merged = {**(env or {}), **overrides}
        exports = "\n".join(
            f"export {k}={shlex.quote(v)}"
            for k, v in merged.items()
            if k in PROFILE_ENV_KEYS or k == "PATH"
        )
        arg_str = " ".join(shlex.quote(a) for a in argv)
        body = (
            "#!/bin/sh\n"
            f"cd {shlex.quote(workdir)} || exit 1\n"
            f"{exports}\n"
            "trap 'rm -f \"$0\"' EXIT\n"
            f"set -- {arg_str}\n"
            "while true; do\n"
            '  "$@"\n'
            "  rc=$?\n"
            '  printf "\\n[Hell\'sGate] session \'%s\' exited (code %s)\\n" "$1" "$rc"\n'
            '  printf "Press [Enter] to close, [r] to relaunch, or [s] for interactive shell: "\n'
            '  IFS= read -r ans || break\n'
            '  case "$ans" in\n'
            '    r|R) continue ;;\n'
            '    s|S) "${SHELL:-/bin/zsh}" -i ; break ;;\n'
            '    *) break ;;\n'
            "  esac\n"
            "done\n"
        )
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(body)
        os.chmod(script_path, 0o700)
        app_name = "iTerm" if term == "iTerm.app" else "Terminal"
        proc = subprocess.Popen(["open", "-a", app_name, script_path], env=gui_env, start_new_session=True)
        _reap_later(proc)
        return term

    # Linux / POSIX terminals
    shell_wrap = [
        "/bin/sh",
        "-c",
        _posix_interactive_script(workdir=workdir, overrides=overrides),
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

    spawn_detached(cmd, cwd=workdir, env=gui_env)
    return tname
