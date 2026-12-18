# Hell'sGate Plugin Development Kit (SDK v1)

Build cross-platform extensions for Hell'sGate (`hellsgate`) that add **Cross-OS Command Dictionary packs**, **declarative Overview Dashboard Widgets**, **adaptive dark themes (`ui:theme`)**, and **non-privileged CLI integrations** — while keeping host API keys, OS keychains, SQLite tables, and Obsidian vaults strictly isolated.

Reference files on `main`:
- [`docs/PLUGIN_SDK.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/PLUGIN_SDK.md)
- [`examples/hello-hellgate-plugin/`](https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin)
- [`src/hellgate/data/plugin_packs/desktop-accent-theme/`](https://github.com/Madboy11/Hells-Gate/tree/main/src/hellgate/data/plugin_packs/desktop-accent-theme)
- [`src/hellgate/plugins.py`](https://github.com/Madboy11/Hells-Gate/blob/main/src/hellgate/plugins.py)

---

## 1. 0-to-100 Step-by-Step Authoring Tutorial

### Step 1 — Scaffold Your Plugin (`hellsgate plugin init` or UI Developer Kit)
Run the CLI scaffolder or open **Plugins & Store -> Developer kit** (`#plugins`) in the app:

```bash
hellsgate plugin init my-dev-pack --name "My Dev Pack"
cd my-dev-pack
```

Generated repository structure:
- `hellgate-plugin.json` — plugin ID, version, permissions, and file entrypoints
- `commands.json` — static cross-OS Command Dictionary items
- `plugin.py` — isolated `python -I` JSON stdin/stdout handler
- `test_plugin.py` — automated verification calling `validate_plugin_dir(..., run_probe=True)`
- `README.md` — install & SHA-256 trust notes

> **Tip for AI-Assisted Plugin Authoring:** Hell'sGate bundles and installs the **`hellsgate`** agent skill (`hellsgate skills install`) directly into `~/.agents/skills`, `~/.gemini/config/skills`, `~/.claude/skills`, `~/.codex/skills`, and `~/.config/opencode/skills`. Ask your coding agent to build a Hell'sGate plugin and it will follow every AST rule, permission scope, and `python -I` contract cleanly.

### Step 2 — Declare Manifest & Permissions (`hellgate-plugin.json`)

```json
{
  "schemaVersion": 1,
  "id": "my-dev-pack",
  "name": "My Dev Pack",
  "version": "0.1.0",
  "minAppVersion": "0.1.0",
  "author": "YourHandle",
  "license": "MIT",
  "description": "Adds devops commands, a status widget, and an adaptive dark theme.",
  "permissions": ["commands:contribute", "ui:widget", "ui:theme"],
  "entrypoints": {
    "python": "plugin.py",
    "commands": "commands.json",
    "theme": "theme.json"
  }
}
```

### Step 3 — Contribute Cross-OS Commands (`commands.json` & `"commands"`)
Declare static entries in `commands.json` (up to `60` items) and/or emit dynamic commands from `"action": "commands"` (up to `40` items). Every entry renders automatically in `#commands` (OS-filtered cleanly to the host OS by default) and `hellsgate cmd`:

```json
[
  {
    "id": "my-dev-pack-ports",
    "category": "DevOps Pack",
    "title": "Show listening TCP/UDP ports",
    "summary": "List active listening sockets and owning PIDs cleanly.",
    "linux": "ss -tulpn",
    "macos": "lsof -iTCP -sTCP:LISTEN -nP",
    "windowsPs": "Get-NetTCPConnection -State Listen",
    "windowsCmd": "netstat -ano | findstr LISTENING",
    "flags": ["-tulpn: TCP/UDP listening sockets with PIDs"],
    "examples": ["ss -tulpn | grep :8765"],
    "tips": "Combine with grep to find processes holding port 8765.",
    "risk": "safe",
    "warning": "",
    "tags": ["ports", "sockets", "network"]
  }
]
```

*(Valid `"risk"` values: `"safe"`, `"caution"`, `"elevated"`, `"destructive"`.)*

### Step 4 — Build a Declarative Overview Widget (`ui:widget`)
Widgets appear inside **Overview (`#overview`)** and render strictly via DOM `textContent` — never raw HTML strings. Return structured `stats` (max `4`) and copyable `items` (max `8`) from `"action": "widget"` or a static `"panel": "panel.json"` file.

### Step 5 — Support Desktop or Custom Theme Sync (`ui:theme`)
Either point `"entrypoints.theme"` at a static `theme.json` or implement `"action": "theme"` in `plugin.py` emitting allowlisted hex/`rgba()` custom properties (`tokensFull` and `tokensAccent`). See Section 4 below for the complete allowlist and contrast rules.

### Step 6 — Validate, Install, Trust & Test
```bash
# Run unit tests & verify sandbox probe
pytest -v

# Run manifest check, static AST audit, path containment, and python -I health probe
hellsgate plugin validate . --json

# Install cleanly from local directory (always starts disabled for review)
hellsgate plugin install .

# Inspect SHA-256 digest & permissions, then pin trust
hellsgate plugin list
hellsgate plugin enable my-dev-pack
```

Manual plugin directory paths by OS:
- **Linux:** `~/.local/share/hellgate/plugins/<id>`
- **macOS:** `~/Library/Application Support/HellGate/plugins/<id>`
- **Windows:** `%LOCALAPPDATA%\HellGate\plugins\<id>`

### Step 7 — Publish to the Store
Push to GitHub with topic **`hellgate-plugin`** and submit a Pull Request adding your plugin entry to `registry/community-plugins.json`. See [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution).

---

## 2. Manifest Reference (`hellgate-plugin.json`)

| Field | Type | Required | Constraints |
|---|---|---|---|
| `schemaVersion` | integer | Yes | Must equal `1` |
| `id` | string | Yes | Must match `^[a-z0-9][a-z0-9-]{1,40}$` (`2`–`41` chars: lowercase letters, digits, hyphens, starting alphanumeric) |
| `name` | string | Yes | Non-empty display name, max `64` characters |
| `version` | string | Yes | Semver matching `^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$` (e.g. `0.1.0`) |
| `minAppVersion` | string | No | Minimum Hell'sGate app version (`"0.1.0"`) |
| `author` | string | No | Creator name or GitHub handle |
| `license` | string | No | License identifier (e.g. `"MIT"`) |
| `description` | string | No | Short summary shown inside **Plugins & Store** |
| `permissions` | string[] | Yes | Array of strings strictly from `VALID_PERMISSIONS` |
| `entrypoints` | object | No | Relative paths inside plugin root for `"python"`, `"commands"`, `"panel"`, `"theme"` (no `..`, `\`, leading `/`, or escaping symlinks) |

### All 5 `VALID_PERMISSIONS`

| Permission | Scope Granted | Entrypoints / Actions Unlocked |
|---|---|---|
| `commands:contribute` | Appends cross-OS entries to `#commands` and `hellsgate cmd` | `"commands": "commands.json"` + `"action": "commands"` |
| `ui:widget` | Renders a declarative JSON card on `#overview` via `textContent` | `"panel": "panel.json"` + `"action": "widget"` |
| `ui:theme` | Overrides allowlisted studio CSS variables in `"full"` or `"accent"` mode | `"theme": "theme.json"` + `"action": "theme"` |
| `hooks:readonly` | Receives non-sensitive numeric studio counts in `context` | `pathwayCount`, `connectedPlatforms`, `keyCount`, `themeMode` |
| `agent:adapter` | Declares custom non-privileged CLI adapter metadata | Manifest metadata declaration |

---

## 3. Isolated `python -I` IPC Schemas & Environment

Plugins **never** import inside the Hell'sGate server process. Hell'sGate spawns:

```text
python -I plugin.py   (cwd=plugin_dir, PYTHONNOUSERSITE=1, PYTHONDONTWRITEBYTECODE=1, timeout=5s)
```

### Forwarded Environment Variables

| Variable | Purpose |
|---|---|
| `PATH` | System binaries (`gsettings`, `defaults`, etc.) |
| `PYTHONNOUSERSITE` | `"1"` (pure Python `>=3.11` stdlib only — zero user site-packages) |
| `PYTHONDONTWRITEBYTECODE` | `"1"` |
| `HELLGATE_PLUGIN_ID` | Manifest `id` |
| `HELLGATE_PLUGIN_DATA` | Dedicated cache directory `<data_dir>/plugin_data/<id>` (omitted during `validate --probe`) |
| `HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `DBUS_SESSION_BUS_ADDRESS`, `USERPROFILE` | Non-secret desktop UI hints so `ui:theme` plugins can read user GTK/Matugen/Waybar/Hyprland/Pywal configs cleanly |
| `SYSTEMROOT`, `COMSPEC` | Forwarded on Windows (`os.name == "nt"`) |

Zero `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, API keys, keyring tokens, or OAuth sessions are ever passed.

### Stdin Request & Stdout Response Schemas

Stdin always receives a single JSON object `{"action": "...", "pluginId": "...", "context": {...}}`. Stdout must return a single JSON object:

1. **`"action": "health"`**
   ```json
   {"ok": true, "pluginId": "my-dev-pack", "version": "0.1.0"}
   ```
   *(Required to pass `validate_plugin_dir(..., run_probe=True)`.)*

2. **`"action": "widget"`**
   - `context`: `{"pathwayCount": 1, "connectedPlatforms": 2, "keyCount": 1, "themeMode": "full"}` *(note: `keyCount` is provided on `/api/state`; guard with `ctx.get("keyCount", 0)`)*
   - Response limits enforced by `_sanitize_widget_spec`:
     - `title` (<=`80` chars), `subtitle` (<=`180` chars), `badge` (<=`28` chars)
     - `stats`: up to `4` objects `{"label": <=36, "value": <=36}`
     - `items`: up to `8` objects `{"title": <=96, "detail": <=220, "command": <=240}`

3. **`"action": "commands"`**
   ```json
   {"ok": true, "commands": [ ... ]}
   ```
   *(Up to `40` dynamic commands merged with up to `60` static entries from `commands.json`.)*

4. **`"action": "theme"`**
   - `context`: `{"mode": "full" | "accent"}`
   - Response:
     ```json
     {
       "ok": true,
       "theme": {
         "name": "My Adaptive Theme",
         "source": "GTK 4 CSS (~/.config/gtk-4.0/gtk.css)",
         "tokensFull": {
           "--accent": "#38bdf8",
           "--accent-ink": "#120c0a",
           "--accent-text": "#5ccbff",
           "--accent-soft": "rgba(56, 189, 248, 0.14)",
           "--border-accent": "rgba(56, 189, 248, 0.36)",
           "--bg-deep": "#0b0f14",
           "--bg": "#10151c",
           "--surface": "#161d26",
           "--surface-2": "#1d2631",
           "--surface-3": "#242e3b",
           "--text": "#edeff2",
           "--text-2": "#bcc5d0",
           "--muted": "#9aa6b5"
         },
         "tokensAccent": {
           "--accent": "#38bdf8",
           "--accent-ink": "#120c0a",
           "--accent-text": "#5ccbff",
           "--accent-soft": "rgba(56, 189, 248, 0.14)",
           "--border-accent": "rgba(56, 189, 248, 0.36)"
         }
       }
     }
     ```

---

## 4. `ui:theme` Token Allowlist, Sanitizer & Desktop Accent Theme

### Allowlisted CSS Custom Properties (`ALLOWED_THEME_TOKENS`)

| Category | Exact Token Names | Applied in `accent` mode | Applied in `full` mode |
|---|---|---|---|
| **Accent (`5`)** | `--accent`, `--accent-ink`, `--accent-text`, `--accent-soft`, `--border-accent` | Yes | Yes |
| **Surface, Border & Text (`10`)** | `--bg-deep`, `--bg`, `--surface`, `--surface-2`, `--surface-3`, `--border`, `--border-strong`, `--text`, `--text-2`, `--muted` | No | Yes |

### Strict Value Sanitizer (`_sanitize_css_color` + `SAFE_THEME_COLOR_RE`)
- Accepted formats only (max `48` chars): `#RGB`, `#RRGGBB`, `#RRGGBBAA`, or `rgba(r, g, b, a)` (`r,g,b` in `0..255`, `a` in `0.0..1.0`).
- Rejects newlines, semicolons, braces, `/*` comments, `url()`, `var()`, `calc()`, and arbitrary CSS properties.
- Static `"theme": "theme.json"` files can specify `"tokensFull"`, `"tokensAccent"`, or `"tokens"`. If dynamic `"action": "theme"` runs, it overrides static `"theme.json"` cleanly; the first enabled, trusted `ui:theme` plugin in alphabetical order is active.
- Users switch `"full"` vs `"accent"` mode anytime in **Plugins & Store -> Desktop Accent Theme** (`POST /api/plugins/theme-mode` -> SQLite `meta["plugin_theme_mode"]`) or force live reload via `POST /api/plugins/theme-refresh`.

### How `desktop-accent-theme` (`v0.2.0`) Normalizes Host Desktop Palettes
The bundled [`desktop-accent-theme`](https://github.com/Madboy11/Hells-Gate/tree/main/src/hellgate/data/plugin_packs/desktop-accent-theme) plugin reads desktop configs safely without external dependencies:
- **Linux extraction (`_detect_linux_palette`):** Compares file mtime across `~/.config/gtk-4.0/gtk.css` and `~/.cache/ryoku/colors.json` / `~/.config/matugen/colors.json` cleanly, then falls back through `~/.config/matugen/generated/obsidian.css`, `~/.config/gtk-3.0/gtk.css`, `~/.config/waybar/{colors,style}.css` (`@import` resolved), `~/.config/kdeglobals` / `kdeglobals-colors.conf`, `~/.config/hypr/{colors.conf,palette.conf,theme.conf}` + `hypr-colors.lua`, terminal themes (`kitty`, `ghostty`), `~/.cache/wal/colors.json`, and `gsettings get org.gnome.desktop.interface accent-color`.
- **macOS:** `defaults read -g AppleAccentColor`, `AppleHighlightColor`, or Default Blue fallback.
- **Windows:** `HKCU\Software\Microsoft\Windows\DWM` (`AccentColor` / `ColorizationColor`) and `Explorer\Accent` (`AccentColorMenu`) via `winreg`.
- **Monotonic Contrast Enforcement:** Clamps dark backgrounds (`_rel_luminance <= 0.08`, falling back to accent-tinted Basalt if the desktop runs a light theme), guarantees `--accent-ink` >= `4.5:1`, `--text` >= `7.0:1`, `lum(--text) > lum(--text-2) > lum(--muted) >= 4.5:1`, `--accent-text` >= `4.9:1`, and tints `--border`/`--border-strong` cleanly.

---

## 5. Security Scanner, Archive Limits & SHA-256 Tamper Lifecycle

`hellsgate plugin validate` and `install_plugin_from_source()` enforce all checks **before** saving and **before** enabling:

1. **AST Marker Scanner (`_audit_python_ast`):** Rejects any Python `ast.Constant` string literal containing (case-insensitive): `secrets.json`, `.agy-cli-manager`, `antigravity-oauth`, `.ssh`, `.aws`, `secret-tool`, `keyring`, `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, `HELLGATE_LEGACY_GATE_STUDIO`.
2. **Blocked Dynamic/Shell Calls:** Rejects `eval()`, `exec()`, `os.system()`, and `subprocess.Popen/run/call(..., shell=True)`.
3. **Archive & Path Guards:** Maximum `250` files and `12 MiB` uncompressed/download limit; blocks `..`, `\`, leading `/`, symlink zip/tar entries, device nodes, and symlinks pointing outside the plugin root.
4. **SHA-256 Trust Pinning Lifecycle:**
   - Newly installed plugins always start **`disabled`**.
   - Enabling computes `compute_plugin_digest()` across sorted relative file paths/bytes (ignoring dotfiles and `__pycache__`) and pins `approved_hash` in SQLite `plugins_state`.
   - Any post-enable file change flips `trustStatus` to **`tampered`** and immediately blocks `commands`, `widget`, and `theme` execution until re-validated and re-trusted.

---

## 6. Debugging & Troubleshooting Recipes

- **Run `plugin.py` directly under `-I`:**
  ```bash
  echo '{"action":"health","pluginId":"my-dev-pack","context":{}}' | python3 -I plugin.py
  echo '{"action":"theme","pluginId":"my-dev-pack","context":{"mode":"full"}}' | python3 -I plugin.py
  ```
- **AST blocks a string inside a comment/docstring:** `_audit_python_ast` scans every Python string literal (`ast.Constant`), including triple-quoted docstrings. Keep blocked secret-marker keywords out of Python string constants.
- **Plugin flips to `tampered` after editing:** Expected security behavior! Run `hellsgate plugin validate ~/.local/share/hellgate/plugins/<id>` and click **Trust & enable** (or `hellsgate plugin enable <id>`) to pin the new SHA-256 hash.
- **Third-party import fails:** `PYTHONNOUSERSITE=1` disables `pip` packages inside plugins — stick to Python `>=3.11` stdlib modules (`json`, `urllib.request`, `re`, `pathlib`, `subprocess`, `sqlite3`, `winreg`).

Next read: [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution)
