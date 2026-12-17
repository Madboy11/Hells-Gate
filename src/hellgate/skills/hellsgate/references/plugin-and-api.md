# Hell'sGate Plugin SDK & HTTP API Reference

## 1. Complete `hellgate-plugin.json` Manifest Contract

```json
{
  "schemaVersion": 1,
  "id": "my-devops-pack",
  "name": "DevOps Diagnostic Pack",
  "version": "0.1.0",
  "minAppVersion": "0.1.0",
  "author": "AuthorHandle",
  "license": "MIT",
  "description": "Adds container checks and an isolated host health card.",
  "permissions": ["commands:contribute", "ui:widget"],
  "entrypoints": {
    "python": "plugin.py",
    "commands": "commands.json"
  }
}
```

### Contributed Command Object Schema (`commands.json`)

```json
[
  {
    "id": "my-devops-pack-disk",
    "category": "DevOps Pack",
    "title": "Show largest local build caches",
    "summary": "Quick cross-OS folder size diagnostic.",
    "linux": "du -xhd 1 ~ | sort -hr | head -n 15",
    "macos": "du -xhd 1 ~ | sort -hr | head -n 15",
    "windowsPs": "Get-PSDrive -PSProvider FileSystem",
    "windowsCmd": "dir /s /-c",
    "flags": ["-x: stay on single filesystem"],
    "examples": ["du -sh ~/.cache/* | sort -hr"],
    "tips": "Check before running package cache cleanups.",
    "risk": "safe",
    "warning": "",
    "tags": ["disk", "cache"]
  }
]
```

*Valid `"risk"` values:* `"safe"`, `"elevated"`, `"destructive"`.

---

## 2. Declarative Python Plugin Template (`plugin.py`)

```python
import json
import os
import platform
import sys
from pathlib import Path

def handle(req: dict) -> dict:
    action = req.get("action")
    ctx = req.get("context") or {}
    data_dir = Path(os.environ.get("HELLGATE_PLUGIN_DATA") or ".")

    if action == "health":
        return {"ok": True, "version": "0.1.0"}

    if action == "widget":
        return {
            "ok": True,
            "widget": {
                "title": "Runtime Snapshot",
                "subtitle": f"{platform.system()} ({platform.machine()})",
                "badge": "sandboxed",
                "stats": [
                    {"label": "Pathways", "value": str(ctx.get("pathwayCount", 0))},
                    {"label": "Connected CLIs", "value": str(ctx.get("connectedPlatforms", 0))},
                ],
                "items": [
                    {
                        "title": "Plugin cache directory",
                        "detail": data_dir.name,
                        "command": "hellgate plugin list",
                    }
                ],
            },
        }

    if action == "commands":
        return {"ok": True, "commands": []}

    return {"ok": False, "error": f"Unsupported action: {action}"}

if __name__ == "__main__":
    payload = json.loads(sys.stdin.read() or "{}")
    print(json.dumps(handle(payload)))
```

---

## 3. Core Loopback HTTP Endpoints (`http://127.0.0.1:8765`)

All `POST` requests enforce same-origin checks (`Origin` / `Sec-Fetch-Site`).

- **State & Health:** `GET /api/health`, `GET /api/state`
- **Study Hub:** `GET /api/study/pathways`, `POST /api/study/pathways/generate`, `POST /api/study/pathways/save`, `POST /api/study/topic/toggle`, `POST /api/study/pathway/reset`, `POST /api/study/pathway/delete`, `POST /api/tutor`, `POST /api/generate-pyq`, `POST /api/check-solution`
- **Commands & Packages:** `GET /api/commands`, `POST /api/commands`, `POST /api/commands/delete`, `POST /api/commands/favorite`
- **Agents & Accounts:** `GET /api/platforms`, `GET /api/agy`, `POST /api/platforms/toggle`, `POST /api/platforms/profile`, `POST /api/platforms/profile/auth`, `POST /api/platforms/profile/import`, `POST /api/platforms/profile/delete`, `POST /api/platforms/profile/default`, `POST /api/platforms/share-history`, `POST /api/platforms/launch`
- **Keys & Routing:** `GET /api/keys`, `POST /api/keys`, `POST /api/keys/toggle`, `POST /api/keys/delete`, `POST /api/keys/test`, `GET/POST /api/routing`
- **Workspaces & Graph:** `GET/POST /api/workspaces`, `POST /api/workspaces/delete`, `GET /api/note`, `GET /api/graph`, `GET /api/fs/dirs`, `POST /api/open-obsidian`
- **Settings, Plugins, Skills & Telemetry:** `GET/POST /api/settings`, `GET /api/plugins`, `POST /api/plugins/toggle`, `POST /api/plugins/validate`, `POST /api/plugins/init`, `GET /api/skills`, `POST /api/skills/install`, `GET /api/support/crashes`, `POST /api/support/feedback/preview`
