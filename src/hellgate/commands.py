"""Cross-platform Linux / macOS / Windows Command Dictionary, custom commands, favorites, and plugin packs."""
from __future__ import annotations

import importlib.resources
import json
import platform
import re
import shutil
import uuid
from typing import Any

from .db import Database, utc_iso

VALID_RISKS = ("safe", "elevated", "destructive")
INSTALL_COMMAND_KEYS = ("arch", "aur", "debian", "fedora", "flatpak", "macos", "windows")
CANONICAL_STAGES = ("Install", "Setup", "Daily", "Debug", "Clean", "Uninstall")
_STAGE_ALIASES = {stage.lower(): stage for stage in CANONICAL_STAGES}


def _detect_host_os_key() -> str:
    sys_name = platform.system().lower()
    if sys_name.startswith("win"):
        return "windowsPs"
    if sys_name == "darwin":
        return "macos"
    return "linux"


def _has_real_cmd(value: str) -> bool:
    s = (value or "").strip()
    if not s:
        return False
    return not (s.startswith("#") or re.match(r"^rem(?:\s|$)", s, re.IGNORECASE))


def _normalize_install_commands(raw: Any) -> dict[str, str]:
    src = raw if isinstance(raw, dict) else {}
    return {key: str(src.get(key) or "").strip() for key in INSTALL_COMMAND_KEYS}


def _pick_host_install_cmd(install_cmds: dict[str, str], host_os: str) -> str:
    if host_os == "macos":
        return install_cmds.get("macos", "")
    if host_os == "windowsPs":
        return install_cmds.get("windows", "")
    if shutil.which("pacman"):
        order: tuple[str, ...] = ("arch", "aur", "flatpak")
    elif shutil.which("apt-get") or shutil.which("apt"):
        order = ("debian", "flatpak")
    elif shutil.which("dnf"):
        order = ("fedora", "flatpak")
    else:
        order = ("arch", "aur", "debian", "fedora", "flatpak")
    for key in order:
        val = install_cmds.get(key, "")
        if val:
            return val
    return ""


def _normalize_stage_name(raw_stage: str) -> str:
    clean = re.sub(r"^\d+\.\s*", "", (raw_stage or "").strip())
    return _STAGE_ALIASES.get(clean.lower(), clean)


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
                "examples": [str(e) for e in (item.get("examples") or []) if str(e).strip()],
                "tips": str(item.get("tips") or ""),
                "pkgRef": str(item.get("pkgRef") or ""),
                "risk": str(item.get("risk") or "safe") if item.get("risk") in VALID_RISKS else "safe",
                "warning": str(item.get("warning") or ""),
                "tags": [str(t).lower() for t in (item.get("tags") or []) if str(t).strip()],
                "source": "builtin",
                "sourceLabel": "Built-in",
            }
        )
    return out


def load_builtin_packages() -> list[dict[str, Any]]:
    """Load clickable Linux / cross-OS package & tool lifecycle playbooks."""
    raw = importlib.resources.files("hellgate").joinpath("data", "packages_directory.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Bundled packages_directory.json must be a JSON array.")
    host_os = _detect_host_os_key()
    out: list[dict[str, Any]] = []
    for pkg in data:
        if not isinstance(pkg, dict) or not pkg.get("id") or not pkg.get("name"):
            continue
        bins = [str(b).strip() for b in (pkg.get("binaries") or []) if str(b).strip()]
        detected_bin = next((b for b in bins if shutil.which(b)), "")
        install_cmds = _normalize_install_commands(pkg.get("installCommands"))
        host_install = _pick_host_install_cmd(install_cmds, host_os)
        stages_out: list[dict[str, Any]] = []
        cmd_count = 0
        for st in pkg.get("stages") or []:
            if not isinstance(st, dict) or not st.get("stage"):
                continue
            items_out: list[dict[str, Any]] = []
            for it in st.get("items") or []:
                if not isinstance(it, dict) or not it.get("cmd"):
                    continue
                risk_val = str(it.get("risk") or "safe")
                items_out.append(
                    {
                        "label": str(it.get("label") or ""),
                        "cmd": str(it.get("cmd") or ""),
                        "risk": risk_val if risk_val in VALID_RISKS else "safe",
                    }
                )
                cmd_count += 1
            if items_out:
                stages_out.append({"stage": _normalize_stage_name(str(st["stage"])), "items": items_out})
        out.append(
            {
                "id": str(pkg["id"]),
                "name": str(pkg["name"]),
                "category": str(pkg.get("category") or "General"),
                "summary": str(pkg.get("summary") or ""),
                "binaries": bins,
                "installed": bool(detected_bin),
                "detectedBinary": detected_bin,
                "installCommands": install_cmds,
                "hostInstallCmd": host_install,
                "configPaths": [str(c) for c in (pkg.get("configPaths") or []) if str(c).strip()],
                "tags": [str(t).lower() for t in (pkg.get("tags") or []) if str(t).strip()],
                "tips": [str(tp) for tp in (pkg.get("tips") or []) if str(tp).strip()],
                "stages": stages_out,
                "commandCount": cmd_count,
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
        os_filter: str = "auto",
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
                    "examples": [str(e) for e in (pc.get("examples") or []) if str(e).strip()],
                    "tips": str(pc.get("tips") or ""),
                    "pkgRef": "",
                    "risk": str(pc.get("risk") or "safe") if pc.get("risk") in VALID_RISKS else "safe",
                    "warning": str(pc.get("warning") or ""),
                    "tags": [str(t).lower() for t in (pc.get("tags") or [])],
                    "source": f"plugin:{pc.get('pluginId', 'community')}",
                    "sourceLabel": f"Plugin · {pc.get('pluginName') or pc.get('pluginId') or 'Community'}",
                }
            )

        for it in items:
            it.setdefault("examples", [])
            it.setdefault("tips", "")
            it.setdefault("pkgRef", "")

        host_os = _detect_host_os_key()
        raw_osf = (os_filter or "auto").strip()
        osf = host_os if raw_osf == "auto" else raw_osf

        categories: list[str] = []
        seen_cats: set[str] = set()
        for it in items:
            it["favorite"] = it["id"] in fav_ids
            if osf in ("linux", "macos", "windowsPs", "windowsCmd") and not _has_real_cmd(it.get(osf, "")):
                continue
            if it["category"] not in seen_cats:
                seen_cats.add(it["category"])
                categories.append(it["category"])

        q = (query or "").strip().lower()
        cat = (category or "").strip()

        filtered: list[dict[str, Any]] = []
        for it in items:
            if cat and cat.lower() != "all" and it["category"] != cat:
                continue
            if favorites_only and not it["favorite"]:
                continue
            if osf in ("linux", "macos", "windowsPs", "windowsCmd") and not _has_real_cmd(it.get(osf, "")):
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
                        it.get("tips", ""),
                        " ".join(it.get("examples") or []),
                        " ".join(it["tags"]),
                        " ".join(it["flags"]),
                    ]
                ).lower()
                if not all(tok in hay for tok in re.split(r"\s+", q) if tok):
                    continue
            filtered.append(it)

        all_packages = load_builtin_packages()
        pkg_cats: list[str] = []
        seen_pcats: set[str] = set()
        for pk in all_packages:
            pk["favorite"] = pk["id"] in fav_ids
            if pk["category"] not in seen_pcats:
                seen_pcats.add(pk["category"])
                pkg_cats.append(pk["category"])

        filtered_pkgs: list[dict[str, Any]] = []
        for pk in all_packages:
            if cat and cat.lower() != "all" and pk["category"] != cat:
                continue
            if favorites_only and not pk["favorite"]:
                continue
            if q:
                hay_parts = [
                    pk["id"],
                    pk["name"],
                    pk["category"],
                    pk["summary"],
                    " ".join(pk["binaries"]),
                    " ".join(pk["tags"]),
                    " ".join(pk["configPaths"]),
                    " ".join(pk["tips"]),
                    pk.get("hostInstallCmd", ""),
                    " ".join(v for v in (pk.get("installCommands") or {}).values() if v),
                ]
                for st in pk["stages"]:
                    hay_parts.append(st["stage"])
                    for item in st["items"]:
                        hay_parts.append(item["label"])
                        hay_parts.append(item["cmd"])
                hay_pk = " ".join(hay_parts).lower()
                if not all(tok in hay_pk for tok in re.split(r"\s+", q) if tok):
                    continue
            filtered_pkgs.append(pk)

        return {
            "hostOs": host_os,
            "osFilter": osf,
            "categories": categories,
            "total": len(items),
            "matched": len(filtered),
            "commands": filtered,
            "packageCategories": pkg_cats,
            "totalPackages": len(all_packages),
            "matchedPackages": len(filtered_pkgs),
            "packages": filtered_pkgs,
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
        return self.list_commands(query=cid, os_filter="all")["commands"][0]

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
