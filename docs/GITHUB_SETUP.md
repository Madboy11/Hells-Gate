# GitHub Repository, Releases, Docs & Community Setup Guide (`Madboy11/HellGate`)

**Original Author:** **MadBoy11** (`https://github.com/Madboy11/HellGate`)

This guide walks through configuring `Madboy11/HellGate` cleanly on GitHub—covering repository metadata, Social Preview branding, Issues/Feedback labels, Branch Protection, building Releases (`.whl` / `.tar.gz`), cross-OS installation commands, and hosting documentation and community plugin guidelines.

---

## 1. Repository Metadata, Topics & Social Preview

Open `https://github.com/Madboy11/HellGate/settings` (and the right-hand **About** gear on the main repository page):

1. **Description:**
   ```text
   Cross-platform personal command hub, Linux/macOS/Windows Command Dictionary, Study & AI Pathway builder, multi-account CLI orchestrator, external API router & sandboxed Plugin SDK.
   ```
2. **Topics:**
   ```text
   python cli dashboard study-planner multi-agent obsidian command-dictionary plugin-sdk developer-tools cross-platform
   ```
3. **Social Preview Banner (`1280×640` or `icon-512.png`):**
   - Under **Settings -> General -> Social preview**, render a crisp dark obsidian banner (`#121010` background with `src/hellgate/static/brand/hellsgate-lockup-dark.svg`):
     ```bash
     rsvg-convert -w 1280 -h 640 -b "#121010" src/hellgate/static/brand/hellsgate-lockup-dark.svg -o /tmp/hellgate-social-preview.png
     ```
     *(Tip: or wrap it inside a `1280×640` padded frame so the logo has generous breathing room around the edges before uploading to GitHub.)*

---

## 2. Labels & Issues Setup (Connecting Sanitized Crash & Feedback Reports)

Hell'sGate already includes `.github/ISSUE_TEMPLATE/`:
- `bug_report.yml` (adds label `bug`)
- `feature_request.yml` (adds label `enhancement`)
- `config.yml` (links community developers to `docs/PLUGIN_SDK.md`)

On GitHub (`https://github.com/Madboy11/HellGate/issues/labels`), ensure these three labels exist so Hell'sGate's **Open on GitHub** / **`gh issue create`** actions attach labels cleanly:
- `bug` (built-in)
- `enhancement` (built-in)
- `feedback` (`#EA622C` — click **New label** if missing!)

> **Privacy Reminder:** Hell'sGate automatically strips usernames, home folders (`~`), hostnames, email addresses, API tokens, and vault contents in `telemetry.py` before previewing or sending to GitHub. Users always inspect the exact Markdown payload first.

---

## 3. GitHub Actions CI & Branch Protection (`main`)

Workflow [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs automatically on every `push` to `main` and every pull request across **6 runners**:
- `ubuntu-latest` (`Python 3.11`, `3.12`)
- `macos-latest` (`Python 3.11`, `3.12`)
- `windows-latest` (`Python 3.11`, `3.12`)

Recommended Branch Protection (**Settings -> Branches -> Add branch ruleset** for `main`):
1. Enable **Require a pull request before merging** (when collaborating with community contributors).
2. Enable **Require status checks to pass**: select all 6 `test (...)` checks.
3. Block force-pushes to preserve attribution & release history.

---

## 4. Publishing Releases & Prebuilt Packages (`.whl` & `.tar.gz`)

When cutting a release (e.g., `v0.1.0` or `v0.2.0`) for easy installation across Windows, macOS, and Linux:

```bash
# 1. Verify tests, lint, JS syntax & build cleanly
ruff check src tests
python3 -m compileall -q src tests
node --check src/hellgate/static/app.js src/hellgate/static/gate-boot.js
pytest -v
rm -rf dist build && python -m build

# 2. Tag & push release with attached wheel + source tarball via GitHub CLI
git tag -a v0.2.0 -m "Hell'sGate v0.2.0"
git push origin v0.2.0
gh release create v0.2.0 dist/*.whl dist/*.tar.gz \
  -R Madboy11/HellGate \
  --title "Hell'sGate v0.2.0" \
  --notes "Split-portal brand kit, Command Dictionary (Linux/macOS/Windows), interactive Account Sign-In & shared history toggle, Community Plugin SDK, and anonymized GitHub feedback."
```

### Installing on Other Machines
- **Public repository / release wheel (`uv` — all OSes):**
  ```bash
  uv tool install git+https://github.com/Madboy11/HellGate.git
  # Or directly from a Release wheel:
  uv tool install https://github.com/Madboy11/HellGate/releases/download/v0.2.0/hellgate-0.1.0-py3-none-any.whl
  ```
- **Private repository access (authorized teammates or your secondary PCs):**
  - **SSH:** `uv tool install git+ssh://git@github.com/Madboy11/HellGate.git` (with SSH key added in GitHub Settings)
  - **HTTPS PAT / `gh`:** `gh auth login` then `git clone https://github.com/Madboy11/HellGate.git && cd HellGate && pip install .`
  - **Offline / zero-GitHub-access machine:** share `dist/hellgate-*.whl` directly (`uv tool install hellgate-*.whl` or `pip install hellgate-*.whl`).

---

## 5. Documentation & GitHub Pages (Optional)

All primary documentation already lives cleanly in Markdown on GitHub:
- [`README.md`](../README.md) — Install commands, overview, architecture & CLI reference
- [`docs/BRANDING.md`](BRANDING.md) — Core Split-Portal mark, palette HEX codes & variants
- [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md) — Plugin manifest, `hellgate plugin init|validate`, & subprocess protocol
- [`docs/SECURITY.md`](SECURITY.md) — Loopback CORS/CSRF, keychain secrets, SHA-256 pinning, & zero-PII scrubbing
- [`examples/hello-hellgate-plugin/`](../examples/hello-hellgate-plugin/) — Runnable starter plugin

To host docs on a dedicated website via **GitHub Pages** (**Settings -> Pages -> Deploy from a branch -> `main` / `/docs`**), GitHub renders `/docs/*.md` cleanly right at `https://madboy11.github.io/HellGate/`.

---

## 6. Community Plugin & Licensing Policy

- **Custom Attribution License ([`LICENSE`](../LICENSE)):** Personal/internal modification is allowed; redistribution or rebranding under anyone else's name is prohibited, and all approved shared derivatives must credit **MadBoy11 (`https://github.com/Madboy11/HellGate`)** first with the full license preserved.
- **Community Plugins:** Recommend authors publish their plugins as separate repositories (`hellgate-plugin-<name>`) following [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md), passing `hellgate plugin validate .`, and releasing clean archives so Hell'sGate users can inspect & trust their SHA-256 fingerprint before enabling.
