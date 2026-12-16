"""One-time / idempotent migration from local `gate-studio` & Obsidian setup to Hell'sGate."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .config import AppPaths, load_settings, save_settings
from .db import Database
from .keys import ExternalKeyManager
from .vaults import WorkspaceManager

DEFAULT_VAULTS = ("Study", "Projects", "Personal", "Lampitex", "Agent-Memory")


def migrate_gate_studio(
    paths: AppPaths,
    db: Database,
    workspaces: WorkspaceManager,
    keys: ExternalKeyManager | None = None,
    *,
    obsidian_root: Path | None = None,
) -> dict[str, Any]:
    """Import GATE syllabus progress, schedule store, Obsidian vaults, and optional ingest key."""
    report: dict[str, Any] = {
        "importedTopics": 0,
        "scheduleCopied": False,
        "registeredVaults": [],
        "importedIngestKey": False,
    }

    legacy_dir = paths.legacy_gate_studio_state

    # 1. Import GATE CS 2027 topic completions cleanly
    prog_file = legacy_dir / "syllabus-progress.json"
    if prog_file.is_file():
        try:
            prog = json.loads(prog_file.read_text(encoding="utf-8"))
            comp = prog.get("completed") if isinstance(prog, dict) else {}
            if isinstance(comp, dict):
                with db.connect() as conn:
                    for legacy_key, done in comp.items():
                        if done:
                            cur = conn.execute(
                                "UPDATE pathway_topics SET done = 1 WHERE pathway_id = 'gate-cs-2027' AND legacy_key = ? AND done = 0",
                                (str(legacy_key),),
                            )
                            report["importedTopics"] += cur.rowcount
        except (OSError, ValueError):
            pass

    # 2. Copy schedule-store.json cleanly if Hell'sGate schedule store doesn't exist yet
    legacy_sched = legacy_dir / "schedule-store.json"
    if legacy_sched.is_file() and not paths.schedule_path.is_file():
        paths.schedule_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(legacy_sched, paths.schedule_path)
        report["scheduleCopied"] = True

    # 3. Register Obsidian 5-vault setup if present
    obs_base = obsidian_root or (Path.home() / "Applications" / "Obsidian Vault")
    if obs_base.is_dir():
        existing_names = {w["name"] for w in workspaces.list_workspaces()}
        for vname in DEFAULT_VAULTS:
            vpath = obs_base / vname
            if vpath.is_dir() and vname not in existing_names:
                workspaces.add_workspace(name=vname, root_path=str(vpath), kind="obsidian", is_default=(vname == "Study"))
                report["registeredVaults"].append(vname)
        save_settings(paths, {"obsidianMode": True})

    # 4. Import legacy obsidian-ingest Gemini key into ExternalKeyManager cleanly if present and not yet imported
    settings = load_settings(paths)
    env_path = Path(settings.get("legacyIngestEnv") or "").expanduser()
    if keys is not None and env_path.is_file() and not any(k["id"] == "obsidian-ingest-gemini" for k in keys.list_keys()):
        try:
            for ln in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    k, v = ln.split("=", 1)
                    if k.strip() in ("OBSIDIAN_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY") and v.strip():
                        keys.save_key(
                            key_id="obsidian-ingest-gemini",
                            label="Obsidian Ingest Gemini Key",
                            provider="gemini",
                            secret=v.strip().strip('"').strip("'"),
                            default_model="gemini-2.5-flash",
                        )
                        report["importedIngestKey"] = True
                        break
        except (OSError, ValueError):
            pass

    return report
