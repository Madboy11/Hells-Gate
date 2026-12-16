"""Study Pathways engine: GATE CS 2027 seed, AI Drop-Syllabus Pathway Builder, Tutor, Quiz & Checker."""
from __future__ import annotations

import json
import re
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from .db import Database, utc_iso
from .router import TaskRouter


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return (slug[:48] or f"pathway-{uuid.uuid4().hex[:8]}")


def parse_outline_text(title: str, raw_input: str, *, description: str = "") -> dict[str, Any]:
    """Deterministic parser turning pasted units/chapters/topics text into a structured pathway."""
    lines = [ln.rstrip() for ln in (raw_input or "").splitlines() if ln.strip()]
    units: list[dict[str, Any]] = []
    cur_unit: dict[str, Any] | None = None

    for raw in lines:
        s = raw.strip()
        is_bullet = s.startswith(("-", "*", "•"))
        is_heading = s.startswith("#") or bool(re.match(r"^(?:unit|module|section|part|chapter)\s*\d*[:.\- ]", s, re.I))
        is_numbered = bool(re.match(r"^\d+[\).]\s+", s)) and not raw.startswith((" ", "\t"))

        if is_heading or is_numbered or (cur_unit is None and not is_bullet):
            u_title = re.sub(r"^#+\s*", "", s)
            u_title = re.sub(r"^\d+[\).]\s+", "", u_title).strip().rstrip(":")
            if not u_title:
                continue
            cur_unit = {
                "num": len(units) + 1,
                "title": u_title,
                "folder": f"{len(units) + 1:02d}-{_slugify(u_title)[:32]}",
                "description": "",
                "topics": [],
            }
            units.append(cur_unit)
            continue

        t_clean = re.sub(r"^[-*•]\s+", "", s)
        t_clean = re.sub(r"^\d+[\).]\s+", "", t_clean).strip()
        if not t_clean:
            continue
        if ":" in t_clean:
            head, tail = t_clean.split(":", 1)
            t_title = head.strip() or t_clean
            t_details = tail.strip()
        else:
            t_title, t_details = t_clean, ""
        if cur_unit is None:
            cur_unit = {"num": 1, "title": "Core Syllabus", "folder": "01-core", "description": "", "topics": []}
            units.append(cur_unit)
        cur_unit["topics"].append({"title": t_title, "details": t_details})

    # Convert comma/sub-topic-less units into single topic if a user wrote only unit headings.
    for u in units:
        if not u["topics"]:
            u["topics"].append({"title": u["title"], "details": u.get("description", "")})

    return {
        "title": title.strip() or "Custom Learning Pathway",
        "description": description.strip(),
        "units": units,
    }


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*\n", "", text)
    text = re.sub(r"\n```\s*$", "", text).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass
    m = re.search(r"\{.*\}", text, flags=re.S)
    if m:
        parsed = json.loads(m.group(0))
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("Model response did not contain a valid pathway JSON object.")


class StudyManager:
    """Manages study pathways (GATE + user-dropped custom pathways), progress, and AI workflows."""

    def __init__(self, db: Database, router: TaskRouter) -> None:
        self.db = db
        self.router = router

    def list_pathways(self, *, include_topics: bool = True) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            p_rows = conn.execute("SELECT * FROM pathways ORDER BY is_builtin DESC, created_at ASC").fetchall()
            u_rows = conn.execute("SELECT * FROM pathway_units ORDER BY pathway_id, sort_order ASC, num ASC").fetchall()
            t_rows = (
                conn.execute("SELECT * FROM pathway_topics ORDER BY pathway_id, unit_id, sort_order ASC").fetchall()
                if include_topics
                else []
            )

        topics_by_unit: dict[str, list[dict[str, Any]]] = {}
        stats_by_pathway: dict[str, list[int]] = {}
        for t in t_rows:
            pid = t["pathway_id"]
            st = stats_by_pathway.setdefault(pid, [0, 0])
            st[1] += 1
            if t["done"]:
                st[0] += 1
            topics_by_unit.setdefault(t["unit_id"], []).append(
                {
                    "id": t["id"],
                    "legacyKey": t["legacy_key"],
                    "title": t["title"],
                    "details": t["details"],
                    "done": bool(t["done"]),
                    "doneAt": t["done_at"],
                }
            )

        units_by_pathway: dict[str, list[dict[str, Any]]] = {}
        for u in u_rows:
            t_list = topics_by_unit.get(u["id"], [])
            done_cnt = sum(1 for t in t_list if t["done"])
            total_cnt = len(t_list)
            units_by_pathway.setdefault(u["pathway_id"], []).append(
                {
                    "id": u["id"],
                    "num": u["num"],
                    "title": u["title"],
                    "folder": u["folder"],
                    "description": u["description"],
                    "done": done_cnt,
                    "total": total_cnt,
                    "pct": round((done_cnt / total_cnt) * 100) if total_cnt else 0,
                    "topics": t_list,
                }
            )

        out: list[dict[str, Any]] = []
        for p in p_rows:
            pid = p["id"]
            u_list = units_by_pathway.get(pid, [])
            done_cnt, total_cnt = stats_by_pathway.get(pid, [0, 0])
            days_left = None
            if p["target_date"]:
                try:
                    days_left = max(0, (date.fromisoformat(p["target_date"]) - date.today()).days)
                except ValueError:
                    days_left = None
            out.append(
                {
                    "id": pid,
                    "slug": p["slug"],
                    "title": p["title"],
                    "category": p["category"],
                    "targetDate": p["target_date"],
                    "daysLeft": days_left,
                    "description": p["description"],
                    "isBuiltin": bool(p["is_builtin"]),
                    "sourceEngine": p["source_engine"],
                    "completedTopics": done_cnt,
                    "totalTopics": total_cnt,
                    "remainingTopics": max(0, total_cnt - done_cnt),
                    "coveragePct": round((done_cnt / total_cnt) * 100) if total_cnt else 0,
                    "units": u_list,
                    "createdAt": p["created_at"],
                }
            )
        return out

    def get_pathway(self, pathway_id: str) -> dict[str, Any]:
        for p in self.list_pathways(include_topics=True):
            if p["id"] == pathway_id or p["slug"] == pathway_id:
                return p
        raise ValueError(f"Pathway not found: {pathway_id}")

    def toggle_topic(self, topic_id: str, done: bool) -> dict[str, Any]:
        now = utc_iso() if done else ""
        with self.db.connect() as conn:
            cur = conn.execute(
                "UPDATE pathway_topics SET done = ?, done_at = ? WHERE id = ? OR legacy_key = ?",
                (int(bool(done)), now, topic_id, topic_id),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Topic not found: {topic_id}")
            row = conn.execute("SELECT id, pathway_id, done FROM pathway_topics WHERE id = ? OR legacy_key = ?", (topic_id, topic_id)).fetchone()
        return {"ok": True, "id": row["id"], "pathwayId": row["pathway_id"], "done": bool(row["done"])}

    def reset_pathway(self, pathway_id: str) -> None:
        with self.db.connect() as conn:
            conn.execute("UPDATE pathway_topics SET done = 0, done_at = '' WHERE pathway_id = ?", (pathway_id,))

    def delete_pathway(self, pathway_id: str) -> None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT is_builtin FROM pathways WHERE id = ?", (pathway_id,)).fetchone()
            if not row:
                raise ValueError(f"Pathway not found: {pathway_id}")
            if row["is_builtin"]:
                raise ValueError("Built-in GATE CS 2027 pathway cannot be deleted (use Reset Progress instead).")
            conn.execute("DELETE FROM pathways WHERE id = ?", (pathway_id,))

    def generate_structured_draft(
        self,
        *,
        title: str,
        raw_input: str,
        category: str = "custom",
        target_date: str = "",
        details: str = "",
        mode: str = "ai",
        override: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Turn dropped subject/units/chapters details into structured JSON using routed AI or local parser."""
        clean_title = (title or "").strip()
        clean_raw = (raw_input or "").strip()
        if not clean_title:
            raise ValueError("Subject or Pathway title is required.")
        if not clean_raw:
            raise ValueError("Paste or drop the units, chapters, and details first.")

        if mode == "local":
            draft = parse_outline_text(clean_title, clean_raw, description=details)
            draft.update({"category": category, "targetDate": target_date, "sourceEngine": "local-parser", "rawSource": clean_raw})
            return draft

        prompt = (
            "You are a curriculum architect for Hell'sGate Study Hub. Convert the user's dropped syllabus, "
            "roadmap, or subject outline into STRICT JSON only (no prose, no markdown explanation).\n\n"
            f"Pathway Title: {clean_title}\n"
            f"Category: {category}\n"
            f"Extra Details / Goal: {details or 'Complete conceptual mastery + practice'}\n\n"
            "Dropped Units / Chapters / Notes:\n"
            f"{clean_raw}\n\n"
            "Return ONLY a JSON object with this exact schema:\n"
            "{\n"
            '  "title": "string",\n'
            '  "description": "short summary string",\n'
            '  "units": [\n'
            "    {\n"
            '      "num": 1,\n'
            '      "title": "Unit name",\n'
            '      "description": "short unit overview",\n'
            '      "topics": [\n'
            '        {"title": "Chapter / topic title", "details": "key subtopics or details from input"}\n'
            "      ]\n"
            "    }\n"
            "  ]\n"
            "}\n"
            "Preserve every unit, chapter, and detail the user supplied; organize cleanly into actionable study checklist items."
        )
        raw_reply, target = self.router.execute_text("pathway_builder", prompt, override=override)
        parsed = _extract_json_object(raw_reply)
        units_in = parsed.get("units")
        if not isinstance(units_in, list) or not units_in:
            raise ValueError("Generated pathway JSON had no units array.")

        normalized_units: list[dict[str, Any]] = []
        for idx, u in enumerate(units_in, start=1):
            if not isinstance(u, dict):
                continue
            utitle = str(u.get("title") or f"Unit {idx}").strip()
            topics_raw = u.get("topics") or []
            norm_topics: list[dict[str, str]] = []
            for t in topics_raw:
                if isinstance(t, str) and t.strip():
                    norm_topics.append({"title": t.strip(), "details": ""})
                elif isinstance(t, dict) and str(t.get("title") or "").strip():
                    norm_topics.append(
                        {"title": str(t["title"]).strip(), "details": str(t.get("details") or "").strip()}
                    )
            if not norm_topics:
                norm_topics.append({"title": utitle, "details": str(u.get("description") or "").strip()})
            normalized_units.append(
                {
                    "num": int(u.get("num") or idx),
                    "title": utitle,
                    "folder": f"{idx:02d}-{_slugify(utitle)[:32]}",
                    "description": str(u.get("description") or "").strip(),
                    "topics": norm_topics,
                }
            )

        engine_lbl = f"{target['targetType']}:{target['targetId']}"
        return {
            "title": str(parsed.get("title") or clean_title).strip(),
            "description": str(parsed.get("description") or details).strip(),
            "category": category,
            "targetDate": target_date,
            "sourceEngine": engine_lbl,
            "rawSource": clean_raw,
            "units": normalized_units,
        }

    def save_pathway(self, payload: dict[str, Any], *, workspace_root: Path | None = None) -> dict[str, Any]:
        """Persist a new pathway with units and topics into SQLite and optional Markdown index."""
        title = str(payload.get("title") or "").strip()
        if not title:
            raise ValueError("Pathway title is required.")
        units = payload.get("units") or []
        if not isinstance(units, list) or not units:
            raise ValueError("At least one unit is required.")

        base_slug = _slugify(title)
        slug = base_slug
        with self.db.connect() as conn:
            suffix = 2
            while conn.execute("SELECT 1 FROM pathways WHERE slug = ?", (slug,)).fetchone():
                slug = f"{base_slug[:42]}-{suffix}"
                suffix += 1
            pid = slug
            now = utc_iso()
            conn.execute(
                """
                INSERT INTO pathways
                (id, slug, title, category, target_date, description, is_builtin, workspace_id, source_engine, raw_source, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    slug,
                    title,
                    str(payload.get("category") or "custom").strip(),
                    str(payload.get("targetDate") or "").strip(),
                    str(payload.get("description") or "").strip(),
                    str(payload.get("workspaceId") or "").strip(),
                    str(payload.get("sourceEngine") or "manual").strip(),
                    str(payload.get("rawSource") or ""),
                    now,
                    now,
                ),
            )
            seen_folders: set[str] = set()
            for u_idx, u in enumerate(units):
                utitle = str(u.get("title") or f"Unit {u_idx + 1}").strip()
                base_folder = str(u.get("folder") or f"{u_idx + 1:02d}-{_slugify(utitle)[:28]}").strip() or f"unit-{u_idx + 1}"
                folder = base_folder
                f_idx = 2
                while folder in seen_folders:
                    folder = f"{base_folder[:24]}-{f_idx}"
                    f_idx += 1
                seen_folders.add(folder)
                uid = f"{pid}::{folder}"
                conn.execute(
                    "INSERT INTO pathway_units (id, pathway_id, num, title, folder, description, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (uid, pid, int(u.get("num") or (u_idx + 1)), utitle, folder, str(u.get("description") or "").strip(), u_idx),
                )
                for t_idx, t in enumerate(u.get("topics") or []):
                    t_title = str(t.get("title") if isinstance(t, dict) else t).strip()
                    t_details = str(t.get("details") or "").strip() if isinstance(t, dict) else ""
                    if not t_title:
                        continue
                    tid = f"{pid}::{folder}::{t_idx:03d}"
                    conn.execute(
                        """
                        INSERT INTO pathway_topics (id, unit_id, pathway_id, legacy_key, title, details, done, done_at, sort_order)
                        VALUES (?, ?, ?, '', ?, ?, 0, '', ?)
                        """,
                        (tid, uid, pid, t_title, t_details, t_idx),
                    )

        saved = self.get_pathway(pid)
        if workspace_root is not None and workspace_root.is_dir():
            self.export_pathway_markdown(saved, workspace_root)
        return saved

    def export_pathway_markdown(self, pathway: dict[str, Any], workspace_root: Path) -> Path:
        """Write clean Markdown roadmap file for a pathway into the selected workspace."""
        dest_dir = workspace_root / "pathways"
        dest_dir.mkdir(parents=True, exist_ok=True)
        out_path = dest_dir / f"{pathway['slug']}.md"
        clean_yaml_title = pathway["title"].replace('"', "")
        desc_line = pathway["description"] or "Generated inside Hell'sGate Study Hub"
        lines = [
            "---",
            f'title: "{clean_yaml_title}"',
            f"category: {pathway['category']}",
            f"target_date: {pathway['targetDate'] or 'none'}",
            f"source_engine: {pathway['sourceEngine']}",
            "---",
            f"# {pathway['title']}",
            "",
            f"> {desc_line}",
            "",
        ]
        for u in pathway.get("units", []):
            lines.append(f"## {u['num']}. {u['title']}")
            if u.get("description"):
                lines.append(f"*{u['description']}*")
            lines.append("")
            for t in u.get("topics", []):
                mark = "x" if t["done"] else " "
                det = f" — {t['details']}" if t.get("details") else ""
                lines.append(f"- [{mark}] {t['title']}{det}")
            lines.append("")
        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path
