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
  "description": "Adds container checks, an isolated host health card, and an optional dark accent theme.",
  "permissions": ["commands:contribute", "ui:widget", "ui:theme"],
  "entrypoints": {
    "python": "plugin.py",
    "commands": "commands.json",
    "theme": "theme.json"
  }
}
```

- **`id` regex (`PLUGIN_ID_RE`):** `^[a-z0-9][a-z0-9-]{1,40}$` (`2`–`41` chars).
- **`permissions` (`VALID_PERMISSIONS`):** `"commands:contribute"`, `"ui:widget"`, `"ui:theme"`, `"hooks:readonly"`, `"agent:adapter"`.
- **`entrypoints`:** `"python"`, `"commands"`, `"panel"`, `"theme"` (relative inside plugin folder, no `..` / `\` / leading `/` / escaping symlinks).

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

*Valid `"risk"` values:* `"safe"`, `"caution"`, `"elevated"`, `"destructive"`.

---

## 2. `ui:theme` Allowlisted CSS Tokens & Sanitizer Rules

Hell'sGate strictly filters plugin themes (`_sanitize_theme_spec` in `plugins.py` + `SAFE_THEME_COLOR_RE` in `app.js`):

- **Accent Tokens (`ALLOWED_THEME_ACCENT_TOKENS` — applied in both `"full"` and `"accent"` modes):**
  `--accent`, `--accent-ink`, `--accent-text`, `--accent-soft`, `--border-accent`
- **Dark Surface, Border & Text Tokens (`ALLOWED_THEME_SURFACE_TOKENS` — applied in `"full"` mode only):**
  `--bg-deep`, `--bg`, `--surface`, `--surface-2`, `--surface-3`, `--border`, `--border-strong`, `--text`, `--text-2`, `--muted`
- **Allowed Color Formats (`_sanitize_css_color`, max `48` chars):**
  - Hex: `#RGB`, `#RRGGBB`, `#RRGGBBAA`
  - Alpha RGBA: `rgba(r, g, b, a)` (`r,g,b` in `0..255`, `a` in `0.0..1.0`)
  - Arbitrary CSS properties, `url()`, `var()`, `;`, `{`, `}`, `/*`, and newlines are rejected.
- **Mode & Precedence:** Dynamic `"action": "theme"` takes precedence over static `"entrypoints.theme"`; users toggle `"full"` vs `"accent"` inside **Plugins & Store** or via `POST /api/plugins/theme-mode`, and trigger live reload via `POST /api/plugins/theme-refresh`. See `src/hellgate/data/plugin_packs/desktop-accent-theme/plugin.py` (`v0.2.0`) for the cross-OS extractor, border tinting & monotonic WCAG contrast clamping reference.

---

## 3. Declarative Python Plugin Template (`plugin.py`)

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
        return {"ok": True, "pluginId": os.environ.get("HELLGATE_PLUGIN_ID", "my-devops-pack"), "version": "0.1.0"}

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
                        "command": "hellsgate plugin list",
                    }
                ],
            },
        }

    if action == "theme":
        return {
            "ok": True,
            "theme": {
                "name": "Cobalt Forge",
                "source": "Static palette",
                "tokensAccent": {
                    "--accent": "#38bdf8",
                    "--accent-ink": "#120c0a",
                    "--accent-text": "#6dd2ff",
                    "--accent-soft": "rgba(56, 189, 248, 0.14)",
                    "--border-accent": "rgba(56, 189, 248, 0.36)",
                },
                "tokensFull": {
                    "--accent": "#38bdf8",
                    "--accent-ink": "#120c0a",
                    "--accent-text": "#6dd2ff",
                    "--accent-soft": "rgba(56, 189, 248, 0.14)",
                    "--border-accent": "rgba(56, 189, 248, 0.36)",
                    "--bg-deep": "#0b0f14",
                    "--bg": "#10151c",
                    "--surface": "#161d26",
                    "--surface-2": "#1d2631",
                    "--surface-3": "#242e3b",
                    "--text": "#edeff2",
                    "--text-2": "#bcc5d0",
                    "--muted": "#9aa6b5",
                },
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

## 4. Core Loopback HTTP Endpoints (`http://127.0.0.1:8765`)

All `POST` requests enforce same-origin checks (`Origin` / `Sec-Fetch-Site`) and `Content-Type: application/json` (`20 MB` cap).

- **State & Health:** `GET /api/health`, `GET /api/state`, `GET /api/focus`, `POST /api/focus`
- **Study Hub:** `GET /api/study/pathways`, `POST /api/study/pathways/generate`, `POST /api/study/pathways/save`, `POST /api/study/topic/toggle`, `POST /api/study/pathway/reset`, `POST /api/study/pathway/delete`, `POST /api/tutor`, `POST /api/generate-pyq`, `POST /api/check-solution`, `POST /api/log-study`
- **Routine & Habits:** `GET /api/schedule`, `GET /api/schedule/export`, `POST /api/schedule/{task,bulk,day,template,history-edit,stopwatch,import}`, `POST /api/todos`, `POST /api/habits`
- **Commands & Packages:** `GET /api/commands`, `POST /api/commands`, `POST /api/commands/delete`, `POST /api/commands/favorite`
- **Agents, Accounts & Auto-Failover:** `GET /api/platforms`, `GET /api/agy`, `POST /api/agy`, `POST /api/agents/failover`, `POST /api/platforms/{toggle,config,custom,custom/delete,profile,profile/auth,profile/import,profile/delete,profile/default,share-history,launch}`
- **Keys & Routing:** `GET /api/keys`, `POST /api/keys`, `POST /api/keys/toggle`, `POST /api/keys/delete`, `POST /api/keys/test`, `GET/POST /api/routing`
- **Workspaces & Graph:** `GET/POST /api/workspaces`, `POST /api/workspaces/delete`, `GET /api/note`, `GET /api/graph`, `GET /api/fs/dirs`, `POST /api/open-obsidian`, `POST /api/{yt-transcript,clip-youtube,convert-raw,polish-drafts}`
- **Plugins, Store, Skills & Support:** `GET /api/plugins`, `GET /api/plugins/store`, `POST /api/plugins/{toggle,theme-mode,theme-refresh,validate,init,install,remove}`, `GET/POST /api/settings`, `GET /api/skills`, `POST /api/skills/install`, `GET/POST /api/support/crashes`, `POST /api/support/crashes/{retry,delete,clear}`, `POST /api/support/feedback/{preview,submit}`
