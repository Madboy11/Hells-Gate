"""Hyprland & Wayland Rice Kit plugin for Hell'sGate (isolated python -I)."""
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
                "title": "Hyprland & Wayland Diagnostics",
                "subtitle": "Live compositor probes & XDG portal recovery commands",
                "badge": "Wayland",
                "stats": [
                    {"label": "Contributed cmds", "value": "3"},
                    {"label": "Shortcut", "value": "Alt+Space"},
                ],
                "items": [
                    {
                        "title": "Reload Hyprland config cleanly",
                        "detail": "Re-apply keybinds, animations, and special workspace rules immediately.",
                        "command": "hyprctl reload && hyprctl activewindow",
                    },
                    {
                        "title": "Tail Hell'sGate service journal",
                        "detail": "Inspect background unit logs during Wayland debugging.",
                        "command": "journalctl --user -u hellgate.service -n 50 --no-pager",
                    },
                ],
            },
        }
    if action == "commands":
        return {"ok": True, "commands": []}
    return {"ok": False, "error": f"Unknown action: {action}"}


if __name__ == "__main__":
    print(json.dumps(handle(json.loads(sys.stdin.read() or "{}"))))
