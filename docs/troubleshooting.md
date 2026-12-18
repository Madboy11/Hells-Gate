# Troubleshooting & Diagnostics Playbook

Most runtime questions can be diagnosed in seconds using `hellsgate doctor` and the checks below.

---

## 1. Run `hellsgate doctor` First

```bash
hellsgate doctor --json
```

Verify that:
- `database` exists and `ok: true`,
- `browser_webapp` detects Chrome/Brave/Edge/Chromium cleanly (or falls back to default browser),
- `terminal` detects your terminal emulator (`kitty`, `wt.exe`, `Terminal.app`, etc.),
- `connected_platforms` lists every CLI you expect as `ok`.

---

## 2. Missing CLI (`claude` / `codex` / `agy` shows "Not installed on this system")

Hell'sGate strictly blocks connecting binaries that do not resolve on disk.
- Check where the executable lives (`which claude` on Linux/macOS, `where.exe claude` on Windows).
- Either add its folder (e.g., `~/.local/bin`, `~/.npm-global/bin`) to `PATH` or paste the exact full executable path into **Path to executable -> Check path** under **Not installed on this system**.

---

## 3. Isolated `agy` Login Fails with Keyring Socket Error

On Linux, headless or isolated `HOME` invocations of `agy login` fail if D-Bus attempts to contact an unavailable keyring socket (`/tmp/agy-cli-manager-isolated-no-keyring`).

Hell'sGate handles this automatically inside **Agents & Keys -> `+ Add & sign in account` -> Interactive Browser / CLI Sign-In** and `hellsgate agent auth agy <name>` by injecting `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` cleanly into the auth process. If authenticating manually in a terminal, export `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` before running login.

---

## 4. `Share main history` Says an Active Parallel Session Is Running

`agy-cli-manager share-history --apply` safeguards database integrity by refusing to create or remove `conversations/` symlinks while a parallel `agy` process is open.

1. Check **Overview -> Active / running agent sessions** (or `agy-cli-manager list`).
2. Save your work and close active parallel `agy` terminal sessions.
3. Click **`Share main history`** on the Antigravity card (or toggle it in **Settings** / run `hellsgate agent share-history --enable`).

---

## 5. `hellsgate` Command Not Found on Windows After `pip install`

If Windows installs Python packages into the user site `Scripts` folder and it isn't on `PATH`:
- Use `uv tool install ...` (and run `uv tool update-shell`), or
- Invoke `python -m hellgate doctor` / `python -m hellgate install-service`, or
- Add `%APPDATA%\Python\Python3xx\Scripts` (or `%LOCALAPPDATA%\Programs\Python\Python3xx\Scripts`) to your Windows User `PATH`.

---

## 6. Port `8765` Already in Use / Reloading After Update

Change port cleanly in **Settings -> Bind port (requires restart)**, via `--port 8766`, or restart an existing background daemon:

```bash
# Linux
systemctl --user restart hellgate.service

# macOS / Windows / General
hellsgate install-service
```

---

## 7. `hellsgate toggle` Opens a New Window Instead of Minimizing (Hyprland)

- Ensure your keybind invokes `hellsgate toggle` (or compatibility alias `hellgate toggle`), not `hellsgate open`.
- Confirm `hyprctl` is installed and accessible in your user session environment (`hellsgate doctor`).
- Toggle detection matches `--app=http://127.0.0.1:8765/` windows by class/title/URL.

---

## 8. Browser "Restore pages?" or "Can't update Brave" Popup on Webapp Launch

Hell'sGate isolates standalone `--app=` launches by default into `<data_dir>/webapp-profile` (`webappIsolatedProfile: true` in **Settings**) rather than your personal Chromium `Profile 1`, clears stale `"exit_type": "Crashed"` / session-restore flags automatically before opening, and passes `--hide-crash-restore-bubble`, `--disable-session-crashed-bubble`, and `--simulate-outdated-no-au`.

- Keep **Isolate dashboard browser profile (recommended)** enabled in **Settings** so clicking **Restore** in your regular browser never reopens old dashboard or media windows.
- If Brave still displays `"Can't update Brave"` in your *regular* browsing windows on Arch Linux, update `brave-bin` (`yay -S brave-bin`) so the main browser binary isn't beyond Chromium's build-age window.

---

## 9. Privacy-Safe Crash Inspection & Automatic GitHub Reporting

Once [`TERMS.md`](../TERMS.md) is accepted during installation (or first launch), Hell'sGate captures unhandled HTTP, frontend, CLI, and thread exceptions locally and submits zero-PII traces automatically via the built-in Cloudflare Worker relay (`https://hellsgate-crash-relay.vanshgamer1101.workers.dev`), `GITHUB_TOKEN`/`GH_TOKEN`, or authenticated `gh` CLI (duplicate issues auto-close via `.github/workflows/crash-dedup.yml`):

1. Open **Settings -> Support, sanitized crash reports & GitHub feedback** (or click **`Feedback & crash log`** in the bottom-left sidebar) to inspect delivery status, click **Sync pending to GitHub**, or toggle capture/auto-submit off anytime.
2. In terminal, run `hellsgate report list`, `hellsgate report preview --kind bug --title "Short summary"`, `hellsgate report submit`, or `hellsgate report clear`.
3. Every report automatically replaces home paths (`~`), OS usernames (`<user>`), hostnames (`<host>`), emails (`<redacted-email>`), query secrets (`<redacted>`), and API keys / Bearer tokens (`<redacted-secret>`).
4. Set `HELLGATE_DISABLE_AUTO_CRASH_SUBMIT=1` to disable automatic background submission completely via environment variable.
