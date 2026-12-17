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

## 3. Privacy-First Crash Collection & GitHub Feedback
- **Local Until Submitted:** Crash traces stay strictly in local SQLite (`crash_reports`) unless the user explicitly inspects the sanitized payload and clicks **Open on GitHub** or **Submit via `gh` CLI**.
- **Automatic PII & Token Scrubbing (`telemetry.py`):** Strips OS usernames, home directory paths (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>` -> `~`), hostnames, email addresses, query tokens, Bearer headers, and provider keys (`AIza...`, `sk-...`, `ghp_...`). Vault note contents and key stores are never included.

---

## 4. Community Plugin Sandbox & Integrity
- **Disabled by Default:** Discovered folders under `plugins/` never auto-execute.
- **Static AST + Manifest Validation:** Rejects unknown permissions, path traversal (`..` / external symlinks), `eval`/`exec`, `os.system`, `shell=True`, and probes targeting sensitive credential paths (`secrets.json`, `.ssh`, `.agy-cli-manager`, `keyring`).
- **SHA-256 Digest Pinning:** Enabling a plugin pins its folder SHA-256 hash. Any file modification flips its status to `tampered` and blocks execution immediately until re-approved by the user.

---

## Reporting a Security Vulnerability
For security issues in Hell'sGate itself, please inspect our issue templates or contact **MadBoy11** cleanly via `https://github.com/Madboy11/Hells-Gate/issues` **without** pasting real secrets or private traces.
