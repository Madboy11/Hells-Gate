# WORKFLOWS.md — HellGate

> Development, cross-platform testing, migration, and release workflow.

## 1. Feature & Branching Workflow
0. **Two separate timelines:** Keep **`main`** strictly for stable, tested releases (PyPI, GitHub Releases, Pages, installers). Do all active development, maintenance, and plugin changes on **`dev`** (via short-lived `feat/*`, `fix/*`, `chore/*`, `plugin/*` branches targeting `dev`), promoting `dev` -> `main` via Pull Request when release-ready.
1. Check `PRD.md`, `DECISIONS.md`, and `./references/` before modifying contracts.
2. Add/update unit + integration tests in `tests/` covering backend + API boundaries + UI JS syntax.
3. Verify code runs with zero hardcoded host paths (`platformdirs`/XDG/AppData abstractions tested under temp HOME overrides).

## 2. Quality Gate (Before Any Release / Merge)
```bash
PYTHONPATH=src python3 -m unittest discover -s tests -q
PYTHONPATH=src pytest -q
python3 -m compileall -q src tests
node --check src/hellgate/static/app.js
python3 ~/.gemini/config/skills/ai-dev-pipeline/scripts/scaffold.py validate .
```

## 3. Packaging, Automated CodeRabbit Review & Cross-Platform CI
- Package build: `pyproject.toml` (`setuptools`) installs `hellsgate` (plus `hellgate` alias) script with static UI & seed assets bundled inside `src/hellgate/`.
- GitHub Actions (`.github/workflows/ci.yml`) tests across `ubuntu-latest`, `macos-latest`, and `windows-latest` (`compileall`, `ruff`, `node --check`, `pytest`, CLI smoke, `build`).
- CodeRabbit (`.coderabbit.yaml`, free for open source) auto-reviews PRs to both `dev` and `main` with `ruff`, `shellcheck`, `psscriptanalyzer`, `actionlint`, `zizmor`, `gitleaks`, `skillspector`, AI-agent fix prompts, anti-slop detection, issue enrichment, and Hell'sGate custom pre-merge checks (`Zero Runtime Deps`, `Cross-OS Safety`, `OWASP & Zero-PII`, `Branch Policy`).

## 4. Cutover & Migration on Host
1. Import existing `gate-studio` data (`syllabus-progress.json`, `schedule-store.json`) cleanly via `hellsgate migrate`.
2. Switch `systemd --user` unit from `gate-studio.service` to `hellgate.service` on `127.0.0.1:8765`.
3. Optionally update your local maintainer Obsidian logs (`Agent-Memory/logs/YYYY-MM-DD.md` and `projects/HellGate.md`).
