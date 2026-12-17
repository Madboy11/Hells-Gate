# Changelog

Notable changes to **Hell'sGate** (`Madboy11/HellGate`). Detailed subsystem guides live in [`docs/`](docs/README.md).

## Unreleased

### Added
- **Interactive Package Playbooks & Expanded Linux Command Directory:** Expanded `commands_dictionary.json` to `88+` beginner-to-pro Linux/cross-OS commands across `18` categories (including collapsible **Examples & tips** + package deep-links) and added `packages_directory.json` (**33** clickable multi-stage Package Playbooks covering **Install -> Setup -> Daily -> Debug -> Clean -> Remove**, `hellgate cmd --packages`, and `hellgate cmd --pkg <name>`).
- **Bundled `hellsgate` & Companion AI Agent Skills (`src/hellgate/skills/`, `skills.py`, `hellgate skills`):** Ships `hellsgate` (complete dashboard/CLI/Plugin SDK assistant skill), `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, and `ai-dev-pipeline` inside the Python wheel with automatic install during `hellgate install-service` plus 1-click **Settings -> Bundled AI agent skills** sync.
- **Per-Launch Destination Prompt (`askLaunchDirOnEveryLaunch`):** Clicking **Launch**, **Run parallel**, **Relay chat**, or **TUI dashboard** now prompts for the target working folder inside `#cwd-modal` (`Launch terminal here`), with an inline `Ask every time` switch synced cleanly to **Settings** (`3a9da10`).
- **Expanded Runtime Settings Toggles:** Added dedicated toggle cards inside **Settings** for per-launch destination prompting, shared conversation history, cold-launch gate animation (`gateIntroEnabled`), automatic study Markdown sync, `obsidian://` deep links, last-tab restoration (`rememberLastTab`), local anonymized crash collection, **Hide/Show all page guides**, and companion tool path overrides (`3a9da10`).
- **GitHub Maintainer Checklist (`docs/GITHUB_SETUP.md`) & Full Documentation Suite:** Added 0-to-100% guides across `docs/`, governance specs (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `NOTICE`, `CHANGELOG.md`), PR template, showcase media (`docs/media/`), and automated Markdown link checks in `.github/workflows/docs-sync.yml`.
- **Shared Main Conversation History Across Parallel Accounts:** Added `shareAgentHistory`, **`Share main history`** on the Antigravity card, and `hellgate agent share-history` so parallel agent profiles share chat history while isolating OAuth credentials (`88ee52e`).
- **Core Split-Portal Logo Kit & Brand System (`docs/BRANDING.md`):** Standardized the Chalk Bone (`#EFEAE4`) + Threshold Ember (`#EA622C`) + 45° diamond keystone symbol across app icons, favicons, lockups, `README.md`, and slowed smooth ~`2.86s` `--cinematic` opening gate (`eb6d22e`, `88ee52e`).
- **Redesigned Account Auth (`#acct-modal`, `hellgate agent auth|add|import`):** Replaced empty skeleton-only account creation with real interactive OAuth/CLI authentication (`AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1`), active-session import, and automatic `agy-cli-manager` synchronization (`eb6d22e`).
- **Cross-OS Command Dictionary (`#tab-commands`, `hellgate cmd`):** Added 58 searchable Linux, macOS, PowerShell, and Windows CMD recipes across 16 categories with risk tags, Favorites, custom entries, and plugin command packs (`eb6d22e`).
- **Privacy-Safe Crash Collection & GitHub Feedback (`telemetry.py`, `hellgate report`):** Captures scrubbed local crash logs (stripping OS usernames, home directories, emails, API keys, and tokens) with full Markdown payload preview before GitHub submission (`eb6d22e`).
- **Zero-Trust Community Plugin SDK (`plugins.py`, `docs/PLUGIN_SDK.md`, `examples/hello-hellgate-plugin/`):** Added SHA-256 tamper pinning, static AST checks, `python -I` stripped-env execution, and `hellgate plugin init|validate|enable|disable|list` (`eb6d22e`).

### Fixed
- **Medium-Viewport Overflow & Table Containment:** Eliminated horizontal overflow on `920px–1180px` / half-screen windows via `min-width: 0` grid guards, `.table-wrap` scroll containment, and responsive `.platform-grid` tracks (`53cd805`).
- **Fullscreen Graph Studio & Pulse Timeline:** Docked **Agents & timeline** on the left, added Viewport Fullscreen mode (`Esc` exit), interactive 60fps draggable graph physics, dark custom folder dropdown (`#cwd-menu`), 12-bucket activity sparkline, and `Focus` / `Read` node deep-links (`2ecd8d0`, `53cd805`).
- **Daemon-Independent Parallel Terminals & Windows/macOS CI Parity:** Scoped Linux spawned terminals into independent `systemd-run --user --scope` units with `KillMode=process`, resolved cross-platform binary/path handling, and stabilized all 6 GitHub Actions test targets (`1b5568c`, `c29834a`).
- **Single-Instance Webapp Toggle & Installed-Only CLI Guards:** Added `hellgate toggle` for minimize/reopen window toggling, enforced installed-only connection state for external CLIs (`claude`, `codex`, `opencode`, `agy`), deduplicated duplicate Antigravity cards, and unified branding as **Hell'sGate** (`edc6185`, `c6cabc5`).

## [0.1.0] - 2026-12-16

### Added
- **Initial Cross-Platform Release (`4e251dd`):** Pure Python `>=3.11` stdlib server (`ThreadingHTTPServer` + SQLite), Study Hub seeded with **GATE CS 2027** (`338` topics across `11` sections), **Drop Syllabus** AI/offline Pathway Builder, **AI Tutor**, **Quiz/PYQ Generator**, **Solution Grader**, Weekly **Routine & Habits**, **Focus Chronometer**, **External API Key Vault** (`Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, custom endpoints), **Task Routing Matrix**, **Notes & Inbox Knowledge Studio**, and cross-platform CLI (`serve`, `open`, `doctor`, `install-service`, `migrate`, `agent`, `key`, `study`).
- **Knowledge Studio Reader & Attribution License (`08094ff`, `cfc0968`):** Added nested workspace/folder/file Explorer (`vaultCatalog`), XSS-safe DOM Markdown renderer with `[[wikilinks]]`, Canvas & Excalidraw support, Fullscreen Reader, comprehensive `README.md`, and custom Source-Available & Attribution License (`MadBoy11`).
