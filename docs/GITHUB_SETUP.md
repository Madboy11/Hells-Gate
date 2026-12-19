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
2. **Topics (12 configured):**
   ```text
   apache-2-0 cli command-dictionary cross-platform dashboard developer-tools local-first multi-agent obsidian plugin-sdk python study-planner
   ```
3. **Social Preview Banner (`1280×640`):**
   - Upload [`docs/media/github-social-preview.png`](media/github-social-preview.png) (`1280×640`, already rendered & mirrored under `website/assets/media/`) in **Settings -> General -> Social preview**.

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

### Live Zero-Auth Crash Relay (Cloudflare Worker `v1.3`)
Because GitHub's REST API requires authentication to create issues (and embedding a PAT inside open-source client code would leak repo access), the production Cloudflare Worker under [`workers/crash-relay/`](../workers/crash-relay/README.md) is **live** at `https://hellsgate-crash-relay.vanshgamer1101.workers.dev` and wired into `DEFAULT_CRASH_RELAY_URL` in [`src/hellgate/telemetry.py`](../src/hellgate/telemetry.py). End users require zero Cloudflare or `gh` setup.

- **Edge Rate Limiting (Zero Custom Domain Needed):** Protected by Cloudflare's native free Workers Rate Limiting binding (`CRASH_LIMITER`: `5` POSTs / `60s` per IP in `workers/crash-relay/wrangler.toml`), plus `HellsGate/` `User-Agent` enforcement (`403`), strict hex fingerprint validation (`400`), and duplicate occurrence tracking.
- **Self-Hosting a Fork:** Run `npx wrangler deploy` + `npx wrangler secret put GITHUB_TOKEN` inside `workers/crash-relay/` and override via `HELLGATE_CRASH_RELAY_URL` or **Settings -> Advanced -> Anonymous crash collector relay URL**.

---

## 3. GitHub Actions CI & Branch Protection (`main`)

Workflow [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs automatically on every `push` to `main` and every pull request across **6 runners**:
- `ubuntu-latest` (`Python 3.11`, `3.12`)
- `macos-latest` (`Python 3.11`, `3.12`)
- `windows-latest` (`Python 3.11`, `3.12`)

Status on **`Madboy11/Hells-Gate` (`PUBLIC`, `v0.2.0`)**: Branch Protection on `main` is active requiring all 6 `test (...)` checks, blocking force-pushes & deletions (`enforce_admins: false`), with `delete_branch_on_merge` enabled.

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

### Installing on Other Machines & Package Channels
- **Public repository / release wheel (`uv` — all OSes):**
  ```bash
  uv tool install git+https://github.com/Madboy11/Hells-Gate.git
  # Or directly from a Release wheel (matching VERSION):
  uv tool install https://github.com/Madboy11/Hells-Gate/releases/download/v<ver>/hellgate-<ver>-py3-none-any.whl
  ```
- **Offline / airgapped machine:** share `dist/hellgate-*.whl` directly (`uv tool install hellgate-*.whl` or `pip install hellgate-*.whl`).
- **PyPI Package (LIVE):** [`https://pypi.org/project/hellgate/`](https://pypi.org/project/hellgate/) (`0.2.0`, auto-published via OIDC Trusted Publishing with digital attestations in [`.github/workflows/publish-pypi.yml`](../.github/workflows/publish-pypi.yml)). Install via `uv tool install hellgate`, `pipx install hellgate`, or `pip install hellgate`.
- **AUR Package (`packaging/aur/`):** `hellsgate-bin` is verified & ready to push once AUR registrations reopen (see [`packaging/aur/README.md`](../packaging/aur/README.md)).
- **Official Community:** Discord ([`https://discord.gg/Rteh3WXXph`](https://discord.gg/Rteh3WXXph)) & Buy Me a Coffee kit ([`docs/BUY_ME_A_COFFEE.md`](BUY_ME_A_COFFEE.md)).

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
