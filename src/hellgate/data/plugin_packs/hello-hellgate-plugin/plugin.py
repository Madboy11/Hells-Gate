"""Hell'sGate Starter Community Plugin entrypoint (isolated JSON stdin/stdout protocol)."""
from __future__ import annotations

import json
import os
import sys


def handle(request: dict) -> dict:
    action = request.get("action") or "health"
    if action == "health":
        return {"ok": True, "pluginId": os.environ.get("HELLGATE_PLUGIN_ID", "hello-hellgate-plugin"), "version": "0.1.0"}

    if action == "widget":
        ctx = request.get("context") or {}
        return {
            "ok": True,
            "widget": {
                "title": "Hello Hell'sGate",
                "subtitle": "Reference SDK v1 extension running inside isolated python -I",
                "badge": "SDK v1",
                "stats": [
                    {"label": "Active pathways", "value": str(ctx.get("pathwayCount", 0))},
                    {"label": "Connected agents", "value": str(ctx.get("connectedPlatforms", 0))},
                ],
                "items": [
                    {
                        "title": "Validate plugin integrity",
                        "detail": "Run static audit, permission check, and isolated subprocess probe.",
                        "command": "hellsgate plugin validate ~/.local/share/hellgate/plugins/hello-hellgate-plugin",
                    }
                ],
            },
        }

    if action == "commands":
        return {"ok": True, "commands": []}

    return {"ok": False, "error": f"Unknown action: {action}"}


if __name__ == "__main__":
    payload = json.loads(sys.stdin.read() or "{}")
    print(json.dumps(handle(payload)))
