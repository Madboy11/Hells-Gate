# Installation & Cross-Platform Setup

Complete instructions to bootstrap, configure, upgrade, and remove Hell'sGate on **Linux**, **macOS**, and **Windows**.

## 1-Command Auto-Setup (Recommended)

New users and fresh OS user accounts do **not** need to pre-install Python `>= 3.11`, `uv`, or `git`, nor run a second command to register the daemon. The cross-platform installers handle everything automatically:

- **Linux & macOS (`scripts/install.sh`):**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash
  ```
- **Windows PowerShell 5.1+ / 7+ (`scripts/install.ps1`):**
  ```powershell
  irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex
  ```

### What the Bootstrapper Automates
1. **Installs `uv`** automatically if missing (`astral.sh/uv/install.sh` or `install.ps1`).
2. **Installs managed Python `3.12`** via `uv python install 3.12` whenever system Python is missing or `< 3.11` (zero `sudo` required).
3. **Configures `PATH`** cleanly in `~/.profile` / `~/.bashrc` / `~/.zshrc` / `~/.config/fish/config.fish` (or Windows User `PATH`) so `hellsgate` (and compatibility alias `hellgate`) work in new shells immediately.
4. **Installs `hellsgate`** cleanly via `uv tool install --force` (with automatic GitHub archive fallback via `curl`/PowerShell if `git` isn't installed), plus `agy-cli-manager` if `agy` is detected or `--with-agy-manager` (`-WithAgyManager`) is passed.
5. **Registers & starts the OS daemon** (`hellsgate install-service`), waits for `GET /api/health` -> HTTP `200`, syncs all 7 bundled AI skills (`hellsgate skills install`), checks optional OS extras (`secret-tool`, Chromium/Brave/Chrome/Edge), and opens the dashboard (`--no-open` / `-NoOpen` to skip).

**Installer options (`scripts/install.sh` / `scripts/install.ps1`):**
- `--from <source>` / `-From <source>`: install from a local repo checkout, `.whl`, `.tar.gz`, or git URL (auto-detects `.` if run inside a repo folder).
- `--with-agy-manager` / `--no-agy-manager` (`-WithAgyManager` / `-NoAgyManager`)
- `--no-service` / `-NoService`, `--no-open` / `-NoOpen`, `--host <addr>` / `-BindHost <addr>`, `--port <port>` / `-Port <port>`

---

## Manual Prerequisites (When Not Using the Auto-Installer)

- **Python 3.11 or newer** (`python3 --version` on Linux/macOS, `python --version` on Windows)
- **Git** (`git --version`)
- *Optional (recommended):* [`uv`](https://docs.astral.sh/uv/) or [`pipx`](https://pipx.pypa.io/) for isolated global CLI installation
- *Optional (recommended):* Chromium-based browser (**Brave**, **Google Chrome**, **Chromium**, or **Microsoft Edge**) for frameless `--app=` webapp windows (falls back automatically to your default OS browser if missing)

> **Terms & Conditions During Install:** Both `scripts/install.sh` and `scripts/install.ps1` confirm [`TERMS.md`](../TERMS.md) (anonymous zero-PII crash reporting + Apache-2.0 attribution). For automated CI/unattended runs, pass `--accept-terms` (`install.sh`), `-AcceptTerms` (`install.ps1`), or `HELLGATE_ACCEPT_TERMS=1`. Manual `uv`/`pip` installs display a one-time Terms prompt on first dashboard open (or run `hellsgate terms accept`).

> **Offline or Airgapped Install:** Build a portable wheel (`python -m build`) and install `dist/hellgate-0.2.2-py3-none-any.whl` via `./scripts/install.sh --from ./hellgate-0.2.2-py3-none-any.whl` or `uv tool install`. See [`docs/GITHUB_SETUP.md`](GITHUB_SETUP.md).

---

## Manual Package Installation (All OSes)

*(Note: Even when installed manually via `uv`, `pipx`, or `pip`, running **`hellsgate open`** or **`hellsgate toggle`** automatically starts the background daemon if it isn't running yet!)*

### Using `uv` (Recommended — PyPI)

```bash
# Latest official PyPI release (zero runtime dependencies)
uv tool install hellgate

# Direct from GitHub HTTPS / SSH
uv tool install git+https://github.com/Madboy11/Hells-Gate.git
uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git

# From an offline built wheel
uv tool install hellgate-0.2.2-py3-none-any.whl
```

### Using `pipx` or `pip`

```bash
pipx install hellgate
python3 -m pip install hellgate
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
hellsgate doctor
```

---

## OS-Specific Setup

### Linux

1. **Install & start the `systemd --user` background service:**

   ```bash
   hellsgate install-service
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
     On Hyprland, `hellsgate toggle` detects existing `127.0.0.1:8765` `--app=` windows, minimizes them into `special:hellsgate` when active (handing focus cleanly to the previous window), and restores/focuses them on repeat press.
   - **Other DEs (niri, GNOME, KDE, Sway):** Bind `Alt + Space` (or any free hotkey) to `~/.local/bin/hellsgate toggle`.

4. **Supported Linux Terminal Emulators:**
   `kitty`, `ghostty`, `alacritty`, `wezterm`, `foot`, `gnome-terminal`, `konsole`, `xfce4-terminal`, `xterm`, or your `$TERMINAL` env var. Interactive launches run inside independent `systemd-run --user --scope --quiet --collect` cgroups with Wayland/X11 GUI environment preserved cleanly.

5. **Optional Keyring Support (`secret-tool`):**
   Ensure `libsecret` / `secret-tool` and an unlocked D-Bus Secret Service (such as GNOME Keyring / `gnome-keyring-daemon`) are available for native OS keyring storage. Without D-Bus Secret Service (e.g., headless SSH), Hell'sGate falls back safely to `0600` owner-only `secrets.json`.

---

### macOS

1. **Install & start the `LaunchAgent` background service:**

   ```bash
   hellsgate install-service
   ```

   Creates `~/Library/LaunchAgents/io.madboy.hellgate.plist`, starts Hell'sGate automatically on login via `launchctl`, and binds `http://127.0.0.1:8765/`.

2. **Open or toggle standalone webapp:**

   ```bash
   hellsgate open
   # Or focus/minimize toggle:
   hellsgate toggle
   ```

3. **Terminal & Keychain Integration:**
   - **Terminals:** Uses **iTerm2** or **Terminal.app** via AppleScript (`osascript`) with safe single-quoted path escaping.
   - **Secrets:** Uses native **macOS Keychain** (`security add-generic-password` / `find-generic-password` / `delete-generic-password`).
   - **Data paths:** `~/Library/Application Support/HellGate` and `~/Library/Caches/HellGate`.

---

### Windows

1. **Startup App, Start Menu & Desktop Shortcuts (no terminal required):**

   ```powershell
   hellsgate install-service
   ```

   Pass optional flags if you want to customize Windows integration:
   ```powershell
   hellsgate install-service --hotkey Ctrl+Alt+G --no-open-on-logon --no-desktop-shortcut
   ```

   - Registers **`Hell'sGate.lnk`** inside **Windows Startup apps** (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Hell'sGate.lnk`) so it appears cleanly inside **Task Manager -> Startup apps** and **Windows Settings -> Apps -> Startup** and opens the dashboard on logon without a console window (uses `pythonw.exe` + `hellsgate.ico`). Turn off **Open dashboard window on Windows logon** in **Settings** (or pass `--no-open-on-logon` / `-NoOpenOnLogon`) for silent server-only startup.
   - Creates a **Start Menu shortcut** (`Press Win -> search Hell'sGate`, pinnable to Start/Taskbar) and **Desktop shortcut** (`--no-desktop-shortcut` / `-NoDesktopShortcut` to skip) running single-instance `hellsgate toggle --no-install-service`.
   - Removes any legacy hidden `HellGateDashboard` Scheduled Task automatically so there are never duplicate autostart entries.

2. **Global Toggle Hotkey (`Ctrl+Alt+Shift+G` — avoids `Alt+Space`):**
   - Windows reserves **`Alt+Space`** for the active window's **System Menu** (and tools like PowerToys Run / Copilot also bind it).
   - Hell'sGate binds its Start Menu shortcut to **`Ctrl+Alt+Shift+G`** by default (also avoids international `AltGr`, VS Code, and browser shortcuts). Pressing it toggles the single-instance Hell'sGate window (focus/restore when hidden, minimize when active, launch if closed).
   - Customize it in **Settings -> Windows global toggle hotkey**, or via `hellsgate install-service --hotkey Ctrl+Alt+G` (`--hotkey none` to disable).

3. **PATH Check (for manual CLI use):**
   If PowerShell says `'hellsgate' is not recognized`, verify Python's `Scripts\` folder (`%LOCALAPPDATA%\Programs\Python\Python3xx\Scripts` or `%USERPROFILE%\.local\bin` for `uv`) is on your User `PATH`, or invoke `python -m hellgate ...`.

4. **Terminals & Secrets on Windows:**
   - **Terminals:** Prefers **Windows Terminal (`wt.exe`)**, then **PowerShell 7 (`pwsh.exe`)**, **Windows PowerShell (`powershell.exe`)**, or `cmd.exe`.
   - **Secrets:** Uses PowerShell **DPAPI CurrentUser** (`ProtectedData`) stored inside `%LOCALAPPDATA%\HellGate\secrets.dpapi.json`.

---

## Migrating Existing Setup (Linux `gate-studio` & Obsidian Vaults)

If migrating from prior local `gate-studio` + 5 Obsidian Vault directories:

```bash
hellsgate migrate --obsidian-root "/path/to/Obsidian Vault"
```

This idempotently imports existing `syllabus-progress.json`, `schedule-store.json`, default workspaces (`Study`, `Projects`, `Personal`, `Lampitex`, `Agent-Memory`), and legacy keys without overwriting newer edits.

---

## Upgrading & Uninstalling

### Automatic Startup Updates & Manual Upgrade

Hell'sGate checks for updates automatically in the background on startup (configurable in **Settings** via **Check & install updates automatically on startup** and **Update channel**: `stable` for PyPI/GitHub Releases, `main` for GitHub `main` installs). Editable git checkouts and `--root` sandboxes are always skipped. On **Windows**, updates run through a detached PowerShell helper that stops running `pythonw.exe` / `hellsgate.exe` processes first so `uv tool install --force` never hits `Access is denied (os error 5)`.

```bash
# Check or apply updates via CLI:
hellsgate update --check
hellsgate update

# Manual uv / pipx upgrade:
uv tool install --force git+https://github.com/Madboy11/Hells-Gate.git
pipx upgrade hellgate

# Re-register and restart background service after manual upgrade:
hellsgate install-service
```

> **Windows `os error 5` / `Access is denied` tip:** `scripts/install.ps1` now automatically stops lingering `HellGateDashboard` / `pythonw.exe` / `hellsgate.exe` processes and retries up to 3 times before replacing `uv\tools\hellgate\Scripts`. If upgrading from an older script where `pythonw.exe` is still locked, stop `pythonw.exe` / `hellsgate.exe` first (or close any open Hell'sGate window) and re-run `scripts/install.ps1`.

### Uninstall Completely

```bash
# 1. Stop and remove the OS background daemon
hellsgate uninstall-service

# 2. Remove the Python tool / package
uv tool uninstall hellgate      # or: pipx uninstall hellgate / pip uninstall hellgate
```

*(User SQLite databases, schedules, and saved Markdown notes under your OS data directory are intentionally preserved on uninstall unless you remove those folders manually; see [`docs/structure.md`](structure.md#cross-platform-storage-locations).)*
