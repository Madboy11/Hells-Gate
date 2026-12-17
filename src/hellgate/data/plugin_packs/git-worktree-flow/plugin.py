"""Git Worktree & PR Flow plugin for Hell'sGate (isolated python -I)."""
from __future__ import annotations

import json
import sys


def handle(request: dict) -> dict:
    action = request.get("action") or "health"
    if action == "health":
        return {"ok": True, "version": "0.1.0"}
    if action == "widget":
        return {
            "ok": True,
            "widget": {
                "title": "Git Worktree & Parallel Agent Flow",
                "subtitle": "Isolate agent checkouts cleanly with git worktree + GitHub PR CLI",
                "badge": "Git VCS",
                "stats": [
                    {"label": "Contributed cmds", "value": "3"},
                    {"label": "Use case", "value": "Parallel CLIs"},
                ],
                "items": [
                    {
                        "title": "List active repository worktrees",
                        "detail": "See all checked-out feature folders and branch locks.",
                        "command": "git worktree list",
                    },
                    {
                        "title": "Prune stale deleted worktrees",
                        "detail": "Clean up metadata after removing temporary folders.",
                        "command": "git worktree prune",
                    },
                ],
            },
        }
    if action == "commands":
        return {"ok": True, "commands": []}
    return {"ok": False, "error": f"Unknown action: {action}"}


if __name__ == "__main__":
    print(json.dumps(handle(json.loads(sys.stdin.read() or "{}"))))
