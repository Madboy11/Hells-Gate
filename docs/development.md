# Development & Quality Gates

This guide explains how to develop locally from source, reload the live background service, write tests, and pass all CI checks across Linux, macOS, and Windows.

---

> **Branching Policy:** Active development, maintenance, and plugin updates happen on the **`dev`** branch (or short-lived `feat/*`, `fix/*`, `chore/*`, `plugin/*` branches targeting **`dev`**), keeping **`main`** strictly as the stable, release-ready timeline. Promote `dev` -> `main` via PR only after all 6 CI checks pass.

---

## 1. Set Up Editable Dev Checkout

```bash
git clone https://github.com/Madboy11/Hells-Gate.git
cd Hells-Gate
git checkout dev   # Active development timeline (main stays stable/release-ready)

# Install in editable mode with pytest & ruff dev dependencies
python3 -m pip install --no-build-isolation -e ".[dev]"
```

Run an isolated development server without touching your main desktop database by passing `--root`:

```bash
PYTHONPATH=src python3 -m hellgate --root /tmp/hg-dev serve --port 8770
```

If developing against your installed Linux user service (`systemd --user` editable checkout), restart after editing Python backend modules:

```bash
systemctl --user restart hellgate.service
```

*(Static HTML/CSS/JS changes under `src/hellgate/static/` reload immediately on browser refresh; Python changes require restarting `hellgate.service` or `serve`.)*

---

## 2. Full Verification Suite

Run every check below after your final edit before committing:

```bash
# 1. JS syntax validation
node --check src/hellgate/static/app.js
node --check src/hellgate/static/gate-boot.js

# 2. Python bytecode compile & Ruff linter
python3 -m compileall -q src tests
uvx ruff check src tests

# 3. Full cross-platform unit & HTTP integration tests
PYTHONPATH=src pytest -v

# 4. Community Plugin SDK audit
PYTHONPATH=src python3 -m hellgate plugin validate examples/hello-hellgate-plugin --json

# 5. CLI doctor check
PYTHONPATH=src python3 -m hellgate --root /tmp/hg-smoke doctor --json
```

---

## 3. What GitHub Actions CI Validates

Pushes and PRs trigger two automated workflows under [`.github/workflows/`](../.github/workflows/):

1. **[`ci.yml`](../.github/workflows/ci.yml):** Matrix across `ubuntu-latest`, `macos-latest`, and `windows-latest` on both `Python 3.11` and `Python 3.12`:
   - `pip install ".[dev]"`
   - `python -m compileall -q src tests`
   - `ruff check src tests`
   - `pytest -q`
   - CLI smoke & plugin scaffold/validate test (`hellsgate doctor --json`, `hellsgate cmd`, `hellsgate plugin validate examples/hello-hellgate-plugin`, `hellsgate plugin init`)
   - Wheel & sdist packaging build (`python -m build`, inspecting zipimport asset inclusion)
2. **[`docs-sync.yml`](../.github/workflows/docs-sync.yml):** Validates every relative Markdown link and image `src="..."` asset across all `.md` files in the repository so broken links fail fast.

---

## 4. Adding Features Cleanly

- **Adding an HTTP Route:** Implement domain logic in the dedicated manager (`study.py`, `platforms.py`, `commands.py`, `vaults.py`, `telemetry.py`, `plugins.py`), wire JSON dispatch inside [`server.py`](../src/hellgate/server.py) with origin/schema checks, document the contract if public, and add integration test coverage in [`tests/test_hellgate.py`](../tests/test_hellgate.py).
- **Adding a Settings Toggle:** Add default key + validation inside `default_settings()` / `save_settings()` in [`config.py`](../src/hellgate/config.py), bind UI controls cleanly in [`index.html`](../src/hellgate/static/index.html) & [`app.js`](../src/hellgate/static/app.js), and extend `test_launch_directory_picker_and_vault_graph` in [`tests/test_hellgate.py`](../tests/test_hellgate.py).
- **UI Verification:** Check both `1440×900` desktop, `920×1004` medium tiled width, and `390×844` mobile in headless Chromium/Brave for zero console/page errors and `0` horizontal overflow.
- **No Slop or Secrets Rule:** Never commit personal API keys, real email addresses, host `/home/<user>` strings in test screenshots, commented-out code blocks, or unattributed modifications.

See [`CONTRIBUTING.md`](../CONTRIBUTING.md) and [`AGENTS.md`](../AGENTS.md) for commit and PR checklists.
