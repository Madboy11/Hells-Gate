# Hell'sGate

Cross-platform personal command dashboard, Study & AI Pathway builder, multi-platform agent account orchestrator, and External API Key routing hub (**Windows, macOS, and Linux**).

## Features
- **Main Command Overview:** Daily focus timer, routine & habit tracker, to-do list, active study pathways, connected agent platforms, accounts, and background jobs.
- **Dedicated Study Hub & AI Pathway Builder:** Includes the built-in **GATE CS 2027** 338-topic syllabus plus an interactive **Drop-Syllabus AI Builder** — paste any subject, units, chapters, and details to generate a structured checklist using any connected agent (`agy`, `opencode`, `claude`, `codex`) or configured external API key, complete with AI Tutor, PYQ/Quiz generator, and solution/mistake reviewer.
- **Pluggable Agent Platforms & Multi-Account Orchestration:** Connect or disconnect `agy`, `opencode`, `claude`, `codex`, or custom CLIs; launch **multiple isolated accounts per platform in parallel** while sharing skills, rules, plugins, and MCP configurations cleanly.
- **External API Key Vault & Task Routing Matrix:** Store keys for Google Gemini, OpenAI, Anthropic, OpenRouter, or custom OpenAI-compatible endpoints (using OS keychains / `0600` user-private storage with masked UI previews) and assign which agent/account/key handles each workflow slot.
- **Workspaces, Raw Inbox & Browser Webapp Mode:** Browse Markdown/Obsidian folders, extract/clip YouTube notes, and launch Hell'sGate in Chromium/Brave/Edge `--app=` standalone webapp mode (`hellgate open` / `hellsgate open`).

## Installation (Windows, macOS, Linux)

Requires **Python 3.11+**.

```bash
# With uv (recommended)
uv tool install git+https://github.com/Madboy11/HellGate.git

# Or with pipx / pip
pipx install git+https://github.com/Madboy11/HellGate.git
# Or from a local clone:
pip install -e .
```

## Quick Start

```bash
# Start server on http://127.0.0.1:8765 and open as a standalone webapp window
hellgate serve
hellgate open

# Check environment, connected CLIs, and storage health
hellgate doctor

# Install background service (systemd user unit / macOS LaunchAgent / Windows Task)
hellgate install-service

# Import existing local gate-studio progress, schedule, and Obsidian vaults (if migrating)
hellgate migrate
```

## Development & Tests

```bash
PYTHONPATH=src pytest -q
python3 -m compileall -q src tests
node --check src/hellgate/static/app.js
```
