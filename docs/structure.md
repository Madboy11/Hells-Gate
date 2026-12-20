# Repository Structure & Storage Map

Architecture rule: every module owns **one coherent boundary**. OS adaptations (`config.py`, `secrets.py`, `terminal.py`, `service.py`, `webapp.py`) stay cleanly separated from domain managers and HTTP handlers.

## Top-Level Layout

```text
Hells-Gate/
├── pyproject.toml                 # Package metadata, console scripts (hellsgate primary + hellgate alias), Ruff/Pytest config
├── VERSION                        # Current release version (0.2.0)
├── LICENSE                        # Apache License, Version 2.0 (Apache-2.0)
├── NOTICE                         # Mandatory MadBoy11 attribution (Apache-2.0 Section 4(d)) & third-party notices
├── TERMS.md                       # Installation & first-run Terms & Conditions (zero-PII crash collection + attribution)
├── README.md                      # Primary landing showcase, quickstart & documentation map
├── CHANGELOG.md                   # Chronological release and development changelog
├── CONTRIBUTING.md                # Contributor guide, quality gates & PR rules
├── CODE_OF_CONDUCT.md             # Contributor Covenant 2.1
├── SECURITY.md                    # Vulnerability reporting policy
├── AGENTS.md                      # Authoritative engineering rules for human & AI contributors
├── DECISIONS.md                   # Architecture Decision Records (ADR-001 to ADR-005)
├── PRD.md                         # Product requirements specification
├── WORKFLOWS.md                   # Release & quality verification workflow
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md   # Standard PR verification checklist
│   ├── ISSUE_TEMPLATE/            # bug_report.yml, feature_request.yml, config.yml
│   ├── workflows/
│   │   ├── ci.yml                 # 6-target OS × Python matrix (Ubuntu/macOS/Windows × 3.11/3.12)
│   │   ├── crash-dedup.yml        # Automatically links and closes duplicate GitHub crash report issues
│   │   ├── docs-sync.yml          # Automated Markdown relative link & media validator
│   │   ├── pages.yml              # Safe GitHub Pages deployment for website/ (https://madboy11.github.io/Hells-Gate/)
│   │   ├── publish-pypi.yml       # OIDC PyPI Trusted Publishing on published GitHub Releases
│   │   └── wiki-sync.yml          # Syncs docs/wiki/*.md to GitHub Wiki on push
│   └── scripts/
│       └── dedup_crashes.py       # Stdlib GitHub API crash deduplication & issue-closing script
├── docs/                          # Full 0-to-100% guides, docs/wiki/ sources & docs/media/ screenshots/SVGs
├── packaging/
│   └── aur/hellsgate-bin/         # Arch AUR PKGBUILD, .SRCINFO, desktop entry & maintainer guide
├── registry/
│   └── community-plugins.json     # Public Community Plugin Store index (GitHub PR submissions, 5 packs)
├── scripts/
│   ├── install.sh                 # Zero-dependency 1-command Linux/macOS bootstrapper (Terms, uv, Python 3.12, PATH, daemon)
│   ├── install.ps1                # Zero-dependency 1-command Windows PowerShell bootstrapper (Terms, uv, Python 3.12, PATH, Startup app & shortcuts)
│   ├── build_website.py           # Generates all 14 multi-page website/ HTML files from scripts/site_content.py
│   └── site_content.py            # Single source of truth for website docs, FAQs & navigation
├── workers/
│   └── crash-relay/               # Live Cloudflare Worker v1.3 anonymous crash intake & CRASH_LIMITER edge rate limit
├── website/                       # Standalone static Project Website, interactive Docs/SDK portal & Plugin Store browser
│   ├── index.html, styles.css, app.js, .nojekyll
│   └── assets/                    # Self-hosted IBM Plex Sans & Newsreader fonts, brand SVGs, media & community-plugins.json
├── examples/
│   └── hello-hellgate-plugin/     # Working reference plugin implementing Community Plugin SDK v1
├── references/                    # Pinned contracts (HTTP/SQLite, OS spec, Agent CLIs, LLM HTTP APIs)
├── src/hellgate/                  # Installable Python package
└── tests/
    └── test_hellgate.py           # Cross-platform unit, HTTP security, SDK & telemetry test suite
```

## Python Modules (`src/hellgate/`)

### Core Infrastructure & OS Adapters

| File | Responsibility |
|---|---|
| `cli.py` | CLI entry point exposing `hellsgate` (and `hellgate` alias) (`serve`, `open`, `toggle`, `doctor`, `install-service`, `uninstall-service`, `migrate`, `agent`, `cmd`, `plugin`, `report`, `key`, `study`) |
| `config.py` | OS-native `AppPaths` (`resolve_paths`), `--root` and env var overrides (`HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, `HELLGATE_CACHE_DIR`, `HELLGATE_HOST`, `HELLGATE_PORT`), atomic writes & validated `settings.json` (`default_settings`) |
| `db.py` | Thread-safe SQLite manager (`Database`), full relational schema (14 tables), initial `DEFAULT_PLATFORMS` & `DEFAULT_TASK_ROUTES` defaults |
| `server.py` | Loopback `ThreadingHTTPServer`, CORS & `Origin` / `Sec-Fetch-Site` mutation protection, CSP/security headers, background `JobRunner` & AGY failover watcher, JSON endpoints & bundled static delivery |
| `service.py` | Cross-platform user daemon & autostart installer (`systemd --user`, `LaunchAgent`, Windows Startup app + Start Menu/Desktop `.lnk` shortcuts via `pythonw.exe`), `is_service_healthy()` & `ensure_service_running()` auto-start/detached fallback |
| `updater.py` | Cross-platform startup update checker (`stable` PyPI/GitHub Releases & `main` commit SHA) and detached OS updater (stops locked Windows processes before `uv tool install --force`, skips editable dev checkouts) |
| `webapp.py` | Chromium/Brave/Chrome/Edge `--app=` launcher and single-instance `toggle_webapp()` (Hyprland `special:hellsgate` + Windows Win32 `ctypes` minimize/restore/focus) |
| `terminal.py` | Detached interactive terminal launcher (`systemd-run --user --scope` on Linux, `osascript` on macOS, `wt.exe`/`pwsh`/`cmd` on Windows) with clean GUI vs `PROFILE_ENV_KEYS` separation |
| `secrets.py` | Native OS keyring integration (`secret-tool`, macOS `security`, Windows DPAPI `ProtectedData`) + `0600` fallback file + `mask_secret()` |

### Domain Managers

| File | Responsibility |
|---|---|
| `study.py` | Study Pathways engine: `parse_outline_text` offline parser, AI Drop-Syllabus structuring/save, custom learning tracks, topic progress toggles, Markdown sync, AI Tutor, Quiz/PYQ & Solution Grader |
| `platforms.py` | Installed-only CLI detection (`find_binary`), platform connect/disconnect/binary override, isolated profile creation/deletion with skill & MCP linking (`sync_platform_profile_assets`), `agy-cli-manager` quota/cooldown telemetry, **AGY Auto-Failover & Reset Reclaim** (`set_agy_failover`, `reconcile_agy_failover`), interactive OAuth/CLI auth (`run_account_auth_blocking`), `toggle_shared_history()`, and terminal launch execution |
| `keys.py` | External API Key registry & direct HTTPS LLM callers (`gemini`, `openai`, `anthropic`, `openrouter`, `openai-compatible`), provider connection test, and Task Routing Matrix persistence |
| `router.py` | Resolves any of the 7 Task Routing Matrix slots (`resolve_target`) into either a connected CLI execution (`execute_text` / `launch_interactive`) or an External API key HTTP call |
| `schedule.py` | Cross-platform Routine Tracker (`mon`–`sun` blocks), To-Dos with Overview pinning, weekly Habits & streaks, history editor, stopwatch, Time Audit, and backup JSON export/import |
| `linux_ryoku.py` | Cross-platform 60-tick Focus Chronometer & Break Focus Guard tracker (`FocusTracker`), syncing optionally to Linux Ryoku desktop focus files unless `HELLGATE_DISABLE_RYOKU=1` |
| `vaults.py` | Registered workspace/Obsidian Vault manager (`WorkspaceManager`), nested `scan_catalog()` directory tree indexer (`vaultCatalog`), raw inbox discovery, `realpath` containment guard, and `obsidian://` / OS file opening |
| `graph.py` | `build_knowledge_and_agent_graph()`: parses `[[wikilinks]]`, Markdown links, and Canvas connections; correlates live running agent PIDs, AGY brain transcripts, OpenCode sessions, Obsidian daily logs, and `agent_sessions` launches |
| `commands.py` | `CommandDictionaryManager`: OS-detected default filtering (`_detect_host_os_key`, `--os auto`), **276** built-in Linux/macOS/PowerShell/CMD commands (`data/commands_dictionary.json`), **144** clickable install-to-uninstall package & desktop app playbooks (`data/packages_directory.json` with `installCommands` & binary detection), custom commands, favorites & plugin packs |
| `skills.py` | Bundled AI Agent Skills registry (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`) & cross-agent installer (`~/.agents/skills`, etc.) |
| `plugins.py` | Zero-trust Community Plugin SDK (`v1`) & **Plugins & Store** (`#plugins`, `PluginManager`): curated Store registry (`5` packs), safe HTTPS/archive/GitHub/local installer, AST security scanner, SHA-256 tamper pinning, isolated `python -I` runner (`5s` timeout), **`ui:theme`** strict CSS token sanitizer (`ALLOWED_THEME_TOKENS`), and starter scaffolder |
| `telemetry.py` | Privacy-first `CrashReporter`: deterministic regex & local user scrubbing (`sanitize_text`), anonymous environment summary (`build_anonymous_diagnostics`), SQLite local crash log, GitHub Issue URL/Markdown bundler & optional `gh` submission |
| `media.py` | YouTube URL canonicalization and transcript extraction pipeline (`yt-dlp` VTT -> `local-transcribe` -> opt-in AI routing fallback) |
| `migrate.py` | Idempotent importer (`migrate_gate_studio`) bringing legacy `gate-studio` progress/schedules and default Obsidian vaults cleanly into Hell'sGate |

### Bundled Package Assets (`src/hellgate/`)

- **`data/commands_dictionary.json`** — **276** structured cross-OS & everyday shell commands across **18** categories (`272` Linux, `236` macOS, `213` PowerShell, `174` CMD).
- **`data/packages_directory.json`** — **144** clickable multi-stage Package, CLI Utility & Desktop App Playbooks (`1,076` commands across **9** categories including `usbutils`/`lsusb`, `pciutils`/`lspci`, `lshw`, `smartmontools`, `strace`, `lsof`, `pacman`, `yay`, `apt`, `dnf`, `flatpak`, `brew`, `winget`, `systemd`, `hyprland`, `niri`, `docker`, and `18` desktop apps).
- **`data/plugin_registry.json` & `data/plugin_packs/*/`** — Curated Store catalog & **5** starter/community packs (`hello-hellgate-plugin`, `docker-ops-pack`, `git-worktree-flow`, `hyprland-wayland-pack`, **`desktop-accent-theme`**).
- **`skills/`** — 7 bundled AI skills (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`) installed cleanly into detected agent directories.
- **`static/index.html`, `styles.css`, `app.js`, `gate-boot.js`** — Bundled single-page web studio (`importlib.resources` zipimport-safe) + self-hosted `IBM Plex Sans` & `Newsreader` fonts (`static/fonts/`).
- **`static/brand/`** — Master Split-Portal SVG logos, monochrome stencils, `favicon.ico`, PNG icons (`192px`/`512px`/`apple-touch-icon`), and `site.webmanifest`.

---

## SQLite Database Schema (`hellgate.db`)

All tables use parameterized queries inside `Database.connect()` (`src/hellgate/db.py`, `PRAGMA foreign_keys = ON`):

| Table | Purpose |
|---|---|
| `pathways` | Top-level study tracks dropped or imported by the user |
| `pathway_units` | Numbered sections/units belonging to a pathway (`ON DELETE CASCADE`) |
| `pathway_topics` | Individual syllabus items with `done`, `done_at`, `details`, and legacy keys |
| `platforms` | Configured built-in (`agy`, `opencode`, `claude`, `codex`) and custom agent CLIs (`connected`, `binary_path`, args templates) |
| `agent_profiles` | Saved isolated multi-account profile records per platform |
| `external_keys` | API key metadata (`label`, `provider`, `base_url`, `default_model`, `secret_ref`, `masked_preview`, `enabled`) — never raw keys |
| `task_routes` | 7 Task Routing Matrix mappings (`pathway_builder`, `tutor`, `quiz_pyq`, `solution_grader`, `raw_ingest`, `yt_fallback`, `general_chat`) |
| `workspaces` | Registered Obsidian vaults and local Markdown workspace directories |
| `agent_sessions` | History of Hell'sGate-launched agent sessions (`platform_id`, `account_name`, `cwd`, `started_at`) |
| `custom_commands` | User-added custom snippets inside Command Dictionary |
| `command_favorites` | Starred Command Dictionary IDs |
| `crash_reports` | Scrubbed local crash reports, fingerprints, delivery status (`submitted`, `duplicate`, `queued_terms`, `queued_no_auth`, `failed`), and linked GitHub issue URLs |
| `plugins_state` | Installed community plugin opt-in state and pinned SHA-256 folder digest (`trusted_sha256`) |
| `meta` | Key-value state & preferences (`schema_version`, migration stamps, `plugin_theme_mode`, `plugin_store_remote_cache`) |

---

## Cross-Platform Storage Locations

Every path resolves automatically per OS and can be overridden cleanly with `hellsgate --root <dir>` or `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, and `HELLGATE_CACHE_DIR`:

| Platform | Config Directory (`settings.json`, `secrets.json`) | Data Directory (`hellgate.db`, `schedule-store.json`, `profiles/`, `plugins/`, `notes/`) | Cache Directory |
|---|---|---|---|
| **Linux** | `~/.config/hellgate` | `~/.local/share/hellgate` | `~/.cache/hellgate` |
| **macOS** | `~/Library/Application Support/HellGate` | `~/Library/Application Support/HellGate` | `~/Library/Caches/HellGate` |
| **Windows** | `%APPDATA%\HellGate` | `%LOCALAPPDATA%\HellGate` | `%LOCALAPPDATA%\HellGate\Cache` |
