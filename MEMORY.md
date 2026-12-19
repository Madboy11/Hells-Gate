# MEMORY.md — Hell'sGate

> Current architecture map, module inventory, environment quirks, and live integration notes.

## Package Layout (`src/hellgate/`)
- `config.py` — Cross-platform OS directories (`AppData`/`Application Support`/`XDG`), atomic `0600` writes, `settings.json` persistence (including `termsAccepted`, `crashRelayUrl`, `webappIsolatedProfile`, `autoQuotaReclaimOnReset`), `accept_terms()`, and legacy `gate-studio` migration paths.
- `db.py` — Parameterized SQLite schema & thread-safe connection factory (`14` tables: `pathways`, `pathway_units`, `pathway_topics`, `platforms`, `agent_profiles`, `external_keys`, `task_routes`, `workspaces`, `agent_sessions`, `custom_commands`, `command_favorites`, `crash_reports`, `plugins_state`, `meta`).
- `secrets.py` — Cross-platform secret storage (`secret-tool` / macOS `security` / Windows DPAPI via PowerShell / `0600` file fallback) returning only masked previews externally.
- `keys.py` — External LLM providers (`gemini`, `openai`, `anthropic`, `openrouter`, `openai-compatible`), connectivity testing, structured prompt execution, and Task Routing Matrix persistence.
- `router.py` — Resolves all 7 Task Routing Matrix slots to a connected CLI (`agent:<id>:<acct>`) or external API key (`key:<id>:<model>`).
- `platforms.py` — Installed-only CLI detection (`agy`, `opencode`, `claude`, `codex`, custom), isolated profile dirs with shared skills/MCP symlinks, `agy-cli-manager` quota/failover/reset-reclaim bridge, shared chat history toggle, and parallel launch specs.
- `study.py` — Clean initial start (zero pre-seeded syllabus clutter), AI & offline **Drop-Syllabus** pathway builder, Markdown checklist sync, AI Tutor, Quiz/PYQ generator, and Solution/Mistake grader.
- `schedule.py` — Weekly routine tracker (`mon`–`sun`), recurring/one-time tasks, bulk ingest parser, stopwatch, To-Dos, Habits, Time Audit, and backup export/import.
- `vaults.py` — Multi-workspace file catalog (`vaultCatalog`), `realpath`-guarded Markdown/Canvas preview, Raw Inbox discovery, and `obsidian://` / OS file opening.
- `graph.py` — Interactive Knowledge Vault & Live Agent Activity Graph correlating `[[wikilinks]]`, Canvas edges, live CLI PIDs, AGY transcripts, OpenCode sessions, and daily logs.
- `commands.py` — OS-detected **Command & Terminal Help Center** (`276` everyday commands across `18` categories + `144` multi-stage Package & Desktop App Playbooks, custom snippets, favorites).
- `plugins.py` — Zero-trust Community Plugin SDK (`v1`), Store catalog (`5` packs including `desktop-accent-theme` `v0.2.0`), AST security scanner, `python -I` sandbox (`15` allowlisted `ui:theme` tokens), SHA-256 trust pinning, and semver updater.
- `skills.py` — Registry & cross-agent installer for `7` bundled AI skills (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`).
- `telemetry.py` — Zero-PII crash scrubber (`~`, `<user>`, `<host>`, `<redacted-email>`, `<redacted-secret>`), fingerprint deduplication, global `install_exception_hooks()`, `TERMS.md` loader, and zero-interaction delivery via live Cloudflare Worker relay (`https://hellsgate-crash-relay.vanshgamer1101.workers.dev`), `GITHUB_TOKEN`/`GH_TOKEN`, or authenticated `gh` CLI.
- `media.py` — YouTube URL normalization and transcript extraction (`yt-dlp` VTT -> `local-transcribe` -> opt-in AI routing fallback).
- `linux_ryoku.py` — Optional Linux Ryoku status-bar focus chronometer & Focus Guard integration (safe no-op off Linux or with `HELLGATE_DISABLE_RYOKU=1`).
- `terminal.py` — Detached cross-platform terminal launcher (`systemd-run --user --scope` on Linux, `osascript` on macOS, `wt.exe`/`pwsh`/`cmd` on Windows).
- `webapp.py` — Isolated Chromium/Brave/Edge `--app=` launcher (`webappIsolatedProfile: true`) with update/restore bubble suppression and single-instance `toggle_webapp()`.
- `service.py` — Cross-platform user daemon installer (`systemd --user`, `LaunchAgent`, Windows Scheduled Task) and `ensure_service_running()` auto-start helper.
- `migrate.py` — Idempotent legacy `gate-studio` importer (preserving existing user progress/schedules/vaults).
- `server.py` — Loopback `ThreadingHTTPServer` (`127.0.0.1:8765`), Origin/`Sec-Fetch-Site` guards, CSP, failover loop, background crash sync loop, `installed_cli_ids()`, `/api/terms`, and REST/static routes.
- `cli.py` — Primary console script `hellsgate` (`hellgate` alias): `serve`, `open`, `toggle`, `doctor`, `install-service`, `uninstall-service`, `migrate`, `agent`, `cmd`, `plugin`, `skills`, `report`, `terms`, `key`, `study`.
- `static/` — `index.html`, `styles.css`, `app.js`, `gate-boot.js`, `favicon.svg`, `brand/`, `fonts/` (`IBM Plex Sans`, `Newsreader`).

## Repo Automation & Live Services
- **License & Terms:** Official `Apache-2.0` (`LICENSE` + `NOTICE` mandatory `MadBoy11` attribution under Section 4(d)) and `TERMS.md` (also bundled in `src/hellgate/data/TERMS.md`).
- **Live Crash Relay:** `workers/crash-relay/` (`v1.3`) deployed at `https://hellsgate-crash-relay.vanshgamer1101.workers.dev` (`DEFAULT_CRASH_RELAY_URL` in `telemetry.py`) with native Cloudflare `CRASH_LIMITER` (`5` req/`60s` per IP).
- **GitHub Workflows (`.github/workflows/`):** `ci.yml` (6-target OS × Python matrix), `crash-dedup.yml` (`.github/scripts/dedup_crashes.py` auto-consolidates/closes duplicate crash issues), `docs-sync.yml` (Markdown link check), `pages.yml` (`website/`), `publish-pypi.yml` (OIDC PyPI Trusted Publishing), `wiki-sync.yml` (`docs/wiki/`).
- **Packaging & Community:** Public repo `Madboy11/Hells-Gate` (`v0.2.0`, `main` protected across all 6 CI checks), live on PyPI ([`hellgate 0.2.0`](https://pypi.org/project/hellgate/)), `packaging/aur/hellsgate-bin/` (AUR ready), Discord (`https://discord.gg/Rteh3WXXph`), and Buy Me a Coffee kit (`docs/BUY_ME_A_COFFEE.md`).

## Typical Linux Integration Notes
- `obsidian-web-clipper-custom` posts to `http://127.0.0.1:8765/api/yt-transcript` and `/api/clip-youtube`.
- Optional window shortcut (e.g., `Alt + Space` / `Super + Alt + D` in Hyprland) invokes `hellsgate toggle` (isolated webapp profile under `<data_dir>/webapp-profile`).
- Optional Ryoku bar widget (`gate-focus`) syncs via `~/.local/state/ryoku/plugins/gate-focus/{progress,live,cmd}.json`.
