# Security Policy

## Supported Versions

Hell'sGate is under active development on `main` across Linux, macOS, and Windows. Security fixes target `main` and the most recent tagged release. Always test against an up-to-date install before reporting.

## Reporting a Vulnerability

Please report potential security issues **privately** — do not disclose vulnerabilities inside public GitHub issues, pull requests, or Discussions before maintainers can investigate and ship a fix.

- **Preferred:** Open a private GitHub Security Advisory under **Security > Report a vulnerability** on `https://github.com/Madboy11/Hells-Gate/security/advisories/new`.
- **Direct contact:** Reach the original author **MadBoy11** via `https://github.com/Madboy11`.

Include enough context to reproduce cleanly:

- Affected module (`server.py`, `secrets.py`, `plugins.py`, `vaults.py`, `platforms.py`, etc.) and OS/Python version.
- Step-by-step reproduction or minimal proof-of-concept request/plugin payload.
- Observed impact and any suggested mitigation.

## Security Architecture Highlights

Full technical controls live in [`docs/SECURITY.md`](docs/SECURITY.md). In brief:

- **Loopback-Only Bind & Origin Isolation:** Default HTTP server binds `127.0.0.1` and blocks cross-site `Origin` / `Sec-Fetch-Site: cross-site` mutations with `HTTP 403`.
- **Masked Secret Storage:** External API keys live in OS keychains (`secret-tool`, macOS `security`, Windows DPAPI) or `0600` private storage and are never exposed unmasked over HTTP or UI telemetry.
- **Zero-Trust Plugin Sandbox:** Community plugins remain disabled until SHA-256 trust-pinned, pass AST scanning, and run via `python -I` (`PYTHONNOUSERSITE=1`) with stripped environment variables.
- **Path Traversal & Shell Safety:** `/api/note` verifies `realpath` containment inside registered workspaces, and subprocess wrappers execute with `shell=False`.
- **Zero-PII Telemetry & Consent:** Crash dumps strip usernames, home paths, email addresses, tokens, and API secrets before local storage or automatic zero-interaction GitHub submission (accepted during installation via [`TERMS.md`](TERMS.md), toggleable anytime in **Settings**).
