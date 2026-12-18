# Hell'sGate Documentation Map

Complete **0-to-100%** documentation covering installation, every dashboard surface, CLI tooling, plugin development, security boundaries, and contributing.

> **Start with the guide that matches what you need right now:**

## 1. Install, Run & Maintain

| Guide | Covers |
|---|---|
| [Installation & OS Setup](installation.md) | `uv` / `pipx` / `pip` / offline wheel installs, Linux `systemd` + `Alt+Space` toggle, macOS `LaunchAgent`, Windows Scheduled Task, upgrades & uninstall |
| [Frequently Asked Questions (FAQ)](FAQ.md) | Plain-English answers for auto-install, `ui:widget` vs desktop widgets, `desktop-accent-theme`, parallel accounts, webapp container isolation & licensing |
| [CLI Reference](cli.md) | Every `hellsgate` command, flag, `--root` override, exit code & JSON payload (`serve`, `open`, `toggle`, `doctor`, `agent`, `cmd`, `plugin`, `skills`, `report`, `terms`, `key`, `study`) plus `hellgate` alias |
| [Troubleshooting & Diagnostics](troubleshooting.md) | Fixing `agy` isolated keyring auth, active parallel session history locks, missing binaries, Windows PATH, port conflicts & sanitized crash bundles |

## 2. Master Every Surface & Workflow

| Guide | Covers |
|---|---|
| [What Hell'sGate Is](hellsgate.md) | Philosophy, design constraints, and how the local studio surfaces connect |
| [Study Hub & AI Pathways](study-hub.md) | Clean blank Study Hub start, Drop-Syllabus AI & deterministic builder, two-way Markdown sync, AI Tutor, Quiz/PYQ & Solution Grader |
| [Agents & Parallel Accounts](agents-and-accounts.md) | Installed-only CLI detection, interactive OAuth/CLI account onboarding, AGY Auto-Failover & Reset Reclaim, shared skills/MCP sync, shared main chat history & per-launch folder prompt |
| [External API Keys & Task Routing](api-keys-and-routing.md) | Saving keys in OS keychains (`Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, custom endpoints) & mapping all 7 Task Routing Matrix slots |
| [Knowledge Studio & Live Agent Graph](knowledge-studio.md) | Obsidian & Markdown vaults, Explorer tree, DOM Markdown & `.canvas` viewer, Fullscreen Reader, raw/YouTube clipping & live Agent Activity Graph |
| [Command & Terminal Help Center](command-dictionary.md) | 276 OS-detected Linux, macOS, PowerShell & Windows CMD commands across 18 categories (`--os auto`), 144 Package & Desktop App Playbooks (`usbutils`, `pciutils`, `lshw`, `smartmontools`, `strace`, `lsof`, `pacman`, Firefox, VS Code, etc.), inline expand, dedicated package page & `hellsgate cmd` |
| [Routine, Habits & Focus Chronometer](routine-and-timers.md) | Weekly timetable (`mon`–`sun`), pinned To-Dos, weekly habits, Time Audit, 60-tick Pomodoro chronometer & optional Linux Ryoku bar sync |
| [UI, Design System & Interaction Language](ui-ux.md) | Basalt & Threshold Ember tokens, `ui:theme` desktop accent syncing, Split-Portal opening reveal, 8-room guided tour, Settings toggles & responsive containment |

## 3. Architecture, Extensibility & Governance

| Guide | Covers |
|---|---|
| [Repository Structure & Storage Map](structure.md) | Complete map of all Python modules, static web studio, SQLite schema, tests, references & OS config/data/cache paths |
| [Brand Identity & Core Logo Kit](BRANDING.md) | Split-Portal mark geometry, vector/icon assets in `static/brand/`, monochrome rules & contrast-verified palette |
| [Community Plugin SDK (`v1`) & Store](PLUGIN_SDK.md) | **Plugins & Store** (`#plugins`), all 5 Store packs, **`ui:theme`** + `desktop-accent-theme`, manifest schema, isolated `python -I` protocol, SHA-256 trust pinning & [`hello-hellgate-plugin`](../examples/hello-hellgate-plugin/README.md) |
| [Comprehensive GitHub Wiki Sources](wiki/Home.md) | 0-to-100 multi-page Wiki (`docs/wiki/` -> `https://github.com/Madboy11/Hells-Gate/wiki`) covering install, architecture, SDK, Store publishing & curated packs |
| [Project Website & Interactive Portal](../website/index.html) | Standalone static site (`website/` -> `https://madboy11.github.io/Hells-Gate/` via GitHub Pages) with interactive Docs/SDK portal, Plugin Store browser, Builder & FAQs |
| [Community & Discord Server Blueprint](COMMUNITY.md) | Community growth strategy, plugin/rice showcase channels & copy-paste Discord setup kit |
| [Buy Me a Coffee & Showcase Kit](BUY_ME_A_COFFEE.md) | Copy-paste BMC tagline/bio/tiers, cover banner, GitHub Social Preview & Profile README spotlight |
| [System Security & Privacy Architecture](SECURITY.md) | Threat boundaries, loopback HTTP guards, keyring vs `0600` secret storage, `realpath` workspace containment & zero-PII scrubbing |
| [Development & Quality Gates](development.md) | Dev server workflow, static checks (`ruff`, `node --check`, `compileall`), test suite & Playwright visual verification |
| [GitHub Setup, Releases & Packaging](GITHUB_SETUP.md) | Repository About metadata, social preview, issue labels, branch protection, wheel releases & installation distribution |
| [Engineering Roadmap](roadmap.md) | Measurable milestones for startup speed, desktop packaging, offline LLM endpoints & plugin signing |
| [Architecture Decisions (`DECISIONS.md`)](../DECISIONS.md) | Recorded ADRs explaining core stack & isolation choices |
| [Engineering Rules (`AGENTS.md`)](../AGENTS.md) | Non-negotiable coding standards for human & AI contributors |
| [Contributing](../CONTRIBUTING.md) · [Terms](../TERMS.md) · [Security Policy](../SECURITY.md) · [Changelog](../CHANGELOG.md) · [Notice](../NOTICE) · [License](../LICENSE) | Community governance, anonymous crash-reporting Terms, vulnerability reporting, release notes & Apache-2.0 license (`MadBoy11` attribution) |
