"""Bundled AI Agent Skills registry and cross-agent skill installer."""
from __future__ import annotations

import importlib.resources
import os
import re
import shutil
from pathlib import Path
from typing import Any

from .config import atomic_write_text

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def _parse_skill_meta(skill_md: Path) -> dict[str, str]:
    raw = skill_md.read_text(encoding="utf-8", errors="replace")
    name = skill_md.parent.name
    desc = ""
    m = _FRONTMATTER_RE.match(raw)
    if m:
        block = m.group(1)
        for line in block.splitlines():
            if line.startswith("name:") and ":" in line:
                val = line.split(":", 1)[1].strip().strip('"').strip("'")
                if val:
                    name = val
            elif line.startswith("description:") and ":" in line:
                val = line.split(":", 1)[1].strip().strip('"').strip("'")
                if val and val != ">-":
                    desc = val
        if not desc:
            dm = re.search(r"description:\s*>-\s*\n((?:\s+.*\n?)+)", block)
            if dm:
                desc = " ".join(ln.strip() for ln in dm.group(1).splitlines() if ln.strip())
    return {"name": name, "description": desc}


def bundled_skills_root() -> Path:
    """Return filesystem path to bundled `hellgate/skills/` package directory cleanly."""
    ref = importlib.resources.files("hellgate").joinpath("skills")
    return Path(str(ref))


def discover_skill_targets(home_override: Path | None = None) -> list[dict[str, Any]]:
    """Detect user AI agent skill directories cleanly across Linux, macOS, and Windows."""
    home = Path(home_override) if home_override else Path.home()
    xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME") or (home / ".config"))
    candidates = [
        ("agents", "Universal (~/.agents/skills)", home / ".agents" / "skills", True),
        ("gemini", "Antigravity / Gemini CLI (~/.gemini/config/skills)", home / ".gemini" / "config" / "skills", (home / ".gemini").exists()),
        ("claude", "Claude Code (~/.claude/skills)", home / ".claude" / "skills", (home / ".claude").exists()),
        ("codex", "OpenAI Codex (~/.codex/skills)", home / ".codex" / "skills", (home / ".codex").exists()),
        ("opencode", "OpenCode (~/.config/opencode/skills)", xdg_cfg / "opencode" / "skills", (xdg_cfg / "opencode").exists()),
    ]
    targets: list[dict[str, Any]] = []
    for tid, label, path, present in candidates:
        targets.append(
            {
                "id": tid,
                "label": label,
                "path": str(path),
                "detected": bool(present),
                "exists": path.exists(),
            }
        )
    return targets


def list_bundled_skills(home_override: Path | None = None) -> dict[str, Any]:
    """List bundled Hell'sGate & companion skills plus host install status."""
    src_root = bundled_skills_root()
    targets = discover_skill_targets(home_override=home_override)
    items: list[dict[str, Any]] = []

    if src_root.is_dir():
        for entry in sorted(src_root.iterdir(), key=lambda p: (0 if p.name == "hellsgate" else 1, p.name)):
            if not entry.is_dir():
                continue
            skill_md = entry / "SKILL.md"
            if not skill_md.is_file():
                continue
            meta = _parse_skill_meta(skill_md)
            total_bytes = sum(p.stat().st_size for p in entry.rglob("*") if p.is_file())
            installed_in: list[str] = []
            for t in targets:
                if (Path(t["path"]) / entry.name / "SKILL.md").exists():
                    installed_in.append(t["id"])
            items.append(
                {
                    "id": entry.name,
                    "name": meta["name"] or entry.name,
                    "description": meta["description"],
                    "sizeKb": max(1, round(total_bytes / 1024)),
                    "core": entry.name == "hellsgate",
                    "installedTargets": installed_in,
                    "installed": len(installed_in) > 0,
                }
            )

    return {
        "sourceDir": str(src_root),
        "total": len(items),
        "skills": items,
        "targets": targets,
    }


def _copy_skill_dir(src: Path, dst: Path, *, force: bool) -> str:
    marker = dst / ".hellsgate-bundled"
    if dst.exists() and not dst.is_symlink():
        if not force and not marker.is_file():
            return "kept_existing"
        shutil.rmtree(dst)
    elif dst.is_symlink():
        if not force:
            return "kept_symlink"
        dst.unlink()
    shutil.copytree(src, dst)
    atomic_write_text(marker, f"managed-by=hellgate\nskill={src.name}\n")
    return "installed"


def install_bundled_skills(
    *,
    target: str = "auto",
    force: bool = False,
    home_override: Path | None = None,
) -> dict[str, Any]:
    """Install bundled Hell'sGate & companion skills cleanly into agent skill folders."""
    src_root = bundled_skills_root()
    if not src_root.is_dir():
        raise FileNotFoundError(f"Bundled skills directory not found: {src_root}")

    targets = discover_skill_targets(home_override=home_override)
    tmap = {t["id"]: Path(t["path"]) for t in targets}

    dest_dirs: list[tuple[str, Path]] = []
    targ = (target or "auto").strip()
    if targ == "auto":
        for t in targets:
            if t["detected"]:
                dest_dirs.append((t["id"], Path(t["path"])))
    elif targ == "all":
        for t in targets:
            dest_dirs.append((t["id"], Path(t["path"])))
    elif targ in tmap:
        dest_dirs.append((targ, tmap[targ]))
    else:
        custom_path = Path(targ).expanduser().resolve()
        dest_dirs.append(("custom", custom_path))

    if not dest_dirs:
        dest_dirs.append(("agents", tmap["agents"]))

    results: list[dict[str, Any]] = []
    skill_dirs = [d for d in sorted(src_root.iterdir()) if d.is_dir() and (d / "SKILL.md").is_file()]

    for label_id, base_dir in dest_dirs:
        base_dir.mkdir(parents=True, exist_ok=True)
        for sdir in skill_dirs:
            outcome = _copy_skill_dir(sdir, base_dir / sdir.name, force=force)
            results.append(
                {
                    "skill": sdir.name,
                    "target": label_id,
                    "path": str(base_dir / sdir.name),
                    "status": outcome,
                }
            )

    installed_count = sum(1 for r in results if r["status"] == "installed")
    return {
        "ok": True,
        "installed": installed_count,
        "totalActions": len(results),
        "targets": [{"id": tid, "path": str(p)} for tid, p in dest_dirs],
        "results": results,
    }
