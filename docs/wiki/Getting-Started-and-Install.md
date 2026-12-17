# Getting Started & Cross-Platform Install

Hell'sGate requires **only Python `>=3.11`** — no Node bundler step or third-party PyPI runtime dependencies are needed.

---

## 1. Install CLI & Service

### Linux (Arch / CachyOS / Ubuntu / Fedora)
```bash
uv tool install git+https://github.com/Madboy11/Hells-Gate.git
# Or with pipx: pipx install git+https://github.com/Madboy11/Hells-Gate.git

hellgate doctor
hellgate install-service        # systemd --user service + syncs 7 bundled AI skills
hellgate open                   # Opens Chromium/Brave/Edge standalone webapp window
```

Optional Hyprland single-instance minimize/restore hotkey (`~/.config/hypr/hyprland.conf`):
```ini
bind = ALT, space, exec, hellgate toggle
```

### macOS (Apple Silicon & Intel)
```bash
uv tool install git+https://github.com/Madboy11/Hells-Gate.git
hellgate doctor
hellgate install-service        # LaunchAgent io.madboy.hellgate.plist + skills sync
hellgate open
```

### Windows (10 & 11 — PowerShell)
```powershell
uv tool install git+https://github.com/Madboy11/Hells-Gate.git
hellgate doctor
hellgate install-service        # Scheduled Task via pythonw.exe + skills sync
hellgate open
```

Full OS flags, SSH/private wheel sharing, and upgrades live in [`docs/installation.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/installation.md).

---

## 2. Clean First-Run Interactive Tour

New installations start with:
- Clean **Study Hub** (zero preloaded study tracks — click **Drop syllabus** or **Fill sample syllabus** to create your first structured roadmap cleanly).
- Auto-detected **installed CLIs only** (`agy`, `opencode`, `claude`, `codex`) — uninstalled CLIs remain cleanly disabled until present on `PATH`.
- **Interactive Guide** across all 7 workspace rooms (`Overview`, `Study Hub`, `Routine`, `Notes`, `Commands`, `Agents`, `Settings`) with live progress bars, target spotlighting, manual step checks, and cross-room navigation.

Next read: [Docs & Architecture Map](https://github.com/Madboy11/Hells-Gate/wiki/Docs-and-Architecture)
