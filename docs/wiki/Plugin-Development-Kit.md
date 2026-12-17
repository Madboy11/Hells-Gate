# Hell'sGate Plugin Development Kit (SDK v1)

Build extensions that add **Cross-OS Command Dictionary packs**, **declarative Overview Dashboard Widgets**, and **non-privileged integrations** while keeping host secrets, API keys, and Obsidian vaults isolated cleanly.

Reference repository files:
- [`docs/PLUGIN_SDK.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/PLUGIN_SDK.md)
- [`examples/hello-hellgate-plugin/`](https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin)
- [`src/hellgate/plugins.py`](https://github.com/Madboy11/Hells-Gate/blob/main/src/hellgate/plugins.py)

---

## 1. Scaffold, Test & Validate in 3 Commands

```bash
# 1. Generate a complete starter repository
hellgate plugin init my-dev-pack --name "My Dev Pack"
cd my-dev-pack

# 2. Validate manifest schema, AST security scan, and python -I health probe
hellgate plugin validate . --json

# 3. Install into Hell'sGate (always starts disabled for security review)
hellgate plugin install .
hellgate plugin enable my-dev-pack
```

> **Tip for AI-Assisted Plugin Authoring:** Hell'sGate installs the **`hellsgate`** agent skill (`hellgate skills install`) directly into `~/.agents/skills`, `~/.gemini/config/skills`, `~/.codex/skills`, and `~/.config/opencode/skills`. Ask your coding CLI to build a Hell'sGate plugin and it automatically follows all `python -I` and AST sandbox rules.

---

## 2. Manifest Contract (`hellgate-plugin.json`)

Every plugin repository places `hellgate-plugin.json` at its root (or inside a named subfolder if installed with `--subdir`):

```json
{
  "schemaVersion": 1,
  "id": "my-dev-pack",
  "name": "My Dev Pack",
  "version": "0.1.0",
  "minAppVersion": "0.1.0",
  "author": "YourHandle",
  "license": "MIT",
  "description": "Adds concise container/git workflows and an overview status widget.",
  "permissions": ["commands:contribute", "ui:widget"],
  "entrypoints": {
    "python": "plugin.py",
    "commands": "commands.json"
  }
}
```

### Valid Permissions (`VALID_PERMISSIONS`)
| Permission | Scope |
|---|---|
| `commands:contribute` | Appends cross-OS entries from `commands.json` or `"commands"` action to `#commands` |
| `ui:widget` | Returns a declarative JSON widget card (`title`, `stats`, `items`) rendered safely via DOM `textContent` |
| `hooks:readonly` | Receives non-sensitive numeric counts (`pathwayCount`, `connectedPlatforms`) |
| `agent:adapter` | Declares custom CLI metadata cleanly |

---

## 3. Isolated `python -I` Execution Protocol

Plugins **never** import inside the Hell'sGate server process. Hell'sGate spawns:
```text
python -I plugin.py   (PYTHONNOUSERSITE=1, stripped environment, 5-second timeout)
```

- **Environment variables supplied:** `PATH`, `HELLGATE_PLUGIN_ID`, and `HELLGATE_PLUGIN_DATA` (dedicated folder for plugin cache/state). Zero API keys or OS secrets are passed.
- **Stdin JSON:** `{"action": "health" | "widget" | "commands", "pluginId": "...", "context": {...}}`
- **Stdout JSON:** Single JSON object matching the action:
  - `health`: `{"ok": true, "version": "0.1.0"}`
  - `widget`: `{"ok": true, "widget": {"title": "...", "subtitle": "...", "badge": "...", "stats": [{"label": "...", "value": "..."}], "items": [{"title": "...", "detail": "...", "command": "..."}]}}`
  - `commands`: `{"ok": true, "commands": [...]}`

---

## 4. Security Rules & Hard Blocks

`hellgate plugin validate` enforces before install AND before enable:
1. **Pure Python `>=3.11` stdlib only** — plugins run with `PYTHONNOUSERSITE=1`.
2. **AST Scanner (`_audit_python_ast`):** Rejects `eval()`, `exec()`, `os.system()`, `subprocess(..., shell=True)`, or references to `secrets.json`, `keyring`, `secret-tool`, `.ssh`, `.aws`, `.agy-cli-manager`, or `HELLGATE_DATA_DIR`.
3. **Zero Path Escape:** Archive installs (`zip`/`tar.gz`) block `..`, absolute paths, external symlinks, files >250 count, or archives >12 MiB.
4. **SHA-256 Pinning:** Any file modification inside an enabled plugin marks it `tampered` immediately and disables execution until re-verified.

Next read: [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution)
