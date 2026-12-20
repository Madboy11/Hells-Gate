# Hell'sGate Wiki

**Hell'sGate** (`hellsgate`) is a cross-platform, zero-dependency Python `>=3.11` local command center uniting an interactive **Study Hub**, **Weekly Routine & Focus Chronometer**, **Obsidian/Markdown Knowledge Studio & Live Agent Graph**, **Command & Terminal Help Center (`276` OS-Detected Commands & `144` Package/App Playbooks)**, **Multi-Account Agent CLI Orchestrator with Auto-Failover**, **External API Key Vault**, and a dedicated **Plugins & Store** Foundry tab (`ui:theme`, widgets, custom commands, and SHA-256 trust pinning).

---

## 1-Command Auto-Setup (Zero Manual Prerequisites)

Fresh machines and new user accounts can install **`uv`**, managed **Python 3.12** (whenever host Python `< 3.11`), user `PATH`, `hellsgate`, bundled AI skills, and the running OS background daemon in **one command**:

- **Linux & macOS:** `curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash`
- **Windows (PowerShell):** `irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex`

*(Even if installed manually via `uv`/`pip`/`pipx`, running `hellsgate open` or `hellsgate toggle` auto-starts the background daemon transparently if not yet running. Backward-compatible `hellgate` alias also works.)*

---

## Workspace Map (All 8 Studio Rooms)

Hell'sGate organizes every surface cleanly into **Threshold** (daily execution) and **Foundry** (tools, agents, and extensibility) at `http://127.0.0.1:8765/`:

| Group | Tab | Route | Key Capabilities |
|---|---|---|---|
| **Threshold** | **Overview** | `#overview` | Command Gate, study progress telemetry, Mastery Horizon SVG chart, 60-tick Focus Chronometer (+ optional Ryoku sync), pinned To-Dos, System Agent Pool, and live **Plugin Widgets** |
| **Threshold** | **Study Hub** | `#study` | Clean first-run slate, **Drop Syllabus** (AI or deterministic local parser), two-way Markdown checklist sync, **AI Tutor**, **Quiz / PYQ Generator**, and **Solution Grader** |
| **Threshold** | **Routine & Habits** | `#routine` | Weekly timetable (`mon`–`sun`), bulk time-slot parser, Stopwatch, To-Dos (`Pin to Overview`), weekly Habits, History editor, Time Audit, and portable `schedule-store.json` backup |
| **Foundry** | **Notes & Inbox** | `#vaults` | Explorer tree (`All`, `Notes`, `Canvas`, `Logs`, `Drafts`), XSS-safe DOM Markdown & `.canvas` viewer with `[[wikilinks]]` + Fullscreen, YouTube/raw clipping inbox, and **Interactive 60fps Knowledge & Agent Graph** |
| **Foundry** | **Commands** | `#commands` | **Command & Terminal Help Center**: host-OS auto-filtered (`#cmd-os-select` -> `auto`) `276` everyday commands across `18` categories + `144` multi-stage Package & Desktop App Playbooks (`1,076` commands) with inline expand, dedicated package detail page (`#pkg-detail-page`), `Installed on PC` filter, custom macros, and Favorites |
| **Foundry** | **Agents & Keys** | `#agents` | Installed-only CLI detection (`agy`, `opencode`, `claude`, `codex` + custom CLIs), isolated parallel accounts with shared skills/MCP, `+ Add & sign in account`, `Share main history`, per-launch folder picker, **AGY Auto-Failover & Reset Reclaim** (`auto` mode, 5 candidate strategies, Pro/default reclaim, `agent:agy:auto` routing), OS-keychain API Key Vault, and 7-slot Task Routing Matrix |
| **Foundry** | **Plugins & Store** | `#plugins` | Dedicated plugin workbench: 4-step sandbox pipeline strip, **Desktop Accent Theme** live sync card (`ui:theme` full-surfaces vs accent-only toggle), **Plugin store** (`5` curated packs + remote catalog refresh), **Installed** management with SHA-256 trust pinning, **Developer kit** starter generator, and **`+ Add plugin`** |
| **Foundry** | **Settings** | `#settings` | Network & browser launcher settings, runtime & quota-reclaim toggles, **Custom plugin store registry URL**, quick jump card to `#plugins`, **7 Bundled AI Agent Skills**, and **0-PII Crash Vault & GitHub Feedback** |

---

## Where to Find the Plugin Store & Project Website

- **In-App Community Plugin Store (`#plugins`):** Click **Plugins & Store** directly under **Foundry** in the left sidebar (or click **Open Plugins & Store ->** inside **Settings**). From here you can install verified curated packs (including **`desktop-accent-theme`** to mirror your Linux/macOS/Windows accent color with WCAG contrast clamping), refresh the remote catalog, add any GitHub repo via **`+ Add plugin`**, inspect SHA-256 digests, or scaffold a new plugin with **Developer kit**.
- **Project Website & GitHub Pages Portal:** Hell'sGate includes a standalone static product showcase, interactive documentation portal, and searchable **Community Plugin Store Browser** under ``website/`` in the repository, published to GitHub Pages via ``.github/workflows/pages.yml`` at **<https://madboy11.github.io/Hells-Gate/>**.

---

## Wiki & Repository Documentation Map

| Section | Wiki Page | Source Docs (`main` branch) |
|---|---|---|
| Install, OS Daemons & Hotkeys | [Getting Started & Install](https://github.com/Madboy11/Hells-Gate/wiki/Getting-Started-and-Install) | [`docs/installation.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/installation.md) |
| Architecture, CLI, HTTP API & SQLite | [Docs & Architecture Map](https://github.com/Madboy11/Hells-Gate/wiki/Docs-and-Architecture) | [`docs/README.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/README.md) · [`docs/structure.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/structure.md) |
| Plugin Developer Kit (`SDK v1` + `ui:theme`) | [Plugin Development Kit](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Development-Kit) | [`docs/PLUGIN_SDK.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/PLUGIN_SDK.md) |
| Store Architecture & Publishing Guide | [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution) | [`registry/community-plugins.json`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json) |
| All 5 Curated Store Packs | [Community Plugins Directory](https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory) | [`examples/hello-hellgate-plugin`](https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin) |
| Frequently Asked Questions | [FAQ](https://github.com/Madboy11/Hells-Gate/wiki/FAQ) | [`docs/FAQ.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/FAQ.md) |
| Community & Discord Server Kit | [Community & Discord](https://github.com/Madboy11/Hells-Gate/wiki/Community-and-Discord) · [Join Discord](https://discord.gg/Rteh3WXXph) | [`docs/COMMUNITY.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/COMMUNITY.md) |

---

## Highlights for New Users

- **Clean First Start:** Fresh installs begin with **zero pre-seeded clutter** — drop any syllabus outline, connect only the CLIs genuinely installed on your system, and walk through every room interactively via the built-in **Interactive Guide**.
- **Automatic Quota Failover & Reset Reclaim:** When `agy-cli-manager` is present, Hell'sGate monitors 5h & weekly quotas, switches automatically on exhaustion (`agent:agy:auto`), defers gracefully on Secret Service locks, and reclaims your preferred Pro/default account once its reset timer expires.
- **Settings & Terms (`#settings`):** Review [`TERMS.md`](https://github.com/Madboy11/Hells-Gate/blob/main/TERMS.md) (anonymous crash reporting + **Apache License 2.0** attribution to **MadBoy11**), toggle auto-submit or inspect the live Cloudflare Worker relay (`workers/crash-relay/`) and automatic GitHub deduplication (`.github/workflows/crash-dedup.yml`).
- **Standalone Webapp Mode:** Run `hellsgate toggle` (recommended shortcut: `Alt+Space` on Linux Hyprland; default **`Ctrl+Alt+Shift+G`** on Windows Start Menu shortcut to avoid Windows' reserved `Alt+Space` System Menu) to summon or minimize the frameless Basalt & Threshold Ember studio in a single instance.

---

## Support, License & Attribution

Built and maintained by **MadBoy11** ([GitHub](https://github.com/Madboy11/Hells-Gate)) under the **Apache License, Version 2.0** ([`LICENSE`](https://github.com/Madboy11/Hells-Gate/blob/main/LICENSE) + [`NOTICE`](https://github.com/Madboy11/Hells-Gate/blob/main/NOTICE) — free to use, modify, redistribute & sell with attribution to **MadBoy11** preserved). If **Hell'sGate** saves you time on Linux, macOS, or Windows workflows:

[![Buy Me a Coffee](https://img.shields.io/badge/Buy_Me_a_Coffee-Madboy11-EA622C?style=for-the-badge&logo=buy-me-a-coffee&logoColor=EFEAE4)](https://buymeacoffee.com/Madboy11)

<sub>[Project Website](https://madboy11.github.io/Hells-Gate/) &middot; [Wiki](https://github.com/Madboy11/Hells-Gate/wiki) &middot; [Docs](https://github.com/Madboy11/Hells-Gate/blob/main/docs/README.md) &middot; [Issues &amp; Ideas](https://github.com/Madboy11/Hells-Gate/issues/new/choose) &middot; [Buy Me a Coffee](https://buymeacoffee.com/Madboy11)</sub>
