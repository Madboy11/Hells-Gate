# Hell'sGate Security Architecture

**Original Author:** **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`)

Hell'sGate is designed as a **local-first, zero-cloud control studio**. This document outlines the security invariants enforced across HTTP endpoints, secret storage, isolated multi-account sessions, telemetry scrubbing, and community plugins.

---

## 1. Local HTTP & CSRF Defense
- **Loopback Default:** Server binds to `127.0.0.1` (`port 8765`) by default so external hosts on LAN cannot reach management routes.
- **Origin & `Sec-Fetch-Site` Guard:** All `POST` mutations reject disallowed `Origin` headers and `Sec-Fetch-Site: cross-site` requests with HTTP `403`, permitting browser-extension origins *only* on `/api/yt-transcript` and `/api/clip-youtube`.
- **JSON Content-Type Enforcement:** State-changing endpoints enforce `application/json` (`20 MB` cap) and reject form-encoded CSRF payloads.
- **HTTP Hardening Headers:** Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Content-Security-Policy`.
- **Zero-`innerHTML` Frontend:** Markdown, `.canvas` previews, graph nodes, command examples, and plugin widgets render purely through DOM node builders (`textContent` + validated URL schemes `http:` / `https:` / `obsidian:`).

---

## 2. Secret & Multi-Account Credential Isolation
- **External API Key Vault:** Stores secrets via OS Keychain / Secret Service (`secret-tool` on Linux, `security` on macOS, DPAPI on Windows) with private `0600` (`atomic_write_text`) fallback when headless. UI endpoints expose `maskedPreview` only (`sk-...abcd`), never plaintext keys.
- **Subprocess Environment Hygiene:** Community plugins run under `python -I` (`PYTHONNOUSERSITE=1`) with stripped environment variables (`PATH`, `HELLGATE_PLUGIN_ID`, `HELLGATE_PLUGIN_DATA`), ensuring external API keys and CLI OAuth tokens never leak into third-party code.
- **Multi-Account Symlink Safety:** Deleting an isolated agent profile removes symlinks cleanly without traversing target folders (`~/.agents`, shared skills, MCP servers).

---

## 3. Privacy-First Crash Collection, Terms & Automatic GitHub Reporting
- **Installation & First-Run Consent (`TERMS.md`, `termsAccepted`):** Both bootstrap installers (`scripts/install.sh`, `scripts/install.ps1`) and the first-run dashboard modal present [`TERMS.md`](../TERMS.md) disclosing anonymous zero-PII crash collection and Apache-2.0 attribution before enabling automatic external transmission.
- **Zero-PII Scrubbing Before Persist/Send (`telemetry.py`):** Strips OS usernames, home directory paths (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>` -> `~`), hostnames, email addresses, query tokens, Bearer headers, and provider keys (`AIza...`, `sk-...`, `ghp_...`). Vault note contents, prompts, and key stores are never included.
- **Anonymous Auto-Submit & Fingerprint Deduplication:** Once Terms are accepted (`termsAccepted: true`, plus `crashCollectionEnabled: true` & `autoSubmitCrashReports: true`), Hell'sGate captures unhandled HTTP, frontend, CLI, and thread crashes (`install_exception_hooks`), computes a deterministic stack fingerprint (`compute_fingerprint`), deduplicates locally and on GitHub, enforces a `10/24h` daily cap, and reports automatically in the background via:
  1. A configured HTTPS collector relay (`crashRelayUrl` / `HELLGATE_CRASH_RELAY_URL`, deployable from [`workers/crash-relay/`](../workers/crash-relay/README.md)),
  2. Direct GitHub REST API (`GITHUB_TOKEN` / `GH_TOKEN` env var if present), **or**
  3. Local authenticated `gh` CLI (`gh issue create -R Madboy11/Hells-Gate`).
- **Automatic Duplicate Issue Closure (`.github/workflows/crash-dedup.yml`):** Any duplicate crash issue opened on GitHub with a matching `hellsgate-fingerprint` or normalized error signature is automatically linked onto the original open issue, labeled `duplicate`, and closed.
- **No Embedded GitHub Tokens:** Hell'sGate never ships or hardcodes a GitHub PAT inside client code. When the built-in Cloudflare Worker relay (`https://hellsgate-crash-relay.vanshgamer1101.workers.dev`), token env var, or authenticated `gh` are unavailable/offline, scrubbed reports queue locally (`queued_no_auth`) and retry automatically via `start_crash_sync_loop()`.

---

## 4. Community Plugin Sandbox & Integrity
- **Disabled by Default:** Discovered folders under `plugins/` never auto-execute.
- **Static AST + Manifest Validation:** Rejects unknown permissions, path traversal (`..` / external symlinks), `eval`/`exec`, `os.system`, `shell=True`, and probes targeting sensitive credential paths (`secrets.json`, `.ssh`, `.agy-cli-manager`, `keyring`).
- **SHA-256 Digest Pinning:** Enabling a plugin pins its folder SHA-256 hash. Any file modification flips its status to `tampered` and blocks execution immediately until re-approved by the user.

---

## Reporting a Security Vulnerability
For security issues in Hell'sGate itself, please inspect our issue templates or contact **MadBoy11** cleanly via `https://github.com/Madboy11/Hells-Gate/issues` **without** pasting real secrets or private traces.
