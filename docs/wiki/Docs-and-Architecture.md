# Documentation, API & Subsystem Architecture

Hell'sGate (`hellsgate`) is a **local-first, zero-dependency Python `>=3.11`** command center uniting daily execution (**Threshold**) with developer/knowledge tooling (**Foundry**). Full standalone source docs live in [`docs/`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/README.md), and the interactive web docs portal runs at **<https://madboy11.github.io/Hells-Gate/>**.

---

## 1. Architecture & Subsystem Boundaries

Every module owns one strict responsibility: OS adapters (`config.py`, `secrets.py`, `terminal.py`, `service.py`, `webapp.py`) stay cleanly separated from domain managers and the loopback HTTP handler (`server.py`).

```text
          hellsgate CLI (cli.py: serve / open / toggle / doctor / agent / cmd / plugin / skills / report / key)
                                                │
                                 Loopback HTTP Studio (:8765, server.py)
                                 Static Basalt & Ember UI (static/ + fonts/)
                                                │
     ┌──────────────────┬──────────────────┬────┴─────────────┬──────────────────┬──────────────────┐
     ▼                  ▼                  ▼                  ▼                  ▼                  ▼
Study & Routine    Agents & Failover   Keys & Routing    Vaults & Graph     Help Center       Plugins & Safety
- study.py         - platforms.py      - secrets.py      - vaults.py        - commands.py     - plugins.py
- schedule.py      - terminal.py       - keys.py         - graph.py                           - skills.py
- linux_ryoku.py   - agy-cli-manager   - router.py       - media.py                           - telemetry.py
     │                  │                  │                  │                  │                  │
     └──────────────────┴──────────────────┴──────────────────┴──────────────────┴──────────────────┘
                                                │
                         Local SQLite (hellgate.db, 14 tables) + OS Keyring + Vaults
```

### Core Python Modules (`src/hellgate/`)

| Layer | Module | Responsibility |
|---|---|---|
| **OS Adapters** | `config.py`, `service.py`, `webapp.py`, `terminal.py`, `secrets.py` | Cross-OS paths (`AppPaths`, `--root`), atomic `0600` writes, `systemd`/`LaunchAgent`/Scheduled Task, `--app=` & Hyprland `toggle`, detached terminals with `PROFILE_ENV_KEYS`, OS keyring (`secret-tool`, `security`, DPAPI) |
| **HTTP & CLI** | `server.py`, `cli.py`, `db.py` | Loopback `ThreadingHTTPServer`, `Origin`/`Sec-Fetch-Site` CSRF guard, CSP headers, `JobRunner`, AGY failover loop, 14-table parameterized SQLite schema |
| **Study & Time** | `study.py`, `schedule.py`, `linux_ryoku.py` | Syllabus parser (`parse_outline_text`), AI/local pathway builder, Markdown checklist sync, Tutor/Quiz/Grader, `mon`–`sun` routine + To-Dos + habits, 60-tick focus chronometer |
| **Agents & Routing** | `platforms.py`, `keys.py`, `router.py` | Installed-only CLI detection (`agy`, `opencode`, `claude`, `codex`, custom), isolated account pools with shared skills/MCP, interactive OAuth auth, **AGY Auto-Failover & Reset Reclaim**, External Key Vault, 7-slot Task Routing Matrix |
| **Knowledge & Cmds** | `vaults.py`, `graph.py`, `media.py`, `commands.py` | `realpath`-contained workspace explorer, `.canvas` & Markdown DOM viewer, live agent PID & file graph, YouTube VTT/`local-transcribe` extractor, **276** OS-detected commands + **144** Package/App Playbooks |
| **Plugins & Safety** | `plugins.py`, `skills.py`, `telemetry.py`, `migrate.py` | Curated Store + remote HTTPS cache (`#plugins`), AST scanner, `python -I` sandbox (`ui:theme`, `ui:widget`, `commands:contribute`, `hooks:readonly`, `agent:adapter`), SHA-256 tamper pinning, 7 bundled skills, 0-PII crash/feedback scrubber |

All 8 frontend rooms map directly via hash URLs (`#overview`, `#study`, `#routine`, `#vaults`, `#commands`, `#agents`, `#plugins`, `#settings`).

---

## 2. Automatic AGY Quota Failover & Reset Reclaim (`platforms.py` + `server.py`)

When `agy-cli-manager` is present, Hell'sGate prevents mid-run `429 RESOURCE_EXHAUSTED` stalls and restores preferred accounts automatically:
- **Failover Controls (`#agents` -> Antigravity CLI card & `POST /api/agents/failover`):** Toggle `switchMode` (`"auto"` vs `"manual"`), pick `candidateStrategy` (`"balanced"`, `"highest-short"`, `"round-robin"`, `"consume-first"`, `"soonest-reset"`), configure `shortThreshold` (`0`–`100%`), toggle **Auto-reclaim Pro/default after reset** (`autoQuotaReclaimOnReset`), adjust polling interval (`autoQuotaCheckIntervalSec`, `30`–`3600s`, default `90s`), or click **Check / rotate now** (`checkNow=true`).
- **Live Telemetry:** Displays `Next quota reset` countdown (`nextResetAt` / `nextResetAccount`), `exhaustedCount`, `readyCount`, and per-account `cooldown_until` / `last_error` indicators.
- **Unattended Execution & Reclaim:** Routing through `agent:agy:auto` runs `agy-cli-manager exec -- -p <prompt>` cleanly. Background ticks invoke `agy-cli-manager auto --once --json`, defer gracefully without crashing if D-Bus Secret Service reports a lock conflict with an interactive TUI, and automatically switch back to your Pro or default account once cooldown/reset expires.

---

## 3. Complete CLI Reference (`hellsgate`)

Global flag before any subcommand: `--root <dir>` isolates config, SQLite DB, profiles, and plugins (`hellgate` also works as a backward-compatible alias).

| Command | Usage & Key Flags |
|---|---|
| `serve` | `hellsgate serve [--host 127.0.0.1] [--port 8765] [--open]` |
| `open` / `toggle` | `hellsgate open [--tab overview\|study\|routine\|vaults\|commands\|agents\|plugins\|settings] [--toggle]` · `hellsgate toggle [--tab ...]` |
| `doctor` | `hellsgate doctor [--json]` |
| `install-service` / `uninstall-service` | `hellsgate install-service [--host 127.0.0.1] [--port 8765]` · `hellsgate uninstall-service` |
| `migrate` | `hellsgate migrate [--obsidian-root "/path/to/Obsidian Vault"]` |
| `agent` | `list` · `connect <id>` · `disconnect <id>` · `add <p> <acct> [--email E] [--no-login] [--no-browser]` · `auth <p> <acct> [--no-browser]` · `import <p> <acct>` · `run <p> [acct]` · `remove <p> <acct>` · `share-history [--enable \| --disable] [--json]` |
| `cmd` | `hellsgate cmd [query] [--os auto\|all\|linux\|macos\|windowsPs\|windowsCmd] [--cat C] [--packages] [--pkg ID_OR_BIN] [--json]` |
| `plugin` | `list` · `store [--refresh] [--json]` · `install <source> [--subdir D] [--force] [--json]` · `remove <id>` · `init <id> [--dir .] [--name "..."]` · `validate <path> [--no-probe] [--json]` · `enable <id>` · `disable <id>` |
| `skills` | `hellsgate skills list [--json]` · `hellsgate skills install [--target auto\|all\|agents\|gemini\|claude\|codex\|opencode\|<dir>] [--force] [--json]` |
| `report` | `hellsgate report list` · `clear` · `preview [--kind bug\|feature\|feedback] [--title "..."] [--crash-id ID]` · `submit [--crash-id ID] [--force]` |
| `terms` | `hellsgate terms show` · `status [--json]` · `accept [--disable-crashes] [--json]` |
| `key` / `study` | `hellsgate key list \| add --label L --provider P [--model M] [--base-url U] \| delete <id>` · `hellsgate study list` |

### Environment Variables

| Variable | Effect |
|---|---|
| `HELLGATE_CONFIG_DIR` / `HELLGATE_DATA_DIR` / `HELLGATE_CACHE_DIR` | Override OS-native config, data, and cache paths |
| `HELLGATE_HOST` / `HELLGATE_PORT` | Override loopback HTTP bind host (`127.0.0.1`) and port (`8765`) |
| `HELLGATE_DISABLE_KEYRING` | Force `0600` file secrets store instead of OS keyring |
| `HELLGATE_DISABLE_RYOKU` | Disable Linux Ryoku focus bar integration |
| `HELLGATE_LEGACY_GATE_STUDIO` | Custom legacy source folder for `hellsgate migrate` |
| `HELLGATE_PLUGIN_ID` / `HELLGATE_PLUGIN_DATA` | Injected safely inside isolated `python -I` plugin subprocesses |
| `HELLGATE_ACCEPT_TERMS` | Non-interactive Terms acceptance (`1`/`true`) for CI/container installs |
| `HELLGATE_CRASH_RELAY_URL` | Override built-in HTTPS crash relay (`DEFAULT_CRASH_RELAY_URL`) |
| `HELLGATE_DISABLE_AUTO_CRASH_SUBMIT` | Disable automatic crash submission & global hooks (`1`) |
| `HELLGATE_GITHUB_TOKEN` / `GH_TOKEN` / `GITHUB_TOKEN` | Optional direct GitHub REST API fallback token |

---

## 4. Loopback HTTP REST API (`http://127.0.0.1:8765`)

All `POST` endpoints enforce `Content-Type: application/json` (`20 MB` cap), `Origin` validation, and `Sec-Fetch-Site` CSRF blocking (`chrome-extension://` / `moz-extension://` permitted strictly on `/api/yt-transcript` and `/api/clip-youtube`). Responses enforce `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and strict `Content-Security-Policy`.

- **Core State & Routine:** `GET /api/health`, `GET /api/state`, `GET /api/focus`, `POST /api/focus`, `GET /api/schedule`, `GET /api/schedule/export`, `POST /api/schedule/{task,bulk,day,template,history-edit,stopwatch,import}`, `POST /api/todos`, `POST /api/habits`
- **Study Hub:** `GET /api/study/pathways`, `POST /api/study/pathways/{generate,save}`, `POST /api/study/topic/toggle`, `POST /api/study/pathway/{reset,delete}`, `POST /api/tutor`, `POST /api/generate-pyq`, `POST /api/check-solution`, `POST /api/log-study`
- **Agents, Failover & Keys:** `GET /api/platforms`, `GET /api/agy`, `POST /api/agy`, `POST /api/agents/failover`, `POST /api/platforms/{toggle,config,custom,custom/delete,profile,profile/auth,profile/import,profile/delete,profile/default,share-history,launch}`, `GET /api/keys`, `POST /api/keys`, `POST /api/keys/{toggle,delete,test}`, `GET/POST /api/routing`
- **Vaults, Graph & Commands:** `GET/POST /api/workspaces`, `POST /api/workspaces/delete`, `GET /api/note`, `GET /api/graph`, `GET /api/fs/dirs`, `POST /api/open-obsidian`, `POST /api/{yt-transcript,clip-youtube,convert-raw,polish-drafts}`, `GET/POST /api/commands`, `POST /api/commands/{delete,favorite}`
- **Plugins, Skills & Support:** `GET /api/plugins`, `GET /api/plugins/store`, `POST /api/plugins/{toggle,theme-mode,validate,init,install,remove}`, `GET /api/skills`, `POST /api/skills/install`, `GET/POST /api/settings`, `GET/POST /api/support/crashes`, `POST /api/support/crashes/{delete,clear}`, `POST /api/support/feedback/{preview,submit}`

---

## 5. SQLite Schema (`hellgate.db`, 14 Tables) & OS Storage Paths

Every table uses parameterized queries inside `Database.connect()` with `PRAGMA foreign_keys = ON`:
`pathways` · `pathway_units` · `pathway_topics` · `platforms` · `agent_profiles` · `external_keys` *(masked preview only — never raw secrets)* · `task_routes` · `workspaces` · `agent_sessions` · `custom_commands` · `command_favorites` · `crash_reports` *(0-PII scrubbed)* · `plugins_state` *(pinned `approved_hash`)* · `meta` *(including `plugin_theme_mode`, `plugin_store_remote_cache`, migration stamps)*

| OS | Config (`settings.json`, `secrets.json`) | Data (`hellgate.db`, `profiles/`, `plugins/`, `notes/`) | Cache |
|---|---|---|---|
| **Linux** | `~/.config/hellgate` | `~/.local/share/hellgate` | `~/.cache/hellgate` |
| **macOS** | `~/Library/Application Support/HellGate` | `~/Library/Application Support/HellGate` | `~/Library/Caches/HellGate` |
| **Windows** | `%APPDATA%\HellGate` | `%LOCALAPPDATA%\HellGate` | `%LOCALAPPDATA%\HellGate\Cache` |

---

## 6. Deep-Dive Repository Guides (`docs/` on `main`)

| Topic | Document |
|---|---|
| Architecture & Design Philosophy | [`docs/hellsgate.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/hellsgate.md) · [`DECISIONS.md`](https://github.com/Madboy11/Hells-Gate/blob/main/DECISIONS.md) |
| Study Hub & Roadmaps | [`docs/study-hub.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/study-hub.md) |
| Agents, Isolated Pool & Failover | [`docs/agents-and-accounts.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/agents-and-accounts.md) |
| API Keys & 7-Slot Routing | [`docs/api-keys-and-routing.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/api-keys-and-routing.md) |
| Knowledge Studio & Agent Graph | [`docs/knowledge-studio.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/knowledge-studio.md) |
| Command & Terminal Help Center | [`docs/command-dictionary.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/command-dictionary.md) |
| Routine, Habits & Focus Timer | [`docs/routine-and-timers.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/routine-and-timers.md) |
| UI System, Branding & Security | [`docs/ui-ux.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/ui-ux.md) · [`docs/BRANDING.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/BRANDING.md) · [`docs/SECURITY.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/SECURITY.md) |
| Plugin SDK (`v1` + `ui:theme`) | [Plugin Development Kit Wiki](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Development-Kit) · [`docs/PLUGIN_SDK.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/PLUGIN_SDK.md) |
| Troubleshooting, Dev & Roadmap | [`docs/troubleshooting.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/troubleshooting.md) · [`docs/development.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/development.md) · [`docs/roadmap.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/roadmap.md) |
