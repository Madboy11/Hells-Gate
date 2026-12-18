# Hell'sGate Community Plugin SDK (`v1`)

Hell'sGate lets community developers extend the **Command & Terminal Help Center** (`#commands`), add **declarative Overview Widgets** (`#overview`), synchronize **adaptive dark themes** (`ui:theme`), inspect **non-sensitive runtime counts** (`hooks:readonly`), and package **custom non-privileged CLI metadata** (`agent:adapter`) — while keeping host API keys, OS keychains, SQLite tables, and Obsidian vaults strictly isolated.

Inside the studio UI, manage everything from the dedicated **Plugins & Store** Foundry tab (`#plugins`).

---

## 1. 0-to-100 Step-by-Step Authoring Tutorial

### Step 1 — Scaffold a Starter Plugin
Use either the CLI or **Plugins & Store -> Developer kit** (`POST /api/plugins/init`):

```bash
hellsgate plugin init my-dev-pack --name "My Dev Pack"
cd my-dev-pack
```

This generates a complete runnable layout:
- `hellgate-plugin.json` — manifest metadata, permissions, and file entrypoints
- `commands.json` — static cross-OS Command Dictionary entries
- `plugin.py` — isolated `python -I` stdin/stdout JSON handler
- `test_plugin.py` — pytest/unittest verification using `validate_plugin_dir(..., run_probe=True)`
- `README.md` — local validation and installation instructions

See the repository starter at [`examples/hello-hellgate-plugin/`](../examples/hello-hellgate-plugin/).

> **AI-Assisted Authoring:** Hell'sGate ships and installs the **`hellsgate`** agent skill (`hellsgate skills install`) directly into `~/.agents/skills`, `~/.gemini/config/skills`, `~/.claude/skills`, `~/.codex/skills`, and `~/.config/opencode/skills`. Ask your coding CLI to generate a Hell'sGate plugin and it will follow every AST and `python -I` boundary automatically.

### Step 2 — Configure `hellgate-plugin.json`
Declare only the exact permissions you use (`VALID_PERMISSIONS`) and point `entrypoints` to relative files inside the plugin folder:

```json
{
  "schemaVersion": 1,
  "id": "my-dev-pack",
  "name": "My Dev Pack",
  "version": "0.1.0",
  "minAppVersion": "0.1.0",
  "author": "YourHandle",
  "license": "MIT",
  "description": "Adds devops commands, a status widget, and a custom dark accent theme.",
  "permissions": ["commands:contribute", "ui:widget", "ui:theme"],
  "entrypoints": {
    "python": "plugin.py",
    "commands": "commands.json",
    "theme": "theme.json"
  }
}
```

### Step 3 — Contribute Cross-OS Commands (`commands.json` or `"commands"` action)
Static entries in `commands.json` (up to `60` entries loaded per plugin) or dynamic results returned by `"action": "commands"` (up to `40` entries) merge automatically into `#commands` and `hellsgate cmd`:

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
    "flags": ["-tulpn: TCP/UDP listening sockets with process IDs"],
    "examples": ["ss -tulpn | grep :8765"],
    "tips": "Combine with grep/Select-String to locate port conflicts quickly.",
    "risk": "safe",
    "warning": "",
    "tags": ["ports", "network", "sockets"]
  }
]
```

*(Valid `"risk"` values: `"safe"`, `"caution"`, `"elevated"`, `"destructive"`.)*

### Step 4 — Build a Declarative Widget (`panel.json` or `"widget"` action)
Plugins never emit HTML, `<script>`, or `<style>`. Instead, Hell'sGate sanitizes your structured JSON widget and builds safe DOM nodes via `textContent`:

- Static `panel.json` entrypoint (loaded automatically when `"ui:widget"` is granted)
- Dynamic `"action": "widget"` response in `plugin.py` (receives `context` counts when `"hooks:readonly"` or overview context is passed)

### Step 5 — Add Desktop / Custom Theme Sync (`ui:theme`)
Either point `"entrypoints.theme"` to a static `theme.json` file or handle `"action": "theme"` in `plugin.py` (see Section 4 below for the full 15-token CSS allowlist, monotonic contrast normalization, and `desktop-accent-theme` reference architecture).

### Step 6 — Test, Validate, Install & Trust
```bash
# 1. Run local unit test (from inside your plugin folder with Hell'sGate installed)
pytest -v

# 2. Run schema check, static AST security audit, path checks & isolated python -I health probe
hellsgate plugin validate . --json

# 3. Install into Hell'sGate (stages safely & installs disabled for trust review)
hellsgate plugin install .

# 4. Inspect permissions & SHA-256 digest, then trust & enable
hellsgate plugin list
hellsgate plugin enable my-dev-pack
```

OS plugin install directories when copying manually:
- **Linux:** `~/.local/share/hellgate/plugins/<plugin_id>`
- **macOS:** `~/Library/Application Support/HellGate/plugins/<plugin_id>`
- **Windows:** `%LOCALAPPDATA%\HellGate\plugins\<plugin_id>`

### Step 7 — Publish to the Community Store
Tag your GitHub repository with topic **`hellgate-plugin`** and open a PR adding your metadata entry to [`registry/community-plugins.json`](../registry/community-plugins.json). Full distribution guide in [`docs/wiki/Plugin-Store-and-Distribution.md`](wiki/Plugin-Store-and-Distribution.md).

---

## 2. Manifest Schema (`hellgate-plugin.json`)

| Field | Type | Required | Rules & Constraints |
|---|---|---|---|
| `schemaVersion` | integer | Yes | Must equal `1` |
| `id` | string | Yes | Must match `^[a-z0-9][a-z0-9-]{1,40}$` (`2`–`41` lowercase letters, digits, or hyphens, starting with `[a-z0-9]`). Directory name should match `id` once installed in `plugins/`. |
| `name` | string | Yes | Non-empty display name, maximum `64` characters |
| `version` | string | Yes | Semver matching `^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$` (e.g. `0.1.0`) |
| `minAppVersion` | string | No | Minimum Hell'sGate version string (e.g. `0.1.0`) |
| `author` | string | No | Creator name or GitHub handle |
| `license` | string | No | SPDX license identifier (e.g. `MIT`) |
| `description` | string | No | Concise summary shown inside Store & Installed lists |
| `permissions` | string[] | Yes | Array containing only strings from `VALID_PERMISSIONS` |
| `entrypoints` | object | No | Relative paths inside plugin root for `"python"`, `"commands"`, `"panel"`, `"theme"` (no `..`, no `\`, no leading `/`, no external symlinks) |

### Valid Permissions (`VALID_PERMISSIONS`)

| Permission | Scope Granted | Entrypoints / Actions Unlocked |
|---|---|---|
| `commands:contribute` | Contribute cross-OS entries to `#commands` and `hellsgate cmd` | `"commands": "commands.json"` and `plugin.py` `"commands"` action |
| `ui:widget` | Render a declarative structured card on `#overview` | `"panel": "panel.json"` and `plugin.py` `"widget"` action |
| `ui:theme` | Apply allowlisted CSS custom-property tokens across the studio | `"theme": "theme.json"` and `plugin.py` `"theme"` action |
| `hooks:readonly` | Receive scrubbed summary telemetry (`pathwayCount`, `connectedPlatforms`, `keyCount`, `themeMode`) | `context` dictionary inside isolated `plugin.py` actions |
| `agent:adapter` | Declare custom non-privileged CLI integration metadata | Manifest capability marker for non-privileged adapter extensions |

> Any unknown permission string, invalid `id`, missing entrypoint file, or path traversal causes `validate_plugin_dir()` to fail immediately.

---

## 3. Isolated `python -I` IPC Protocol

Community Python code **never** executes inside the Hell'sGate server process. Instead, Hell'sGate spawns:

```text
python -I plugin.py   (cwd=plugin_dir, PYTHONNOUSERSITE=1, PYTHONDONTWRITEBYTECODE=1, timeout=5s)
```

### Environment Variables Available Inside `plugin.py`

| Variable | Description |
|---|---|
| `PATH` | System binary search path (`gsettings`, `defaults`, etc.) |
| `PYTHONNOUSERSITE` | Always `"1"` (stdlib Python `>=3.11` only — zero third-party pip packages) |
| `PYTHONDONTWRITEBYTECODE` | Always `"1"` |
| `HELLGATE_PLUGIN_ID` | Manifest `id` of the running plugin |
| `HELLGATE_PLUGIN_DATA` | Dedicated persistent cache folder (`<data_dir>/plugin_data/<id>`) during runtime actions (`None` during `validate --probe`) |
| `HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `DBUS_SESSION_BUS_ADDRESS`, `USERPROFILE` | Forwarded safely (when set) so `ui:theme` plugins can inspect desktop CSS/dconf theme files cleanly |
| `SYSTEMROOT`, `COMSPEC` | Forwarded on Windows (`os.name == "nt"`) |

Zero `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, API keys, keyring tokens, or OAuth profiles are ever placed in the plugin environment.

### Request (`sys.stdin`) & Response (`sys.stdout`) Contracts

Every invocation receives a single JSON object on `stdin` and must print a single JSON object to `stdout`:

| `action` | Input `context` | Expected `stdout` JSON & Sanitizer Limits |
|---|---|---|
| `"health"` | `{}` | `{"ok": true, "pluginId": "...", "version": "0.1.0"}` (`"ok": true` required by probe) |
| `"widget"` | `{"pathwayCount", "connectedPlatforms", "keyCount"?, "themeMode"}` | `{"ok": true, "widget": {"title" (<=80), "subtitle" (<=180), "badge" (<=28), "stats" (<=4 of {"label" (<=36), "value" (<=36)}), "items" (<=8 of {"title" (<=96), "detail" (<=220), "command" (<=240)})}}` |
| `"commands"` | `{}` | `{"ok": true, "commands": [...]}` (up to `40` dynamic commands appended alongside up to `60` from `commands.json`) |
| `"theme"` | `{"mode": "full" \| "accent"}` | `{"ok": true, "theme": {"name" (<=80), "source" (<=140), "tokensFull": {...}, "tokensAccent": {...}}}` |

*(Note: `/api/state` supplies `keyCount` inside widget context; `/api/plugins` passes `pathwayCount`, `connectedPlatforms`, and `themeMode`. Always access `ctx.get(...)` defensively with defaults.)*

---

## 4. `ui:theme` Capability, Token Allowlist & Contrast Normalization

Plugins declaring `"ui:theme"` let users restyle Hell'sGate cleanly without arbitrary CSS injection.

### Allowlisted CSS Custom Properties (`ALLOWED_THEME_TOKENS`)

| Group | Allowlisted Tokens | Applied in `"accent"` Mode | Applied in `"full"` Mode |
|---|---|---|---|
| **Accent Tokens (`5`)** | `--accent`, `--accent-ink`, `--accent-text`, `--accent-soft`, `--border-accent` | Yes | Yes |
| **Dark Surface, Border & Text Tokens (`10`)** | `--bg-deep`, `--bg`, `--surface`, `--surface-2`, `--surface-3`, `--border`, `--border-strong`, `--text`, `--text-2`, `--muted` | No (keeps native Basalt `#0C0B0B` / `#EFEAE4`) | Yes |

Any CSS property outside those 15 names is stripped by `_sanitize_theme_token_map()`.

### Strict Color Validation (`_sanitize_css_color`)

Every token value **must** match one of two exact formats (max `48` chars; any `\n`, `\r`, `;`, `{`, `}`, `/*`, `var()`, `url()`, or CSS function is rejected):
1. Hex color: `#RGB`, `#RRGGBB`, or `#RRGGBBAA` (normalized lowercase)
2. Alpha RGBA: `rgba(r, g, b, a)` with integer `r, g, b` in `0..255` and float `a` in `0.0..1.0`

### Static `theme.json` vs Dynamic `plugin.py`

- **Static (`"entrypoints": {"theme": "theme.json"}`):** Validated immediately during `validate_plugin_dir()`. Must contain valid allowlisted tokens inside `"tokensFull"`, `"tokensAccent"`, or `"tokens"`.
- **Dynamic (`"action": "theme"`):** When `"python"` is declared, `PluginManager.collect_active_theme()` invokes `"action": "theme"` first; if omitted or unsuccessful, it falls back to `"theme.json"`.
- **Token Fallback Rules (`_sanitize_theme_spec`):**
  - If `"tokensFull"` is omitted, `"tokens"` is sanitized into `tokensFull`.
  - If `"tokensAccent"` is omitted, accent tokens are extracted automatically from `tokensFull`.
  - If only `"tokensAccent"` is provided, `tokensFull` defaults to a copy of `tokensAccent`.
- **Mode Persistence & Frontend Application:**
  - Users switch `"full"` vs `"accent"` inside **Plugins & Store -> Desktop Accent Theme** or via `POST /api/plugins/theme-mode` (`{"mode": "full" | "accent"}`), stored in SQLite `meta["plugin_theme_mode"]` (default `"full"`).
  - The frontend (`applyActivePluginTheme()` in `src/hellgate/static/app.js`) validates every value client-side against `SAFE_THEME_COLOR_RE` before calling `document.documentElement.style.setProperty(...)`, updates `<meta name="theme-color">`, and cleanly calls `removeProperty(...)` when disabled or removed.

### Reference Implementation: `desktop-accent-theme` (`v0.2.0`)

Bundled in [`src/hellgate/data/plugin_packs/desktop-accent-theme/`](../src/hellgate/data/plugin_packs/desktop-accent-theme/), this plugin demonstrates cross-OS theme mirroring in pure Python stdlib:
- **Linux extraction (`_detect_linux_palette`):** Compares mtime cleanly between GTK 4 CSS (`~/.config/gtk-4.0/gtk.css`) and Ryoku/Matugen Material 3 JSON (`~/.cache/ryoku/colors.json`, `~/.config/matugen/colors.json`) so disabled GTK app-theming never pins stale colors; falls back through Matugen Obsidian CSS (`~/.config/matugen/generated/obsidian.css`), GTK 3 CSS, Waybar CSS (`colors.css` / `style.css` + `@import`), KDE Plasma (`kdeglobals` / `kdeglobals-colors.conf`), Hyprland configs (`colors.conf`/`palette.conf`/`theme.conf` with `$var` resolution + `hypr-colors.lua`), terminal themes (`kitty`, `ghostty`), Pywal (`colors.json`), and GNOME `gsettings accent-color`.
- **macOS extraction:** `defaults read -g AppleAccentColor` (`-1` Graphite through `6` Pink), `AppleHighlightColor`, or macOS Default Blue fallback when absent.
- **Windows extraction:** `HKCU\Software\Microsoft\Windows\DWM` (`AccentColor` / `ColorizationColor`) and `Explorer\Accent` (`AccentColorMenu`) via `winreg`.
- **Monotonic WCAG Contrast & Borders:**
  - Lifts accent luminance (`>= 0.11`) and honors extracted `accentFg` when `>= 4.5:1`, otherwise picks dark (`#120c0a`) or light (`#faf7f4`) `--accent-ink` (`>= 4.5:1`).
  - Accepts detected background colors only when dark (`_rel_luminance <= 0.08`, clamped to `--bg-deep <= 0.025`, `--bg <= 0.04`, `--surface <= 0.055`, `--surface-2 <= 0.07`, `--surface-3 <= 0.08`); otherwise synthesizes accent-tinted Basalt surfaces.
  - Enforces `--text >= 7.0:1`, `--text-2 >= 5.4:1`, monotonic `--muted >= 4.5:1` strictly darker than `--text-2` (`lum(text) > lum(text-2) > lum(muted)`), `--accent-text >= 4.9:1`, plus harmonized `--border` and `--border-strong`.
  - Dashboard resyncs cleanly via **Resync desktop** (`POST /api/plugins/theme-refresh`) and window-focus checks, and Store surfaces **Update -> v0.2.0** whenever a newer version ships.

---

## 5. Security Scanner, Archive Limits & SHA-256 Lifecycle

### Static AST & Path Checks (`validate_plugin_dir`)

1. **Blocked AST String Literals (`_SENSITIVE_AST_STRINGS`):** Case-insensitive scan across **all** Python `ast.Constant` string literals (including docstrings and help text!) rejecting:
   `secrets.json`, `.agy-cli-manager`, `antigravity-oauth`, `.ssh`, `.aws`, `secret-tool`, `keyring`, `HELLGATE_CONFIG_DIR`, `HELLGATE_DATA_DIR`, `HELLGATE_LEGACY_GATE_STUDIO`.
2. **Blocked Dynamic/Shell Execution:** Rejects `eval(...)`, `exec(...)`, `os.system(...)`, and `subprocess.Popen/run/call(..., shell=True)`.
3. **Path & Archive Guards (`install_plugin_from_source`):**
   - Enforces `MAX_ARCHIVE_BYTES = 12 MiB` and `MAX_ARCHIVE_FILES = 250`.
   - Rejects `..`, backslashes (`\`), leading `/`, symlink entries inside `.zip` / `.tar.gz`, device/FIFO tar entries, and external symlinks leaving the plugin directory.

### SHA-256 Trust Pinning Lifecycle

```text
Install / Copy on disk ──▶ [ disabled ]  (never auto-executes)
                                │
   (User reviews permissions & SHA-256, runs Trust & enable / plugin enable)
                                ▼
                           [ trusted ]   (approved_hash pinned in SQLite plugins_state)
                                │
        ┌───────────────────────┴────────────────────────┐
        ▼ (Any file in folder modified/added/deleted)    ▼ (Manifest/AST broken)
   [ tampered ]  (blocks execution immediately)     [ invalid ]
        │
        └──▶ Re-validate & re-enable ──▶ [ trusted ] (new approved_hash pinned)
```

---

## 6. Debugging & Troubleshooting Recipes

- **Test `plugin.py` identically to Hell'sGate:**
  ```bash
  printf '{"action":"theme","pluginId":"my-pack","context":{"mode":"full"}}\n' | python3 -I plugin.py
  printf '{"action":"widget","pluginId":"my-pack","context":{"pathwayCount":2,"connectedPlatforms":1,"themeMode":"full"}}\n' | python3 -I plugin.py
  ```
- **Error: `references sensitive marker 'keyring'` even though you didn't call it:** `_audit_python_ast` inspects *every* string literal in Python files (including comments inside triple-quoted docstrings). Avoid mentioning blocked token names (`keyring`, `secrets.json`, `.ssh`, etc.) inside Python string literals.
- **Error: `Plugin is marked tampered` after editing your code:** Expected behavior — `compute_plugin_digest()` detected a changed SHA-256 hash. Run `hellsgate plugin validate ~/.local/share/hellgate/plugins/<id>` and click **Trust & enable** (or `hellsgate plugin enable <id>`) to pin the new digest.
- **Warning: `Directory name differs from manifest id`:** Ensure the folder inside `plugins/` matches `manifest["id"]` (automatic when installing via `hellsgate plugin install`).
- **ImportError for third-party library:** Plugins execute with `python -I` and `PYTHONNOUSERSITE=1`. Rewrite external dependencies using Python `>=3.11` stdlib modules (`urllib.request`, `json`, `re`, `sqlite3`, `subprocess`, `pathlib`, `winreg`).

---

## 7. Community Store & Distribution

1. **In-App Community Plugin Store (`Plugins & Store` tab `#plugins`):** Ships `5` curated packs (`desktop-accent-theme`, `hyprland-wayland-pack`, `docker-ops-pack`, `git-worktree-flow`, `hello-hellgate-plugin`) backed by [`registry/community-plugins.json`](../registry/community-plugins.json), plus **Refresh online catalog** and custom `https://` registry URLs in **Settings -> Advanced**.
2. **`+ Add plugin` & `hellsgate plugin install <source>`:** Accepts Store IDs, `owner/repo`, `https://github.com/owner/repo` (including `/tree/<branch>/<subdir>` URLs), `.zip` / `.tar.gz` / `.tgz` HTTPS URLs, or local folders/archives.
3. **Publishing:** Push your validated plugin repo with GitHub topic **`hellgate-plugin`** and submit a PR to [`registry/community-plugins.json`](../registry/community-plugins.json). Read [`docs/wiki/Plugin-Store-and-Distribution.md`](wiki/Plugin-Store-and-Distribution.md) and [`docs/SECURITY.md`](SECURITY.md) for the full review checklist.
