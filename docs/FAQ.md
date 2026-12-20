# Hell'sGate Frequently Asked Questions (FAQ)

Answers to the most common questions about installing, securing, customizing, orchestrating AI CLIs, and building plugins for **Hell'sGate** (`hellsgate`).

---

## 1. General, Installation & Architecture

### What is Hell'sGate?
Hell'sGate (`hellsgate`) is a local-first Python `>=3.11` personal command studio running on your loopback interface (`http://127.0.0.1:8765/`) with zero external PyPI runtime dependencies. It combines 8 rooms across **Threshold** (`Overview`, `Study Hub`, `Routine & Habits`) and **Foundry** (`Notes & Inbox`, `Commands`, `Agents & Keys`, `Plugins & Store`, `Settings`).

### Do I need to install Python 3.11+, `uv`, or start a background server separately?
No. The one-command bootstrap scripts handle everything automatically:
- **Linux & macOS:** `curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash`
- **Windows (PowerShell):** `irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex`

If `uv` or Python `>=3.11` is missing, the installer installs `uv`, fetches managed Python `3.12`, adds user `PATH`, registers your OS startup integration (`systemd --user`, `LaunchAgent`, or Windows Startup app + Start Menu/Desktop shortcuts with `Ctrl+Alt+Shift+G` hotkey), syncs the 7 bundled AI skills, waits for `/api/health`, and launches the dashboard. Even on manual `uv tool install` or `pip install`, running `hellsgate open` or `hellsgate toggle` auto-starts the background daemon transparently.

### Why is the command `hellsgate` (and does `hellgate` still work)?
The primary command across documentation, Wiki, website, installers, and CLI help (`prog="hellsgate"`) matches the project name **Hell'sGate**. The legacy `hellgate` entry point remains installed as a full compatibility alias so existing scripts and keybindings keep working.

### Does Hell'sGate upload my private notes or API keys (and how do automatic crash reports work)?
Your **vault notes, commands, prompts, and API keys** never leave your machine unless you explicitly configure a cloud AI route — Hell'sGate binds strictly to loopback (`127.0.0.1`), enforces same-origin `Origin` / `Sec-Fetch-Site` checks on mutations, and stores API keys inside your OS keyring (`secret-tool` on Linux, macOS Keychain, Windows DPAPI) with `0600` private fallback.

For **stability telemetry**, Hell'sGate obtains acceptance of [`TERMS.md`](../TERMS.md) during installation (or on first launch for manual `pip`/`uv` installs) and automatically captures **0-PII anonymized crash traces** (`crashCollectionEnabled: true` & `autoSubmitCrashReports: true` by default — both one-click toggleable in **Settings**). Before saving or sending, `telemetry.py` scrubs usernames, home directories (`~`), hostnames, emails, Bearer headers, query secrets, and API keys (`AIza`, `sk-`, `ghp_`). Reports deduplicate locally by stack fingerprint, auto-submit without user interaction via a configured HTTPS crash collector relay (`workers/crash-relay/`), `GITHUB_TOKEN`/`GH_TOKEN`, or authenticated `gh` CLI, and duplicate GitHub issues are automatically consolidated and closed by `.github/workflows/crash-dedup.yml`.

### Which operating systems and Linux compositors are supported?
- **Linux (Wayland & X11):** `systemd --user` service, Brave/Chrome/Chromium/Edge `--app=` standalone mode with `hellsgate toggle` (`Alt+Space` recommended on Hyprland), `kitty` / `ghostty` / `alacritty` / `wezterm` / `foot` / GNOME Terminal / Konsole / `xterm`, plus optional Waybar/Ryoku focus bar sync.
- **macOS (Apple Silicon & Intel):** `LaunchAgent`, Chromium `--app=` with Safari fallback, Terminal.app / iTerm2 via `osascript`, and macOS `security` Keychain.
- **Windows 10 & 11:** Visible **Windows Startup app** (`Task Manager -> Startup apps -> Hell'sGate`), Start Menu & Desktop shortcuts via `pythonw.exe` + `Ctrl+Alt+Shift+G` toggle hotkey (avoiding `Alt+Space`), Edge/Chrome/Brave `--app=`, Windows Terminal (`wt.exe`) / PowerShell / CMD, and DPAPI encryption.

---

## 2. Plugins, Widgets & `Desktop Accent Theme`

### Where do I find, install, and manage plugins?
- **Inside the app:** Open **Foundry -> Plugins & Store** (`#plugins`) in the left sidebar (or click **Open Plugins & Store ->** inside **Settings**).
- **Online before installing:** Browse all curated packs and SDK docs on the [Project Website Plugin Store](https://madboy11.github.io/Hells-Gate/#store) or the [Community Plugins Directory](wiki/Community-Plugins-Directory.md).
- **Via CLI:**
  ```bash
  hellsgate plugin store --refresh
  hellsgate plugin install desktop-accent-theme
  hellsgate plugin enable desktop-accent-theme
  ```

### What is `Hello Hell'sGate` (`hello-hellgate-plugin`), and is it a desktop widget?
`Hello Hell'sGate` (`hello-hellgate-plugin`) is the **official starter/reference plugin** for developers learning the SDK (`examples/hello-hellgate-plugin/`). You do not need to keep it enabled unless you want to inspect how plugins work.
- It contributes 1 cross-OS starter command (**"Quick workspace status check"**: `git status -sb && df -h .`) into the **Commands** tab under the **`Hello Hell'sGate`** category.
- Its `ui:widget` permission renders an **in-app Overview card** inside Hell'sGate (`#overview` -> **Trusted community plugin widgets**), **not** an OS floating desktop widget on your wallpaper or bar. For XSS safety, `ui:widget` accepts strict structured JSON (`stats` and copyable `items`) rendered with pure DOM `textContent` rather than HTML/JS overlays.

### Which plugins come in the official Community Store right now?
Hell'sGate ships `5` curated starter & power-user packs offline-ready in the Store (`registry/community-plugins.json`):
1. **`desktop-accent-theme`** (`ui:theme`, `ui:widget`) — Mirrors your Linux (`GTK 4`, `Matugen`, `GTK 3`, `Waybar`, `Hyprland`, `Pywal`, `GNOME gsettings`), macOS (`AppleAccentColor`), or Windows (`DWM AccentColor`) accent palette with automatic WCAG AA contrast clamping (`Full desktop surfaces` vs `Accent highlight only`).
2. **`hyprland-wayland-pack`** (`commands:contribute`, `ui:widget`) — Live `hyprctl monitors all && hyprctl clients -j`, XDG Desktop Portal Hyprland restart, PipeWire/WirePlumber audio recovery, and Wayland diagnostic card.
3. **`docker-ops-pack`** (`commands:contribute`, `ui:widget`) — Compact `docker ps` table, `docker compose logs -f --tail=120`, safe container/builder prune preserving volumes, and readiness card.
4. **`git-worktree-flow`** (`commands:contribute`, `ui:widget`) — Sibling `git worktree` creation for parallel AI agents, `git reflog` recovery, `gh pr checkout && gh pr checks`, and branch card.
5. **`hello-hellgate-plugin`** (`commands:contribute`, `ui:widget`) — Minimal SDK v1 starter example.

### How does `Desktop Accent Theme` avoid unreadable light-mode or low-contrast themes?
When your OS runs a light desktop palette (like `#ffffff` GTK window background) or a dim accent color, `desktop-accent-theme` lifts dull accents (`Y >= 0.11`), enforces `>= 4.5:1` contrast for `--accent-ink` button text, clamps dark surfaces (`Y <= 0.08`, falling back to Basalt if the desktop is light), and preserves `>= 7.0:1` primary text contrast.

### Why do plugins install disabled and turn `tampered` when I edit them?
Hell'sGate enforces **zero-trust SHA-256 pinning**. Newly installed plugins stay disabled until you inspect their permissions and click **Trust & enable** (or run `hellsgate plugin enable <id>`). If a plugin's files change on disk afterward, the stored SHA-256 digest mismatches, marking it `tampered` and halting execution until you re-run `hellsgate plugin validate` and re-pin trust. Every Python entrypoint also passes an AST audit (blocking `eval`, `exec`, `shell=True`, and secret paths) and executes in `python -I` (`PYTHONNOUSERSITE=1`, `5s` timeout, zero secrets in env).

### How can someone make and publish their own Hell'sGate plugin?
1. Run `hellsgate plugin init my-pack --name "My Pack"` (or use **Plugins & Store -> Developer kit**). Or ask your coding AI CLI (`Claude`, `Codex`, `OpenCode`, `agy`) after running `hellsgate skills install` — the bundled `hellsgate` skill teaches the full SDK contract automatically.
2. Implement `hellgate-plugin.json` plus any combination of `commands.json` (`commands:contribute`), `plugin.py` / `panel.json` (`ui:widget`), and `theme.json` (`ui:theme`).
3. Verify locally: `pytest -v && hellsgate plugin validate . --json && hellsgate plugin install . && hellsgate plugin enable my-pack`.
4. Push to GitHub with topic `hellgate-plugin` and open a Pull Request adding your metadata to [`registry/community-plugins.json`](../registry/community-plugins.json) (full guide in [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md)).

---

## 3. Multi-Account CLIs, Quotas & History

### Why do `claude` or `codex` show `Not installed on this system`?
Unlike mock UIs, Hell'sGate runs genuine binary resolution (`which` / `where.exe`) and checks for executables that actually exist on `PATH` (or at the custom binary path you specify on the card). It never marks missing CLIs as connected.

### If I create parallel `agy` or `opencode` accounts, do I lose my skills, MCP servers, or chat history?
- **Skills, rules & MCP configs:** Shared automatically via safe directory symlinks from your main agent home into each isolated profile (`~/.agents/skills`, `~/.gemini/config/skills`, MCP configs), so every parallel account gets your full toolset immediately. Removing an isolated profile unlinks symlinks without deleting shared targets.
- **Conversation history:** Enable **`Share main history`** inside **Agents & Keys** (or `hellsgate agent share-history --enable`) so parallel AGY profiles share your main workspace conversation history while keeping OAuth credentials separate.

### How does AGY Auto-Failover & Reset Reclaim work?
When `agy-cli-manager` is present, Hell'sGate tracks 5h & weekly quotas across your accounts. In **`auto`** mode (`POST /api/agents/failover`), when an active account exhausts quota (or `ralph-local` hits a `429`), traffic automatically rotates to the highest-headroom candidate (`balanced`, `highest-short`, `round-robin`, `consume-first`, or `soonest-reset`), skips headless Keyring-locked accounts gracefully, and automatically switches back to your Pro/default account once its reset cooldown expires.

### How do I choose a different project folder before spawning a CLI terminal?
Leave **Prompt for destination folder on every Launch** enabled in **Settings** (`askLaunchDirOnEveryLaunch`), or pick any directory from the **Dir** dropdown / **Browse** picker in `#agents` or `#overview` before clicking **Launch**, **Run parallel**, or **Relay chat**.

---

## 4. Browser Webapp Mode, Study Hub & Knowledge Studio

### Why did the Hell'sGate (or Music) window open old tabs or show `"Can't update Brave"` on Linux?
When `--app=` webapps share Brave's regular `Profile 1` user data directory, Chromium stores `--app=` windows in the browser's session restore log (`exit_type: Crashed`) and shows profile-wide outdated-build dialogs (`Can't update Brave`). Hell'sGate fixes this automatically by launching inside an isolated webapp `--user-data-dir` (`webappIsolatedProfile: true` default in **Settings**), resetting crash/restore flags before spawn, and passing `--hide-crash-restore-bubble --disable-session-crashed-bubble --simulate-outdated-no-au=Tue, 31 Dec 2099 23:59:59 GMT`. For regular Brave browser windows, run your system package update (`yay -S brave-bin` on Arch).

### Why does Study Hub start empty instead of preloading GATE CS?
Shared repository installs intentionally start blank (`Clean first start`) so students, engineers, and learners on any topic aren't stuck deleting someone else's syllabus. Click **Drop Syllabus**, paste any outline/units/chapters, and let Hell'sGate's routed agent/API key (or offline deterministic parser) build trackable checklists and Obsidian Markdown files automatically. *(Upgrading users retain their existing database via automatic migration.)*

### What happens if I have existing Obsidian Vaults?
Register any local folder in **Notes & Inbox** (`#vaults`). Hell'sGate indexes Markdown and `.canvas` boards in place without copying files out of your vault, resolves `[[wikilinks]]`, opens notes via `obsidian://` when enabled, and visualizes active agent file touches on the live 60fps Knowledge & Agent Graph.

---

## 5. Community, Licensing & Support

### Can I fork, modify, or commercially sell Hell'sGate?
Yes. Hell'sGate is open-source software released under the **Apache License, Version 2.0** ([`LICENSE`](../LICENSE) + [`NOTICE`](../NOTICE)):
- Anyone may freely use, study, modify, build upon, redistribute, and commercially sell Hell'sGate or derivative works.
- Pursuant to **Apache-2.0 Section 4(c)–(d)** and [`NOTICE`](../NOTICE), all redistributions and derivative works MUST preserve `LICENSE`, copyright headers, and a readable copy of the attribution notice crediting **Original Work & Author: Hell'sGate by MadBoy11 (`https://github.com/Madboy11/Hells-Gate`)** in `NOTICE`, documentation, or an in-app credits display (without implying endorsement).

### How can I report a bug, suggest a feature, or support development?
- **Bug / crash reports (zero PII):** Scrubbed crashes auto-sync to GitHub in the background when enabled (`Settings -> Auto-send scrubbed crash reports`), or click **Feedback & crash log** to inspect status, click **Sync pending to GitHub**, or file manually via [GitHub Issues](https://github.com/Madboy11/Hells-Gate/issues/new/choose).
- **Support MadBoy11:** [Buy Me a Coffee](https://buymeacoffee.com/Madboy11) (`https://buymeacoffee.com/Madboy11`).
- **Join the Community:** [Hell'sGate Discord](https://discord.gg/Rteh3WXXph) (`https://discord.gg/Rteh3WXXph`) & blueprint in [`docs/COMMUNITY.md`](COMMUNITY.md).
