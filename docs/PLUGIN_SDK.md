# Hell'sGate Community Plugin SDK (`v1`)

Hell'sGate lets community developers extend the **Command Dictionary**, add **declarative Dashboard Widgets**, subscribe to **scrubbed lifecycle events**, and package **custom CLI integrations** while keeping host API keys, OS keychains, and private Obsidian vaults strictly isolated.

---

## 1. Quick Start (`hellgate plugin` CLI)

```bash
# 1. Scaffold a starter plugin
hellgate plugin init my-dev-pack

# 2. Run schema, static AST security audit, path checks & isolated subprocess probe
hellgate plugin validate ./my-dev-pack

# 3. Install into Hell'sGate's plugins folder
#   Linux:   ~/.local/share/hellgate/plugins/my-dev-pack
#   macOS:   ~/Library/Application Support/HellGate/plugins/my-dev-pack
#   Windows: %LOCALAPPDATA%\HellGate\plugins\my-dev-pack
cp -r ./my-dev-pack ~/.local/share/hellgate/plugins/my-dev-pack

# 4. Inspect & trust explicitly (computes SHA-256 hash pin)
hellgate plugin list
hellgate plugin enable my-dev-pack
```

See the reference starter inside [`examples/hello-hellgate-plugin/`](../examples/hello-hellgate-plugin/).

> **AI-Assisted Plugin Authoring:** Hell'sGate automatically installs the **`hellsgate`** agent skill (`hellgate skills install`) covering every manifest field, sandbox/AST rule, and `python -I` protocol so your coding agent (`agy`, `opencode`, `claude`, `codex`) generates passing plugins cleanly on the first try.

---

## 2. Manifest Schema (`hellgate-plugin.json`)

Every plugin folder must place `hellgate-plugin.json` at its root:

```json
{
  "schemaVersion": 1,
  "id": "hello-hellgate-plugin",
  "name": "Hello Hell'sGate Extension",
  "version": "0.1.0",
  "minAppVersion": "0.1.0",
  "author": "CommunityAuthor",
  "license": "MIT",
  "description": "Adds devops commands and an isolated diagnostic widget.",
  "permissions": ["commands:contribute", "ui:widget"],
  "entrypoints": {
    "python": "plugin.py",
    "commands": "commands.json",
    "panel": "panel.json"
  }
}
```

### Valid Permissions (`permissions`)
| Permission | Scope Granted |
|---|---|
| `commands:contribute` | Contribute cross-OS command entries to the Command Dictionary |
| `ui:widget` | Return a structured, declarative widget card (rendered XSS-safely with DOM `textContent`) |
| `hooks:readonly` | Receive non-sensitive summary context (`pathwayCount`, `connectedPlatforms`) |
| `agent:adapter` | Declare custom non-privileged CLI metadata |

> Unknown permission strings or path traversal (`..` / symlinks leaving the plugin directory) fail validation immediately.

---

## 3. Isolated Python Execution Protocol (`plugin.py`)

Community Python entrypoints **never** import inside the Hell'sGate server process. Instead, Hell'sGate executes:

```text
python -I plugin.py   (with PYTHONNOUSERSITE=1, stripped environment, 5s timeout)
```

- **stdin**: Single JSON object `{"action": "health" | "widget" | "commands", "pluginId": "...", "context": {...}}`
- **stdout**: Single JSON object:
  - `"health"` -> `{"ok": true, "version": "0.1.0"}`
  - `"widget"` -> `{"ok": true, "widget": {"title": "...", "subtitle": "...", "badge": "...", "stats": [{"label": "...", "value": "..."}], "items": [{"title": "...", "detail": "...", "command": "..."}]}}`
  - `"commands"` -> `{"ok": true, "commands": [...]}`

---

## 4. Security Boundaries for Plugin Authors

1. **Zero Secret Access:** `HELLGATE_*` secrets, `secrets.json`, `.ssh`, OS keychains, and AGY/Claude/Codex tokens are stripped from the plugin environment and flagged by the AST security scanner (`hellgate plugin validate`).
2. **SHA-256 Digest Pinning:** Enabling a plugin records the SHA-256 digest of every file inside its folder. Any silent edit on disk marks the plugin `tampered` and blocks execution until the user re-reviews and re-enables it.
3. **XSS-Safe Declarative UI:** Plugins return structured JSON (`stats` and `items`) rather than raw HTML, scripts, or inline `<style>` tags.
4. **Data Storage:** Persist plugin cache solely inside `os.environ["HELLGATE_PLUGIN_DATA"]`.

---

## 5. Community Plugin Store & Internet Distribution

Hell'sGate lets users discover and install plugins cleanly with zero centralized package servers:

1. **In-App Community Plugin Store (`Settings -> Plugin store`):** Ships curated packs (`hello-hellgate-plugin`, `docker-ops-pack`, `git-worktree-flow`, `hyprland-wayland-pack`) backed by [`registry/community-plugins.json`](../registry/community-plugins.json) and supports **Refresh online catalog** + custom `https://` team registry URLs.
2. **`+ Add plugin` Button & CLI Installer (`hellgate plugin install <source>`):** Accepts `owner/repo`, GitHub repository/tree URLs, `.zip`/`.tar.gz` archives, Store IDs, or local folders—extracting safely into staging and running full AST & `python -I` health validation **before** saving (always starting disabled until the user inspects permissions & clicks **Trust & enable**).
3. **Publishing Your Plugin for Everyone:** Push your validated plugin repository cleanly to GitHub with topic **`hellgate-plugin`**, and open a PR appending your metadata entry to [`registry/community-plugins.json`](../registry/community-plugins.json) cleanly so it appears in every user's Store! Full publishing walkthrough in [`docs/wiki/Plugin-Store-and-Distribution.md`](wiki/Plugin-Store-and-Distribution.md).
