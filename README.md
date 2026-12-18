<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="src/hellgate/static/brand/hellsgate-lockup-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="src/hellgate/static/brand/hellsgate-lockup-light.svg">
  <img alt="Hell'sGate" src="src/hellgate/static/brand/hellsgate-lockup-light.svg" width="520" />
</picture>

# Hell'sGate

**Threshold & Foundry** &middot; *One local command center, zero cloud lock-in.*

A cross-platform personal command hub, **Linux / macOS / Windows Command Dictionary**, **Study & AI Pathway studio**, **multi-account agent orchestrator**, **External API Key router**, and **Knowledge Vault & Live Agent Graph** — built cleanly in Python `>=3.11` with zero third-party runtime dependencies.

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0_(MadBoy11)-EA622C?style=for-the-badge)](LICENSE)
[![CI](https://github.com/Madboy11/Hells-Gate/actions/workflows/ci.yml/badge.svg)](https://github.com/Madboy11/Hells-Gate/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-191716?style=for-the-badge&logo=python&logoColor=EFEAE4)](pyproject.toml)

[![Linux](https://img.shields.io/badge/Linux-0d0d0d?style=for-the-badge&logo=linux&logoColor=white)](docs/installation.md#linux)
[![macOS](https://img.shields.io/badge/macOS-0d0d0d?style=for-the-badge&logo=apple&logoColor=white)](docs/installation.md#macos)
[![Windows](https://img.shields.io/badge/Windows-0d0d0d?style=for-the-badge&logo=windows&logoColor=white)](docs/installation.md#windows)
[![SQLite Local-First](https://img.shields.io/badge/Storage-SQLite_%2B_OS_Keyring-0d0d0d?style=for-the-badge)](docs/SECURITY.md)

<kbd>[Install](#install)</kbd> &middot; <kbd>[Docs Portal](https://madboy11.github.io/Hells-Gate/docs/)</kbd> &middot; <kbd>[Plugins &amp; SDK](https://madboy11.github.io/Hells-Gate/plugins/)</kbd> &middot; <kbd>[FAQ](https://madboy11.github.io/Hells-Gate/faq/)</kbd> &middot; <kbd>[Community](https://madboy11.github.io/Hells-Gate/community/)</kbd> &middot; <kbd>[Repo Markdown Docs](docs/README.md)</kbd> &middot; <kbd>[Contributing](CONTRIBUTING.md)</kbd>

</div>

<img src="docs/media/hero-overview.png" alt="Hell'sGate Command Overview showing the 60-tick focus chronometer, syllabus mastery curve, pinned directives, and system agent pool" width="100%" />

<table>
  <tr>
    <td width="33%"><img src="docs/media/study-hub.png" alt="Study Hub with custom syllabus pathways and Drop syllabus builder" width="100%" /><br /><sub><b>Study Hub.</b> Clean start with <b>Drop Syllabus</b> AI &amp; offline pathway builder, Markdown checklist sync, AI Tutor, Quiz &amp; Grader.</sub></td>
    <td width="33%"><img src="docs/media/agents-keys.png" alt="Agents &amp; Keys managing isolated multi-account pools, quotas, and Auto-Failover" width="100%" /><br /><sub><b>Agents &amp; Keys.</b> Connect installed CLIs, run isolated parallel accounts, manage AGY Auto-Failover &amp; Reset Reclaim, and route API keys.</sub></td>
    <td width="33%"><img src="docs/media/commands-dict.png" alt="Command &amp; Terminal Help Center showing OS-detected Linux everyday commands and Switch OS selector" width="100%" /><br /><sub><b>Command &amp; Terminal Help Center.</b> 276 OS-detected everyday commands (with Switch OS selector) plus 144 inline-expandable &amp; full-page package/app playbooks.</sub></td>
  </tr>
  <tr>
    <td width="33%"><img src="docs/media/vault-studio.png" alt="Notes & Inbox Knowledge Studio with hierarchical tree and formatted Markdown reader" width="100%" /><br /><sub><b>Knowledge Studio.</b> Workspace tree, category filters, XSS-safe DOM Markdown renderer, clickable <code>[[wikilinks]]</code>, Canvas & fullscreen reader.</sub></td>
    <td width="33%"><img src="docs/media/vault-graph.png" alt="Interactive Knowledge Vault Graph and Live Agent File Timeline" width="100%" /><br /><sub><b>Vault &amp; Agent Graph.</b> Interactive 60fps physics graph linking Markdown/Canvas files, running CLI processes, and an activity pulse timeline.</sub></td>
    <td width="33%"><img src="docs/media/plugins-store.png" alt="Plugins &amp; Store Foundry tab showing the 4-step sandbox pipeline, Desktop Accent Theme, and all 5 Store packs" width="100%" /><br /><sub><b>Plugins &amp; Store.</b> Dedicated Foundry tab with 5 Store packs, <code>ui:theme</code> Desktop Accent Theme sync, SHA-256 trust pinning &amp; <code>python -I</code> Developer Kit.</sub></td>
  </tr>
</table>

<div align="center"><sub>Real interface screenshots captured cleanly from the standalone Hell'sGate loopback web studio.</sub></div>

---

## What It Is

**Hell'sGate** (`hellsgate`) unifies the daily tools developers and learners juggle across terminals, notes, focus timers, study roadmaps, and multiple AI coding CLIs into **one fast, loopback-only local dashboard**:

- **Zero external PyPI runtime dependencies:** Pure Python `>=3.11` standard library (`ThreadingHTTPServer` + `sqlite3` + `urllib.request`) serving a bundled static HTML/CSS/JS studio. Installs in seconds with `uv`, `pipx`, or `pip`.
- **Multi-platform agent orchestration without credential leaks:** Detects genuinely installed CLIs (`agy`, `opencode`, `claude`, `codex`, plus custom binaries), creates isolated account profiles that still **share your skills, rules, and MCP configs**, supports **shared main conversation history** across parallel profiles (`agy-cli-manager` integrated), provides **AGY Auto-Failover & Reset Reclaim** (`auto` mode, candidate strategies, Pro/default reset reclaim, `agent:agy:auto`), and asks which project folder to target before launching a terminal (`askLaunchDirOnEveryLaunch`, toggleable anytime).
- **Study Hub & AI Syllabus Engine:** Starts clean with zero clutter alongside a **Drop Syllabus** builder that turns any pasted outline or syllabus into trackable SQLite + Obsidian Markdown checklists via your routed CLI, External API key, or deterministic local parser, plus interactive onboarding walkthroughs on every tab.
- **External API Key Vault & Task Routing Matrix:** Stores `Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, and custom OpenAI-compatible keys inside your OS keyring (`secret-tool`, macOS Keychain, Windows DPAPI) or `0600` private storage, returning masked hints only while routing each capability independently.
- **Knowledge Studio & Live Agent Graph:** Indexes multiple Markdown workspaces / Obsidian Vaults cleanly (`Explorer`, `Formatted` Markdown & `.canvas` viewer, `Fullscreen` reader, YouTube/raw ingestion inbox) plus a real-time force-directed graph tracking running agent processes and touched files.
- **OS-Detected Command & Terminal Help Center (`#commands`):** Built-in **276 everyday command dictionary** (`272` Linux / `236` macOS / `213` PowerShell / `174` CMD, filtered automatically to your host OS via `--os auto`) + **144 major package, CLI utility & desktop app playbooks** (with inline quick-install drawer + dedicated package detail page, `hellsgate cmd`).
- **Dedicated Plugins & Store Foundry Tab (`#plugins`) & Project Website (`website/`):** Browse **5 curated Store packs** including **`desktop-accent-theme`** (`ui:theme` OS accent & WCAG-clamped dark surface mirroring across Linux/macOS/Windows), install GitHub repos or archives via **`+ Add plugin`** under `python -I` + SHA-256 trust pinning (`hellsgate plugin`), and explore the standalone **Project Website & Interactive SDK/Store Portal** at `https://madboy11.github.io/Hells-Gate/` (`website/`).

Read [`docs/hellsgate.md`](docs/hellsgate.md) for the full design philosophy and system overview.

---

## Supported Platforms

| OS | Background Service | Standalone Webapp | Interactive Terminals | Keyring Backend | Guide |
|---|---|---|---|---|---|
| **Linux** (Wayland / X11) | `systemd --user` (`KillMode=process`) | Brave / Chrome / Chromium / Edge `--app=` + `Alt+Space` toggle | `kitty`, `ghostty`, `alacritty`, `wezterm`, `foot`, `gnome-terminal`, `konsole`, `xterm` via `systemd-run --scope` | `secret-tool` (D-Bus Secret Service) + `0600` fallback | [`docs/installation.md#linux`](docs/installation.md#linux) |
| **macOS** (Apple Silicon & Intel) | `LaunchAgent` (`io.madboy.hellgate.plist`) | Chrome / Brave / Edge `--app=` or Safari fallback | `Terminal.app` / `iTerm2` via `osascript` | `security` Keychain CLI + `0600` fallback | [`docs/installation.md#macos`](docs/installation.md#macos) |
| **Windows** (10 & 11) | Scheduled Task (`HellGateDashboard` via `pythonw.exe`) | Edge / Chrome / Brave `--app=` | Windows Terminal (`wt.exe`), PowerShell (`pwsh`), CMD | PowerShell DPAPI `ProtectedData` + user ACL fallback | [`docs/installation.md#windows`](docs/installation.md#windows) |

---

## Install

### 1-Command Auto-Setup (Recommended — Linux, macOS, Windows)

No pre-installed `uv`, Python `3.11+`, or second service command required — the bootstrapper automatically installs **`uv`**, provisions managed **Python 3.12** (if host Python is missing or `< 3.11`), configures your `PATH`, installs `hellsgate`, starts the persistent background daemon (`GET /api/health` -> `200`), syncs the 7 bundled AI skills, and opens the dashboard:

**Linux & macOS:**

```bash
curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash
```

**Windows (PowerShell 5.1+ / 7+):**

```powershell
irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex
```

*(Running inside a local clone? Run `./scripts/install.sh` or `.\scripts\install.ps1` directly — it auto-detects `.` cleanly. Installers prompt to confirm the [`TERMS.md`](TERMS.md) anonymous crash-reporting & Apache-2.0 notice; pass `--accept-terms` / `-AcceptTerms` for automated CI runs. Also supports `--from <wheel|path|url>`, `--with-agy-manager`, `--no-open`, `--no-service`, `--host`, and `--port`.)*

> **Private or Offline Sharing:** While `Madboy11/Hells-Gate` is private, target machines need GitHub HTTPS/SSH credentials with repository access or a built wheel (`python -m build` -> `dist/hellgate-0.1.0-py3-none-any.whl`) passed via `./scripts/install.sh --from ./hellgate-0.1.0-py3-none-any.whl`. See [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md).

### Manual Package Install (`uv`, `pipx`, or `pip`)

```bash
# uv (Linux, macOS, Windows)
uv tool install git+https://github.com/Madboy11/Hells-Gate.git

# Over SSH or offline wheel
uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git
uv tool install hellgate-0.1.0-py3-none-any.whl

# pipx or source clone
pipx install git+https://github.com/Madboy11/Hells-Gate.git
git clone https://github.com/Madboy11/Hells-Gate.git && cd Hells-Gate && python3 -m pip install .
```

Manual installs don't need a separate service step either: **`hellsgate open`** and **`hellsgate toggle`** automatically detect when the background server isn't reachable, install/start the daemon for your user, wait for `/api/health`, and open the standalone frameless webapp window (`hellsgate doctor` verifies OS paths anytime).

*(Backward-compatible `hellgate` alias also invokes the exact same CLI entry point.)*

---

## Day to Day

```bash
hellsgate toggle                         # Open/focus or minimize the standalone dashboard window
hellsgate doctor --json                  # Check Python, DB, browser, terminal, and detected CLIs
hellsgate cmd "find port"                # Search everyday commands filtered to your detected host OS
hellsgate agent add agy work             # Create & authenticate a parallel isolated AGY account
hellsgate agent share-history --enable   # Merge & link main chat history across parallel AGY accounts
hellsgate agent run agy work             # Spawn an isolated parallel session keeping shared skills/MCP
hellsgate cmd --pkg lsusb                # Read full Install -> Setup -> Daily -> Debug -> Uninstall playbook (resolves usbutils)
hellsgate skills install                 # Sync hellsgate, hyprland-rice, unslop & self-learning skills to agents
hellsgate plugin validate ./my-plugin    # Audit a Community Plugin manifest, AST & isolated sandbox
hellsgate report preview --kind bug      # Preview a zero-PII scrubbed GitHub bug/crash report
```

Upgrading an existing `uv` installation:

```bash
uv tool install --force git+https://github.com/Madboy11/Hells-Gate.git
hellsgate install-service
```

See [`docs/cli.md`](docs/cli.md) for the complete command reference.

---

## Where Things Are

Hell'sGate includes complete **0-to-100%** documentation organized under [`docs/`](docs/README.md):

| Guide | What It Covers |
|---|---|
| [`docs/README.md`](docs/README.md) | Master documentation map organized by task and module. |
| [`docs/hellsgate.md`](docs/hellsgate.md) | Philosophy, design principles, and how every subsystem fits together. |
| [`docs/installation.md`](docs/installation.md) | Step-by-step installation, service setup, Chromium `--app=`, hotkeys & migration across Linux, macOS, and Windows. |
| [`docs/structure.md`](docs/structure.md) | Complete source tree map (`src/hellgate/`, `static/`, `tests/`), SQLite tables, and OS storage paths. |
| [`docs/cli.md`](docs/cli.md) | Every `hellsgate` subcommand, flag, environment variable, and JSON output format (plus `hellgate` compatibility alias). |
| [`docs/study-hub.md`](docs/study-hub.md) | Clean start Study Pathways, Drop Syllabus AI/offline builder, Markdown sync, Tutor, Quiz & Grader. |
| [`docs/agents-and-accounts.md`](docs/agents-and-accounts.md) | Installed-only CLI detection, interactive account auth, AGY Auto-Failover & Reset Reclaim, shared skills/MCP, shared chat history, and per-launch folder prompt. |
| [`docs/api-keys-and-routing.md`](docs/api-keys-and-routing.md) | External API Key Vault (`Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, custom endpoints) & Task Routing Matrix. |
| [`docs/knowledge-studio.md`](docs/knowledge-studio.md) | Obsidian & Markdown workspaces, DOM Markdown/Canvas reader, YouTube/raw inbox, and interactive Knowledge & Agent Graph. |
| [`docs/command-dictionary.md`](docs/command-dictionary.md) | **Command & Terminal Help Center:** 276 OS-detected commands across 18 categories + 144 package & desktop app playbooks (`usbutils`, `pciutils`, `strace`, `pacman`, `docker`, Firefox, VS Code, etc.). |
| [`docs/routine-and-timers.md`](docs/routine-and-timers.md) | Weekly routine timetable, To-Dos, weekly Habits, Time Audit, Focus Chronometer & optional Ryoku bar sync. |
| [`docs/ui-ux.md`](docs/ui-ux.md) | Basalt & Threshold Ember design tokens, `ui:theme` adaptive syncing, Split-Portal opening animation, 8-room studio navigation & shortcuts. |
| [`docs/BRANDING.md`](docs/BRANDING.md) | Split-Portal vector kit, monochrome stencils, app icons, palette hex tokens & clear-space rules. |
| [`docs/PLUGIN_SDK.md`](docs/PLUGIN_SDK.md) | Zero-trust Community Plugin SDK (`v1`), **Plugins & Store** (`#plugins`), **`ui:theme`** + `desktop-accent-theme`, GitHub distribution (`registry/community-plugins.json`) & [`examples/hello-hellgate-plugin/`](examples/hello-hellgate-plugin/README.md). |
| [`docs/wiki/Home.md`](docs/wiki/Home.md) | Comprehensive **0-to-100%** multi-page **GitHub Wiki** sources (`docs/wiki/` -> synced cleanly to `Madboy11/Hells-Gate/wiki`). |
| [`website/index.html`](website/index.html) | Standalone **Project Website** & interactive Docs/SDK + Plugin Store portal (`https://madboy11.github.io/Hells-Gate/` via `.github/workflows/pages.yml`). |
| [`docs/SECURITY.md`](docs/SECURITY.md) | Full threat & isolation model: loopback HTTP guards, keychains, `realpath` traversal checks & PII scrubbing. |
| [`docs/development.md`](docs/development.md) | Local dev server workflow, quality gates (`ruff`, `pytest`, `node --check`, Brave UI audit) & adding features cleanly. |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Diagnostics playbook (`doctor`, AGY keyring bypass, active session locks, Windows PATH, anonymized crash reporting). |
| [`docs/FAQ.md`](docs/FAQ.md) | Project FAQs covering auto-install, `ui:widget` vs desktop widgets, `desktop-accent-theme`, multi-account history/failover, webapp isolation & licensing. |
| [`docs/COMMUNITY.md`](docs/COMMUNITY.md) | Community growth playbook, Plugin Store PR track & ready-to-deploy **Discord Server Blueprint**. |
| [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md) | Maintainer checklist: social preview, labels, branch protection, wheel releases & repository publishing. |
| [`docs/roadmap.md`](docs/roadmap.md) | Performance baselines, packaging, local model connectors & telemetry roadmap. |
| [`TERMS.md`](TERMS.md) | Installation Terms & Conditions for anonymous zero-PII crash reporting and attribution. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Contributor rules, code organization & pull request gates. |
| [`CHANGELOG.md`](CHANGELOG.md) | Chronological release and development changelog. |

---

## FAQ

Quick answers to common questions (see [`docs/FAQ.md`](docs/FAQ.md) or the [searchable website FAQ](https://madboy11.github.io/Hells-Gate/#faq) for the full list):

- **Do I need Python 3.11+, `uv`, or a second start command after installing?** No — `scripts/install.sh` / `scripts/install.ps1` auto-install `uv` and Python `3.12` (when missing), register the daemon, sync skills, and open the dashboard. Manual `hellsgate open` / `hellsgate toggle` also auto-starts the background daemon transparently.
- **What is `Hello Hell'sGate` (`hello-hellgate-plugin`) and is it a desktop widget?** It is the official SDK v1 starter example. Its `ui:widget` permission adds a sandboxed **in-app Overview card** (`#overview` -> Trusted community plugin widgets), not a floating OS desktop widget outside Hell'sGate.
- **Where are plugins managed?** Open **Foundry -> Plugins & Store** (`#plugins`) inside Hell'sGate, browse online at [https://madboy11.github.io/Hells-Gate/#store](https://madboy11.github.io/Hells-Gate/#store), or run `hellsgate plugin store --refresh` / `hellsgate plugin install desktop-accent-theme`.
- **Why do parallel accounts keep my skills and chat history?** Skills and MCP directories link safely from your primary home directory while credentials stay isolated; enabling **`Share main history`** links main chat history across parallel profiles, and **AGY Auto-Failover** rotates accounts & reclaims Pro/default when quotas reset.
- **How can I join the community or set up a team Discord?** Read [`docs/COMMUNITY.md`](docs/COMMUNITY.md) for the Plugin & Study showcase tracks plus the full copy-paste Discord Server Blueprint.

---

## Security & Privacy Highlights

- **Strict Loopback & Origin Isolation:** Bound by default to `127.0.0.1` (`http://127.0.0.1:8765/`). Rejects cross-origin `Origin` and `Sec-Fetch-Site: cross-site` mutations (`HTTP 403`) and attaches `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: no-referrer`.
- **Zero Secret Leakage:** Plaintext API keys stay exclusively in OS keychains (`secret-tool` / macOS `security` / Windows DPAPI) or `0600` private storage and are never returned by HTTP endpoints or CLI lists.
- **Zero-Trust Plugin Sandbox:** Community plugins stay disabled until reviewed and SHA-256 hash-pinned, pass AST safety validation, and run isolated inside `python -I` with stripped environment variables.
- **Zero-PII Telemetry & Auto-Dedup Policy:** During installation (or first run via [`TERMS.md`](TERMS.md)), users confirm strictly anonymous crash reporting. Usernames, home directories, emails, tokens, API secrets, and vault contents are stripped locally before automatic submission to GitHub, and duplicate crash issues are automatically consolidated and closed.

See [`docs/SECURITY.md`](docs/SECURITY.md) and [`SECURITY.md`](SECURITY.md) for details.

---

## Credits and License

- **Original Author:** **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`)
- Released under the **Apache License, Version 2.0** ([`LICENSE`](LICENSE)): open-source software that anyone may freely use, modify, build upon, redistribute, and commercially sell, provided [`LICENSE`](LICENSE), copyright headers, and the mandatory [`NOTICE`](NOTICE) attribution crediting **Original Work & Author: Hell'sGate by MadBoy11 (`https://github.com/Madboy11/Hells-Gate`)** are preserved across all redistributions and derivative works (see [`TERMS.md`](TERMS.md)).

---

<div align="center">

<a href="https://buymeacoffee.com/Madboy11">
  <img src="https://img.shields.io/badge/Buy_Me_a_Coffee-Madboy11-EA622C?style=for-the-badge&logo=buy-me-a-coffee&logoColor=EFEAE4" alt="Buy Me a Coffee for Madboy11" />
</a>

<sub>Built by <strong>MadBoy11</strong> &middot; <a href="https://madboy11.github.io/Hells-Gate/">Website</a> &middot; <a href="https://github.com/Madboy11/Hells-Gate/wiki">Wiki</a> &middot; <a href="docs/FAQ.md">FAQ</a> &middot; <a href="docs/README.md">Docs</a> &middot; <a href="docs/COMMUNITY.md">Community</a> &middot; <a href="https://github.com/Madboy11/Hells-Gate/issues/new/choose">Feedback &amp; Issues</a> &middot; <a href="https://buymeacoffee.com/Madboy11">Support on Buy Me a Coffee</a></sub>

</div>
