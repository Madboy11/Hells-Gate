# CLI Reference (`hellsgate`)

Both `hellsgate` (primary command) and `hellgate` (backward-compatible alias) execute the exact same entry point (`hellgate.cli:main`). Every command accepts the global `--root <dir>` option before the subcommand to isolate configuration, database, and data into an arbitrary directory (useful for separate workspaces or testing).

```text
hellsgate [--root <dir>] <command> [options]
```

## Quick Command Summary

| Command | Summary |
|---|---|
| `serve` | Start the Hell'sGate HTTP studio & SQLite backend (default if no command given) |
| `open` | Launch Hell'sGate in standalone Chromium/Brave/Chrome/Edge `--app=` webapp mode |
| `toggle` | Minimize an active Hell'sGate webapp window, or reopen/focus it cleanly |
| `doctor` | Check OS paths, Python version, DB, browser, terminal, CLIs & saved keys |
| `install-service` | Install & start persistent OS user background service (`systemd`, `LaunchAgent`, Scheduled Task) |
| `uninstall-service` | Stop & remove the OS background service |
| `migrate` (`migrate-gate-studio`) | Import existing `gate-studio` JSON progress, schedule, Obsidian vaults & keys |
| `agent ...` | List, connect/disconnect, authenticate, import, run parallel, or share chat history |
| `cmd ...` | Search Linux / macOS / PowerShell / Windows CMD commands and open multi-stage Package Playbooks |
| `skills ...` | Inspect or install bundled `hellsgate` & companion AI agent skills (`~/.agents/skills`, etc.) |
| `plugin ...` | Scaffold (`init`), security-audit (`validate`), SHA-256 trust-pin (`enable`), or list plugins |
| `report ...` | Inspect, clear, or build sanitized zero-PII GitHub bug/feedback bundles |
| `key ...` | List (masked), add/update (via secure stdin prompt), or delete External API keys |
| `study list` | Display all Study Pathways and topic completion percentages |

---

## Core Daemon & Window Commands

### `hellsgate serve`

Starts the HTTP server and serves the web UI on loopback.

```bash
hellsgate serve [--host 127.0.0.1] [--port 8765] [--open]
```

- `--host`: Override bind address (defaults to `settings["host"]`, `127.0.0.1`).
- `--port`: Override port (defaults to `settings["port"]`, `8765`).
- `--open`: Launch the standalone webapp window right after binding.
- Also honors environment overrides `HELLGATE_HOST` and `HELLGATE_PORT`.

### `hellsgate open` & `hellsgate toggle`

```bash
hellsgate open [--tab overview|study|routine|vaults|commands|agents|plugins|settings] [--host H] [--port P] [--toggle] [--no-auto-start] [--no-install-service] [--startup]
hellsgate toggle [--tab ...] [--host H] [--port P] [--no-auto-start] [--no-install-service]
```

- Automatically verifies `/api/health` (`is_service_healthy`); if unreachable, installs/starts the user background daemon (`ensure_service_running`, falling back to a detached process in headless/container sessions or custom `--root` runs) so fresh accounts never hit connection refused (pass `--no-auto-start` to skip, or `--no-install-service` to start detached without re-registering OS autostart).
- Opens `http://<host>:<port>/#<tab>` in frameless Chromium `--app=` window chrome (respecting `browserProfile`, e.g., `"Profile 1"`), falling back to the OS default browser if no Chromium binary is detected.
- `toggle` minimizes active `127.0.0.1:8765` windows and restores/focuses them on repeat press on both **Linux Hyprland** (`Alt + Space` -> `special:hellsgate`) and **Windows 10/11** (default **`Ctrl+Alt+Shift+G`**, avoiding Windows' reserved `Alt+Space` System Menu).
- `--startup` (used by the Windows Startup folder shortcut) starts the background server and opens the window only when `windowsOpenOnLogon` is enabled.

### `hellsgate doctor`

Verifies environment readiness across Python, SQLite, detected Chromium browser, detected interactive terminal emulator, connected agent platforms, and External API key count.

```bash
hellsgate doctor [--json]
```

### `hellsgate install-service` & `uninstall-service`

```bash
hellsgate install-service [--host 127.0.0.1] [--port 8765] [--hotkey Ctrl+Alt+Shift+G|none] [--no-open-on-logon] [--no-desktop-shortcut]
hellsgate uninstall-service
```

- **Linux:** Installs and enables `~/.config/systemd/user/hellgate.service` (`KillMode=process`).
- **macOS:** Installs and loads `~/Library/LaunchAgents/io.madboy.hellgate.plist`.
- **Windows:** Registers **`Hell'sGate.lnk`** in **Windows Startup apps** (`Startup\Hell'sGate.lnk`), **Start Menu** (`Programs\Hell'sGate.lnk` with global toggle hotkey, default **`Ctrl+Alt+Shift+G`**), and **Desktop** (`--no-desktop-shortcut` to skip) using `pythonw.exe` + `hellsgate.ico`, removes any legacy `HellGateDashboard` Scheduled Task, and starts the server immediately.

### `hellsgate update`

```bash
hellsgate update [--check] [--channel stable|main] [--force] [--record-current] [--json]
```

- Checks **PyPI** / **GitHub Releases** (`stable`, default) or **GitHub `main`** commit SHA (`main`, auto-set by `scripts/install.sh` and `scripts/install.ps1`).
- Runs upgrades through a detached OS helper script (stopping locked `pythonw.exe` / `hellsgate.exe` processes on Windows first to avoid `os error 5` file locks), restarts the service via `hellsgate install-service`, logs to `<data_dir>/update.log`, and always skips editable source checkouts.

### `hellsgate migrate`

```bash
hellsgate migrate [--obsidian-root "/path/to/Obsidian Vault"]
# Alias: hellsgate migrate-gate-studio
```

Idempotently imports legacy `~/.local/state/gate-studio/` state, GATE syllabus checkboxes, weekly schedule, and registered Obsidian vaults.

---

## Agent Platform & Multi-Account CLI (`hellsgate agent`)

```bash
hellsgate agent list
hellsgate agent connect <platform_id>
hellsgate agent disconnect <platform_id>
hellsgate agent add <platform_id> <account> [--email E] [--no-login] [--no-browser]
hellsgate agent auth <platform_id> <account> [--no-browser]
hellsgate agent import <platform_id> <account>
hellsgate agent run <platform_id> [account]
hellsgate agent remove <platform_id> <account>
hellsgate agent share-history [--enable | --disable] [--json]
```

- **`agent add <platform_id> <account>`:** Creates isolated account home (`profiles/<platform>/<account>/`), syncs host skills/rules/MCP configs via symlinks/copies, and launches interactive CLI/OAuth sign-in cleanly unless `--no-login` is passed. Set `--no-browser` for headless/paste-callback OAuth links.
- **`agent auth <platform_id> <account>`:** Runs interactive login directly inside the current TTY cleanly (`AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` on Linux to avoid keyring socket errors) and automatically registers authenticated Antigravity accounts with `agy-cli-manager`.
- **`agent import <platform_id> <account>`:** Imports the currently active host session into `<account>` cleanly (`agy-cli-manager import-current` for `agy`, or profile directory clone for other CLIs).
- **`agent run <platform_id> [account]`:** Opens a detached interactive OS terminal window scoped cleanly to that isolated account inside your active `launchCwd` workspace.
- **`agent remove <platform_id> <account>`:** Safely deletes an isolated account without following symlinked shared skills/MCP/history targets into your main home folder!
- **`agent share-history --enable | --disable [--json]`:** Links or detaches Antigravity main `conversations/` history across parallel accounts (`agy-cli-manager share-history`). Fails cleanly without corrupting files if a parallel `agy` session is currently open.

---

## Command & Terminal Help Center (`hellsgate cmd`)

```bash
hellsgate cmd [query] [--os auto|all|linux|macos|windowsPs|windowsCmd] [--cat CATEGORY] [--packages] [--pkg ID_NAME_OR_BIN] [--json]
```

Examples:

```bash
hellsgate cmd lsusb                        # Auto-filters to detected host OS (--os auto default)
hellsgate cmd "listening ports" --os all   # Compare commands across Linux, macOS, PowerShell & CMD
hellsgate cmd --packages                   # List all 144 package & desktop app playbooks
hellsgate cmd --packages lsusb             # Filter packages by name, binary, tag, or install command
hellsgate cmd --pkg lsusb                  # Match by binary/ID/name (resolves usbutils) & print OS install + stages
hellsgate cmd --pkg pacman                 # Print full Install -> Setup -> Daily -> Debug -> Clean -> Uninstall playbook
hellsgate cmd "service" --os windowsPs --json
```

Displays matching commands filtered to the detected host OS by default (`--os auto`, omitting unsupported comment placeholders unless `--os all` is passed), with summary, risk level (`safe`, `elevated`, `destructive`), flag breakdowns, host-OS install commands, and complete `144`-package handbooks.

---

## Bundled AI Agent Skills (`hellsgate skills`)

Hell'sGate packages 7 reusable skills (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`) directly inside the Python package and syncs them automatically during `hellsgate install-service`:

```bash
hellsgate skills list [--json]
hellsgate skills install [--target auto|all|agents|gemini|claude|codex|opencode|<dir>] [--force] [--json]
```

- Preserves pre-existing unmanaged user skills safely unless `--force` is passed.

---

## Community Plugin SDK (`hellsgate plugin`)

```bash
hellsgate plugin list
hellsgate plugin store [--refresh] [--json]
hellsgate plugin install <source> [--subdir DIR] [--force] [--json]
hellsgate plugin remove <plugin_id>
hellsgate plugin init <plugin_id> [--dir .] [--name "Display Name"]
hellsgate plugin validate <path> [--no-probe] [--json]
hellsgate plugin enable <plugin_id>
hellsgate plugin disable <plugin_id>
```

- `plugin store`: Lists all 5 curated & online-refreshed Store packs (including `desktop-accent-theme` for `ui:theme` OS accent mirroring) alongside local installation & trust status.
- `plugin install`: Safely fetches and validates plugins from Store ID, GitHub `owner/repo` / URL, `.zip` / `.tar.gz`, or local folder before installing into **Plugins & Store** (`#plugins`; starts disabled until reviewed).
- `plugin remove`: Uninstalls a plugin folder cleanly and removes its `plugins_state` trust entry.
- `plugin init`: Scaffolds `hellgate-plugin.json`, `plugin.py`, `commands.json`, `README.md`, and `test_plugin.py`.
- `plugin validate`: Validates manifest schema & all 5 permissions (`commands:contribute`, `ui:widget`, `ui:theme`, `hooks:readonly`, `agent:adapter`), rejects symlinks/path traversal leaving plugin directory, checks Python AST for sensitive strings/unsafe calls (`eval`, `exec`, `shell=True`, OS credential paths), and executes a `"health"` probe in `python -I`.
- `plugin enable`: Runs full audit and stores the plugin directory's SHA-256 hash into `plugins_state` (unlocking `commands`, `widget`, or `ui:theme` capabilities). Any subsequent unverified edit on disk flags the plugin `tampered` and blocks execution.

---

## Scrubbed Diagnostics, Terms & GitHub Feedback (`hellsgate report` / `hellsgate terms`)

```bash
hellsgate report list
hellsgate report clear
hellsgate report preview [--kind bug|feature|feedback] [--title "..."] [--crash-id ID]
hellsgate report submit [--crash-id ID] [--force]

hellsgate terms show
hellsgate terms status [--json]
hellsgate terms accept [--disable-crashes] [--json]
```

- `report preview`: Outputs a scrubbed JSON bundle (`githubUrl`, `title`, `body`, `label`, `privacyAudit`) with usernames (`<user>`), home paths (`~`), hostnames (`<host>`), emails (`<redacted-email>`), API keys, and Bearer tokens (`<redacted-secret>`) stripped cleanly.
- `report submit`: Flushes pending scrubbed local crash reports (`local`, `queued_terms`, `queued_no_auth`, `failed`) through the live Cloudflare Worker relay (`DEFAULT_CRASH_RELAY_URL`), `GITHUB_TOKEN`/`GH_TOKEN`, or authenticated `gh` CLI.
- `terms accept`: Persists acceptance of [`TERMS.md`](../TERMS.md) (`termsAccepted`, `termsAcceptedAt`, `termsVersion`). Invoked automatically by `scripts/install.sh` and `scripts/install.ps1` after confirmation (`--disable-crashes` accepts Apache-2.0 terms while keeping crash capture disabled).

---

## External API Key Vault (`hellsgate key`) & Study (`hellsgate study`)

```bash
hellsgate key list
hellsgate key add --label "Work Gemini" --provider gemini [--model gemini-2.5-flash] [--base-url URL]
hellsgate key delete <key_id>

hellsgate study list
```

- Supported `--provider` values: `gemini`, `openai`, `anthropic`, `openrouter`, `openai-compatible`.
- `hellsgate key add` prompts securely on hidden input (`getpass`) so raw keys never enter shell history (`~/.bash_history` / `~/.zsh_history`).
- `hellsgate key list` prints masked previews only (e.g., `AIza...9xQp`).

---

## Environment Variables Recognized

| Variable | Effect |
|---|---|
| `HELLGATE_CONFIG_DIR` | Override configuration root (`settings.json`, `secrets.json`) |
| `HELLGATE_DATA_DIR` | Override data root (`hellgate.db`, `profiles/`, `plugins/`, `notes/`) |
| `HELLGATE_CACHE_DIR` | Override cache directory |
| `HELLGATE_HOST` | Override HTTP bind host (`127.0.0.1` default) |
| `HELLGATE_PORT` | Override HTTP bind port (`8765` default) |
| `HELLGATE_DISABLE_KEYRING` | Force `0600` private file secret store even when OS keyring is available |
| `HELLGATE_DISABLE_RYOKU` | Disable Linux Ryoku status-bar focus file sync |
| `HELLGATE_LEGACY_GATE_STUDIO` | Custom path when running `hellsgate migrate` |
| `HELLGATE_PLUGIN_ID` / `HELLGATE_PLUGIN_DATA` | Passed cleanly inside `python -I` plugin sandbox subprocesses |
| `HELLGATE_ACCEPT_TERMS` | Set to `1` / `true` for non-interactive Terms acceptance in CI/containers |
| `HELLGATE_CRASH_RELAY_URL` | Override the built-in HTTPS crash relay URL (`DEFAULT_CRASH_RELAY_URL`) |
| `HELLGATE_DISABLE_AUTO_CRASH_SUBMIT` | Set to `1` to disable automatic background crash submission & global exception hooks |
| `HELLGATE_GITHUB_TOKEN` / `GH_TOKEN` / `GITHUB_TOKEN` | Optional token for direct GitHub REST API crash submission fallback |
