# Contributing to Hell'sGate

Thanks for helping improve **Hell'sGate**. This guide explains how the codebase is structured, what non-negotiable standards apply, and how to test and submit changes cleanly across Linux, macOS, and Windows.

## Before You Start

Read these foundational docs first:

- [`AGENTS.md`](AGENTS.md) — non-negotiable engineering rules and security constraints.
- [`DECISIONS.md`](DECISIONS.md) — architectural decision records (zero runtime dependencies, OS isolation, secret handling).
- [`docs/hellsgate.md`](docs/hellsgate.md) — what Hell'sGate is and how its subsystems connect.
- [`docs/structure.md`](docs/structure.md) — exact module map (`src/hellgate/`, `static/`, `tests/`, `docs/`).
- [`docs/development.md`](docs/development.md) — day-to-day local checkout workflow and verification suite.

## Cardinal Rules

1. **Zero mandatory third-party PyPI runtime dependencies:** Keep core features inside Python `>=3.11` stdlib (`sqlite3`, `ThreadingHTTPServer`, `urllib.request`, `subprocess`, `pathlib`, `argparse`) + bundled vanilla HTML/CSS/JS.
2. **Respect OS portability:** Never hardcode Linux home directories (`/home/...`), `kitty`, `systemd`, or shell assumptions in shared modules. Gate OS behavior cleanly behind `sys.platform` helpers in [`config.py`](src/hellgate/config.py), [`secrets.py`](src/hellgate/secrets.py), [`terminal.py`](src/hellgate/terminal.py), [`service.py`](src/hellgate/service.py), and [`webapp.py`](src/hellgate/webapp.py).
3. **Strict OWASP boundaries:**
   - Default HTTP bind stays loopback (`127.0.0.1`) with same-origin / `Sec-Fetch-Site` guards.
   - Use parameterized SQLite queries only (`db.py`).
   - Validate all user file paths with `realpath` prefix checks before reading or exporting (`vaults.py`).
   - Never pass `shell=True` with user strings (`terminal.py`, `platforms.py`, `plugins.py`).
   - Never return raw external API keys over HTTP or write PII into crash bundles.
4. **XSS-safe DOM UI (`unslop` craft):** Render user Markdown, Canvas cards, plugin widgets, and graph labels with pure DOM APIs (`textContent` / element builders, never `innerHTML`). Keep layouts responsive (`0` horizontal overflow at `1440px`, `920px`, and `390px`).
5. **Attribution integrity:** Retain [`LICENSE`](LICENSE), [`NOTICE`](NOTICE) (Apache-2.0 Section 4(d)), and **MadBoy11** author attribution across all redistributed code, commercial offerings, and derivative builds.

## Where Changes Belong

| Change Type | Location |
|---|---|
| HTTP endpoints, origin checks, request dispatch | [`src/hellgate/server.py`](src/hellgate/server.py) |
| CLI subcommands & arguments | [`src/hellgate/cli.py`](src/hellgate/cli.py) |
| SQLite tables, migrations & built-in seeds | [`src/hellgate/db.py`](src/hellgate/db.py) |
| OS paths, atomic writes & settings schema | [`src/hellgate/config.py`](src/hellgate/config.py) |
| Study Hub, Drop-Syllabus & AI study helpers | [`src/hellgate/study.py`](src/hellgate/study.py) |
| Agent CLI registry, auth & isolated profiles | [`src/hellgate/platforms.py`](src/hellgate/platforms.py) |
| External API keys & Task Routing Matrix | [`src/hellgate/keys.py`](src/hellgate/keys.py), [`src/hellgate/router.py`](src/hellgate/router.py), [`src/hellgate/secrets.py`](src/hellgate/secrets.py) |
| Workspaces, Explorer & Knowledge Graph | [`src/hellgate/vaults.py`](src/hellgate/vaults.py), [`src/hellgate/graph.py`](src/hellgate/graph.py) |
| Linux/macOS/Windows Command Dictionary | [`src/hellgate/commands.py`](src/hellgate/commands.py), [`src/hellgate/data/commands_dictionary.json`](src/hellgate/data/commands_dictionary.json) |
| Community Plugin SDK & sandbox | [`src/hellgate/plugins.py`](src/hellgate/plugins.py), [`examples/hello-hellgate-plugin/`](examples/hello-hellgate-plugin/) |
| Static HTML, Basalt & Ember CSS, client JS, brand SVGs | [`src/hellgate/static/`](src/hellgate/static/) |
| Unit & HTTP integration tests | [`tests/test_hellgate.py`](tests/test_hellgate.py) |
| Documentation & showcase media | [`docs/`](docs/README.md), [`README.md`](README.md) |

## Verify Before Committing

Run every check cleanly before committing or opening a pull request:

```bash
# 1. JavaScript syntax checks
node --check src/hellgate/static/app.js
node --check src/hellgate/static/gate-boot.js

# 2. Python bytecode & Ruff lint
python3 -m compileall -q src tests
uvx ruff check src tests

# 3. Full unit & HTTP integration suite
PYTHONPATH=src pytest -v

# 4. Community Plugin SDK example validation
PYTHONPATH=src python3 -m hellgate plugin validate examples/hello-hellgate-plugin --json
```

If you edited documentation or relative Markdown links, also verify every relative link resolves locally (matching `.github/workflows/docs-sync.yml`), and update [`CHANGELOG.md`](CHANGELOG.md).

## Branching Model (Two Separate Timelines)

> **Important:** All active development, maintenance, documentation, and plugin work happens on the **`dev`** branch (via short-lived `feat/*`, `fix/*`, `chore/*`, or `plugin/*` branches) — **not** directly on `main`.

| Branch | Purpose |
|---|---|
| **`main`** | Stable, protected, release-ready timeline matching PyPI (`hellgate`), GitHub Releases, GitHub Pages, and `install.sh`/`install.ps1`. |
| **`dev`** | Active development timeline for ongoing features, bug fixes, maintenance, and plugin updates. Promoted to `main` via Pull Request only after all 6 OS/Python CI checks pass. |

---

## Pull Request Flow

1. Fork or branch cleanly from **`dev`** (`feat/*`, `fix/*`, `chore/*`, `plugin/*`) with one focused change per PR — target **`dev`**, never `main` directly (only release promotions merge `dev` -> `main`).
2. Add or update unit/integration coverage in [`tests/test_hellgate.py`](tests/test_hellgate.py).
3. Update matching documentation in [`docs/`](docs/README.md) if CLI flags, endpoints, or UI behavior changed.
4. Fill out [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) accurately and confirm all 6 OS/Python matrix CI jobs pass.
5. **Automated CodeRabbit reviews (free for OSS):** [`.coderabbit.yaml`](.coderabbit.yaml) configures reviews for PRs targeting both `dev` and `main` using `ruff`, `shellcheck`, `psscriptanalyzer`, `actionlint`, `zizmor`, `gitleaks`, `skillspector`, and Hell'sGate custom pre-merge checks (`Zero Runtime Deps`, `Cross-OS Safety`, `OWASP & Zero-PII`, `Branch Policy`). Comment `@coderabbitai review` to trigger a review (CodeRabbit enables fully automatic reviews once a public repo reaches 10+ stars) or `@coderabbitai generate unit tests` to iterate.

## Easy First Contributions

New to Hell'sGate? Pick one of these low-friction PR tracks (look for `good first issue` and `help wanted` labels):

- **Command Dictionary & Package Playbooks:** Add or improve Linux, macOS, PowerShell, or CMD entries in `src/hellgate/data/commands_dictionary.json` or `packages_directory.json` (15-line JSON PRs!).
- **Community Plugin Packs:** Build a pure-Python stdlib widget, command pack, or `ui:theme` adapter, verify with `hellsgate plugin validate <path> --json`, and submit via the [Plugin Submission form](.github/ISSUE_TEMPLATE/plugin_submission.yml).
- **OS Parity & Accessibility Fixes:** Test Windows, macOS, or Linux desktop integrations and attach `hellsgate doctor --json` output when reporting gaps.

## AI-Assisted Contributions & Related Policies

- **AI tools are welcome** when a human reviews, understands, and runs the local verification suite before opening a PR. Disclose significant AI assistance in the PR body; unreviewed or low-effort PRs may be marked `slop` and closed with resubmission guidance.
- See [`GOVERNANCE.md`](GOVERNANCE.md) (roles, RFCs, release & Store revocation policy), [`SUPPORT.md`](SUPPORT.md) (where to ask for help), [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md), and [`SECURITY.md`](SECURITY.md).

## Reporting Bugs, Ideas & Security Issues

- **Bugs & crashes:** Use the anonymized **Feedback & crash log** helper in **Settings**, or open a [Bug Report](.github/ISSUE_TEMPLATE/bug_report.yml).
- **Feature suggestions:** Open a [Feature Request](.github/ISSUE_TEMPLATE/feature_request.yml).
- **Security issues:** Report privately per [`SECURITY.md`](SECURITY.md) — never open a public issue for a vulnerability.
