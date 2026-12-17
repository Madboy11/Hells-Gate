# CLI Reference (`hellgate` / `hellsgate`)

Both `hellgate` and `hellsgate` execute the exact same entry point (`hellgate.cli:main`). Every command accepts the global `--root <dir>` option before the subcommand to isolate configuration, database, and data into an arbitrary directory (useful for separate workspaces or testing).

```text
hellgate [--root <dir>] <command> [options]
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

### `hellgate serve`

Starts the HTTP server and serves the web UI on loopback.

```bash
hellgate serve [--host 127.0.0.1] [--port 8765] [--open]
```

- `--host`: Override bind address (defaults to `settings["host"]`, `127.0.0.1`).
- `--port`: Override port (defaults to `settings["port"]`, `8765`).
- `--open`: Launch the standalone webapp window right after binding.
- Also honors environment overrides `HELLGATE_HOST` and `HELLGATE_PORT`.

### `hellgate open` & `hellgate toggle`

```bash
hellgate open [--tab overview|study|routine|vaults|commands|agents|plugins|settings] [--toggle] [--no-auto-start]
hellgate toggle [--tab ...] [--no-auto-start]
```

- Automatically verifies `/api/health` (`is_service_healthy`); if unreachable, installs/starts the user background daemon (`ensure_service_running`, falling back to a detached process in headless/container sessions or custom `--root` runs) so fresh accounts never hit connection refused (pass `--no-auto-start` to skip).
- Opens `http://<host>:<port>/#<tab>` in frameless Chromium `--app=` window chrome (respecting `browserProfile`, e.g., `"Profile 1"`), falling back to the OS default browser if no Chromium binary is detected.
- `toggle` (ideal for OS keyboard shortcuts such as `Alt + Space`) minimizes existing active `127.0.0.1:8765` windows into `special:hellsgate` on Hyprland Linux and restores/focuses them on repeat press.

### `hellgate doctor`

Verifies environment readiness across Python, SQLite, detected Chromium browser, detected interactive terminal emulator, connected agent platforms, and External API key count.

```bash
hellgate doctor [--json]
```

### `hellgate install-service` & `uninstall-service`

```bash
hellgate install-service [--host 127.0.0.1] [--port 8765]
hellgate uninstall-service
```

- **Linux:** Installs and enables `~/.config/systemd/user/hellgate.service` (`KillMode=process`).
- **macOS:** Installs and loads `~/Library/LaunchAgents/io.madboy.hellgate.plist`.
- **Windows:** Installs per-user Scheduled Task `HellGateDashboard` launched hidden via `pythonw.exe`.

### `hellgate migrate`

```bash
hellgate migrate [--obsidian-root "/path/to/Obsidian Vault"]
# Alias: hellgate migrate-gate-studio
```

Idempotently imports legacy `~/.local/state/gate-studio/` state, GATE syllabus checkboxes, weekly schedule, and registered Obsidian vaults.

---

## Agent Platform & Multi-Account CLI (`hellgate agent`)

```bash
hellgate agent list
hellgate agent connect <platform_id>
hellgate agent disconnect <platform_id>
hellgate agent add <platform_id> <account> [--email E] [--no-login] [--no-browser]
hellgate agent auth <platform_id> <account> [--no-browser]
hellgate agent import <platform_id> <account>
hellgate agent run <platform_id> [account]
hellgate agent remove <platform_id> <account>
hellgate agent share-history [--enable | --disable] [--json]
```

- **`agent add <platform_id> <account>`:** Creates isolated account home (`profiles/<platform>/<account>/`), syncs host skills/rules/MCP configs via symlinks/copies, and launches interactive CLI/OAuth sign-in cleanly unless `--no-login` is passed. Set `--no-browser` for headless/paste-callback OAuth links.
- **`agent auth <platform_id> <account>`:** Runs interactive login directly inside the current TTY cleanly (`AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` on Linux to avoid keyring socket errors) and automatically registers authenticated Antigravity accounts with `agy-cli-manager`.
- **`agent import <platform_id> <account>`:** Imports the currently active host session into `<account>` cleanly (`agy-cli-manager import-current` for `agy`, or profile directory clone for other CLIs).
- **`agent run <platform_id> [account]`:** Opens a detached interactive OS terminal window scoped cleanly to that isolated account inside your active `launchCwd` workspace.
- **`agent remove <platform_id> <account>`:** Safely deletes an isolated account without following symlinked shared skills/MCP/history targets into your main home folder!
- **`agent share-history --enable | --disable [--json]`:** Links or detaches Antigravity main `conversations/` history across parallel accounts (`agy-cli-manager share-history`). Fails cleanly without corrupting files if a parallel `agy` session is currently open.

---

## Command & Terminal Help Center (`hellgate cmd`)

```bash
hellgate cmd [query] [--os auto|all|linux|macos|windowsPs|windowsCmd] [--cat CATEGORY] [--packages] [--pkg ID_NAME_OR_BIN] [--json]
```

Examples:

```bash
hellgate cmd lsusb                        # Auto-filters to detected host OS (--os auto default)
hellgate cmd "listening ports" --os all   # Compare commands across Linux, macOS, PowerShell & CMD
hellgate cmd --packages                   # List all 144 package & desktop app playbooks
hellgate cmd --packages lsusb             # Filter packages by name, binary, tag, or install command
hellgate cmd --pkg lsusb                  # Match by binary/ID/name (resolves usbutils) & print OS install + stages
hellgate cmd --pkg pacman                 # Print full Install -> Setup -> Daily -> Debug -> Clean -> Uninstall playbook
hellgate cmd "service" --os windowsPs --json
```

Displays matching commands filtered to the detected host OS by default (`--os auto`, omitting unsupported comment placeholders unless `--os all` is passed), with summary, risk level (`safe`, `elevated`, `destructive`), flag breakdowns, host-OS install commands, and complete `144`-package handbooks.

---

## Bundled AI Agent Skills (`hellgate skills`)

Hell'sGate packages 7 reusable skills (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`) directly inside the Python package and syncs them automatically during `hellgate install-service`:

```bash
hellgate skills list [--json]
hellgate skills install [--target auto|all|agents|gemini|claude|codex|opencode|<dir>] [--force] [--json]
```

- Preserves pre-existing unmanaged user skills safely unless `--force` is passed.

---

## Community Plugin SDK (`hellgate plugin`)

```bash
hellgate plugin list
hellgate plugin store [--refresh] [--json]
hellgate plugin install <source> [--subdir DIR] [--force] [--json]
hellgate plugin remove <plugin_id>
hellgate plugin init <plugin_id> [--dir .] [--name "Display Name"]
hellgate plugin validate <path> [--no-probe] [--json]
hellgate plugin enable <plugin_id>
hellgate plugin disable <plugin_id>
```

- `plugin store`: Lists all 5 curated & online-refreshed Store packs (including `desktop-accent-theme` for `ui:theme` OS accent mirroring) alongside local installation & trust status.
- `plugin install`: Safely fetches and validates plugins from Store ID, GitHub `owner/repo` / URL, `.zip` / `.tar.gz`, or local folder before installing into **Plugins & Store** (`#plugins`; starts disabled until reviewed).
- `plugin remove`: Uninstalls a plugin folder cleanly and removes its `plugins_state` trust entry.
- `plugin init`: Scaffolds `hellgate-plugin.json`, `plugin.py`, `commands.json`, `README.md`, and `test_plugin.py`.
- `plugin validate`: Validates manifest schema & all 5 permissions (`commands:contribute`, `ui:widget`, `ui:theme`, `hooks:readonly`, `agent:adapter`), rejects symlinks/path traversal leaving plugin directory, checks Python AST for sensitive strings/unsafe calls (`eval`, `exec`, `shell=True`, OS credential paths), and executes a `"health"` probe in `python -I`.
- `plugin enable`: Runs full audit and stores the plugin directory's SHA-256 hash into `plugins_state` (unlocking `commands`, `widget`, or `ui:theme` capabilities). Any subsequent unverified edit on disk flags the plugin `tampered` and blocks execution.

---

## Scrubbed Diagnostics & GitHub Feedback (`hellgate report`)

```bash
hellgate report list
hellgate report clear
hellgate report preview [--kind bug|feature|feedback] [--title "..."] [--crash-id ID]
```

- `report preview`: Outputs a scrubbed JSON bundle (`issueUrl`, `title`, `markdown`, `diagnostics`) with usernames, home paths, emails, API keys, and Bearer tokens stripped cleanly.

---

## External API Key Vault (`hellgate key`) & Study (`hellgate study`)

```bash
hellgate key list
hellgate key add --label "Work Gemini" --provider gemini [--model gemini-2.5-flash] [--base-url URL]
hellgate key delete <key_id>

hellgate study list
```

- Supported `--provider` values: `gemini`, `openai`, `anthropic`, `openrouter`, `openai-compatible`.
- `hellgate key add` prompts securely on hidden input (`getpass`) so raw keys never enter shell history (`~/.bash_history` / `~/.zsh_history`).
- `hellgate key list` prints masked previews only (e.g., `AIza...9xQp`).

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
| `HELLGATE_LEGACY_GATE_STUDIO` | Custom path when running `hellgate migrate` |
| `HELLGATE_PLUGIN_ID` / `HELLGATE_PLUGIN_DATA` | Passed cleanly inside `python -I` plugin sandbox subprocesses |
