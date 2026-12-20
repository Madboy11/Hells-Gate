# AGENTS.md — HellGate

> Engineering rules, verified commands, and hard constraints for all AI agents working in this repo.

## 1. Project Goal & Stack
- **Goal:** Cross-platform (Windows, macOS, Linux) personal command center, Study & custom AI Pathway studio, multi-platform agent & account orchestrator (`agy`, `opencode`, `claude`, `codex`), and External API Key routing hub.
- **Stack:** Pure Python `>=3.11` (`src/hellgate/`, stdlib `sqlite3` + `ThreadingHTTPServer` + `urllib.request`) + static modular HTML/CSS/JS UI.

## 2. Verified Commands
- **Dev Server:** `PYTHONPATH=src python3 -m hellgate serve --port 8765` (installed primary CLI: `hellsgate`, compatibility alias: `hellgate`)
- **Test:** `PYTHONPATH=src pytest -q` (and `PYTHONPATH=src python3 -m unittest discover -s tests -q`)
- **Lint / Compile:** `python3 -m compileall -q src tests .github/scripts` (plus `ruff check src tests .github/scripts`)
- **JS Check:** Check embedded/static JS cleanly with `node --check src/hellgate/static/app.js src/hellgate/static/gate-boot.js workers/crash-relay/worker.js`
- **Build:** `python3 -m build` / `uv build` (or `pip install --no-build-isolation -e .`)
- **Scaffold / Gate Check:** `python3 ~/.gemini/config/skills/ai-dev-pipeline/scripts/scaffold.py validate .`

## 3. Non-Negotiable Engineering Standards
- **SOLID & Clean Code:** Keep OS abstraction (`config.py`, `secrets.py`, `terminal.py`, `service.py`, `webapp.py`) separate from domain logic (`db.py`, `study.py`, `pathways.py`, `platforms.py`, `keys.py`, `router.py`, `schedule.py`, `vaults.py`, `media.py`) and HTTP routes (`server.py`). Zero duplicated logic.
- **Cross-Platform Parity:** Never assume Linux paths (`/home/...`), `kitty`, `hyprctl`, or `systemctl` in core paths; gate OS-specific integrations cleanly via `sys.platform`.
- **OWASP Security:** Loopback bind (`127.0.0.1`) by default; parameterized SQLite queries only; `realpath` traversal validation for all workspace reads/writes; strict regex validation for IDs passed to subprocesses (`shell=False`); never return unmasked API keys over HTTP.
- **Accessibility (A11Y) & UI Craft (`unslop`):** High-contrast neutral palette, single accent color, `tabular-nums` alignment, semantic `<nav>`, `<main>`, `<button>`, visible focus rings, `<label for>` bindings, keyboard navigation, zero glowing gradients or emoji clutter.

## 4. Multi-Agent Collaboration, Branching & Logging
- **Branch Policy:** Never develop directly on `main`. Do all active development, maintenance, and plugin work on the **`dev`** branch (or short-lived `feat/*`, `fix/*`, `chore/*`, `plugin/*` branches targeting `dev`). Keep **`main`** strictly as the stable, protected release timeline promoted from `dev` only after all 6 CI checks pass.
- Roles: **Design** → **Architecture** (`DECISIONS.md` + `./references/`) → **Development** → **QA** (fresh subagent context, full check suite) → **Deployment**.
- **Automated PR Review:** [`.coderabbit.yaml`](.coderabbit.yaml) configures CodeRabbit (OSS free tier) on PRs targeting `dev` and `main` using `AGENTS.md`, `DECISIONS.md`, `CONTRIBUTING.md`, `SECURITY.md`, and `WORKFLOWS.md` as coding guidelines, plus `ruff`/`shellcheck`/`psscriptanalyzer`/`actionlint`/`zizmor`/`gitleaks`/`skillspector`.
- After work sessions, update your local maintainer notes / Obsidian vault logs (`Agent-Memory/logs/YYYY-MM-DD.md` and `Agent-Memory/logs/projects/HellGate.md`) if configured.
