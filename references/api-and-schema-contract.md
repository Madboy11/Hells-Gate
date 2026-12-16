# API, SQLite Schema & Migration Spec — HellGate

## 1. SQLite Schema (`hellgate.db`)
- `pathways (id TEXT PRIMARY KEY, slug TEXT UNIQUE, title TEXT, category TEXT, target_date TEXT, description TEXT, source_engine TEXT, workspace_id TEXT, created_at TEXT, updated_at TEXT)`
- `pathway_units (id TEXT PRIMARY KEY, pathway_id TEXT, num INTEGER, title TEXT, folder TEXT, description TEXT, sort_order INTEGER)`
- `pathway_topics (id TEXT PRIMARY KEY, unit_id TEXT, pathway_id TEXT, title TEXT, details TEXT, done INTEGER DEFAULT 0, done_at TEXT, sort_order INTEGER)`
- `platforms (id TEXT PRIMARY KEY, kind TEXT, label TEXT, binary_name TEXT, binary_path TEXT, connected INTEGER DEFAULT 1, is_custom INTEGER DEFAULT 0, config_json TEXT, updated_at TEXT)`
- `agent_profiles (id TEXT PRIMARY KEY, platform_id TEXT, name TEXT, label TEXT, account_email TEXT, profile_dir TEXT, status TEXT, meta_json TEXT, created_at TEXT)`
- `external_keys (id TEXT PRIMARY KEY, label TEXT, provider TEXT, base_url TEXT, default_model TEXT, secret_ref TEXT, masked_preview TEXT, enabled INTEGER DEFAULT 1, created_at TEXT)`
- `task_routes (task_key TEXT PRIMARY KEY, label TEXT, target_type TEXT, target_id TEXT, account_name TEXT, model TEXT, updated_at TEXT)`
- `workspaces (id TEXT PRIMARY KEY, name TEXT, root_path TEXT, kind TEXT, is_default INTEGER DEFAULT 0)`

## 2. Core HTTP Endpoints (`127.0.0.1:8765` default)
- `GET /api/state` — Full overview dashboard payload (study pathways summary, active focus, schedule summary, platforms, accounts, masked keys, task routes, workspaces, jobs).
- `GET /api/study/pathways` — List pathways with units, topics, completion stats.
- `POST /api/study/pathways/generate` — Accepts `{title, category, targetDate, rawInput, engineOverride, mode}` -> invokes routed CLI or External API key (or `local-parser` fallback) to produce validated Units -> Chapters/Topics preview or saved pathway.
- `POST /api/study/pathways/save` — Persists manual or previewed pathway.
- `POST /api/study/topic/toggle` — Toggles topic completion (also syncs Markdown checklist if workspace sync enabled).
- `POST /api/study/pathway/delete` — Deletes non-locked custom pathways.
- `POST /api/tutor`, `POST /api/check-solution`, `POST /api/generate-pyq`, `POST /api/log-study` — Pathway-aware actions (defaulting cleanly to active pathway/GATE).
- `GET /api/platforms`, `POST /api/platforms/toggle`, `POST /api/platforms/config`, `POST /api/platforms/profile`, `POST /api/platforms/launch`, `POST /api/platforms/agy` — Connect/disconnect platforms, create/remove isolated profiles, launch parallel terminal sessions, refresh AGY quotas.
- `GET /api/keys`, `POST /api/keys`, `POST /api/keys/delete`, `POST /api/keys/test` — Manage External API keys (masked response only).
- `GET /api/routing`, `POST /api/routing` — Read/update Task Routing Matrix.
- `GET/POST /api/schedule*`, `/api/todos`, `/api/habits`, `/api/focus`, `/api/yt-transcript`, `/api/clip-youtube`, `/api/convert-raw`, `/api/polish-drafts`, `/api/note`, `/api/workspaces`, `/api/open-obsidian`, `/api/settings` — Preserves 100% compatibility with existing Web Clipper & schedule/focus workflows.
