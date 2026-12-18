# Engineering Roadmap

Hell'sGate evolves deliberately: zero bloated runtime dependencies, strict loopback security, fast startup, and measurable improvements across Linux, macOS, and Windows.

## Completed Foundation (`v0.1.0`)

- Cross-platform zero-dependency Python `>=3.11` server (`ThreadingHTTPServer` + SQLite + `pyproject.toml`)
- Basalt & Threshold Ember visual system + Split-Portal logo kit + ~`2.86s` `--cinematic` opening gate
- Study Hub with clean blank start + Drop-Syllabus AI & offline parser + sample template + Markdown sync + AI Tutor/Quiz/Grader
- Multi-platform installed-only CLI pool (`agy`, `opencode`, `claude`, `codex`, custom CLIs) + isolated accounts + shared skills/MCP + shared main chat history + **AGY Auto-Failover & Reset Reclaim** (`agent:agy:auto`, `POST /api/agents/failover`) + per-launch destination prompt
- OS Keychain + `0600` External API Key Vault & 7-slot Task Routing Matrix
- Knowledge Studio Markdown/Canvas Reader + Live Agent Activity Graph & Pulse Timeline
- 276-entry OS-Detected Command Dictionary (`--os auto`) + 144 Package & Desktop App Playbooks + Command & Terminal Help Center (inline expand + dedicated package page)
- Dedicated **Plugins & Store** Foundry tab (`#plugins`) with 5 curated Store packs, **`ui:theme`** strict CSS sanitizer + **`desktop-accent-theme`**, Zero-Trust Community Plugin SDK (`v1`), Bundled AI Skills, Anonymized GitHub Feedback, 0-to-100 **GitHub Wiki** (`docs/wiki/`), and standalone **Project Website** (`website/` -> `https://madboy11.github.io/Hells-Gate/` via `.github/workflows/pages.yml`)

---

## Upcoming Milestones

### Phase 1 — Distribution & Binary Convenience (`v0.2.0`)
- **Measurable target:** Publish signed/checksummed wheel releases (`dist/*.whl`) on GitHub Releases alongside PyPI/Homebrew/Winget packaging recipes.
- Enable one-line upgrade status badge inside **Settings** comparing local `VERSION` against latest GitHub release tag cleanly (opt-in check).

### Phase 2 — Local & Offline AI Endpoints
- **Measurable target:** First-class preset presets & model discovery for local OpenAI-compatible runtimes (**Ollama**, **LM Studio**, **llama.cpp** server) without external internet access.
- Sub-second offline Drop-Syllabus chunking for large PDF/text syllabus drops.

### Phase 3 — Deep Multi-Agent Activity Telemetry Parity
- **Measurable target:** Bring file-level read/edit timeline extraction for **Claude Code** and **OpenAI Codex** local logs on parity with Antigravity (`agy`) and OpenCode session indexing inside [`graph.py`](../src/hellgate/graph.py).
- Optional export of Knowledge Graph snapshots directly into `.canvas` or Mermaid diagrams inside registered workspaces.

### Phase 4 — Cryptographic Plugin Signing & Richer Declarative Primitives
- **Measurable target:** Extend [`registry/community-plugins.json`](../registry/community-plugins.json) with optional author GPG/minisign verification alongside local SHA-256 tamper pinning in `hellsgate plugin validate`.
- Additional declarative widget primitives (status sparks, quick-action triggers) strictly within DOM-safe JSON boundaries.

### Phase 5 — Window Toggle Parity Beyond Hyprland
- **Measurable target:** Native single-instance minimize/focus toggle parity for **niri** (`niri msg`), **GNOME Shell** / X11 (`wmctrl`/`xdotool`), **macOS** (`osascript` Window visibility), and **Windows** (`User32` HWND toggle) inside [`webapp.py`](../src/hellgate/webapp.py).
