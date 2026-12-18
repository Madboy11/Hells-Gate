# Knowledge Studio, Workspaces & Live Agent Graph

**Notes & Inbox** (`#vaults`, [`src/hellgate/vaults.py`](../src/hellgate/vaults.py) + [`src/hellgate/graph.py`](../src/hellgate/graph.py)) brings your Markdown folders and Obsidian vaults together inside one fast browser studio — combining a formatted Markdown/Canvas reader with a live force-directed graph of what your agents are touching right now.

<table>
  <tr>
    <td width="50%"><img src="media/vault-studio.png" alt="Notes & Inbox Knowledge Studio Explorer and Formatted Markdown Reader" width="100%" /><br /><sub><b>Explorer &amp; Formatted Reader.</b> Hierarchical folder tree, category chips, frontmatter pills, callouts &amp; clickable <code>[[wikilinks]]</code>.</sub></td>
    <td width="50%"><img src="media/vault-graph.png" alt="Knowledge Vault Graph and Live Agent Activity Pulse Timeline" width="100%" /><br /><sub><b>Graph &amp; Agent Activity.</b> Interactive 60fps draggable force graph paired with the live agent pulse timeline.</sub></td>
  </tr>
</table>

---

## 1. Multi-Workspace Registration & Tree Explorer

Register any Markdown workspace, project docs folder, or Obsidian vault (`POST /api/workspaces`):

- On first boot on a fresh PC, Hell'sGate seeds a default **Local Notes** Markdown folder (`<data_dir>/notes`).
- With `hellsgate migrate`, existing Obsidian vaults (`Study`, `Projects`, `Personal`, `Lampitex`, `Agent-Memory`) register cleanly.
- **`scan_catalog()`** builds a nested **Workspace -> Folder -> File** catalog (`vaultCatalog`, up to `350` `.md`, `.canvas`, `.excalidraw.md` files per workspace) served cleanly inside `/api/state`.
- Filter instantly by filename (`Filter files or folders`) or category tabs: **All**, **Notes**, **Canvas**, **Logs**, **Drafts**.

---

## 2. XSS-Safe Formatted Markdown, Canvas & Fullscreen Reader

All note content loads safely through `GET /api/note?workspace=<id>&path=<rel>` (protected by `WorkspaceManager.resolve_safe_path()` `realpath` containment against directory traversal, 256 KiB cap) and renders purely via DOM APIs (`zero innerHTML`):

- **YAML Frontmatter Pills:** Tags, types, dates, and status keys display as clean metadata pills above the document.
- **Rich Markdown Support:** Headings, callout blocks (`> [!TIP]`, `[!WARNING]`, `[!NOTE]`, etc.), fenced code blocks, nested bold/italic inline code, GFM tables, and task lists.
- **Cross-Vault Clickable `[[Wikilinks]]`:** Clicking any `[[Note]]` or `[[Folder/Note.md]]` pill navigates directly to that target across all registered workspaces.
- **Formatted / Source Switch & Fullscreen Mode:** Toggle raw Markdown source anytime, launch externally (`Open file` using `obsidian://open` when **`Prefer obsidian:// deep links`** is ON or your OS default app), or click **Fullscreen** (`Esc` exits; **Files** toggle collapses/docks the left file tree).
- **Obsidian `.canvas` & Excalidraw:** Renders JSON Canvas (`nodes`, `edges`, node colors, file/text links) cleanly in structured node & connection grids.

---

## 3. Raw Clipping Inbox & YouTube Transcript Pipeline (`media.py`)

Compatible with browser web clippers (`POST /api/yt-transcript`, `POST /api/clip-youtube`):

- **Zero-Token Transcript First:** [`MediaExtractor`](../src/hellgate/media.py) normalizes YouTube URLs and prefers local `yt-dlp` VTT/subtitle extraction (`0` AI tokens), falling back to optional local Whisper (`local-transcribe`) or opt-in AI routing (`yt_fallback`) only when needed.
- **Raw Folder Ingestion (`Agent-Memory/raw/` or default workspace `raw/`):** Shows queued clips and drafts with **Convert & route inbox** (`POST /api/convert-raw`) and **Polish drafts** (`POST /api/polish-drafts`) wired to your `obsidian-ingest` / `raw_ingest` route.

---

## 4. Knowledge Graph & Live Agent Activity Timeline (`graph.py`)

Switch to **Graph & Agent Activity** (`GET /api/graph`) to inspect relationships across notes, canvases, and running agents:

- **Left Sidebar (`Agents & timeline`, collapsible):**
  - **Live & active agents:** Lists running processes (`agy`, `opencode`, `claude`, `codex`) detected via `agy-cli-manager`, POSIX `/proc/<pid>` (`cwd`, `fd`), or launched `agent_sessions`. Click any agent card to focus/filter it inside the graph.
  - **Agent file timeline:** Displays a 12-bucket activity sparkline alongside time-grouped events (`LIVE`, `EDIT`, `READ`), repeat counters (`×N`), directory breadcrumbs, and direct **Focus** & **Read** buttons fed from AGY brain `transcript.jsonl`, OpenCode `session_v2` data, daily logs, and launches.
- **Interactive 60fps Canvas/SVG Graph:**
  - Drag nodes cleanly, zoom (`+`/`-`/scroll), pan, click **Shake** to re-settle the force layout, search by note/file/agent, filter by workspace, toggle **Connected only** or **Agents & code**, inspect any clicked node, or open **Fullscreen** Graph mode (`Esc` to exit).
