"""Cross-platform workspace & Obsidian vault browser, raw inbox & safe path resolver."""
from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any

from .db import Database
from .terminal import build_gui_env, spawn_detached


class WorkspaceManager:
    """Manages Markdown/Obsidian workspace roots with strict path-traversal guards."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def list_workspaces(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM workspaces ORDER BY is_default DESC, name ASC").fetchall()
        out = []
        for r in rows:
            p = Path(r["root_path"])
            out.append(
                {
                    "id": r["id"],
                    "name": r["name"],
                    "rootPath": r["root_path"],
                    "kind": r["kind"],
                    "isDefault": bool(r["is_default"]),
                    "exists": p.is_dir(),
                }
            )
        return out

    def get_default_workspace(self) -> dict[str, Any]:
        wss = self.list_workspaces()
        for w in wss:
            if w["isDefault"] and w["exists"]:
                return w
        for w in wss:
            if w["exists"]:
                return w
        return wss[0]

    def add_workspace(self, *, name: str, root_path: str, kind: str = "markdown", is_default: bool = False) -> dict[str, Any]:
        clean_name = (name or "").strip()
        if not clean_name:
            raise ValueError("Workspace name is required.")
        resolved = Path(root_path).expanduser().resolve()
        if not resolved.is_dir():
            raise ValueError(f"Directory does not exist: {resolved}")
        ws_kind = kind if kind in ("obsidian", "markdown", "project") else "markdown"
        base_id = re.sub(r"[^a-zA-Z0-9._-]+", "-", clean_name.lower()).strip("-.")[:40] or "workspace"
        with self.db.connect() as conn:
            ws_id = base_id
            suffix = 2
            while True:
                existing = conn.execute("SELECT root_path FROM workspaces WHERE id = ?", (ws_id,)).fetchone()
                if not existing or Path(existing["root_path"]).resolve() == resolved:
                    break
                ws_id = f"{base_id[:34]}-{suffix}"
                suffix += 1
            if is_default:
                conn.execute("UPDATE workspaces SET is_default = 0")
            conn.execute(
                """
                INSERT INTO workspaces (id, name, root_path, kind, is_default)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    root_path = excluded.root_path,
                    kind = excluded.kind,
                    is_default = excluded.is_default
                """,
                (ws_id, clean_name, str(resolved), ws_kind, int(bool(is_default))),
            )
        return next(w for w in self.list_workspaces() if w["id"] == ws_id)

    def remove_workspace(self, ws_id: str) -> None:
        with self.db.connect() as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM workspaces").fetchone()[0]
            if cnt <= 1:
                raise ValueError("At least one workspace must remain registered.")
            conn.execute("DELETE FROM workspaces WHERE id = ?", (ws_id,))

    def resolve_safe_path(self, rel_spec: str) -> tuple[dict[str, Any], Path, str] | None:
        """Resolve `<workspaceName>/<relativePath>` strictly inside registered workspace directories."""
        raw = (rel_spec or "").strip().replace("\\", "/")
        if not raw or raw.startswith("/"):
            return None
        parts = raw.split("/", 1)
        wss = self.list_workspaces()
        matched_ws = None
        rel = raw
        if len(parts) == 2:
            for w in wss:
                if w["id"] == parts[0] or w["name"] == parts[0]:
                    matched_ws = w
                    rel = parts[1]
                    break
        if matched_ws is None:
            matched_ws = self.get_default_workspace()
        base = os.path.realpath(matched_ws["rootPath"])
        cand = os.path.realpath(os.path.join(base, rel))
        try:
            inside = os.path.commonpath([base, cand]) == base and cand != base
        except ValueError:
            inside = False
        if not inside or not os.path.isfile(cand):
            return None
        parts_rel = Path(cand).relative_to(base).parts
        if any(p == ".git" or p == ".env" or p.startswith(".env.") for p in parts_rel):
            return None
        return matched_ws, Path(cand), os.path.relpath(cand, base).replace("\\", "/")

    def read_note(self, rel_spec: str) -> dict[str, Any] | None:
        res = self.resolve_safe_path(rel_spec)
        if not res:
            return None
        _, fp, _ = res
        return {"path": rel_spec, "content": fp.read_text(encoding="utf-8", errors="ignore")[:262144]}

    def scan_catalog(self) -> dict[str, Any]:
        """Collect hierarchical workspace files, recent notes, drafts, canvas diagrams, and raw inbox items."""
        wss = [w for w in self.list_workspaces() if w["exists"]]
        recent: list[tuple[float, str]] = []
        canvases: list[tuple[float, str]] = []
        drafts: list[str] = []
        vault_catalog: list[dict[str, Any]] = []

        raw_inbox_ws = next((w for w in wss if w["name"] == "Agent-Memory"), None) or self.get_default_workspace()
        raw_dir = Path(raw_inbox_ws["rootPath"]) / "raw"
        proc_dir = raw_dir / "_processed"
        pending_raw: list[str] = []
        if raw_dir.is_dir():
            for r_dir, dirs, files in os.walk(raw_dir):
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "_processed")
                for fn in sorted(files):
                    if not fn.startswith("."):
                        pending_raw.append(os.path.relpath(os.path.join(r_dir, fn), raw_dir).replace("\\", "/"))
            pending_raw.sort()
        proc_cnt = len(os.listdir(proc_dir)) if proc_dir.is_dir() else 0

        for w in wss:
            root = w["rootPath"]
            label = w["name"]
            escaped_root = glob.escape(root)
            ws_files: list[dict[str, Any]] = []

            for p in glob.glob(os.path.join(escaped_root, "**", "*.md"), recursive=True):
                norm = p.replace("\\", "/")
                if "/raw/" in norm or "/.obsidian/" in norm or "/.git/" in norm:
                    continue
                inner = os.path.relpath(p, root).replace(os.sep, "/")
                rel = f"{label}/{inner}"
                folder = inner.rsplit("/", 1)[0] if "/" in inner else ""
                category = inner.split("/", 1)[0] if "/" in inner else "root"
                try:
                    mtime = os.path.getmtime(p)
                    is_exc = norm.endswith(".excalidraw.md")
                    is_draft = False
                    if is_exc:
                        canvases.append((mtime, rel))
                    else:
                        recent.append((mtime, rel))
                        with open(p, encoding="utf-8", errors="ignore") as f:
                            head = f.read(400)
                        if "status: draft-by-gemini" in head:
                            drafts.append(rel)
                            is_draft = True
                    ws_files.append(
                        {
                            "path": rel,
                            "relPath": inner,
                            "name": os.path.basename(inner),
                            "folder": folder,
                            "category": category,
                            "ext": "excalidraw" if is_exc else "md",
                            "isDraft": is_draft,
                            "mtime": mtime,
                        }
                    )
                except OSError:
                    pass

            for p in glob.glob(os.path.join(escaped_root, "**", "*.canvas"), recursive=True):
                norm = p.replace("\\", "/")
                if "/raw/" in norm or "/.obsidian/" in norm or "/.git/" in norm:
                    continue
                try:
                    inner = os.path.relpath(p, root).replace(os.sep, "/")
                    rel = f"{label}/{inner}"
                    folder = inner.rsplit("/", 1)[0] if "/" in inner else ""
                    category = inner.split("/", 1)[0] if "/" in inner else "root"
                    mtime = os.path.getmtime(p)
                    canvases.append((mtime, rel))
                    ws_files.append(
                        {
                            "path": rel,
                            "relPath": inner,
                            "name": os.path.basename(inner),
                            "folder": folder,
                            "category": category,
                            "ext": "canvas",
                            "isDraft": False,
                            "mtime": mtime,
                        }
                    )
                except OSError:
                    pass

            ws_files.sort(key=lambda item: (item["folder"].lower(), item["name"].lower()))
            vault_catalog.append(
                {
                    "id": w["id"],
                    "name": label,
                    "kind": w["kind"],
                    "isDefault": w["isDefault"],
                    "fileCount": len(ws_files),
                    "files": ws_files[:350],
                }
            )

        recent.sort(reverse=True)
        canvases.sort(reverse=True)
        return {
            "rawInbox": [{"vault": raw_inbox_ws["name"], "pending": pending_raw, "processedCount": proc_cnt}],
            "totalRaw": len(pending_raw),
            "draftNotes": sorted(drafts)[:40],
            "canvasFiles": [r for _, r in canvases[:24]],
            "recentNotes": [r for _, r in recent[:32]],
            "vaultCatalog": vault_catalog,
        }

    def raw_inbox_dir(self) -> Path:
        wss = [w for w in self.list_workspaces() if w["exists"]]
        raw_ws = next((w for w in wss if w["name"] == "Agent-Memory"), None) or self.get_default_workspace()
        out = Path(raw_ws["rootPath"]) / "raw"
        out.mkdir(parents=True, exist_ok=True)
        return out

    def open_note_or_app(self, rel_spec: str = "") -> None:
        """Open Obsidian note via URI or reveal workspace folder cleanly on current OS."""
        env = build_gui_env()
        if rel_spec.strip():
            resolved = self.resolve_safe_path(rel_spec)
            if resolved:
                ws, fp, inner_rel = resolved
                if ws["kind"] == "obsidian":
                    uri = f"obsidian://open?vault={urllib.parse.quote(ws['name'])}&file={urllib.parse.quote(inner_rel)}"
                    self._open_os_target(uri, env)
                    return
                self._open_os_target(str(fp), env)
                return

        obs = shutil.which("obsidian", path=env.get("PATH")) or str(Path.home() / ".local" / "bin" / "obsidian")
        if Path(obs).is_file():
            spawn_detached([obs], env=env)
            return
        self._open_os_target(str(Path(self.get_default_workspace()["rootPath"])), env)

    def _open_os_target(self, target: str, env: dict[str, str]) -> None:
        if os.name == "nt":
            os.startfile(target)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            opener = shutil.which("xdg-open", path=env.get("PATH"))
            if opener:
                spawn_detached([opener, target], env=env)
