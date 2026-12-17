---
name: hellsgate
description: Complete operating manual and Community Plugin SDK guide for Hell'sGate (`hellgate` / `hellsgate`, `Madboy11/Hells-Gate`), the cross-platform command dashboard, Study & AI Pathway builder, multi-account CLI pool, OS-detected Command & Terminal Help Center, Knowledge Studio, and sandboxed Plugin SDK. Activate when working inside the Hells-Gate / HellGate repo, operating Hell'sGate via CLI/HTTP, configuring Task Routing/multi-account agents, or authoring a Hell'sGate Community Plugin with AI.
---

# Hell'sGate Skill (`hellgate` / `hellsgate`)

Use this skill whenever:
- Answering questions about Hell'sGate features, dashboard sections, CLI commands, SQLite schema, HTTP API, or security rules.
- Automating Hell'sGate workflows (`serve`, `toggle`, `doctor`, `agent`, `cmd`, `plugin`, `report`, `key`, `study`, `skills`).
- Building, auditing, testing, or packaging a **Hell'sGate Community Plugin** (`hellgate-plugin.json`, `plugin.py`, `commands.json`).

---

## 1. Dashboard Sections & Capabilities

Hell'sGate serves its loopback studio at `http://127.0.0.1:8765/` (`--app=` Chromium/Brave/Edge via `hellgate open` or `hellgate toggle`):

| Tab Hash | Section | Key Backend Module |
|---|---|---|
| `#overview` | Command Gate, 60-tick Focus Chronometer, Mastery Horizon chart, Pinned To-Dos, System Agent Pool | `server.py`, `linux_ryoku.py` |
| `#study` | Clean out-of-the-box start + **Drop Syllabus** AI & offline pathway builder, Markdown sync, **AI Tutor**, **Quiz/PYQ**, **Solution Grader** | `study.py`, `router.py` |
| `#routine` | Weekly timetable (`mon`–`sun`), bulk time parser, To-Dos, weekly Habits, Time Audit & backup export/import | `schedule.py` |
| `#vaults` | **Explorer & Formatted Markdown/Canvas Reader**, raw clipping inbox, YouTube extractor, **Interactive 60fps Knowledge & Agent Graph** | `vaults.py`, `graph.py`, `media.py` |
| `#commands` | OS-detected **Command & Terminal Help Center** (`276` everyday Linux/macOS/PowerShell/CMD commands across `18` categories defaulting to host OS via `#cmd-os-select`, plus `144` multi-stage Package & Desktop App Playbooks across `9` categories with inline quick-install drawer, dedicated package detail page `#pkg-detail-page`, custom snippets, and Favorites) | `commands.py` |
| `#agents` | Installed-only CLI detection (`agy`, `opencode`, `claude`, `codex`, custom CLIs), `+ Add & sign in account`, `Share main history`, `askLaunchDirOnEveryLaunch` folder prompt, External API Key Vault & 7-slot Task Routing Matrix | `platforms.py`, `keys.py`, `secrets.py`, `terminal.py` |
| `#settings` | Network/browser/terminal toggles, custom store registry, companion binary paths, **Community Plugin Store + `+ Add plugin` installer + SDK**, **Bundled Agent Skills**, and **Zero-PII Crash & GitHub Feedback** | `config.py`, `plugins.py`, `skills.py`, `telemetry.py` |

---

## 2. Core CLI Reference (`hellgate` / `hellsgate`)

Global flag before any subcommand: `--root <dir>` isolates config, SQLite DB, and profiles cleanly.

```bash
hellgate doctor [--json]                        # Verify Python, DB, browser, terminal, CLIs, keys & skills
hellgate install-service [--host 127.0.0.1 --port 8765]  # Install background daemon + sync bundled AI skills
hellgate open [--tab agents]                    # Open standalone frameless webapp window
hellgate toggle [--tab ...]                     # Minimize active webapp or reopen cleanly (ideal Alt+Space bind)

hellgate agent list | connect <id> | disconnect <id>
hellgate agent add <platform> <acct> [--email E] [--no-login] [--no-browser]
hellgate agent auth <platform> <acct> [--no-browser]
hellgate agent import <platform> <acct>
hellgate agent run <platform> [acct]
hellgate agent share-history [--enable | --disable] [--json]

hellgate cmd [query] [--os auto|all|linux|macos|windowsPs|windowsCmd] [--cat C] [--pkg <id_name_or_binary>] [--packages] [--json]
hellgate key list | add --label L --provider gemini|openai|anthropic|openrouter|openai-compatible | delete <id>
hellgate study list

hellgate plugin list
hellgate plugin store [--refresh] [--json]
hellgate plugin install <source> [--subdir DIR] [--force] [--json]
hellgate plugin remove <plugin_id>
hellgate plugin init <plugin_id> [--dir .] [--name "Display Name"]
hellgate plugin validate <path> [--no-probe] [--json]
hellgate plugin enable <plugin_id> | disable <plugin_id>

hellgate skills list [--json]
hellgate skills install [--target auto|agents|gemini|claude|codex|opencode|<path>] [--force]

hellgate report list | clear | preview [--kind bug|feature|feedback] [--title "..."]
```

---

## 3. Building a Community Plugin with AI (`SDK v1`)

When a user asks to build a Hell'sGate extension/plugin, **follow this exact sandbox contract** so `hellgate plugin validate` and runtime execution pass on the first attempt. Read `references/plugin-and-api.md` for full schemas and examples.

### Step-by-Step Authoring Workflow

1. **Scaffold Starter:**
   ```bash
   hellgate plugin init my-plugin-id --name "My Plugin Display Name"
   ```
   ID regex rule: `^[a-z0-9][a-z0-9_-]{1,47}$`.

2. **Declare Strictly Valid Permissions (`hellgate-plugin.json`):**
   Only four permissions exist (`VALID_PERMISSIONS`):
   - `"commands:contribute"` — contribute entries via `"entrypoints": {"commands": "commands.json"}`
   - `"ui:widget"` — emit a declarative structured widget card from `"widget"` action
   - `"hooks:readonly"` — inspect non-sensitive runtime counts (`pathwayCount`, `connectedPlatforms`)
   - `"agent:adapter"` — declare custom non-privileged CLI metadata

3. **Respect Hard Sandbox & AST Constraints (`plugins.py`):**
   - Plugins execute cleanly via `python -I plugin.py` (`PYTHONNOUSERSITE=1`, `5s` timeout, **zero third-party pip packages** — use Python `>=3.11` stdlib only!).
   - **NEVER** import/use symlinks escaping the plugin folder or `..` path traversal in entrypoints.
   - **NEVER** use `eval()`, `exec()`, `compile()`, `os.system()`, `subprocess.run(..., shell=True)`, or reference sensitive paths/env keys (`.ssh`, `.gnupg`, `secrets.json`, `apikey`, `token`, `secret`, `~/.gemini`, etc.) — Hell'sGate's AST scanner blocks them immediately!
   - **Environment available:** Only stripped safe variables (`PATH`, `HELLGATE_PLUGIN_ID`, `HELLGATE_PLUGIN_DATA`). Store any plugin cache/state strictly inside `os.environ["HELLGATE_PLUGIN_DATA"]`.

4. **Implement `plugin.py` Stdin/Stdout Protocol:**
   - Read a single JSON object from `sys.stdin`: `{"action": "health" | "widget" | "commands", "pluginId": "...", "context": {...}}`.
   - Write a single JSON object to `sys.stdout`:
     - `"health"` -> `{"ok": true, "version": "0.1.0"}`
     - `"widget"` -> `{"ok": true, "widget": {"title": "...", "subtitle": "...", "badge": "...", "stats": [{"label": "...", "value": "..."}], "items": [{"title": "...", "detail": "...", "command": "..."}]}}`
     - `"commands"` -> `{"ok": true, "commands": [...]}`
   - Do **not** return raw HTML `<script>` / `<img>` strings — Hell'sGate renders every field XSS-safely using DOM `textContent`.

5. **Validate, Install & Pin SHA-256 Digest:**
   ```bash
   hellgate plugin validate ./my-plugin-id --json
   ```
   Copy into the OS plugin directory (`~/.local/share/hellgate/plugins/<id>` on Linux, `~/Library/Application Support/HellGate/plugins/<id>` on macOS, `%LOCALAPPDATA%\HellGate\plugins\<id>` on Windows), then run `hellgate plugin enable <id>` (or enable inside **Settings -> Community Plugins**). Any post-enable edit marks the plugin `tampered` until re-reviewed and re-enabled.

---

## 4. Developing or Debugging Hell'sGate Itself

1. Always check existing code before editing: OS boundaries live in `config.py`, `secrets.py`, `terminal.py`, `service.py`, `webapp.py`; loopback HTTP + origin checks live in `server.py`.
2. Run verification checks after every edit:
   ```bash
   node --check src/hellgate/static/app.js && node --check src/hellgate/static/gate-boot.js
   uvx ruff check src tests
   python3 -m compileall -q src tests
   PYTHONPATH=src pytest -v
   ```
3. Never commit personal emails, home paths (`/home/<user>`), API tokens, or private Obsidian notes.
