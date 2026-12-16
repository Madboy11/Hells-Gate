# PRD — HellGate

## 1. Problem Statement & Vision
Personal productivity, technical learning, and multi-agent AI development live in fragmented tools (`gate-studio`, `agy-cli-manager`, terminal CLIs, API keys, and Obsidian/Markdown notes) and are currently locked to a single Arch Linux host setup.

**HellGate** evolves that local prototype into a **cross-platform (Windows, macOS, Linux), installable personal command & AI orchestration dashboard (`127.0.0.1`)** packaged cleanly for GitHub (`Madboy11/HellGate`):
- Serves as the **single local home dashboard** for daily focus, routine, to-dos, habits, workspaces/vaults, and AI agents.
- Provides a dedicated **Study Hub** housing **GATE CS 2027** plus an **AI Pathway / Syllabus Builder** where dropping any subject, unit, chapter list, and details structures a full trackable syllabus via any connected agent platform or configured external API key.
- Provides an **Agents, Accounts & External API Keys Hub** to connect/disconnect agentic platforms (`agy`, `opencode`, `claude`, `codex`, custom CLIs), run **multiple isolated accounts per platform** simultaneously, store external API keys (`Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, custom OpenAI-compatible endpoints), and route **which engine/account/key handles which HellGate workflow**.

## 2. Target Users & Platforms
- **Primary User:** Developer / student orchestrating multiple AI coding CLIs, personal projects, study pathways, and Markdown/Obsidian notes.
- **Supported Operating Systems:** Windows 10/11, macOS (Apple Silicon & Intel), Linux (Wayland/Hyprland, X11, GNOME/KDE).
- **Packaging:** Standard Python `>=3.11` package (`pyproject.toml`, `hellgate` CLI entry point) installable via `uv tool install`, `pipx install`, or `pip install`.

## 3. Core Flows & Functional Requirements
- **FLOW-1 — Overview Command Dashboard:**
  - Displays live focus timer, active routine blocks, pinned to-dos, study pathway summary cards, connected agent platforms count, saved accounts summary, and recent background jobs.
- **FLOW-2 — Dedicated Study Hub & Custom AI Pathway Builder:**
  - Hosts **GATE CS 2027** (338 topics across 11 sections) plus arbitrary user-created **Learning Pathways / Roadmaps / Syllabi**.
  - **Drop-Syllabus Flow:** User pastes/drops subject/exam title, description/target date, and raw syllabus outline (units, chapters, topics). HellGate sends a structured JSON extraction prompt to whichever connected CLI platform or External API Key is assigned to `pathway_builder` (plus deterministic offline parser option), displays editable preview, saves into SQLite (`pathways`, `pathway_units`, `pathway_topics`), and optionally writes Markdown checklists to a configured workspace/Obsidian vault.
  - Per-pathway **AI Tutor**, **PYQ / Quiz Generator**, and **Solution / Mistake Grader** routed through the active Task Routing Matrix or overridden per action.
- **FLOW-3 — Agentic Platforms Connect / Disconnect & Multi-Account Isolation:**
  - Connect/disconnect cards for `agy`, `opencode`, `claude`, `codex` (and custom CLI presets): auto-detects installed binaries (`shutil.which` + configured override path), persists enabled/connected status, and blocks disabled platforms from dispatch dropdowns/routes.
  - Supports multiple isolated accounts per platform under OS app data dir (`accounts/<platform>/<name>/` or delegating `agy` to `agy-cli-manager` when configured), launching interactive terminal windows in parallel across Windows (`wt` / `powershell` / `cmd`), macOS (`Terminal` / `iTerm`), and Linux (`kitty` / `wezterm` / `alacritty` / `gnome-terminal` / `$TERMINAL`).
- **FLOW-4 — External API Key Vault & Task Routing Matrix:**
  - Store named keys (`provider`: `gemini`, `openai`, `anthropic`, `openrouter`, `openai-compatible`), optional custom `base_url` and `default_model`.
  - Secrets stored in OS native credential vault where available or `0600` user-private key file (Windows ACL / POSIX `chmod 600`); API responses always return **masked previews** (`sk-...4f9a`), never raw secrets.
  - **Task Routing Matrix** configures target (`agent:<platform>:<account>` or `key:<key_id>:<model>`) per workflow slot: `pathway_builder`, `tutor`, `quiz_pyq`, `solution_grader`, `raw_ingest`, `yt_fallback`, `general_chat`.
- **FLOW-5 — Routine, Habits, History & Workspaces / Raw Inbox:**
  - Full weekly routine tracker, time-block audit, habits, stopwatch, pinned to-dos.
  - Multi-workspace Markdown browser & canvas viewer, Raw Inbox clipping + HTTP compatibility endpoints (`POST /api/yt-transcript`, `POST /api/clip-youtube`, `GET /api/focus`, `POST /api/focus`) for Brave Web Clipper & Linux Ryoku widget integration.
- **FLOW-6 — Cross-Platform CLI, Webapp Launcher & Service Installer:**
  - `hellgate serve [--host 127.0.0.1] [--port 8765]`
  - `hellgate open` (opens browser in `--app=` window mode across Chrome/Brave/Edge or OS default browser)
  - `hellgate install-service` / `uninstall-service` (Linux `systemd --user`, macOS `LaunchAgent`, Windows Task Scheduler / Startup launcher)
  - `hellgate migrate-gate-studio` (imports existing `~/.local/state/gate-studio/` data, Obsidian 5 vaults, and Ryoku focus hooks cleanly)
  - `hellgate doctor`, `hellgate agent ...`, `hellgate key ...`

## 4. Non-Goals (v1)
- Multi-tenant cloud hosting, public internet exposure, or user authentication login gates (strictly bound to `127.0.0.1` loopback by default).
- Scraping private billing APIs for platforms that do not expose stable local quota endpoints (multi-account quota telemetry covers `agy` via `agy-cli-manager`; other CLIs provide account profile isolation, binary health, and parallel launch).

## 5. Data & Security Boundaries (OWASP)
- Strict loopback bind (`127.0.0.1`) unless user explicitly configures otherwise; CORS restricted cleanly to localhost and browser extension origins.
- Path-traversal guard (`realpath` prefix check) on all workspace file read/write endpoints.
- Subprocess invocations pass argument vectors (`list[str]`, `shell=False`) with strict identifier regex validation on account/platform/pathway IDs; SQLite uses parameterized queries exclusively.
- External key secrets never serialized into HTML state payloads, logs, or git-tracked files.

## 6. Acceptance Criteria
1. Clean install on Linux, macOS, and Windows via `pip install .` / `uv tool install .` exposes `hellgate` CLI with zero compiled/native dependencies.
2. `hellgate serve` starts HTTP + SQLite backend cleanly on an empty home directory without requiring Obsidian, `kitty`, or `agy`.
3. Disconnecting a platform disables it across Task Routing and Study/Agent actions; connecting re-enables it cleanly.
4. Adding an external API key stores it safely, returns only a masked hint in `/api/keys` / `/api/state`, and lets users bind it to specific workflow slots (e.g. `pathway_builder`, `raw_ingest`).
5. Dropping a custom subject + units + chapters payload generates and saves a structured Study Pathway with full interactive checklist parity alongside GATE CS 2027.
6. Multi-OS CI (`ubuntu-latest`, `macos-latest`, `windows-latest`) passes all lint, typecheck, and unit/integration tests.
7. Local Arch Linux migration preserves existing GATE progress, routine schedule, 5 Obsidian vaults, Web Clipper compatibility, Ryoku focus widget sync, and `Alt + Space` Brave webapp binding.
