<div align="center">

<img src="docs/media/readme-hero-portal.svg" alt="Hell'sGate — Threshold and Foundry local-first command studio by MadBoy11" width="100%" />

<p><strong>Threshold &amp; Foundry</strong> &middot; <em>One local command center, zero cloud lock-in.</em></p>

[![PyPI](https://img.shields.io/pypi/v/hellgate?style=for-the-badge&color=EA622C&labelColor=191716&logo=pypi&logoColor=EFEAE4)](https://pypi.org/project/hellgate/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0_(MadBoy11)-EA622C?style=for-the-badge)](LICENSE)
[![CI](https://github.com/Madboy11/Hells-Gate/actions/workflows/ci.yml/badge.svg)](https://github.com/Madboy11/Hells-Gate/actions/workflows/ci.yml)
[![CodeRabbit Reviews](https://img.shields.io/coderabbit/prs/github/Madboy11/Hells-Gate?style=for-the-badge&color=EA622C&labelColor=191716&logo=coderabbit&logoColor=EFEAE4)](https://coderabbit.ai)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-191716?style=for-the-badge&logo=python&logoColor=EFEAE4)](pyproject.toml)
[![Discord](https://img.shields.io/badge/Discord-Join_Community-191716?style=for-the-badge&logo=discord&logoColor=EFEAE4)](https://discord.gg/Rteh3WXXph)

[![Linux](https://img.shields.io/badge/Linux-121010?style=for-the-badge&logo=linux&logoColor=EFEAE4)](docs/installation.md#linux)
[![macOS](https://img.shields.io/badge/macOS-121010?style=for-the-badge&logo=apple&logoColor=EFEAE4)](docs/installation.md#macos)
[![Windows](https://img.shields.io/badge/Windows-121010?style=for-the-badge&logo=windows&logoColor=EFEAE4)](docs/installation.md#windows)
[![Local SQLite + OS Keyring](https://img.shields.io/badge/Storage-SQLite_%2B_OS_Keyring-121010?style=for-the-badge)](docs/SECURITY.md)

<kbd>[Install](#install)</kbd> &middot; <kbd>[Tour](#inside-the-studio)</kbd> &middot; <kbd>[Architecture](#architecture-and-privacy)</kbd> &middot; <kbd>[Plugin SDK](#build-a-plugin)</kbd> &middot; <kbd>[Docs Portal](https://madboy11.github.io/Hells-Gate/docs/)</kbd> &middot; <kbd>[FAQ](https://madboy11.github.io/Hells-Gate/faq/)</kbd> &middot; <kbd>[Discord](https://discord.gg/Rteh3WXXph)</kbd> &middot; <kbd>[Support](docs/BUY_ME_A_COFFEE.md)</kbd>

</div>

<br />

<img src="docs/media/hero-overview.png" alt="Hell'sGate Command Overview showing the 60-tick focus chronometer, syllabus mastery curve, pinned directives, and system agent pool" width="100%" />

<table>
  <tr>
    <td width="33%"><img src="docs/media/study-hub.png" alt="Study Hub with custom syllabus pathways and Drop syllabus builder" width="100%" /><br /><sub><b>Study Hub.</b> Clean start with <b>Drop Syllabus</b> AI &amp; offline pathway builder, Markdown checklist sync, AI Tutor, Quiz &amp; Grader.</sub></td>
    <td width="33%"><img src="docs/media/agents-keys.png" alt="Agents &amp; Keys managing isolated multi-account pools, quotas, and Auto-Failover" width="100%" /><br /><sub><b>Agents &amp; Keys.</b> Connect installed CLIs, run isolated parallel accounts, manage AGY Auto-Failover &amp; Reset Reclaim, and route API keys.</sub></td>
    <td width="33%"><img src="docs/media/commands-dict.png" alt="Command &amp; Terminal Help Center showing OS-detected Linux everyday commands and Switch OS selector" width="100%" /><br /><sub><b>Command &amp; Terminal Help Center.</b> 276 OS-detected everyday commands (with Switch OS selector) plus 144 inline-expandable &amp; full-page package/app playbooks.</sub></td>
  </tr>
  <tr>
    <td width="33%"><img src="docs/media/vault-studio.png" alt="Notes &amp; Inbox Knowledge Studio with hierarchical tree and formatted Markdown reader" width="100%" /><br /><sub><b>Knowledge Studio.</b> Workspace tree, category filters, XSS-safe DOM Markdown renderer, clickable <code>[[wikilinks]]</code>, Canvas &amp; fullscreen reader.</sub></td>
    <td width="33%"><img src="docs/media/vault-graph.png" alt="Interactive Knowledge Vault Graph and Live Agent File Timeline" width="100%" /><br /><sub><b>Vault &amp; Agent Graph.</b> Interactive 60fps physics graph linking Markdown/Canvas files, running CLI processes, and an activity pulse timeline.</sub></td>
    <td width="33%"><img src="docs/media/plugins-store.png" alt="Plugins &amp; Store Foundry tab showing the 4-step sandbox pipeline, Desktop Accent Theme, and all 5 Store packs" width="100%" /><br /><sub><b>Plugins &amp; Store.</b> Dedicated Foundry tab with 5 Store packs, <code>ui:theme</code> Desktop Accent Theme sync, SHA-256 trust pinning &amp; <code>python -I</code> Developer Kit.</sub></td>
  </tr>
</table>

<div align="center"><sub>Real interface screenshots captured from the standalone Hell'sGate loopback web studio.</sub></div>

---

## Inside the Studio

**Hell'sGate** (`hellsgate`) unifies the daily tools developers and learners juggle across terminals, notes, focus timers, study roadmaps, and multiple AI coding CLIs into **one fast, loopback-only local dashboard** built in pure Python `>=3.11` with zero third-party PyPI runtime dependencies.

| Surface | Room | What It Replaces or Unifies |
|---|---|---|
| **Threshold** | `#overview` · `#routine` · `#study` | 60-tick focus chronometer, weekly timetable, pinned To-Dos, Habits, Time Audit, **Drop Syllabus** AI &amp; offline builder, AI Tutor, Quiz &amp; Grader with two-way Markdown sync. |
| **Foundry** | `#vaults` · `#commands` · `#agents` · `#keys` · `#plugins` | Multi-vault Obsidian/Markdown &amp; `.canvas` reader, live 60fps agent file graph, **276 OS-detected commands + 144 app playbooks**, isolated multi-account CLI pools (`agy`, `opencode`, `claude`, `codex`) with **AGY Auto-Failover &amp; Reset Reclaim**, OS-keyring API Key Vault, and **Plugins &amp; Store** (`desktop-accent-theme` via `ui:theme`). |

**Supported hosts:** Linux (`systemd --user` + `secret-tool`), macOS (`LaunchAgent` + Keychain `security`), and Windows 10/11 (Startup app + Start Menu/Desktop shortcuts, `Ctrl+Alt+Shift+G` toggle hotkey + DPAPI). See [`docs/installation.md`](docs/installation.md) and [`docs/hellsgate.md`](docs/hellsgate.md) for details.

---

## Install

<img src="docs/media/readme-terminal.svg" alt="Animated Hell'sGate terminal quickstart demonstrating 1-command install, OS-detected command search, desktop-accent-theme plugin install, and doctor check" width="100%" />

No pre-installed `uv`, Python `3.11+`, or second service command required. The bootstrapper installs `uv`, provisions managed Python `3.12` if needed, configures `PATH`, starts the persistent loopback daemon (`/api/health` -> `200`), syncs the 7 bundled AI skills, and opens the dashboard.

<details open>
<summary><b>PyPI Package — <code>uv</code>, <code>pipx</code>, or <code>pip</code> (Linux, macOS, Windows)</b></summary>

```bash
uv tool install hellgate      # Recommended (fast, isolated)
pipx install hellgate         # Alternative isolated CLI
python3 -m pip install hellgate
```

Installs both **`hellsgate`** (primary) and **`hellgate`** (alias) with zero third-party runtime dependencies. Run **`hellsgate open`** (or **`hellsgate toggle`**) to auto-start the daemon and confirm [`TERMS.md`](TERMS.md) on first launch.

</details>

<details>
<summary><b>Linux &amp; macOS — 1-Command Auto-Setup (no Python/uv needed)</b></summary>

```bash
curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash
```

Running from a local clone? Execute `./scripts/install.sh` directly. Installers prompt to confirm the [`TERMS.md`](TERMS.md) anonymous crash-reporting and Apache-2.0 notice.

</details>

<details>
<summary><b>Windows (PowerShell 5.1+ / 7+) — 1-Command Auto-Setup</b></summary>

```powershell
irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex
```

Running from a local clone? Execute `.\scripts\install.ps1`. Use `-AcceptTerms` for non-interactive runs, `-NoOpenOnLogon` for silent server-only startup, or `-Hotkey Ctrl+Alt+G` (`none` to disable; default **`Ctrl+Alt+Shift+G`** avoids Windows' reserved `Alt+Space` System Menu). Hell'sGate appears directly in **Task Manager -> Startup apps** and the **Start Menu** so no terminal is needed.

</details>

<details>
<summary><b>Manual Install (<code>uv</code>, <code>pipx</code>, <code>pip</code>, Offline Wheel, CI Flags)</b></summary>

```bash
# Latest PyPI package (recommended)
uv tool install hellgate

# Direct from GitHub / SSH / offline wheel
uv tool install git+https://github.com/Madboy11/Hells-Gate.git
uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git
uv tool install hellgate-0.2.0-py3-none-any.whl

# pipx or source clone
pipx install hellgate
git clone https://github.com/Madboy11/Hells-Gate.git && cd Hells-Gate && python3 -m pip install .

# Non-interactive installer flags
./scripts/install.sh --accept-terms --no-open
./scripts/install.sh --from ./dist/hellgate-0.2.0-py3-none-any.whl --with-agy-manager
```

Manual installs auto-start the background daemon the first time you run **`hellsgate open`** or **`hellsgate toggle`**. Both `hellsgate` (primary) and `hellgate` (compatibility alias) work identically.

</details>

<details>
<summary><b>Day-to-Day CLI Command Deck</b></summary>

```bash
hellsgate toggle                         # Open, focus, or minimize the standalone dashboard window
hellsgate doctor --json                  # Check Python, DB, browser, terminal, and detected CLIs
hellsgate cmd "find port"                # Search everyday commands filtered to your host OS
hellsgate cmd --pkg lsusb                # Read full Install -> Setup -> Daily -> Debug playbook
hellsgate agent add agy work             # Create & authenticate an isolated parallel AGY account
hellsgate agent share-history --enable   # Link main chat history across parallel AGY accounts
hellsgate agent run agy work             # Launch isolated account keeping shared skills/MCP
hellsgate skills install                 # Sync bundled AI skills to agent configs
hellsgate plugin validate ./my-plugin    # Audit manifest, AST, and python -I sandbox probe
hellsgate report preview --kind bug      # Inspect a zero-PII scrubbed diagnostic bundle
hellsgate terms status                   # Verify Terms acceptance state
```

Upgrade an existing `uv` install:

```bash
uv tool upgrade hellgate && hellsgate install-service
```

Full reference: [`docs/cli.md`](docs/cli.md).

</details>

> **Offline or Airgapped Install:** Need to install without internet access? Build a portable wheel (`python -m build` -> `dist/hellgate-0.2.0-py3-none-any.whl`) and pass it via `--from` (or install directly with `uv tool install`). See [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md).

---

## Architecture and Privacy

<details open>
<summary><b>Interactive Architecture Map — Threshold · Foundry · Sandbox · Zero-PII Relay</b></summary>

```mermaid
flowchart LR
  subgraph UI["Standalone Loopback Webapp (127.0.0.1:8765)"]
    TH["Threshold: Overview, Routine, Study"]
    FD["Foundry: Vaults, Commands, Agents, Keys, Plugins"]
  end

  subgraph CORE["Pure Python >= 3.11 Core (server.py)"]
    DB["SQLite WAL State + Markdown Sync"]
    KR["OS Keyring (secret-tool / Keychain / DPAPI)"]
    AG["Multi-Account Pool + AGY Auto-Failover"]
    SB["Plugin Sandbox (SHA-256 + AST + python -I)"]
  end

  subgraph RELAY["Zero-PII Crash Pipeline"]
    SC["Local Scrubber (telemetry.py)"]
    CF["Cloudflare Worker Relay (v1.2)"]
    GH["GitHub Issues + Auto-Dedup Action"]
  end

  TH --> DB
  FD --> DB
  FD --> KR
  FD --> AG
  FD --> SB
  CORE -->|"On crash + Terms accepted"| SC
  SC -->|"HTTPS POST, 0 PII"| CF
  CF -->|"Server-side PAT"| GH
```

</details>

<img src="docs/media/readme-privacy-shield.svg" alt="Animated zero-PII crash-reporting pipeline from local redaction through the Cloudflare Worker relay to GitHub auto-dedup" width="100%" />

<details>
<summary><b>Inspect Exact Zero-PII Crash Redaction (Before vs. After)</b></summary>

Every crash report is scrubbed locally by `sanitize_text()` in [`src/hellgate/telemetry.py`](src/hellgate/telemetry.py) **before** leaving your machine:

```diff
# Before local scrubbing (never transmitted)
- File "/home/alex/Projects/secret-app/sync.py", line 42
- Host: alex-workstation · User: alex · Email: alex@example.com
- Authorization: Bearer ghp_EXAMPLE_TOKEN_VALUE
- GET https://api.example.com/v1?api_key=sk-EXAMPLE_KEY

# After local scrubbing (exact payload format sent to relay)
+ File "~/Projects/secret-app/sync.py", line 42
+ Host: <host> · User: <user> · Email: <redacted-email>
+ Authorization: Bearer <redacted-secret>
+ GET https://api.example.com/v1?api_key=<redacted>
```

End users need **zero Cloudflare or `gh` setup**. Maintainer-side relay keeps `GITHUB_TOKEN` server-side, rate-limits traffic, checks SHA-256 crash fingerprints before creating issues, and `.github/workflows/crash-dedup.yml` closes any racing duplicates automatically.

</details>

- **Strict Loopback & Origin Isolation:** Bound to `127.0.0.1` with `Origin` and `Sec-Fetch-Site: cross-site` mutation blocking (`HTTP 403`), strict `CSP`, `X-Frame-Options: DENY`, `nosniff`, and `Referrer-Policy: no-referrer`.
- **Zero Secret Leakage:** API keys live only in OS keychains or `0600` private storage; HTTP routes and CLI listings return masked hints only.
- **Zero-Trust Plugin Sandbox:** Community plugins remain disabled until reviewed, SHA-256 hash-pinned, AST-audited, and executed inside `python -I` with stripped environment variables.
- **Terms & Transparency:** Anonymous crash collection is confirmed during install (or first run via [`TERMS.md`](TERMS.md)). Read [`docs/SECURITY.md`](docs/SECURITY.md) and [`SECURITY.md`](SECURITY.md) for the full threat model.

---

## Build a Plugin

Extend Hell'sGate with sandboxed `ui:widget` Overview cards, `commands:contribute` dictionary packs, or `ui:theme` desktop accent syncing (like **`desktop-accent-theme`**, pre-listed in **Foundry -> Plugins & Store** (`#plugins`) and online at [`website/`](website/index.html) -> `https://madboy11.github.io/Hells-Gate/#store`).

<details>
<summary><b>Build &amp; Validate a Plugin in 60 Seconds (SDK v1)</b></summary>

1. Create `hellgate-plugin.json`:

```json
{
  "schemaVersion": 1,
  "id": "my-hello-plugin",
  "name": "My Hello Plugin",
  "version": "0.1.0",
  "minAppVersion": "0.1.0",
  "author": "You",
  "license": "Apache-2.0",
  "description": "Adds a sandboxed Overview card inside Hell'sGate.",
  "permissions": ["commands:contribute", "ui:widget"],
  "entrypoints": { "python": "plugin.py", "commands": "commands.json" }
}
```

2. Create `plugin.py` (isolated JSON stdin/stdout protocol under `python -I`):

```python
import json, os, sys

def handle(request: dict) -> dict:
    action = request.get("action") or "health"
    if action == "health":
        return {"ok": True, "pluginId": os.environ.get("HELLGATE_PLUGIN_ID", "my-hello-plugin"), "version": "0.1.0"}
    if action == "widget":
        ctx = request.get("context") or {}
        return {
            "ok": True,
            "widget": {
                "title": "My Hello Plugin",
                "subtitle": "Sandboxed community widget",
                "badge": "v0.1.0",
                "stats": [{"label": "Pathways", "value": str(ctx.get("pathwayCount", 0))}],
                "items": [],
            },
        }
    return {"ok": False, "error": f"Unknown action: {action}"}

if __name__ == "__main__":
    print(json.dumps(handle(json.loads(sys.stdin.read() or "{}"))))
```

3. Validate and test locally:

```bash
hellsgate plugin validate ./my-hello-plugin
```

Full SDK reference: [`docs/PLUGIN_SDK.md`](docs/PLUGIN_SDK.md) and [`examples/hello-hellgate-plugin/`](examples/hello-hellgate-plugin/README.md).

</details>

---

## Where Things Are

Complete **0-to-100%** documentation lives under [`docs/`](docs/README.md) and online at [`https://madboy11.github.io/Hells-Gate/`](https://madboy11.github.io/Hells-Gate/):

| Guide | What It Covers |
|---|---|
| [`docs/README.md`](docs/README.md) | Master documentation map organized by task and module. |
| [`docs/hellsgate.md`](docs/hellsgate.md) | Philosophy, design principles, and how every subsystem fits together. |
| [`docs/installation.md`](docs/installation.md) | Service setup, Chromium `--app=`, hotkeys & migration across Linux, macOS, and Windows. |
| [`docs/structure.md`](docs/structure.md) | Source tree map (`src/hellgate/`, `static/`, `tests/`), SQLite tables, and OS storage paths. |
| [`docs/cli.md`](docs/cli.md) | Every `hellsgate` subcommand, flag, env var, and JSON output format. |
| [`docs/study-hub.md`](docs/study-hub.md) | Clean start Study Pathways, Drop Syllabus AI/offline builder, Markdown sync, Tutor, Quiz & Grader. |
| [`docs/agents-and-accounts.md`](docs/agents-and-accounts.md) | Installed-only CLI detection, account auth, AGY Auto-Failover & Reset Reclaim, shared skills/history. |
| [`docs/api-keys-and-routing.md`](docs/api-keys-and-routing.md) | External API Key Vault & Task Routing Matrix across 7 capability slots. |
| [`docs/knowledge-studio.md`](docs/knowledge-studio.md) | Obsidian & Markdown vaults, DOM Markdown/Canvas reader, raw inbox & live Agent Graph. |
| [`docs/command-dictionary.md`](docs/command-dictionary.md) | 276 OS-detected commands across 18 categories + 144 package & desktop app playbooks. |
| [`docs/routine-and-timers.md`](docs/routine-and-timers.md) | Weekly timetable, To-Dos, Habits, Time Audit, 60-tick Chronometer & optional Ryoku bar sync. |
| [`docs/ui-ux.md`](docs/ui-ux.md) | Basalt & Threshold Ember tokens, `ui:theme` syncing, Split-Portal reveal & 8-room navigation. |
| [`docs/BRANDING.md`](docs/BRANDING.md) | Split-Portal vector kit, monochrome stencils, app icons, hex tokens & clear-space rules. |
| [`docs/PLUGIN_SDK.md`](docs/PLUGIN_SDK.md) | Zero-trust Plugin SDK (`v1`), **Plugins & Store** (`#plugins`), **`ui:theme`** & `desktop-accent-theme`. |
| [`docs/wiki/Home.md`](docs/wiki/Home.md) | Multi-page **GitHub Wiki** sources (`docs/wiki/` -> `Madboy11/Hells-Gate/wiki`). |
| [`website/index.html`](website/index.html) | Standalone **Project Website** & Store Portal (`https://madboy11.github.io/Hells-Gate/`). |
| [`docs/SECURITY.md`](docs/SECURITY.md) | Loopback HTTP guards, keychains, `realpath` traversal checks & PII scrubbing. |
| [`docs/development.md`](docs/development.md) | Dev server workflow, quality gates (`ruff`, `pytest`, `node --check`) & adding features. |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Diagnostics playbook (`doctor`, AGY keyring, session locks, Windows PATH, crash reports). |
| [`docs/FAQ.md`](docs/FAQ.md) | Full 20-question FAQ covering auto-install, widgets, themes, accounts & licensing. |
| [`docs/COMMUNITY.md`](docs/COMMUNITY.md) | Community tracks, Plugin Store PR flow & copy-paste **Discord Server Blueprint**. |
| [`docs/BUY_ME_A_COFFEE.md`](docs/BUY_ME_A_COFFEE.md) | Copy-paste Buy Me a Coffee kit, support tiers, BMC banner & GitHub Social Preview guide. |
| [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md) | Maintainer checklist: social preview, labels, branch protection, wheels & publishing. |
| [`docs/roadmap.md`](docs/roadmap.md) | Performance baselines, packaging, local model connectors & telemetry roadmap. |
| [`TERMS.md`](TERMS.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CHANGELOG.md`](CHANGELOG.md) | Crash-reporting & attribution Terms, PR rules, and chronological changelog. |

---

## FAQ

<details>
<summary><b>Do I need Python 3.11+, <code>uv</code>, or Cloudflare setup before installing?</b></summary>

No. `scripts/install.sh` and `scripts/install.ps1` auto-install `uv` and Python `3.12` when missing, register the daemon, sync skills, and open the dashboard. Anonymous crash reporting routes through the maintainer-hosted Cloudflare relay automatically — end users configure nothing.

</details>

<details>
<summary><b>Is <code>hello-hellgate-plugin</code> a floating OS desktop widget?</b></summary>

No. Its `ui:widget` permission renders a sandboxed **in-app Overview card** inside `#overview` -> *Trusted community plugin widgets*, keeping plugins strictly inside the Hell'sGate sandbox boundary.

</details>

<details>
<summary><b>Where are plugins managed and installed?</b></summary>

Open **Foundry -> Plugins & Store** (`#plugins`), browse online at [`https://madboy11.github.io/Hells-Gate/#store`](https://madboy11.github.io/Hells-Gate/#store), or run `hellsgate plugin store --refresh` and `hellsgate plugin install desktop-accent-theme`.

</details>

<details>
<summary><b>Why do parallel accounts keep my skills and main chat history?</b></summary>

Skills and MCP directories link safely from your primary home directory while auth credentials stay isolated. Enabling **Share main history** links main chat history across parallel profiles, and **AGY Auto-Failover** rotates accounts and reclaims Pro/default when quotas reset.

</details>

Full 20-question list: [`docs/FAQ.md`](docs/FAQ.md) or the [searchable website FAQ](https://madboy11.github.io/Hells-Gate/#faq).

---

> **Branching & Stability Note:** Active development, maintenance, and plugin work happen on the **`dev`** branch (keeping two separate timelines so **`main`** always stays stable and release-ready for PyPI, installers, and GitHub Releases). See [`CONTRIBUTING.md`](CONTRIBUTING.md), [`GOVERNANCE.md`](GOVERNANCE.md), [`SUPPORT.md`](SUPPORT.md), [`SECURITY.md`](SECURITY.md), [`ACCESSIBILITY.md`](ACCESSIBILITY.md), and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## Contribute in 5 Minutes

If **Hell'sGate** helps your workflow, give the repo a **Star** so more developers discover it — and jump into [`good first issue`](https://github.com/Madboy11/Hells-Gate/labels/good%20first%20issue) tasks (15-line Command Dictionary entries, package playbooks, `ui:theme` / widget plugins, or cross-OS polish). All PRs target **`dev`** and get automated CI across Linux/macOS/Windows plus **CodeRabbit** reviews.

---

## Credits and License

- **Original Author:** **MadBoy11** ([`github.com/Madboy11/Hells-Gate`](https://github.com/Madboy11/Hells-Gate))
- Released under the **Apache License, Version 2.0** ([`LICENSE`](LICENSE)): open-source software that anyone may freely use, modify, build upon, redistribute, and commercially sell, provided [`LICENSE`](LICENSE), copyright headers, and the mandatory [`NOTICE`](NOTICE) attribution crediting **Original Work &amp; Author: Hell'sGate by MadBoy11 (`https://github.com/Madboy11/Hells-Gate`)** are preserved across all redistributions and derivative works (see [`TERMS.md`](TERMS.md)).

<br />

<div align="center">

<a href="https://buymeacoffee.com/Madboy11">
  <img src="docs/media/bmc-cover.png" alt="Support Hell'sGate on Buy Me a Coffee — fuels cross-OS testing, free zero-PII crash relay, and community plugins" width="100%" />
</a>

<br /><br />

<a href="https://buymeacoffee.com/Madboy11">
  <img src="https://img.shields.io/badge/Buy_Me_a_Coffee-Madboy11-EA622C?style=for-the-badge&logo=buy-me-a-coffee&logoColor=EFEAE4" alt="Buy Me a Coffee for Madboy11" />
</a>

<br />

<sub>Built by <strong>MadBoy11</strong> &middot; <a href="https://madboy11.github.io/Hells-Gate/">Website</a> &middot; <a href="https://github.com/Madboy11/Hells-Gate/wiki">Wiki</a> &middot; <a href="https://discord.gg/Rteh3WXXph">Discord</a> &middot; <a href="docs/FAQ.md">FAQ</a> &middot; <a href="docs/README.md">Docs</a> &middot; <a href="SUPPORT.md">Support</a> &middot; <a href="GOVERNANCE.md">Governance</a> &middot; <a href="CONTRIBUTING.md">Contribute</a> &middot; <a href="docs/COMMUNITY.md">Community</a> &middot; <a href="https://github.com/Madboy11/Hells-Gate/issues/new/choose">Issues</a></sub>

</div>
