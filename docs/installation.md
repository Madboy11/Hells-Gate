# Installation & Cross-Platform Setup

Complete step-by-step instructions to install, run, toggle, upgrade, and remove Hell'sGate on **Linux**, **macOS**, and **Windows**.

## Prerequisites

- **Python 3.11 or newer** (`python3 --version` on Linux/macOS, `python --version` on Windows)
- **Git** (`git --version`)
- *Optional (recommended):* [`uv`](https://docs.astral.sh/uv/) or [`pipx`](https://pipx.pypa.io/) for isolated global CLI installation
- *Optional (recommended):* Chromium-based browser (**Brave**, **Google Chrome**, **Chromium**, or **Microsoft Edge**) for frameless `--app=` webapp windows (falls back automatically to your default OS browser if missing)

> **Installing from a Private Repo or Airgapped Machine:** While `Madboy11/Hells-Gate` is private on GitHub, either configure SSH keys / GitHub HTTPS credentials or build a portable wheel on an authorized machine (`python -m build`) and install `dist/hellgate-0.1.0-py3-none-any.whl`. See [`docs/GITHUB_SETUP.md`](GITHUB_SETUP.md).

---

## Package Installation (All OSes)

### Using `uv` (Recommended)

```bash
# Public HTTPS or authenticated GitHub HTTPS
uv tool install git+https://github.com/Madboy11/Hells-Gate.git

# Over SSH
uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git

# From an offline built wheel
uv tool install hellgate-0.1.0-py3-none-any.whl
```

### Using `pipx`

```bash
pipx install git+https://github.com/Madboy11/Hells-Gate.git
```

### Using Source Clone + `pip`

```bash
git clone https://github.com/Madboy11/Hells-Gate.git
cd Hells-Gate
python3 -m pip install .
```

*(On Windows PowerShell use `python -m pip install .`. Editable contributor install: `python3 -m pip install --no-build-isolation -e .`.)*

Verify installation works:

```bash
hellgate doctor
```

---

## OS-Specific Setup

### Linux

1. **Install & start the `systemd --user` background service:**

   ```bash
   hellgate install-service
   ```

   Writes `~/.config/systemd/user/hellgate.service` with `KillMode=process` (so restarting the daemon never kills spawned interactive agent terminals), enables it, and starts it on `http://127.0.0.1:8765/`.

2. **Check status & logs:**

   ```bash
   systemctl --user status hellgate.service
   journalctl --user -u hellgate.service -f
   ```

3. **Global Single-Instance Hotkey (`Alt + Space`):**
   - **Hyprland (`hyprland.lua` / `bindings.conf`):**
     ```lua
     hl.bind("ALT", "SPACE", "exec", "~/.local/bin/hellsgate toggle")
     ```
     Or in standard `hyprland.conf`:
     ```ini
     bind = ALT, SPACE, exec, ~/.local/bin/hellsgate toggle
     ```
     On Hyprland, `hellgate toggle` detects existing `127.0.0.1:8765` `--app=` windows, minimizes them into `special:hellsgate` when active (handing focus cleanly to the previous window), and restores/focuses them on repeat press.
   - **Other DEs (niri, GNOME, KDE, Sway):** Bind `Alt + Space` (or any free hotkey) to `~/.local/bin/hellsgate toggle`.

4. **Supported Linux Terminal Emulators:**
   `kitty`, `ghostty`, `alacritty`, `wezterm`, `foot`, `gnome-terminal`, `konsole`, `xfce4-terminal`, `xterm`, or your `$TERMINAL` env var. Interactive launches run inside independent `systemd-run --user --scope --quiet --collect` cgroups with Wayland/X11 GUI environment preserved cleanly.

5. **Optional Keyring Support (`secret-tool`):**
   Ensure `libsecret` / `secret-tool` and an unlocked D-Bus Secret Service (such as GNOME Keyring / `gnome-keyring-daemon`) are available for native OS keyring storage. Without D-Bus Secret Service (e.g., headless SSH), Hell'sGate falls back safely to `0600` owner-only `secrets.json`.

---

### macOS

1. **Install & start the `LaunchAgent` background service:**

   ```bash
   hellgate install-service
   ```

   Creates `~/Library/LaunchAgents/io.madboy.hellgate.plist`, starts Hell'sGate automatically on login via `launchctl`, and binds `http://127.0.0.1:8765/`.

2. **Open or toggle standalone webapp:**

   ```bash
   hellgate open
   # Or focus/minimize toggle:
   hellgate toggle
   ```

3. **Terminal & Keychain Integration:**
   - **Terminals:** Uses **iTerm2** or **Terminal.app** via AppleScript (`osascript`) with safe single-quoted path escaping.
   - **Secrets:** Uses native **macOS Keychain** (`security add-generic-password` / `find-generic-password` / `delete-generic-password`).
   - **Data paths:** `~/Library/Application Support/HellGate` and `~/Library/Caches/HellGate`.

---

### Windows

1. **PATH Check:**
   If PowerShell says `'hellgate' is not recognized`, verify Python's `Scripts\` folder (`%LOCALAPPDATA%\Programs\Python\Python3xx\Scripts` or `%USERPROFILE%\.local\bin` for `uv`) is on your User `PATH`, or invoke `python -m hellgate ...`.

2. **Install & start the Windows logon task:**

   ```powershell
   hellgate install-service
   ```

   Registers a per-user Scheduled Task named `HellGateDashboard` executing via `pythonw.exe` cleanly at logon without opening a console window.

3. **Open dashboard:**

   ```powershell
   hellgate open
   ```

   Detects Microsoft Edge, Chrome, or Brave for `--app=http://127.0.0.1:8765/` mode.

4. **Terminals & Secrets on Windows:**
   - **Terminals:** Prefers **Windows Terminal (`wt.exe`)**, then **PowerShell 7 (`pwsh.exe`)**, **Windows PowerShell (`powershell.exe`)**, or `cmd.exe`.
   - **Secrets:** Uses PowerShell **DPAPI CurrentUser** (`ProtectedData`) stored inside `%LOCALAPPDATA%\HellGate\secrets.dpapi.json`.

---

## Migrating Existing Setup (Linux `gate-studio` & Obsidian Vaults)

If migrating from prior local `gate-studio` + 5 Obsidian Vault directories:

```bash
hellgate migrate --obsidian-root "/path/to/Obsidian Vault"
```

This idempotently imports existing `syllabus-progress.json`, `schedule-store.json`, default workspaces (`Study`, `Projects`, `Personal`, `Lampitex`, `Agent-Memory`), and legacy keys without overwriting newer edits.

---

## Upgrading & Uninstalling

### Upgrade

```bash
# uv install:
uv tool install --force git+https://github.com/Madboy11/Hells-Gate.git

# pipx install:
pipx upgrade hellgate

# Re-register and restart background service after upgrade:
hellgate install-service
```

### Uninstall Completely

```bash
# 1. Stop and remove the OS background daemon
hellgate uninstall-service

# 2. Remove the Python tool / package
uv tool uninstall hellgate      # or: pipx uninstall hellgate / pip uninstall hellgate
```

*(User SQLite databases, schedules, and saved Markdown notes under your OS data directory are intentionally preserved on uninstall unless you remove those folders manually; see [`docs/structure.md`](structure.md#cross-platform-storage-locations).)*
