# GitHub Repository, Releases, Docs & Community Setup Guide (`Madboy11/Hells-Gate`)

**Original Author:** **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`)

This guide walks through configuring `Madboy11/Hells-Gate` cleanly on GitHub—covering repository metadata, Social Preview branding, Issues/Feedback labels, Branch Protection, building Releases (`.whl` / `.tar.gz`), cross-OS installation commands, and hosting documentation and community plugin guidelines.

---

## 1. Repository Metadata, Topics & Social Preview

Open `https://github.com/Madboy11/Hells-Gate/settings` (and the right-hand **About** gear on the main repository page):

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

On GitHub (`https://github.com/Madboy11/Hells-Gate/issues/labels`), ensure these labels exist so Hell'sGate's **Open on GitHub**, **`gh issue create`**, and `.github/workflows/crash-dedup.yml` attach labels cleanly:
- `bug` (built-in)
- `enhancement` (built-in)
- `duplicate` (built-in)
- `feedback` (`#EA622C` — click **New label** if missing!)
- `auto-crash` (`#D97706` — optional label attached automatically by crash relay / REST submissions)

> **Privacy, Terms & Automatic Deduplication Reminder:** Users confirm [`TERMS.md`](../TERMS.md) during installation (`install.sh` / `install.ps1`) or on first launch. Hell'sGate automatically strips usernames, home folders (`~`), hostnames, email addresses, API tokens, and vault contents in `telemetry.py` before saving or sending. Crashes deduplicate by fingerprint (`compute_fingerprint`), auto-submit via the HTTPS relay (`workers/crash-relay/`), `GITHUB_TOKEN`/`GH_TOKEN`, or `gh` CLI — **never** by embedding a GitHub token inside shipped client code — and `.github/workflows/crash-dedup.yml` automatically consolidates and closes any duplicate crash issues opened on GitHub.

### Live Zero-Auth Crash Relay (Cloudflare Worker)
Because GitHub's REST API requires authentication to create issues (and embedding a PAT inside open-source client code would leak repo access), the production Cloudflare Worker under [`workers/crash-relay/`](../workers/crash-relay/README.md) is **live** at `https://hellsgate-crash-relay.vanshgamer1101.workers.dev` and wired into `DEFAULT_CRASH_RELAY_URL` in [`src/hellgate/telemetry.py`](../src/hellgate/telemetry.py). End users require zero Cloudflare or `gh` setup. To self-host a separate relay for a fork, run `npx wrangler deploy` + `npx wrangler secret put GITHUB_TOKEN` inside `workers/crash-relay/` and override via `HELLGATE_CRASH_RELAY_URL` or **Settings -> Advanced -> Anonymous crash collector relay URL**.

> **Recommended Cloudflare WAF Rule (Anti-Abuse):** In Cloudflare Dashboard -> Security -> WAF -> Rate limiting rules, add a rule on `hellsgate-crash-relay` limiting `POST` requests to `5` requests / `1 minute` per IP (action: Block / 429).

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

When cutting a release (replace `<ver>` with the matching version in `VERSION`, `pyproject.toml`, and `src/hellgate/__init__.py`) for easy installation across Windows, macOS, and Linux:

```bash
# 1. Verify tests, lint, JS syntax & build cleanly
ruff check src tests .github/scripts
python3 -m compileall -q src tests .github/scripts
node --check src/hellgate/static/app.js src/hellgate/static/gate-boot.js workers/crash-relay/worker.js
pytest -v
rm -rf dist build && python -m build

# 2. Tag & push release with attached wheel + source tarball via GitHub CLI
VER="$(cat VERSION)"
git tag -a "v${VER}" -m "Hell'sGate v${VER}"
git push origin "v${VER}"
gh release create "v${VER}" dist/*.whl dist/*.tar.gz \
  -R Madboy11/Hells-Gate \
  --title "Hell'sGate v${VER}" \
  --notes "Apache-2.0 open-source license, installation Terms & Conditions, zero-interaction anonymous crash relay + GitHub auto-deduplication, Command & Terminal Help Center, Plugins & Store (v0.2.0 desktop-accent-theme), and AGY Auto-Failover."
```

### Installing on Other Machines
- **Public repository / release wheel (`uv` — all OSes):**
  ```bash
  uv tool install git+https://github.com/Madboy11/Hells-Gate.git
  # Or directly from a Release wheel (matching VERSION):
  uv tool install https://github.com/Madboy11/Hells-Gate/releases/download/v<ver>/hellgate-<ver>-py3-none-any.whl
  ```
- **Private repository access (authorized teammates or your secondary PCs):**
  - **SSH:** `uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git` (with SSH key added in GitHub Settings)
  - **HTTPS PAT / `gh`:** `gh auth login` then `git clone https://github.com/Madboy11/Hells-Gate.git && cd Hells-Gate && pip install .`
  - **Offline / zero-GitHub-access machine:** share `dist/hellgate-*.whl` directly (`uv tool install hellgate-*.whl` or `pip install hellgate-*.whl`).

---

## 5. GitHub Wiki & Project Website (`website/` + GitHub Pages)

All Wiki pages live under [`docs/wiki/`](wiki/Home.md) and are automatically pushed to `https://github.com/Madboy11/Hells-Gate/wiki` by [`.github/workflows/wiki-sync.yml`](../.github/workflows/wiki-sync.yml) on commits to `main`:

1. Visit **<https://github.com/Madboy11/Hells-Gate/wiki>** once on GitHub and click **Create the first page** -> **Save Page** (GitHub keeps `.wiki.git` uninitialized until that initial empty commit exists).
2. Run **Actions -> Sync Wiki -> Run workflow** (or push any update to `docs/wiki/`), and GitHub automatically syncs `Home.md`, `_Sidebar.md`, `Getting-Started-and-Install.md`, `Docs-and-Architecture.md`, `Plugin-Development-Kit.md`, `Plugin-Store-and-Distribution.md`, and `Community-Plugins-Directory.md`.

All primary documentation also lives cleanly in Markdown on `main`:
- [`README.md`](../README.md) — Install commands, overview, architecture & CLI reference
- [`docs/BRANDING.md`](BRANDING.md) — Core Split-Portal mark, palette HEX codes & variants
- [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md) — Plugin manifest, **`ui:theme`** token rules, Store distribution, `hellsgate plugin install|init|validate`
- [`docs/SECURITY.md`](SECURITY.md) — Loopback CORS/CSRF, keychain secrets, SHA-256 pinning, & zero-PII scrubbing
- [`examples/hello-hellgate-plugin/`](../examples/hello-hellgate-plugin/) — Runnable starter plugin

To publish the interactive **Project Website, Docs Portal & Community Plugin Store Browser** (`website/`) at **`https://madboy11.github.io/Hells-Gate/`**:
1. Open **Settings -> Pages** on GitHub and set **Source** to **GitHub Actions**.
2. Push to `main` (or trigger **Actions -> Deploy Project Website -> Run workflow**): [`.github/workflows/pages.yml`](../.github/workflows/pages.yml) validates `website/app.js` + `assets/community-plugins.json`, detects cleanly whether GitHub Pages is active on the repo, and deploys `website/` via `actions/upload-pages-artifact@v3` + `actions/deploy-pages@v4`.

---

## 6. Community Plugin Store & Licensing Policy

- **Apache License 2.0 ([`LICENSE`](../LICENSE) + [`NOTICE`](../NOTICE)):** Fully open-source software allowing anyone to use, modify, extend, redistribute, and commercially sell Hell'sGate or derivatives, provided `LICENSE`, copyright headers, and the mandatory `NOTICE` credit to **MadBoy11 (`https://github.com/Madboy11/Hells-Gate`)** are preserved across all redistributions and derivative works.
- **Community Plugins & Store Discovery:** Recommend authors publish their validated plugin repositories cleanly on GitHub with the topic **`hellgate-plugin`** following [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md), and submit a Pull Request adding their plugin metadata entry to [`registry/community-plugins.json`](../registry/community-plugins.json) (and syncing `website/assets/community-plugins.json`) so all Hell'sGate users see it inside **Plugins & Store** (`#plugins`, alongside the 5 bundled packs including `desktop-accent-theme`) and on the project website, or install cleanly via **`+ Add plugin`** / `hellsgate plugin install owner/repo`.
