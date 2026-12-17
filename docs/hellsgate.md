# What Hell'sGate Is

**Hell'sGate** (`hellgate` / `hellsgate`) is a **local-first, cross-platform command center** built for developers, students, and builders who work across terminals, study roadmaps, knowledge vaults, and multiple AI coding CLIs — without handing their workflows, API keys, or notes over to cloud subscriptions.

## Philosophy

Most personal productivity and AI agent workflows fragment across six unrelated places:
- one terminal window per AI CLI (`agy`, `opencode`, `claude`, `codex`), each fighting over credentials or losing skills when isolated;
- stray shell history snippets or forgotten platform flags across Linux, macOS, and Windows;
- rigid syllabus PDFs that never stay synced with Markdown notes;
- `.env` files leaking API keys in plain text;
- Markdown/Obsidian vaults invisible to what your AI agents are currently touching;
- cloud SaaS trackers demanding accounts and telemetry just to keep a focus timer or habit list.

Hell'sGate puts all of those surfaces behind **one fast loopback web studio (`127.0.0.1`) and unified CLI (`hellgate`)**:

1. **Zero mandatory third-party PyPI runtime dependencies:** Everything ships in standard Python `>=3.11` (`ThreadingHTTPServer`, `sqlite3`, `urllib.request`, `subprocess`) plus vanilla ES modules and handcrafted CSS. No Vite/Webpack build step, no Node runtime required to run or install the app.
2. **Your machine is the database:** All pathways, weekly plans, to-dos, habits, custom commands, trusted plugin hashes, and sanitized local crash traces live in SQLite under OS-native app directories (`~/.local/share/hellgate`, `~/Library/Application Support/HellGate`, `%LOCALAPPDATA%\HellGate`).
3. **Taste first, zero slop:** Basalt dark surfaces (`#0C0B0B` / `#121010`), Chalk Bone typography (`#EFEAE4`), a single Threshold Ember accent (`#EA622C`), tabular numerals, full keyboard shortcuts, and responsive grids verified down to `390px` mobile.
4. **Power user escape hatches everywhere:** Need direct CLI scripting? Use `hellgate cmd`, `hellgate agent`, `hellgate plugin`, `hellgate key`, `hellgate study`, and `hellgate doctor --json`. Want your own automation extension? Scaffold one with `hellgate plugin init` under strict SHA-256 + `python -I` sandboxing.

## Core Goals

- **Clean, reproducible out of the box:** `pip install .` / `uv tool install .` followed by `hellgate serve` starts immediately on a blank home directory with zero hardcoded personal study tracks and an interactive step-by-step workspace walkthrough, requiring zero external services.
- **Account isolation without amnesiac CLIs:** Creating parallel agent profiles gives each account separate OAuth/credential storage while automatically sharing your `~/.agents` / `~/.gemini/config` skills, rules, and MCP configs — plus opt-in **Share main history** so every parallel `agy` session shares conversations cleanly.
- **Transparent AI routing:** Every AI action (**Study Pathway Builder**, **Tutor**, **Quiz/PYQ**, **Solution Grader**, **Raw Note Ingestion**, **YouTube Fallback**, **Quick Agent Launch**) routes explicitly through the **Task Routing Matrix** to whichever installed agent CLI or OS-keychain External API Key you choose.
- **Zero unrequested data exfiltration:** Nothing leaves your machine automatically. Even GitHub crash/bug reporting shows the exact username/path/secret-scrubbed Markdown payload before letting you click **Open on GitHub** or `gh issue create`.

## How the Pieces Connect

```text
                ┌───────────────────────────────────────────────────────┐
                │   hellgate CLI (serve / open / toggle / doctor ...)   │
                └──────────────────────────┬────────────────────────────┘
                                           │
                          ┌────────────────▼────────────────┐
                          │   Loopback HTTP Studio (:8765)  │
                          │   Static Basalt & Ember UI      │
                          └────────────────┬────────────────┘
                                           │
       ┌───────────────────┬───────────────┼───────────────┬────────────────────┐
       ▼                   ▼               ▼               ▼                    ▼
  Study & Routine      Agents Pool     API Keys Vault   Knowledge Studio    Safety & Ext
  - study.py           - platforms.py  - secrets.py     - vaults.py         - commands.py
  - schedule.py        - terminal.py   - keys.py        - graph.py          - plugins.py
  - linux_ryoku.py     - agy manager   - router.py      - media.py          - telemetry.py
       │                   │               │               │                    │
       └───────────────────┴───────────────┴───────────────┴────────────────────┘
                                           │
                   ┌───────────────────────▼───────────────────────┐
                   │   Local SQLite + OS Keyring + Configured      │
                   │   Obsidian / Markdown Workspaces              │
                   └───────────────────────────────────────────────┘
```

Next recommended reads:
- [Installation across Linux, macOS, and Windows](installation.md)
- [Repository structure & module map](structure.md)
- [CLI manual](cli.md)
- [Plugin SDK v1, Store & `ui:theme`](PLUGIN_SDK.md)
- [Project Website & Interactive Docs Portal](../website/index.html) (`https://madboy11.github.io/Hells-Gate/`)
