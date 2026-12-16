# DECISIONS.md — HellGate

> Architecture Decision Records (ADRs) capturing technical choices, alternatives considered, trade-offs, and outcomes.

---

## ADR-001 — Project Scaffold & Engineering Standards (2026-12-16)
- **Status:** Accepted
- **Context:** Establish reproducible multi-agent structure, quality gates, and reference grounding before implementation.
- **Decision:** Adopt the 7-stage `ai-dev-pipeline` (`AGENTS.md`, `MEMORY.md`, `DECISIONS.md`, `WORKFLOWS.md`, `./references/`, SOLID/OWASP/A11Y gates, 5-role handoffs, and Obsidian `Agent-Memory` project changelog).
- **Consequences:** All feature code requires contracts in `./references/` and automated lint/typecheck/test verification.

## ADR-002 — Zero-Runtime-Dependency Cross-Platform Python Package (2026-12-16)
- **Status:** Accepted
- **Context:** Users need effortless installation across Windows, macOS, and Linux via `pip`, `pipx`, or `uv` without Node build toolchains or C/Rust compiler failures.
- **Options Considered:**
  1. Pure Python `>=3.11` stdlib (`sqlite3`, `http.server.ThreadingHTTPServer`, `urllib.request`, `subprocess`) + bundled semantic HTML/CSS/JS frontend.
  2. FastAPI + React/Vite TypeScript SPA compiled into wheel.
  3. Electron / Tauri native binary.
- **Decision:** Pure Python `>=3.11` stdlib package (`pyproject.toml`, `src/hellgate/`) with zero mandatory third-party runtime dependencies.
- **Consequences:** Zero supply-chain CVEs at runtime, instant install across all 3 OSes, direct HTTP+JSON/SSE/UI delivery; UI built cleanly with semantic modular vanilla JS & CSS variables.

## ADR-003 — Portable SQLite Primary Store + Pluggable Workspace Adapters (2026-12-16)
- **Status:** Accepted
- **Context:** Hardcoded `/home/mbg/Applications/Obsidian Vault` and `~/.local/state/gate-studio` paths break on Windows/macOS and non-Obsidian machines.
- **Decision:** Store Pathways, Units, Topics, Task Routing Matrix, Platform Connections, Profile Metadata, Routine/Habits/To-Dos, and Focus stats in OS-native user data SQLite (`~/.local/share/hellgate/hellgate.db`, `~/Library/Application Support/HellGate/hellgate.db`, `%LOCALAPPDATA%\HellGate\hellgate.db`), while supporting arbitrary configured Markdown/Obsidian workspace folders and auto-importing legacy `gate-studio` JSON stores on Linux.
- **Consequences:** Works immediately out-of-the-box anywhere while preserving 100% continuity with `/home/mbg`'s 5 Obsidian vaults and Ryoku bar focus files via an optional Linux/Obsidian adapter module.

## ADR-004 — Cross-Platform Secret Storage & Masked API Boundary (2026-12-16)
- **Status:** Accepted
- **Context:** External API keys (`Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, custom endpoints) must persist safely across Windows, macOS, and Linux without leaking in frontend state or git.
- **Decision:** Primary backend tries native OS keyring CLI/API when available (`secret-tool` / Secret Service on Linux when D-Bus session active, `security` Keychain on macOS, PowerShell/DPAPI protected secret blob on Windows) and falls back cleanly to a `0600` (POSIX) / user-restricted JSON vault in the OS config directory; HTTP APIs and state snapshots never return plaintext secrets (only `keyId`, label, provider, and masked last-4 hint).
- **Consequences:** Zero external cryptography wheels needed; secrets stay strictly on local machine and redacted across UI/logs.

## ADR-005 — Multi-Platform Agent Adapters & Task Routing Matrix (2026-12-16)
- **Status:** Accepted
- **Context:** Users want connect/disconnect toggles for `agy`, `opencode`, `claude`, and `codex`, isolated multi-account runs per platform, plus external API key routing per task.
- **Decision:** Define a clean `AgentPlatformAdapter` abstraction (`platforms.py`):
  - `agy` delegates quota/failover/relay/run to `agy-cli-manager` when installed, or falls back to direct `agy` isolated `HOME` execution.
  - `opencode`, `claude`, and `codex` use platform-specific isolated profile directories and env mappings (`OPENCODE_CONFIG_DIR` / `XDG_*` / `CLAUDE_CONFIG_DIR` / `CODEX_HOME` / `HOME`) plus shared skill linking.
  - `router.py` resolves each HellGate capability (`pathway_builder`, `tutor`, `quiz_pyq`, `solution_grader`, `raw_ingest`, `yt_fallback`, `general_chat`) to either a connected CLI agent/account or a configured External API key + model.
- **Consequences:** Disabling any platform immediately removes it cleanly from dispatch paths; headless structured outputs (like Pathway JSON extraction) work over both CLI agents and direct HTTPS LLM APIs.
