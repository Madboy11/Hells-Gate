---
name: hellsgate
description: Complete operating manual and Community Plugin SDK guide for Hell'sGate (`hellsgate`, `Madboy11/Hells-Gate`), the cross-platform command dashboard, Study & AI Pathway builder, multi-account CLI pool with quota failover, OS-detected Command & Terminal Help Center, Knowledge Studio, dedicated Plugins & Store Foundry tab, and sandboxed Plugin SDK (`ui:theme`). Activate when working inside the Hells-Gate / HellGate repo, operating Hell'sGate via CLI/HTTP, configuring Task Routing/multi-account failover, or authoring a Hell'sGate Community Plugin with AI.
---

# Hell'sGate Skill (`hellsgate`)

Use this skill whenever:
- Answering questions about Hell'sGate features, all 8 dashboard sections, CLI commands, SQLite schema, HTTP API, or security rules.
- Operating Hell'sGate workflows (`serve`, `open`, `toggle`, `doctor`, `agent`, `cmd`, `plugin`, `report`, `terms`, `key`, `study`, `skills`) or project documentation (`docs/wiki/`, `website/`).
- Building, auditing, testing, or packaging a **Hell'sGate Community Plugin** (`hellgate-plugin.json`, `plugin.py`, `commands.json`, `theme.json`).

---

## 1. Dashboard Sections & Capabilities (8 Studio Tabs)

Hell'sGate serves its loopback studio at `http://127.0.0.1:8765/` (`--app=` Chromium/Brave/Edge via `hellsgate open` or `hellsgate toggle`) and hosts its public project website & Store browser under `website/` (`https://madboy11.github.io/Hells-Gate/`):

| Tab Hash | Section | Key Backend Module(s) |
|---|---|---|
| `#overview` | Command Gate, 60-tick Focus Chronometer, Mastery Horizon chart, Pinned To-Dos, System Agent Pool, Sandboxed Plugin Widgets | `server.py`, `linux_ryoku.py`, `plugins.py` |
| `#study` | Clean out-of-the-box start + **Drop Syllabus** AI & offline pathway builder, Markdown sync, **AI Tutor**, **Quiz/PYQ**, **Solution Grader** | `study.py`, `router.py` |
| `#routine` | Weekly timetable (`mon`–`sun`), bulk time parser, To-Dos, weekly Habits, Time Audit & backup export/import | `schedule.py` |
| `#vaults` | **Explorer & Formatted Markdown/Canvas Reader**, raw clipping inbox, YouTube extractor, **Interactive 60fps Knowledge & Agent Graph** | `vaults.py`, `graph.py`, `media.py` |
| `#commands` | OS-detected **Command & Terminal Help Center** (`276` everyday Linux/macOS/PowerShell/CMD commands across `18` categories defaulting to host OS via `#cmd-os-select`, `144` multi-stage Package & Desktop App Playbooks across `9` categories with inline `.pkg-inline-drawer`, dedicated `#pkg-detail-page`, custom snippets & Favorites) | `commands.py` |
| `#agents` | Installed-only CLI detection (`agy`, `opencode`, `claude`, `codex`, custom CLIs), `+ Add & sign in account`, `Share main history`, `askLaunchDirOnEveryLaunch`, **AGY Auto-Failover & Reset Reclaim** (`auto` mode, candidate strategies, Pro/default reclaim, `agent:agy:auto`), External API Key Vault & 7-slot Task Routing Matrix | `platforms.py`, `keys.py`, `secrets.py`, `terminal.py` |
| `#plugins` | Dedicated **Plugins & Store** Foundry tab: 4-step sandbox pipeline strip, **Desktop Accent Theme** live sync (`desktop-accent-theme`, Full surfaces vs Accent-only toggle via `POST /api/plugins/theme-mode`), **Plugin store** (`5` curated packs + remote catalog refresh), **Installed** SHA-256 trust pinning, **Developer kit**, and **`+ Add plugin`** | `plugins.py` |
| `#settings` | Network/browser/terminal toggles, quota reclaim interval, custom store registry URL, `#plugins` jump card, **7 Bundled Agent Skills**, and **Zero-PII Crash & GitHub Feedback** | `config.py`, `skills.py`, `telemetry.py` |

---

## 2. Core CLI Reference (`hellsgate`)

1-command zero-dependency bootstrap installers (`scripts/install.sh` on Linux/macOS, `scripts/install.ps1` on Windows) auto-install `uv`, managed Python `3.12` (when `< 3.11`), user `PATH`, `hellsgate`, optional `agy-cli-manager`, the background service, and bundled skills. Even for manual `uv`/`pip` installs, `hellsgate open` and `hellsgate toggle` automatically install/start the daemon if `/api/health` is unreachable (`--no-auto-start` skips; backward-compatible `hellgate` alias also works).

Global flag before any subcommand: `--root <dir>` isolates config, SQLite DB, profiles, and plugins cleanly.

```bash
hellsgate doctor [--json]                        # Verify Python, DB, browser, terminal, CLIs & skills
hellsgate install-service [--host 127.0.0.1 --port 8765] [--hotkey Ctrl+Alt+Shift+G|none] [--no-open-on-logon] [--no-desktop-shortcut]  # Install daemon / Windows Startup app & shortcuts + sync bundled AI skills
hellsgate open [--tab plugins] [--host H] [--port P] [--no-auto-start] [--no-install-service] [--startup] # Auto-start daemon if needed & open/focus standalone webapp window
hellsgate toggle [--tab ...] [--host H] [--port P] [--no-auto-start] [--no-install-service]   # Auto-start daemon if needed, minimize active webapp or reopen cleanly (Hyprland Alt+Space / Windows Ctrl+Alt+Shift+G)

hellsgate agent list | connect <id> | disconnect <id>
hellsgate agent add <platform> <acct> [--email E] [--no-login] [--no-browser]
hellsgate agent auth <platform> <acct> [--no-browser]
hellsgate agent import <platform> <acct>
hellsgate agent run <platform> [acct]
hellsgate agent share-history [--enable | --disable] [--json]

hellsgate cmd [query] [--os auto|all|linux|macos|windowsPs|windowsCmd] [--cat C] [--pkg <id_name_or_binary>] [--packages] [--json]
hellsgate key list | add --label L --provider gemini|openai|anthropic|openrouter|openai-compatible | delete <id>
hellsgate study list

hellsgate plugin list
hellsgate plugin store [--refresh] [--json]
hellsgate plugin install <source> [--subdir DIR] [--force] [--json]
hellsgate plugin remove <plugin_id>
hellsgate plugin init <plugin_id> [--dir .] [--name "Display Name"]
hellsgate plugin validate <path> [--no-probe] [--json]
hellsgate plugin enable <plugin_id> | disable <plugin_id>

hellsgate skills list [--json]
hellsgate skills install [--target auto|all|agents|gemini|claude|codex|opencode|<path>] [--force] [--json]

hellsgate report list | clear | preview [--kind bug|feature|feedback] [--title "..."] [--crash-id ID] | submit [--crash-id ID] [--force]
hellsgate terms show | status [--json] | accept [--disable-crashes] [--json]
```

---

## 3. Building a Community Plugin with AI (`SDK v1`)

When a user asks to build a Hell'sGate extension/plugin, **follow this exact sandbox contract** so `hellsgate plugin validate` and runtime execution pass on the first attempt. Read `references/plugin-and-api.md` for full schemas, `ui:theme` token rules, and HTTP endpoints.

### Step-by-Step Authoring Workflow

1. **Scaffold Starter:**
   ```bash
   hellsgate plugin init my-plugin-id --name "My Plugin Display Name"
   ```
   ID regex rule (`PLUGIN_ID_RE`): `^[a-z0-9][a-z0-9-]{1,40}$` (`2`–`41` chars: lowercase letters, digits, hyphens, starting alphanumeric).

2. **Declare Strictly Valid Permissions (`hellgate-plugin.json`):**
   Exactly five permissions exist (`VALID_PERMISSIONS`):
   - `"commands:contribute"` — contribute cross-OS entries via `"entrypoints": {"commands": "commands.json"}` or `"action": "commands"`
   - `"ui:widget"` — emit a declarative structured widget card from `"entrypoints": {"panel": "panel.json"}` or `"action": "widget"`
   - `"ui:theme"` — emit allowlisted CSS custom properties (`15` tokens max, strict hex/`rgba()` only) via `"entrypoints": {"theme": "theme.json"}` or `"action": "theme"` (see `desktop-accent-theme` for cross-OS extraction + monotonic WCAG contrast clamping)
   - `"hooks:readonly"` — inspect non-sensitive runtime counts (`pathwayCount`, `connectedPlatforms`, `keyCount`, `themeMode`)
   - `"agent:adapter"` — declare custom non-privileged CLI metadata

3. **Respect Hard Sandbox & AST Constraints (`plugins.py`):**
   - Plugins execute cleanly via `python -I plugin.py` (`PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, `5s` timeout, **zero third-party pip packages** — use Python `>=3.11` stdlib only!).
   - **NEVER** use symlinks escaping the plugin folder or `..` / `\` / leading `/` path traversal in entrypoints or archives (`12 MiB` / `250` file cap).
   - **NEVER** use `eval()`, `exec()`, `os.system()`, `subprocess.run/Popen/call(..., shell=True)`, or reference sensitive string literals anywhere in Python (`secrets.json`, `.agy-cli-manager`, `antigravity-oauth`, `.ssh`, `.aws`, `secret-tool`, `keyring`, `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, `HELLGATE_LEGACY_GATE_STUDIO`) — Hell'sGate's AST scanner inspects every `ast.Constant` string literal (even docstrings!).
   - **Environment available:** `PATH`, `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, `HELLGATE_PLUGIN_ID`, `HELLGATE_PLUGIN_DATA` (when installed), plus non-secret desktop UI config hints (`HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `DBUS_SESSION_BUS_ADDRESS`, `USERPROFILE`, and Windows `SYSTEMROOT`/`COMSPEC`) for `ui:theme` detection. Zero API keys or OS secrets are passed. Store plugin cache/state strictly inside `os.environ["HELLGATE_PLUGIN_DATA"]`.

4. **Implement `plugin.py` Stdin/Stdout Protocol:**
   - Read a single JSON object from `sys.stdin`: `{"action": "health" | "widget" | "commands" | "theme", "pluginId": "...", "context": {...}}`.
   - Write a single JSON object to `sys.stdout`:
     - `"health"` -> `{"ok": true, "version": "0.1.0"}`
     - `"widget"` -> `{"ok": true, "widget": {"title": "...", "subtitle": "...", "badge": "...", "stats": [{"label": "...", "value": "..."}], "items": [{"title": "...", "detail": "...", "command": "..."}]}}`
     - `"commands"` -> `{"ok": true, "commands": [...]}`
     - `"theme"` -> `{"ok": true, "theme": {"name": "...", "source": "...", "tokensFull": {...}, "tokensAccent": {...}}}` (strictly using the 15 allowlisted tokens & hex/`rgba()` values)
   - Do **not** return raw HTML `<script>` / `<img>` strings or arbitrary CSS rules — Hell'sGate renders every field XSS-safely using DOM `textContent` and `SAFE_THEME_COLOR_RE`.

5. **Validate, Install & Pin SHA-256 Digest:**
   ```bash
   hellsgate plugin validate ./my-plugin-id --json
   hellsgate plugin install ./my-plugin-id
   hellsgate plugin enable my-plugin-id
   ```
   Installed plugins always start disabled until the user inspects permissions & pins the SHA-256 digest in **Plugins & Store** (`#plugins`) or `hellsgate plugin enable <id>`. Any post-enable edit marks the plugin `tampered` until re-validated and re-enabled.

---

## 4. Developing or Debugging Hell'sGate Itself

1. Always check existing code before editing: OS boundaries live in `config.py`, `secrets.py`, `terminal.py`, `service.py`, `webapp.py`; loopback HTTP + origin checks live in `server.py`.
2. Run verification checks after every edit:
   ```bash
   node --check src/hellgate/static/app.js && node --check src/hellgate/static/gate-boot.js
   uvx ruff check src tests .github/scripts
   python3 -m compileall -q src tests .github/scripts
   PYTHONPATH=src pytest -v
   ```
3. Never commit personal emails, home paths (`/home/<user>`), API tokens, or private Obsidian notes.
