"""Cross-platform standalone webapp (--app=) launcher for Chromium browsers."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

from .terminal import build_gui_env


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


def open_webapp(url: str, *, profile_directory: str = "", browser_fallback: bool = True) -> str:
    """Open URL as a frameless webapp window (--app=), falling back cleanly to default browser."""
    browser = find_chromium_browser()
    if browser:
        cmd = [browser]
        if profile_directory.strip():
            cmd.append(f"--profile-directory={profile_directory.strip()}")
        cmd.append(f"--app={url}")
        subprocess.Popen(
            cmd,
            env=build_gui_env(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return Path(browser).name
    if browser_fallback:
        webbrowser.open(url)
        return "webbrowser"
    raise RuntimeError("No Chromium/Brave/Edge browser found.")
