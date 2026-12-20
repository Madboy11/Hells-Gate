# Getting Started & Cross-Platform Install

Hell'sGate (`hellsgate`) runs purely on **Python `>=3.11`** — no Node.js runtime, Webpack/Vite build step, or third-party PyPI runtime dependencies are required.

---

## 1. 1-Command Auto-Setup (Recommended)

Never worry about missing Python `>= 3.11`, `uv`, `git`, `PATH`, or remembering to start a separate daemon:

```bash
# Linux & macOS (auto-installs uv, Python 3.12 if <3.11, PATH, skills, daemon & opens studio)
curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash
```

```powershell
# Windows 10 & 11 PowerShell 5.1+ / 7+
irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex
```

From a local repo checkout or offline wheel: `./scripts/install.sh` (or `./scripts/install.sh --from ./hellgate-0.2.0-py3-none-any.whl`). Installers confirm [`TERMS.md`](https://github.com/Madboy11/Hells-Gate/blob/main/TERMS.md) (anonymous zero-PII crash reporting + Apache-2.0 attribution); pass `--accept-terms` (`install.sh`) / `-AcceptTerms` (`install.ps1`) or `HELLGATE_ACCEPT_TERMS=1` for automated CI runs. Also supports `--with-agy-manager`, `--no-agy-manager`, `--no-open`, `--no-service`, `--host`, and `--port`.

---

## 2. Manual Installation & Prerequisites

If installing manually instead of using `scripts/install.sh` / `scripts/install.ps1`:

- **Python `3.11+`:** `python3 --version` (Linux/macOS) or `python --version` (Windows)
- **Git:** `git --version` (or install from a `.whl` / tarball)
- *Recommended:* [`uv`](https://docs.astral.sh/uv/) or `pipx` for clean isolated CLI installation
- *Recommended:* **Brave**, **Google Chrome**, **Chromium**, or **Microsoft Edge** for frameless `--app=` desktop windows (falls back to your default OS browser if absent)

```bash
# Recommended: uv
uv tool install git+https://github.com/Madboy11/Hells-Gate.git

# Over SSH
uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git

# Or with pipx
pipx install git+https://github.com/Madboy11/Hells-Gate.git

# Or from a local clone / offline wheel (.whl)
git clone https://github.com/Madboy11/Hells-Gate.git && cd Hells-Gate && python3 -m pip install .
uv tool install hellgate          # Recommended PyPI package (zero runtime deps)
pipx install hellgate              # Isolated pipx CLI
python3 -m pip install hellgate    # Standard pip
uv tool install hellgate-0.2.0-py3-none-any.whl
```

Verify your environment immediately:

```bash
hellsgate doctor
hellsgate doctor --json
```

*(Note: Manual `uv`/`pip`/`pipx` users don't even have to remember `install-service` — `hellsgate open` and `hellsgate toggle` automatically install and start the user background daemon if `/api/health` is unreachable! Backward-compatible `hellgate` alias also works.)*

---

## 3. OS Background Service & Hotkey Setup

Running `hellsgate install-service` installs the persistent user daemon on `http://127.0.0.1:8765/` and automatically syncs all **7 bundled AI agent skills** (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`) into detected agent folders (`~/.agents/skills`, `~/.gemini/config/skills`, `~/.claude/skills`, `~/.codex/skills`, `~/.config/opencode/skills`).

### Linux (`systemd --user` + Hyprland `Alt+Space`)
```bash
hellsgate install-service          # Writes ~/.config/systemd/user/hellgate.service (KillMode=process)
hellsgate open                     # Opens standalone Chromium/Brave/Edge webapp window
systemctl --user status hellgate.service
journalctl --user -u hellgate.service -f
```
- **Single-Instance Toggle Hotkey (`Alt+Space`):**
  - Standard `hyprland.conf`: `bind = ALT, SPACE, exec, ~/.local/bin/hellsgate toggle`
  - Hyprland Lua (`hyprland.lua`): `hl.bind("ALT", "SPACE", "exec", "~/.local/bin/hellsgate toggle")`
  - On Hyprland, `hellsgate toggle` hides active `127.0.0.1:8765` `--app=` windows into `special:hellsgate` when open and restores/focuses them on repeat press. Other desktops (niri, Sway, GNOME, KDE) can bind `Alt+Space` to `hellsgate toggle`.
- **Supported Terminals:** `kitty`, `ghostty`, `alacritty`, `wezterm`, `foot`, `gnome-terminal`, `konsole`, `xfce4-terminal`, `xterm`, or `$TERMINAL` (launched in isolated `systemd-run --user --scope` cgroups so daemon restarts never kill active CLI terminals).
- **Secrets:** Uses unlocked D-Bus Secret Service (`secret-tool`), falling back safely to `0600` owner-only `secrets.json` on headless machines.

### macOS (`LaunchAgent`)
```bash
hellsgate install-service          # Installs ~/Library/LaunchAgents/io.madboy.hellgate.plist
hellsgate open
hellsgate toggle
```
- **Terminals:** **iTerm2** or **Terminal.app** via AppleScript (`osascript`).
- **Secrets:** Native **macOS Keychain** (`security add-generic-password` / `find-generic-password`).
- **Storage:** `~/Library/Application Support/HellGate` and `~/Library/Caches/HellGate`.

### Windows 10 & 11 (Startup App, Start Menu & `Ctrl+Alt+Shift+G` Hotkey)
```powershell
hellsgate install-service          # Adds Startup app, Start Menu/Desktop shortcuts & hotkey via pythonw.exe
hellsgate install-service --hotkey Ctrl+Alt+G --no-open-on-logon
```
- Appears directly in **Task Manager -> Startup apps** and **Windows Settings -> Apps -> Startup** as **`Hell'sGate`** (removes any legacy hidden `HellGateDashboard` Scheduled Task). Turn off **Open dashboard window on Windows logon** in **Settings** (or pass `--no-open-on-logon` / `-NoOpenOnLogon`) for silent server-only startup.
- Press **`Ctrl+Alt+Shift+G`** (default; avoids Windows' reserved **`Alt+Space`** System Menu and international `AltGr` keys) or search **`Hell'sGate`** in the Start Menu to toggle the single-instance window without opening a terminal. Pass `--hotkey none` or edit **Settings -> Windows global toggle hotkey** to customize or disable.
- If PowerShell cannot find `hellsgate`, run `uv tool update-shell`, verify `%USERPROFILE%\.local\bin` or Python's `Scripts\` folder is on User `PATH`, or invoke `python -m hellgate ...`.
- **Terminals:** **Windows Terminal (`wt.exe`)**, **PowerShell 7 (`pwsh.exe`)**, **Windows PowerShell**, or `cmd.exe`.
- **Secrets:** PowerShell **DPAPI CurrentUser** (`ProtectedData`) stored in `%LOCALAPPDATA%\HellGate\secrets.dpapi.json`.

---

## 4. Clean First-Run Walkthrough (All 8 Rooms)

Fresh installations ship cleanly with **zero hardcoded personal tracks**:

1. **Interactive Guide Across All 8 Tabs:** Click **Guide** in the top header on any tab (`Overview`, `Study Hub`, `Routine & Habits`, `Notes & Inbox`, `Commands`, `Agents & Keys`, `Plugins & Store`, `Settings`) for 3-step live progress tracking and UI target spotlighting.
2. **Study Hub (`#study`):** Click **Drop syllabus** (or **Fill sample syllabus**) and parse offline with **Local parse** (0 tokens) or route through your connected CLI/API key. Progress toggles stay synced two-way with Markdown checklists.
3. **Command & Terminal Help Center (`#commands`):** Auto-filters to your host OS (`#cmd-os-select` -> `auto`) across `276` everyday commands and `144` multi-stage Package & Desktop App Playbooks (click any package card to expand inline or open its dedicated detail page).
4. **Agents & Keys (`#agents`):** Only CLIs genuinely detected on your machine (`agy`, `opencode`, `claude`, `codex`, plus custom CLIs) connect. Add parallel isolated profiles via **`+ Add & sign in account`**, toggle **Share main history**, enable **AGY Auto-Failover & Reset Reclaim** when `agy-cli-manager` is present, or save API keys in your OS keychain and map the 7-slot **Task Routing Matrix**.
5. **Plugins & Store (`#plugins`):** Click **Plugins & Store** under **Foundry** in the sidebar to install **`desktop-accent-theme`** (syncing your GTK4/Matugen/Waybar/Hyprland/macOS/Windows accent color with WCAG contrast clamping) or browse curated packs and **`+ Add plugin`**.

---

## 5. Migrating, Upgrading & Uninstalling

```bash
# Import legacy gate-studio progress, schedules & Obsidian vaults idempotently
hellsgate migrate --obsidian-root "/path/to/Obsidian Vault"

# Upgrade and restart background service
uv tool install --force git+https://github.com/Madboy11/Hells-Gate.git
hellsgate install-service

# Uninstall daemon & CLI (preserves your SQLite DB, schedules, notes & plugins)
hellsgate uninstall-service
uv tool uninstall hellgate
```

Full reference details: [`docs/installation.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/installation.md) · Next read: [Docs, API & Architecture](https://github.com/Madboy11/Hells-Gate/wiki/Docs-and-Architecture)
