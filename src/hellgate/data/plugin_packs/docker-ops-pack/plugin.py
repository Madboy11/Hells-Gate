"""Docker & Compose Ops Pack plugin for Hell'sGate (isolated python -I)."""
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
                "title": "Docker & Compose Quick Ops",
                "subtitle": "3 container & compose workflows added to Command Dictionary",
                "badge": "Containers",
                "stats": [
                    {"label": "Contributed cmds", "value": "3"},
                    {"label": "Isolation", "value": "python -I"},
                ],
                "items": [
                    {
                        "title": "Inspect Docker disk usage",
                        "detail": "Check image, container, volume, and buildx cache size before pruning.",
                        "command": "docker system df -v",
                    },
                    {
                        "title": "Follow Compose logs cleanly",
                        "detail": "Stream last 120 log lines across services.",
                        "command": "docker compose logs -f --tail=120",
                    },
                ],
            },
        }
    if action == "commands":
        return {"ok": True, "commands": []}
    return {"ok": False, "error": f"Unknown action: {action}"}


if __name__ == "__main__":
    print(json.dumps(handle(json.loads(sys.stdin.read() or "{}"))))
