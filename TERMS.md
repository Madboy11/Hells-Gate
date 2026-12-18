# Hell'sGate Terms & Conditions (Anonymous Crash Reporting & Open-Source Attribution)

**Effective Version:** `1.0` (`2026-12`)
**Original Author:** **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`)
**License:** Apache License, Version 2.0 ([`LICENSE`](LICENSE) + [`NOTICE`](NOTICE))

By installing or using **Hell'sGate** (`hellsgate` / `hellgate`), you acknowledge and agree to the following Terms & Conditions:

---

## 1. Anonymous Crash Reporting & Automatic GitHub Submission

To identify defects, maintain cross-platform stability across Linux, macOS, and Windows, and deduplicate known issues automatically, **Hell'sGate collects strictly anonymous crash reports** and transmits them directly to the project's GitHub issue tracker (`https://github.com/Madboy11/Hells-Gate/issues`) without interactive prompts once accepted during installation or first launch.

### What Is Included in an Anonymous Crash Report
- Error type (`errorType`), sanitized message, and scrubbed stack trace (`telemetry.py`)
- Source module (`frontend`, `http-get`, `http-post`, `cli`, `server`) and active tab name (if any)
- Deterministic 12-character SHA-256 crash fingerprint (`fingerprint`) used solely to detect and close duplicate GitHub issues automatically
- Non-identifying runtime environment metadata: app version, OS family, CPU architecture, Python version, and names of detected CLI tools (for example: `agy`, `opencode`, `claude`, `codex`)

### What Is NEVER Collected or Sent (Zero-PII Guarantee)
Before saving locally or transmitting externally, Hell'sGate automatically strips:
- OS usernames, home directory paths (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>` -> `~`), and machine hostnames (`<host>`)
- Email addresses, HTTP `Authorization` / `Bearer` headers, query string secrets (`?key=`, `?token=`), and provider API key patterns (`AIza...`, `sk-...`, `ghp_...`, `github_pat_...`, `xox...`, `glpat-...`)
- Your Obsidian vault note contents, Study Hub syllabi, chat prompts, stored API keys, and environment variables

### Opt-Out & Control Anytime
- You may inspect, delete, or clear locally recorded crash traces at any time in **Settings -> Support, sanitized crash reports & GitHub feedback** or via `hellsgate report list` / `hellsgate report clear`.
- You may disable crash capture (`crashCollectionEnabled`) or automatic GitHub submission (`autoSubmitCrashReports`) anytime inside **Settings** or by setting `HELLGATE_DISABLE_AUTO_CRASH_SUBMIT=1`.

---

## 2. Open-Source License & Mandatory Author Attribution

Hell'sGate is open-source software licensed under the **Apache License, Version 2.0** (`LICENSE`).
- **Permitted Use:** Anyone may freely use, study, modify, build upon, redistribute, and commercially sell Hell'sGate or derivative works in source or compiled form.
- **Required Credit & Attribution:** Pursuant to **Apache-2.0 Section 4(c)–(d)** and `NOTICE`, any redistribution, fork, commercial offering, or derivative work MUST preserve `LICENSE`, copyright headers, and a readable copy of the attribution notice crediting **Original Work & Author: Hell'sGate by MadBoy11 (`https://github.com/Madboy11/Hells-Gate`)** inside `NOTICE`, accompanying documentation, or an in-app credits display.
- **Non-Endorsement:** Pursuant to **Apache-2.0 Section 6**, you may not use the names `MadBoy11` or `Hell'sGate` to imply endorsement of modified or commercial derivatives beyond customary origin attribution.

---

## 3. Disclaimer of Warranty

As provided in Apache License 2.0 Sections 7–8, Hell'sGate is provided **"AS IS"**, without warranties or conditions of any kind, and neither the author nor contributors are liable for damages arising from its use.
