<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="src/hellgate/static/brand/hellsgate-lockup-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="src/hellgate/static/brand/hellsgate-lockup-light.svg">
    <img alt="Hell'sGate" src="src/hellgate/static/brand/hellsgate-lockup-light.svg" width="520">
  </picture>
</p>

# Hell'sGate

**Original Author:** **MadBoy11** (`https://github.com/Madboy11/HellGate`)

Hell'sGate (`hellgate` / `hellsgate`) is a cross-platform (**Windows, macOS, and Linux**) personal command center, **Linux/macOS/Windows Command Dictionary**, **Study Hub & AI Syllabus Pathway Builder**, **multi-platform isolated agent orchestrator**, **External API Key vault**, **Focus & Routine tracker**, **Knowledge Studio Markdown/Canvas & Live Agent Graph reader**, and **sandboxed Community Plugin SDK** — packaged as a **zero-runtime-dependency Python 3.11+** app backed by SQLite and OS keychains.

---

## Quick Install (Command Line)

### Prerequisites
- **Python 3.11+** (`python3 --version` / `python --version`)
- **Git** (`git --version`)
- *Optional (recommended):* [`uv`](https://docs.astral.sh/uv/) or `pipx` for isolated global CLI installation
- *Optional (recommended):* **Brave, Google Chrome, Chromium, or Microsoft Edge** for standalone `--app=` frameless webapp mode

### 1. Install Hell'sGate on Your PC

> **Note for Private / Offline Sharing:** While `Madboy11/HellGate` is private on GitHub, target machines need either GitHub HTTPS/SSH credentials with repository access, or a prebuilt `.whl` package distributed directly (`python -m build` -> `dist/hellgate-0.1.0-py3-none-any.whl`).

#### Using `uv` (Recommended — Linux, macOS, Windows)
```bash
# Public repo or authenticated GitHub HTTPS
uv tool install git+https://github.com/Madboy11/HellGate.git

# Or via SSH key
uv tool install git+ssh://git@github.com/Madboy11/HellGate.git

# Or from a downloaded wheel file
uv tool install hellgate-0.1.0-py3-none-any.whl
```

#### Using `pipx` (Linux, macOS, Windows)
```bash
pipx install git+https://github.com/Madboy11/HellGate.git
```

#### Using Git Clone + `pip`
**Linux / macOS (`bash` / `zsh`):**
```bash
git clone https://github.com/Madboy11/HellGate.git
cd HellGate
python3 -m pip install .
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/Madboy11/HellGate.git
cd HellGate
python -m pip install .
```

*(If `hellgate` is not found on Windows immediately after `pip install`, run `python -m hellgate ...` or add Python's `Scripts\` directory to `PATH`.)*

### 2. Verify, Register Service & Launch

```bash
# 1. Inspect detected browser, terminal, OS storage paths, and installed AI CLIs
hellgate doctor

# 2. Install & start the persistent user background service (runs silently on http://127.0.0.1:8765/)
#    - Linux:   ~/.config/systemd/user/hellgate.service (systemd --user, KillMode=process)
#    - macOS:   ~/Library/LaunchAgents/io.madboy.hellgate.plist (LaunchAgent)
#    - Windows: HellGateDashboard (Scheduled Task on logon via pythonw.exe)
hellgate install-service

# 3. Open the standalone webapp window (--app=http://127.0.0.1:8765/)
hellgate open

# Or use toggle (minimizes when visible, reopens/focuses on repeat press — ideal for a global hotkey)
hellgate toggle
```

*(Both `hellgate` and `hellsgate` execute the exact same CLI entry point.)*

#### Optional: Global Hotkey Example (Hyprland / Linux)
```lua
-- Bind Alt + Space to minimize/reopen the single Hell'sGate webapp window
hl.bind("ALT", "SPACE", "exec", "~/.local/bin/hellsgate toggle")
```

#### Upgrading an Existing Install
```bash
uv tool install --force git+https://github.com/Madboy11/HellGate.git
hellgate install-service   # Reloads the unit/agent and restarts the background server cleanly
```

---

## What We Built & How Hell'sGate Works

Hell'sGate runs a multithreaded loopback HTTP server (`ThreadingHTTPServer` bound by default to `127.0.0.1:8765`) serving a single-page vanilla JS/CSS interface bundled directly inside the Python package (`importlib.resources` zipimport-safe). Every persistent record lives cleanly on the user's machine with zero cloud lock-in and zero third-party PyPI runtime dependencies.

### 1. Command Overview & Basalt Gate Threshold (`gate-boot.js`, `linux_ryoku.py`)
- **Opening Threshold Animation:** Cold loads open through an animated split **Citadel Gate** seal (`Hell's` `Gate`, bypassed with `?nointro=1` or when `prefers-reduced-motion: reduce` is enabled).
- **Per-Page Get Started Guides (`dismissedGuides`):** Every dashboard tab (`Overview`, `Study Hub`, `Routine & Habits`, `Notes & Inbox`, `Agents & Keys`, `Settings`) displays a contextual 3-step onboarding card with live readiness indicators and quick actions for new users, dismissible per tab or toggled anytime from the top header (**Guide** / **Show all page guides**).
- **Focus Chronometer & Live Ledger:** Interactive 60-tick Pomodoro SVG dial (`15m`, `25m`, `50m`, `90m`, Start/Pause/Reset/Finish + Break Focus Guard toggle) paired with a 4-column metric telemetry strip (`Focus today`, `Study mastery`, `Daily plan`, `Agents connected`). On Linux desktop environments running the optional **Ryoku** `gate-focus` bar plugin, focus state synchronizes automatically with `progress.json` and `live.json`.
- **Mastery Horizon & Job Log Streamer:** Interactive SVG bar chart across syllabus units (clicking a column jumps straight to that unit in Study Hub), pinned To-Dos, Today's time blocks, live connected agent accounts, and a background **`JobRunner`** tailing stdout from running CLI commands in real time.

### 2. Study Hub & AI Drop-Syllabus Pathway Builder (`study.py`)
- **Built-in Seed Roadmap:** Ships pre-seeded with the complete **GATE CS 2027** 11-unit, 338-topic curriculum (`src/hellgate/data/gate_2027_syllabus.json`), supporting per-topic completion checkboxes, `/` quick filtering, expand/collapse controls, and instant Markdown sync.
- **Drop-Syllabus AI Builder:** Paste any subject outline, module breakdown, unit/chapter list, or messy raw notes into **Drop syllabus**:
  - **Offline Deterministic Parser (`parse_outline_text`):** Converts Markdown headings, numbered units, bullet topics, and `Topic: details` rows locally with zero API tokens.
  - **AI Extraction & Structuring:** Dispatches structuring prompts through any connected agent CLI or configured External API key via the **Task Routing Matrix**, opens an editable multi-unit JSON/UI preview, and saves into SQLite (`pathways`, `study_units`, `study_topics`, `study_progress`) with optional automatic Markdown roadmap generation into your default workspace.
- **Interactive AI Study Tools:** Dedicated **AI Tutor**, **Quiz & PYQ Generator**, and **Solution & Mistake Grader** tabs routed dynamically through the Task Routing Matrix.

### 3. Pluggable Agent Platforms & Isolated Multi-Account Pool (`platforms.py`, `terminal.py`)
- **Strict Installed-Only Guard:** Auto-detects binaries across `PATH`, `~/.local/bin`, `~/.npm-global/bin`, `~/.cargo/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, and Windows install folders (`find_binary`). Only genuinely installed CLIs can be toggled **Connected** (`POST /api/platforms/toggle` rejects missing binaries with `HTTP 400`); uninstalled CLIs are grouped in a non-toggleable *Not installed on this system* panel with a custom path check field.
- **Supported Runtimes:** Built-in specs for **Antigravity CLI (`agy`)**, **OpenCode CLI (`opencode`)**, **Claude Code CLI (`claude`)**, **OpenAI Codex CLI (`codex`)**, plus unlimited **Custom CLIs**.
- **Deep Antigravity (`agy`) Multi-Account Integration:** Integrates natively with `agy-cli-manager` to read real-time 5-hour & weekly quotas, standby/cooldown/active status, active/default profile switching, Bubblewrap relay chat launches, and `agy-cli-manager` TUI dashboard launches inside one unified pool card.
- **Pre-Launch Working Directory Selector & Folder Browser (`/api/fs/dirs`, `launchCwd`):** Both Overview and Agents & Keys include a persisted launch directory bar and an interactive folder browser modal (`~/Projects/...`, Obsidian vaults, recent directories, custom paths) so you can pick the exact working directory before clicking **Launch** or **Run parallel** (passing `--add-dir` cleanly to `agy` when targeting a non-home directory).
- **How Parallel Account Isolation Works Without Losing Skills or MCP:**
  - Each extra account profile created on any platform receives its own isolated home root (`data_dir/profiles/<platform>/<account>/`) with scoped environment variables (`HOME`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA`, `XDG_*`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `OPENCODE_CONFIG_DIR`, `AGY_CLI_FORCE_FILE_TOKEN_STORAGE`).
  - `sync_platform_profile_assets()` automatically links (or copies on Windows without Developer Mode symlink rights) your host `~/.agents`, `~/.gemini/config/{skills,rules,plugins,commands,agents,mcp_config.json}`, `~/.claude/{skills,commands,agents}`, `~/.codex/skills`, `~/.config/opencode/{skills,commands,agents}`, and merges missing JSON config keys cleanly so **all parallel accounts share your skills, rules, and MCP servers without auth collisions**.
- **Daemon-Independent Terminal Longevity (`spawn_terminal`):**
  - On Linux, `hellgate.service` runs with `KillMode=process` and `spawn_terminal()` spawns interactive terminals (`kitty`, `ghostty`, `alacritty`, `wezterm`, `foot`, `gnome-terminal`, `konsole`, etc.) inside independent `systemd-run --user --scope --quiet --collect` cgroups with `build_gui_env()` hydrated for Wayland/X11/Hyprland.
  - Child commands receive `PROFILE_ENV_KEYS` cleanly in the inner script without polluting the terminal emulator itself, append an interactive `[Enter] to close, [r] to relaunch, or [s] for interactive shell` prompt (Windows `.cmd`/`wt.exe` `pause`), and clean up child PIDs via daemon reaper threads — so **restarting `hellgate.service` or exiting an agent command never kills open terminal windows unexpectedly**.

### 4. External API Key Vault & Task Routing Matrix (`secrets.py`, `keys.py`, `router.py`)
- **Providers Supported:** Google Gemini (`v1beta`), OpenAI, Anthropic (`v1/messages`), OpenRouter, and any Custom OpenAI-Compatible base URL (`http://`/`https://`).
- **Secure OS Keyring Storage:** Secrets are saved to the OS secret store first (`secret-tool` on Linux D-Bus Secret Service, `security` Keychain on macOS, Windows Credential Manager) with a `0600` owner-only private JSON fallback (`secrets.json`) when headless/no-keyring. Neither SQLite nor `/api/state` ever stores or exposes raw keys — UI and CLI only ever receive `mask_secret()` previews (e.g. `sk-...4xYz`).
- **Task Routing Matrix (`TaskRouter`):** Independently bind each of the 7 workflow slots (`pathway_builder`, `tutor`, `quiz_pyq`, `solution_grader`, `raw_ingest`, `yt_fallback`, `general_chat`) to a connected agent CLI + account profile OR an External API key + model override OR a local utility (`obsidian-ingest`, `local-transcribe`).

### 5. Routine, To-Dos, Habits & Time Audit (`schedule.py`)
- Multi-day weekly timetable (`mon`–`sun`), colored category pills, per-day completion percentage, To-Do tracker with Overview pinning, Weekly Habits targets, multi-month/week/day execution history, Time Audit summary table, and full JSON backup export/import (`schedule-store.json`).

### 6. Notes & Inbox Knowledge Studio (`vaults.py`, `media.py`)
- **Multi-Workspace Hierarchy & Category Filters:** Register Markdown folders, project docs dirs, or full Obsidian Vaults (`scan_catalog()`), generating a collapsible **Workspace -> Folder -> File** tree (`vaultCatalog`) with instant search and category tabs (**All**, **Notes**, **Canvas**, **Logs**, **Drafts**).
- **XSS-Safe Formatted Markdown & Canvas Reader:**
  - Pure-DOM Markdown renderer (`app.js`, zero `innerHTML`) supporting YAML frontmatter pills, headings, nested bold/italic/inline code, `[!callout]` blocks, blockquotes, fenced code blocks, GFM tables, task checkboxes, **clickable `[[wikilinks]]`** that navigate directly across vaults, and a `Formatted` / `Source` view switch.
  - Structured **Obsidian `.canvas` visualizer** showing grouped/colored node cards and node-to-node edge connections, plus Excalidraw detection and OS-native `Open file` launch.
  - **Fullscreen Reader Mode** with a collapsible docked file sidebar (`Files` toggle & `Esc` to exit) so you can browse and read across vaults without leaving fullscreen.
- **Knowledge Vault & Live Agent Activity Graph (`graph.py`, `/api/graph`):** Interactive zoom/pan force graph linking Markdown `[[wikilinks]]`, Canvas connections, currently running CLI processes (PID, working directory, open sessions), and a timestamped **Agent file timeline** showing which agent (`agy`, `opencode`, daily logs, Hell'sGate launches) read or edited which file and when.
- **Raw Clipping Inbox & YouTube Extractor (`MediaExtractor`):** Scans `Agent-Memory/raw/` (or default vault `raw/`) for clips & `draft-by-gemini` drafts, and powers `/api/yt-transcript` (`yt-dlp` zero-token VTT extraction -> optional `local-transcribe` Whisper -> opt-in Gemini API fallback).

### 7. Standalone Webapp Window & Single-Instance Toggle (`webapp.py`, `service.py`)
- Launches in native Chromium/Brave/Chrome/Edge `--app=http://127.0.0.1:8765/` window chrome (`webbrowser` fallback if no Chromium binary is installed).
- Single-instance `hellgate toggle`: on Hyprland Linux, detects existing `127.0.0.1:8765` `--app=` windows and smoothly moves active windows to `special:hellsgate` (handing focus cleanly to the previous top window) or restores them onto the current workspace on repeat press.

---

## Architecture & File Map

```text
HellGate/
├── pyproject.toml                 # Package metadata, CLI scripts (hellgate / hellsgate), tool config
├── LICENSE                        # Source-Available & Mandatory Attribution License (MadBoy11)
├── src/hellgate/
│   ├── cli.py                     # CLI subcommands & doctor check
│   ├── config.py                  # Cross-platform AppPaths (Windows/macOS/Linux) & atomic 0600 IO
│   ├── db.py                      # SQLite schema, migrations, seed platforms & task routes
│   ├── server.py                  # Loopback HTTP API, origin/Sec-Fetch-Site guards, static serving, JobRunner
│   ├── service.py                 # systemd --user, macOS LaunchAgent, & Windows Scheduled Task installer
│   ├── webapp.py                  # Chromium --app= launcher & single-instance window toggle
│   ├── terminal.py                # Detached terminal launcher (systemd scope, clean GUI vs profile env)
│   ├── platforms.py               # Platform detection, installed-only guards, isolated home/skill/MCP sync
│   ├── keys.py                    # Multi-provider LLM client & API key registry
│   ├── secrets.py                 # OS keyring + private 0600 fallback secret store + mask_secret
│   ├── router.py                  # TaskRouter binding workflow slots to agents or keys
│   ├── study.py                   # GATE CS 2027 seed, Drop-Syllabus parser/builder, Tutor/Quiz/Grader
│   ├── schedule.py                # Weekly blocks, To-Dos, weekly habits, history & time audit
│   ├── linux_ryoku.py             # Pomodoro focus tracker & optional Linux Ryoku bar integration
│   ├── vaults.py                  # Workspace registry, nested vaultCatalog indexer & safe note reader
│   ├── graph.py                   # Knowledge graph builder & live/recent agent-to-file telemetry
│   ├── commands.py                # Cross-OS command dictionary, custom snippets & favorites
│   ├── plugins.py                 # Community Plugin SDK, SHA-256 trust pinning & python -I sandbox
│   ├── telemetry.py               # PII-scrubbed local crash log & GitHub issue/feedback bundler
│   ├── media.py                   # YouTube transcript extractor (yt-dlp / Whisper / opt-in Gemini)
│   ├── migrate.py                 # Migrates prior gate-studio progress, schedules, vaults & legacy keys
│   ├── data/                      # Built-in seed syllabus (GATE CS 2027) & OS command dictionary
│   └── static/                    # Bundled Basalt & Split Ember UI + /static/brand/ vector/icon kit
├── docs/                          # BRANDING.md, PLUGIN_SDK.md, and SECURITY.md guides
├── examples/                      # Reference community plugin (hello-hellgate-plugin)
└── tests/
    └── test_hellgate.py           # Cross-platform unit, HTTP security, plugin & telemetry integration tests
```

### Cross-Platform Storage Locations
Overridable anytime via `--root <dir>` or `HELLGATE_CONFIG_DIR` / `HELLGATE_DATA_DIR` / `HELLGATE_CACHE_DIR`:

| OS | Config (`settings.json`, `secrets.json`) | Data (`hellgate.db`, `schedule-store.json`, `profiles/`, `notes/`) | Cache |
| :--- | :--- | :--- | :--- |
| **Linux** | `~/.config/hellgate` | `~/.local/share/hellgate` | `~/.cache/hellgate` |
| **macOS** | `~/Library/Application Support/HellGate` | `~/Library/Application Support/HellGate` | `~/Library/Caches/HellGate` |
| **Windows** | `%APPDATA%\HellGate` | `%LOCALAPPDATA%\HellGate` | `%LOCALAPPDATA%\HellGate\Cache` |

---

## CLI Command Reference

```text
hellgate [--root <dir>] <command>
# Alias: hellsgate [--root <dir>] <command>

  serve [--host 127.0.0.1] [--port 8765] [--open]   Run HTTP server (default if no subcommand)
  open [--tab <name>] [--toggle]                   Launch Chromium/Brave/Edge standalone webapp
  toggle [--tab <name>]                            Minimize active webapp or reopen/focus it
  doctor [--json]                                  Check Python, DB, browser, terminal & CLIs
  install-service [--host ...] [--port ...]        Install & start OS user background daemon
  uninstall-service                                Stop & remove OS user background daemon
  migrate [--obsidian-root <dir>]                  Import gate-studio state, vaults & keys

  agent list                                       Show agent CLIs, binaries & profile counts
  agent connect <platform_id>                      Connect an installed platform CLI
  agent disconnect <platform_id>                   Disconnect a platform CLI
  agent run <platform_id> [account]                Spawn isolated parallel terminal session
  agent auth <platform_id> <account> [--no-browser]  Run isolated interactive OAuth/CLI sign-in
  agent import <platform_id> <account>             Import active host login into isolated profile
  agent remove <platform_id> <account>             Remove profile safely (without touching shared skills)
  agent share-history [--enable | --disable]       Share main chat history across parallel accounts

  cmd [query] [--os linux|macos|windowsPs|windowsCmd] [--cat C] [--json]
                                                   Search Linux / macOS / Windows Command Dictionary

  plugin list                                      List discovered plugins, SHA-256 hashes & trust state
  plugin init <plugin_id> [--dir D] [--name N]     Scaffold a starter community plugin
  plugin validate <path> [--no-probe] [--json]     Audit manifest, AST safety & isolated subprocess probe
  plugin enable <plugin_id> | disable <plugin_id>  Trust-pin SHA-256 hash & enable, or disable a plugin

  report list | clear                              Inspect or clear locally stored scrubbed crash logs
  report preview [--kind bug|feature|feedback]     Build sanitized zero-PII GitHub issue URL & Markdown

  key list                                         List stored API keys (masked previews only)
  key add --label L --provider P [--model M] [--base-url U]
  key delete <key_id>                              Remove an External API key

  study list                                       Print all Study Pathways and completion %
```

---

## Documentation Guides

- **Plugin Developer Kit (SDK):** [`docs/PLUGIN_SDK.md`](docs/PLUGIN_SDK.md) & [`examples/hello-hellgate-plugin/`](examples/hello-hellgate-plugin/)
- **System Security Architecture:** [`docs/SECURITY.md`](docs/SECURITY.md)
- **Core Brand Identity & Split-Portal Logo Kit:** [`docs/BRANDING.md`](docs/BRANDING.md)
- **GitHub Setup, Releases & Maintainer Checklist:** [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md)

---

## Security & Privacy Guarantees

- **Strict Loopback Origin Isolation & Security Headers:** HTTP server binds `127.0.0.1` by default, rejects cross-site `Origin` / `Sec-Fetch-Site: cross-site` mutations (`403`), and sends `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: no-referrer`.
- **Zero Secret Leakage:** Raw API keys never leave OS keyring / `0600` private storage and are never returned by `/api/state`, `/api/keys`, or `hellgate key list`.
- **Zero-Trust Community Plugin Sandbox:** Discovered plugins are disabled by default until explicitly enabled; enabling pins the SHA-256 folder digest and blocks tampered plugins on disk. Python plugins run under `python -I` (`PYTHONNOUSERSITE=1`) with stripped environment variables and no access to host secrets.
- **Privacy-Safe Crash Collection & GitHub Feedback:** Sanitized crash traces never leave your machine automatically. Before opening or submitting to GitHub (`Madboy11/HellGate`), Hell'sGate strips usernames, home paths, hostnames, emails, API keys, and vault contents and shows the exact payload preview.
- **Safe Local File Access & XSS-Safe UI:** `/api/note` constrains reads cleanly within registered workspace roots, and Markdown/Canvas/Graph/Plugin widgets render exclusively via DOM APIs (`zero innerHTML` on user/plugin data).

---

## Development & Tests

```bash
pip install -e ".[dev]"
ruff check src tests
python3 -m compileall -q src tests
node --check src/hellgate/static/app.js src/hellgate/static/gate-boot.js
pytest -v
```

*(Automated GitHub Actions CI verifies every push across `ubuntu-latest`, `windows-latest`, and `macos-latest` on Python `3.11` and `3.12`.)*

---

## License & Mandatory Attribution

**Copyright (c) 2026 MadBoy11.**
Hell'sGate is governed by the custom license in [`LICENSE`](LICENSE):

- **You may** install, run, study, and customize Hell'sGate for your own personal, educational, or internal use.
- **You may NOT** redistribute, publish, re-host, sell, or release Hell'sGate (original or modified) under your own name, brand, or product name.
- **Before sharing any approved modifications or derivatives**, you must prominently display **Original Author: MadBoy11 (`https://github.com/Madboy11/HellGate`)** first, preserve `LICENSE` and all copyright notices intact, and document every modification made on top of the original codebase.
