"""Cross-platform Linux / macOS / Windows Command Dictionary, custom commands, favorites, and plugin packs."""
from __future__ import annotations

import importlib.resources
import json
import platform
import re
import uuid
from typing import Any

from .db import Database, utc_iso

VALID_RISKS = ("safe", "elevated", "destructive")


def _detect_host_os_key() -> str:
    sys_name = platform.system().lower()
    if sys_name.startswith("win"):
        return "windowsPs"
    if sys_name == "darwin":
        return "macos"
    return "linux"


def load_builtin_commands() -> list[dict[str, Any]]:
    raw = importlib.resources.files("hellgate").joinpath("data", "commands_dictionary.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Bundled commands_dictionary.json must be a JSON array.")
    out: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict) or not item.get("id") or not item.get("title"):
            continue
        out.append(
            {
                "id": str(item["id"]),
                "category": str(item.get("category") or "General"),
                "title": str(item["title"]),
                "summary": str(item.get("summary") or ""),
                "linux": str(item.get("linux") or ""),
                "macos": str(item.get("macos") or ""),
                "windowsPs": str(item.get("windowsPs") or ""),
                "windowsCmd": str(item.get("windowsCmd") or ""),
                "flags": [str(f) for f in (item.get("flags") or []) if str(f).strip()],
                "risk": str(item.get("risk") or "safe") if item.get("risk") in VALID_RISKS else "safe",
                "warning": str(item.get("warning") or ""),
                "tags": [str(t).lower() for t in (item.get("tags") or []) if str(t).strip()],
                "source": "builtin",
                "sourceLabel": "Built-in",
            }
        )
    return out


class CommandDictionaryManager:
    """Search, filter, bookmark, and extend cross-platform OS commands cleanly."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def list_commands(
        self,
        *,
        query: str = "",
        category: str = "",
        os_filter: str = "all",
        favorites_only: bool = False,
        plugin_commands: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        items: list[dict[str, Any]] = load_builtin_commands()

        with self.db.connect() as conn:
            fav_rows = conn.execute("SELECT command_id FROM command_favorites").fetchall()
            fav_ids = {r["command_id"] for r in fav_rows}
            custom_rows = conn.execute("SELECT * FROM custom_commands ORDER BY created_at DESC").fetchall()

        for r in custom_rows:
            try:
                tags = json.loads(r["tags_json"] or "[]")
            except ValueError:
                tags = []
            items.append(
                {
                    "id": r["id"],
                    "category": r["category"] or "Custom",
                    "title": r["title"],
                    "summary": r["summary"] or "",
                    "linux": r["linux_cmd"] or "",
                    "macos": r["macos_cmd"] or "",
                    "windowsPs": r["windows_ps"] or "",
                    "windowsCmd": r["windows_cmd"] or "",
                    "flags": [ln.strip() for ln in (r["notes"] or "").splitlines() if ln.strip()],
                    "risk": r["risk"] if r["risk"] in VALID_RISKS else "safe",
                    "warning": "",
                    "tags": [str(t).lower() for t in tags if str(t).strip()],
                    "source": "custom",
                    "sourceLabel": "User custom",
                }
            )

        for pc in plugin_commands or []:
            items.append(
                {
                    "id": str(pc.get("id") or f"plg::{uuid.uuid4().hex[:6]}"),
                    "category": str(pc.get("category") or "Plugin"),
                    "title": str(pc.get("title") or "Plugin command"),
                    "summary": str(pc.get("summary") or ""),
                    "linux": str(pc.get("linux") or ""),
                    "macos": str(pc.get("macos") or ""),
                    "windowsPs": str(pc.get("windowsPs") or ""),
                    "windowsCmd": str(pc.get("windowsCmd") or ""),
                    "flags": [str(f) for f in (pc.get("flags") or [])],
                    "risk": str(pc.get("risk") or "safe") if pc.get("risk") in VALID_RISKS else "safe",
                    "warning": str(pc.get("warning") or ""),
                    "tags": [str(t).lower() for t in (pc.get("tags") or [])],
                    "source": f"plugin:{pc.get('pluginId', 'community')}",
                    "sourceLabel": f"Plugin · {pc.get('pluginName') or pc.get('pluginId') or 'Community'}",
                }
            )

        categories: list[str] = []
        seen_cats: set[str] = set()
        for it in items:
            it["favorite"] = it["id"] in fav_ids
            if it["category"] not in seen_cats:
                seen_cats.add(it["category"])
                categories.append(it["category"])

        q = (query or "").strip().lower()
        cat = (category or "").strip()
        osf = (os_filter or "all").strip()

        filtered: list[dict[str, Any]] = []
        for it in items:
            if cat and cat.lower() != "all" and it["category"] != cat:
                continue
            if favorites_only and not it["favorite"]:
                continue
            if osf == "linux" and not it["linux"]:
                continue
            if osf == "macos" and not it["macos"]:
                continue
            if osf == "windowsPs" and not it["windowsPs"]:
                continue
            if osf == "windowsCmd" and not it["windowsCmd"]:
                continue
            if q:
                hay = " ".join(
                    [
                        it["id"],
                        it["category"],
                        it["title"],
                        it["summary"],
                        it["linux"],
                        it["macos"],
                        it["windowsPs"],
                        it["windowsCmd"],
                        " ".join(it["tags"]),
                        " ".join(it["flags"]),
                    ]
                ).lower()
                if not all(tok in hay for tok in re.split(r"\s+", q) if tok):
                    continue
            filtered.append(it)

        return {
            "hostOs": _detect_host_os_key(),
            "categories": categories,
            "total": len(items),
            "matched": len(filtered),
            "commands": filtered,
        }

    def add_custom_command(
        self,
        *,
        title: str,
        category: str = "Custom",
        summary: str = "",
        linux: str = "",
        macos: str = "",
        windows_ps: str = "",
        windows_cmd: str = "",
        risk: str = "safe",
        tags: list[str] | str | None = None,
        notes: str = "",
    ) -> dict[str, Any]:
        clean_title = (title or "").strip()
        if not clean_title:
            raise ValueError("Command title is required.")
        if not any((linux.strip(), macos.strip(), windows_ps.strip(), windows_cmd.strip())):
            raise ValueError("Provide at least one OS command string (Linux, macOS, PowerShell, or CMD).")
        clean_risk = risk if risk in VALID_RISKS else "safe"
        if isinstance(tags, str):
            tag_list = [t.strip().lower() for t in re.split(r"[,\s]+", tags) if t.strip()]
        elif isinstance(tags, list):
            tag_list = [str(t).strip().lower() for t in tags if str(t).strip()]
        else:
            tag_list = []

        cid = f"custom-{uuid.uuid4().hex[:8]}"
        now = utc_iso()
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO custom_commands
                (id, category, title, summary, linux_cmd, macos_cmd, windows_ps, windows_cmd, risk, tags_json, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    (category or "Custom").strip()[:48] or "Custom",
                    clean_title[:140],
                    summary.strip()[:280],
                    linux.strip(),
                    macos.strip(),
                    windows_ps.strip(),
                    windows_cmd.strip(),
                    clean_risk,
                    json.dumps(tag_list[:16]),
                    notes.strip()[:800],
                    now,
                ),
            )
        return self.list_commands(query=cid)["commands"][0]

    def delete_custom_command(self, command_id: str) -> None:
        cid = (command_id or "").strip()
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM custom_commands WHERE id = ?", (cid,))
            if cur.rowcount == 0:
                raise ValueError(f"Custom command '{cid}' not found.")
            conn.execute("DELETE FROM command_favorites WHERE command_id = ?", (cid,))

    def toggle_favorite(self, command_id: str, favorite: bool | None = None) -> bool:
        cid = (command_id or "").strip()
        if not cid:
            raise ValueError("Command ID is required.")
        with self.db.connect() as conn:
            exists = conn.execute("SELECT 1 FROM command_favorites WHERE command_id = ?", (cid,)).fetchone() is not None
            target = (not exists) if favorite is None else bool(favorite)
            if target and not exists:
                conn.execute("INSERT INTO command_favorites (command_id, created_at) VALUES (?, ?)", (cid, utc_iso()))
            elif not target and exists:
                conn.execute("DELETE FROM command_favorites WHERE command_id = ?", (cid,))
            return target
