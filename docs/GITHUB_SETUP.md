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

On GitHub (`https://github.com/Madboy11/Hells-Gate/issues/labels`), ensure these three labels exist so Hell'sGate's **Open on GitHub** / **`gh issue create`** actions attach labels cleanly:
- `bug` (built-in)
- `enhancement` (built-in)
- `feedback` (`#EA622C` — click **New label** if missing!)

> **Privacy & Automatic Reporting Reminder:** Hell'sGate automatically strips usernames, home folders (`~`), hostnames, email addresses, API tokens, and vault contents in `telemetry.py` before saving or sending. When `autoSubmitCrashReports` is enabled (default), crashes deduplicate by fingerprint (`compute_fingerprint`) and auto-submit via `gh` CLI (if `gh auth status` succeeds) or an optional HTTPS collector relay (`crashRelayUrl` / `HELLGATE_CRASH_RELAY_URL`) — **never** by embedding a GitHub token inside shipped client code.

### Optional: Zero-Auth Public Crash Relay (Cloudflare Worker)
Because GitHub's REST API requires authentication to create issues (and embedding a PAT inside open-source client code would leak repo access), maintainers collecting anonymous crashes from users **without** local `gh` auth can deploy a free HTTPS Cloudflare Worker with a repo-scoped secret (`GITHUB_TOKEN` stored strictly in Cloudflare Worker Secrets, never in git):

```javascript
export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("Method Not Allowed", { status: 405 });
    const data = await request.json();
    const fp = String(data.fingerprint || "").replace(/[^a-f0-9]/gi, "").slice(0, 12);
    const title = String(data.title || "[Auto-Crash] Report").slice(0, 140);
    const body = String(data.body || "").slice(0, 3600);
    if (!fp || !body) return Response.json({ ok: false, error: "Invalid payload" }, { status: 400 });

    const headers = {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
      "User-Agent": "HellsGate-Crash-Relay/1.0",
    };
    const q = encodeURIComponent(`repo:Madboy11/Hells-Gate is:issue is:open "${fp}" in:body`);
    const existing = await fetch(`https://api.github.com/search/issues?q=${q}`, { headers }).then(r => r.json());
    if (existing.items && existing.items.length > 0) {
      return Response.json({ ok: true, duplicate: true, issueUrl: existing.items[0].html_url });
    }
    const created = await fetch("https://api.github.com/repos/Madboy11/Hells-Gate/issues", {
      method: "POST",
      headers,
      body: JSON.stringify({ title, body, labels: ["bug"] }),
    }).then(r => r.json());
    return Response.json({ ok: true, issueUrl: created.html_url || "" });
  },
};
```

Set that Worker HTTPS URL in **Settings -> Advanced -> Anonymous crash collector relay URL** (or export `HELLGATE_CRASH_RELAY_URL`, or set `DEFAULT_CRASH_RELAY_URL` in `src/hellgate/telemetry.py` cleanly before tagging a release).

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
  -R Madboy11/Hells-Gate \
  --title "Hell'sGate v0.2.0" \
  --notes "Split-portal brand kit, Command Dictionary (Linux/macOS/Windows), interactive Account Sign-In & shared history toggle, Community Plugin SDK, and anonymized GitHub feedback."
```

### Installing on Other Machines
- **Public repository / release wheel (`uv` — all OSes):**
  ```bash
  uv tool install git+https://github.com/Madboy11/Hells-Gate.git
  # Or directly from a Release wheel:
  uv tool install https://github.com/Madboy11/Hells-Gate/releases/download/v0.2.0/hellgate-0.1.0-py3-none-any.whl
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

- **Custom Attribution License ([`LICENSE`](../LICENSE)):** Personal/internal modification is allowed; redistribution or rebranding under anyone else's name is prohibited, and all approved shared derivatives must credit **MadBoy11 (`https://github.com/Madboy11/Hells-Gate`)** first with the full license preserved.
- **Community Plugins & Store Discovery:** Recommend authors publish their validated plugin repositories cleanly on GitHub with the topic **`hellgate-plugin`** following [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md), and submit a Pull Request adding their plugin metadata entry to [`registry/community-plugins.json`](../registry/community-plugins.json) (and syncing `website/assets/community-plugins.json`) so all Hell'sGate users see it inside **Plugins & Store** (`#plugins`, alongside the 5 bundled packs including `desktop-accent-theme`) and on the project website, or install cleanly via **`+ Add plugin`** / `hellsgate plugin install owner/repo`.
