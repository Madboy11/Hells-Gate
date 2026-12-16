# Cross-Platform OS Spec — HellGate

## 1. Config, Data & State Directories
- **Windows:** Config & Data under `%APPDATA%\HellGate` / `%LOCALAPPDATA%\HellGate` (respecting `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`).
- **macOS:** Config & Data under `~/Library/Application Support/HellGate`.
- **Linux / BSD:** `${XDG_CONFIG_HOME:-~/.config}/hellgate` and `${XDG_DATA_HOME:-~/.local/share}/hellgate`.

## 2. Secret Storage (`secrets.py`)
1. **Linux:** `secret-tool` when `DBUS_SESSION_BUS_ADDRESS` is available, plus `0600` protected `secrets.json` fallback.
2. **macOS:** `security add-generic-password` / `find-generic-password` Keychain CLI, plus `0600` fallback.
3. **Windows:** PowerShell DPAPI (`ConvertFrom-SecureString` / `ProtectedData` CurrentUser) encrypted store in `%LOCALAPPDATA%\HellGate\secrets.dpapi.json` with `0600`-equivalent user-only ACL fallback.

## 3. Terminal & Webapp Launchers
- **Webapp (`--app=`):** Detects Chrome / Brave / Edge / Chromium across Win/Mac/Linux (`--profile-directory` optional), falling back to `webbrowser.open()`.
- **Terminal:** Linux (`kitty`, `wezterm`, `alacritty`, `ghostty`, `gnome-terminal`, `konsole`, `xterm`), macOS (`osascript` Terminal.app / iTerm2), Windows (`wt.exe`, `pwsh`, `powershell`, `cmd`).

## 4. Background Services (`service.py`)
- **Linux:** `~/.config/systemd/user/hellgate.service` (`systemctl --user enable --now hellgate.service`)
- **macOS:** `~/Library/LaunchAgents/io.madboy.hellgate.plist` (`launchctl load -w`)
- **Windows:** Per-user Scheduled Task (`schtasks` / Startup `.vbs` or `pythonw` wrapper)
