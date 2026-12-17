"""SQLite database initialization, seeding, and thread-safe parameterized queries."""
from __future__ import annotations

import importlib.resources
import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from .config import AppPaths, ensure_app_dirs


def utc_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


DEFAULT_PLATFORMS = (
    (
        "agy",
        "Antigravity CLI (agy)",
        "cli",
        "agy",
        json.dumps(
            {
                "description": "Google Antigravity agent runtime with multi-account manager & quota failover.",
                "supports_multi_account": True,
                "interactive_args": ["--add-dir", "{cwd}", "-i", "{prompt}"],
                "headless_args": ["-p", "{prompt}"],
            }
        ),
    ),
    (
        "opencode",
        "OpenCode CLI",
        "cli",
        "opencode",
        json.dumps(
            {
                "description": "OpenCode multi-provider terminal coding agent.",
                "supports_multi_account": True,
                "interactive_args": ["--standalone", "--prompt", "{prompt}", "{cwd}"],
                "headless_args": ["run", "--standalone", "--auto", "{prompt}"],
            }
        ),
    ),
    (
        "claude",
        "Claude Code CLI",
        "cli",
        "claude",
        json.dumps(
            {
                "description": "Anthropic Claude Code terminal agent.",
                "supports_multi_account": True,
                "interactive_args": ["{prompt}"],
                "headless_args": ["-p", "{prompt}"],
            }
        ),
    ),
    (
        "codex",
        "OpenAI Codex CLI",
        "cli",
        "codex",
        json.dumps(
            {
                "description": "OpenAI Codex terminal coding agent.",
                "supports_multi_account": True,
                "interactive_args": ["{prompt}"],
                "headless_args": ["exec", "{prompt}"],
            }
        ),
    ),
)

DEFAULT_TASK_ROUTES = (
    ("pathway_builder", "Study Pathway / Syllabus Builder", "Structures pasted units, chapters, and details into trackable study roadmaps.", "agent", "agy", "", ""),
    ("tutor", "Study Concept Tutor", "Teaches pathway topics, generates structured notes, and runs interactive practice.", "agent", "agy", "", ""),
    ("quiz_pyq", "Quiz & PYQ Generator", "Builds multi-difficulty MCQ/MSQ/NAT question sets for any study pathway.", "agent", "agy", "", ""),
    ("solution_grader", "Solution & Mistake Grader", "Reviews uploaded/typed solutions and logs conceptual gaps.", "agent", "agy", "", ""),
    ("raw_ingest", "Raw Clip / Note Ingestion", "Routes and converts clipped articles/videos into structured vault notes.", "local", "obsidian-ingest", "", ""),
    ("yt_fallback", "YouTube Fallback Extractor", "Opt-in AI extraction when local subtitles and Whisper are unavailable.", "local", "local-transcribe", "", ""),
    ("general_chat", "Quick Command / Agent Run", "Default workspace assistant launch from Command Overview.", "agent", "agy", "", ""),
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pathways (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'general',
    target_date TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    is_builtin INTEGER NOT NULL DEFAULT 0,
    workspace_id TEXT NOT NULL DEFAULT '',
    source_engine TEXT NOT NULL DEFAULT 'builtin',
    raw_source TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pathway_units (
    id TEXT PRIMARY KEY,
    pathway_id TEXT NOT NULL REFERENCES pathways(id) ON DELETE CASCADE,
    num INTEGER NOT NULL,
    title TEXT NOT NULL,
    folder TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pathway_topics (
    id TEXT PRIMARY KEY,
    unit_id TEXT NOT NULL REFERENCES pathway_units(id) ON DELETE CASCADE,
    pathway_id TEXT NOT NULL REFERENCES pathways(id) ON DELETE CASCADE,
    legacy_key TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    done INTEGER NOT NULL DEFAULT 0,
    done_at TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS platforms (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'cli',
    binary_name TEXT NOT NULL DEFAULT '',
    binary_path TEXT NOT NULL DEFAULT '',
    connected INTEGER NOT NULL DEFAULT 1,
    is_custom INTEGER NOT NULL DEFAULT 0,
    config_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_profiles (
    id TEXT PRIMARY KEY,
    platform_id TEXT NOT NULL REFERENCES platforms(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    account_email TEXT NOT NULL DEFAULT '',
    profile_dir TEXT NOT NULL DEFAULT '',
    is_default INTEGER NOT NULL DEFAULT 0,
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    UNIQUE(platform_id, name)
);

CREATE TABLE IF NOT EXISTS external_keys (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    provider TEXT NOT NULL,
    base_url TEXT NOT NULL DEFAULT '',
    default_model TEXT NOT NULL DEFAULT '',
    masked_preview TEXT NOT NULL DEFAULT '',
    backend TEXT NOT NULL DEFAULT 'private-file',
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS task_routes (
    task_key TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    account_name TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workspaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'markdown',
    is_default INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS agent_sessions (
    id TEXT PRIMARY KEY,
    platform_id TEXT NOT NULL,
    account_name TEXT NOT NULL DEFAULT '',
    cwd TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    launched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS custom_commands (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    linux_cmd TEXT NOT NULL DEFAULT '',
    macos_cmd TEXT NOT NULL DEFAULT '',
    windows_ps TEXT NOT NULL DEFAULT '',
    windows_cmd TEXT NOT NULL DEFAULT '',
    risk TEXT NOT NULL DEFAULT 'safe',
    tags_json TEXT NOT NULL DEFAULT '[]',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS command_favorites (
    command_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS crash_reports (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    stack_trace TEXT NOT NULL DEFAULT '',
    app_tab TEXT NOT NULL DEFAULT '',
    os_info TEXT NOT NULL DEFAULT '',
    sanitized_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plugins_state (
    id TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 0,
    approved_hash TEXT NOT NULL DEFAULT '',
    permissions_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def load_builtin_gate_syllabus() -> list[dict]:
    """Load the bundled GATE CS 2027 338-topic seed JSON cleanly from package data."""
    raw = importlib.resources.files("hellgate").joinpath("data", "gate_2027_syllabus.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Bundled gate_2027_syllabus.json is malformed.")
    return data


class Database:
    """Thread-safe SQLite store wrapper with initial schema and seed provisioning."""

    def __init__(self, paths: AppPaths) -> None:
        self.paths = paths
        self._lock = threading.RLock()
        ensure_app_dirs(paths)
        self._init_schema()
        self._seed_defaults()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.paths.db_path), timeout=15.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def _seed_defaults(self) -> None:
        now = utc_iso()
        with self.connect() as conn:
            for pid, label, kind, binary_name, cfg_json in DEFAULT_PLATFORMS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO platforms
                    (id, label, kind, binary_name, binary_path, connected, is_custom, config_json, updated_at)
                    VALUES (?, ?, ?, ?, '', 1, 0, ?, ?)
                    """,
                    (pid, label, kind, binary_name, cfg_json, now),
                )

            for tkey, label, desc, ttype, tid, acct, model in DEFAULT_TASK_ROUTES:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO task_routes
                    (task_key, label, description, target_type, target_id, account_name, model, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (tkey, label, desc, ttype, tid, acct, model, now),
                )

            # Seed default local Markdown workspace if none registered.
            ws_cnt = conn.execute("SELECT COUNT(*) FROM workspaces").fetchone()[0]
            if ws_cnt == 0:
                conn.execute(
                    "INSERT INTO workspaces (id, name, root_path, kind, is_default) VALUES (?, ?, ?, ?, 1)",
                    ("notes", "Local Notes", str(self.paths.default_notes_dir), "markdown"),
                )

            # Seed built-in GATE CS 2027 pathway cleanly if missing.
            exists = conn.execute("SELECT 1 FROM pathways WHERE id = 'gate-cs-2027'").fetchone()
            if not exists:
                self._seed_gate_pathway(conn, now)

    def _seed_gate_pathway(self, conn: sqlite3.Connection, now: str) -> None:
        syllabus = load_builtin_gate_syllabus()
        conn.execute(
            """
            INSERT INTO pathways
            (id, slug, title, category, target_date, description, is_builtin, workspace_id, source_engine, raw_source, created_at, updated_at)
            VALUES ('gate-cs-2027', 'gate-cs-2027', 'GATE CS 2027', 'exam', '2027-02-13',
                    '11-section, 338-topic GATE Computer Science & IT exam syllabus roadmap.',
                    1, '', 'builtin', '', ?, ?)
            """,
            (now, now),
        )
        for u_idx, sec in enumerate(syllabus):
            folder = str(sec.get("folder") or f"unit-{u_idx + 1}")
            uid = f"gate-cs-2027::{folder}"
            num = int(sec.get("num") or (u_idx + 1))
            uname = str(sec.get("name") or f"Section {num}")
            conn.execute(
                """
                INSERT INTO pathway_units (id, pathway_id, num, title, folder, description, sort_order)
                VALUES (?, 'gate-cs-2027', ?, ?, ?, '', ?)
                """,
                (uid, num, uname, folder, u_idx),
            )
            for t_idx, topic in enumerate(sec.get("topics") or []):
                t_title = str(topic).strip()
                if not t_title:
                    continue
                legacy_key = f"{folder}::{t_title}"
                tid = f"gate-cs-2027::{folder}::{t_idx:03d}"
                conn.execute(
                    """
                    INSERT INTO pathway_topics
                    (id, unit_id, pathway_id, legacy_key, title, details, done, done_at, sort_order)
                    VALUES (?, ?, 'gate-cs-2027', ?, ?, '', 0, '', ?)
                    """,
                    (tid, uid, legacy_key, t_title, t_idx),
                )
