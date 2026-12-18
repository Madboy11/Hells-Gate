# Plugin Store & Publishing Plugins on the Internet

Hell'sGate uses a **zero-server, Git-backed distribution architecture** (similar to VS Code, Obsidian, and Homebrew taps): developers publish plugins as regular GitHub repositories, register metadata via PR in [`registry/community-plugins.json`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json), and users browse, inspect, and install them directly from the dedicated **Plugins & Store** Foundry tab (`#plugins`) or CLI (`hellsgate plugin`).

Every Store pack, archive, or GitHub repo is also browsable online in the **Community Plugin Store Browser** on the [Project Website](https://madboy11.github.io/Hells-Gate/).

---

## Part 1: How Store Discovery, Caching & Sandboxed Install Work

1. **Curated Offline Store + Remote Registry Sync:**
   - Every Hell'sGate install bundles [`src/hellgate/data/plugin_registry.json`](https://github.com/Madboy11/Hells-Gate/blob/main/src/hellgate/data/plugin_registry.json) (`5` curated packs working 100% offline).
   - Clicking **Refresh online catalog** inside **Plugins & Store -> Plugin store** (`GET /api/plugins/store?refresh=1`) or running `hellsgate plugin store --refresh` fetches `https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/registry/community-plugins.json` (or your custom registry URL), enforces `https://`, caps payload size at `1 MiB` (`12s` timeout), and caches the merged index in SQLite `meta["plugin_store_remote_cache"]`.
   - If offline or unreachable, Hell'sGate logs a non-fatal warning banner and continues serving the curated offline Store seamlessly.

2. **Isolated Staging & Pre-Scan (`install_plugin_from_source`):**
   - Downloads or copies into an isolated temporary staging directory (`tempfile.TemporaryDirectory`) — **never** touching your live `plugins/` folder until every check succeeds.
   - Enforces `MAX_ARCHIVE_BYTES = 12 MiB` and `MAX_ARCHIVE_FILES = 250`, blocks `..` / `\` / leading `/`, rejects symlink/device entries inside `.zip` or `.tar.gz`/`.tgz`, and rejects external symlinks leaving the plugin root.
   - Runs `validate_plugin_dir(..., run_probe=True)`: manifest schema check, permission allowlist check, Python AST security audit, static `commands.json`/`panel.json`/`theme.json` validation, and an isolated `python -I` `"health"` subprocess probe (`5s` timeout).

3. **Zero-Trust Default State & SHA-256 Pinning:**
   - Newly installed or overwritten plugins **always start disabled** (`plugins_state` cleared).
   - You review exact `permissions` and `sha256` digest inside **Plugins & Store -> Installed** (or `hellsgate plugin list`) and click **Trust & enable** (`hellsgate plugin enable <id>`) before any code executes.

---

## Part 2: 4 Ways Users Install Plugins

### Method A — In-App Community Plugin Store (`Plugins & Store` -> `Plugin store`)
1. Open **Plugins & Store** (`#plugins`) from the **Foundry** sidebar (or click **Open Plugins & Store ->** in **Settings**).
2. Filter by name, category, author, or tag — or click **Refresh online catalog** to pull new community PRs.
3. Click **Install** on any pack (such as **Desktop Accent Theme**, **Docker & Compose Ops Pack**, **Git Worktree & PR Flow**, **Hyprland & Wayland Rice Kit**, or **Hello Hell'sGate**).
4. Switch to **Installed**, inspect the declared permissions (`commands:contribute`, `ui:widget`, `ui:theme`, `hooks:readonly`, `agent:adapter`) and SHA-256 hash, then click **Trust & enable**.

### Method B — `+ Add plugin` Modal (Any GitHub Repo, Archive, or Local Folder)
Click **`+ Add plugin`** (`#btn-plg-add`) in **Plugins & Store** and enter any supported source:

| Source Format | Example | How Hell'sGate Resolves It |
|---|---|---|
| **Store ID** | `desktop-accent-theme` or `store:awesome-pack` | Resolves bundled starter pack or Store `sourceUrl` + `subdir` |
| **GitHub Shorthand** | `owner/my-hellgate-plugin` | Downloads `https://github.com/owner/repo/archive/refs/heads/{main,master}.zip` (falls back to shallow `git clone --depth=1` with `GIT_TERMINAL_PROMPT=0`) |
| **GitHub Repo / Tree URL** | `https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin` | Automatically extracts branch & subfolder (`examples/hello-hellgate-plugin`) unless overridden |
| **Direct HTTPS Archive** | `https://example.com/releases/my-pack.zip` (or `.tar.gz` / `.tgz`) | Downloads over HTTPS (max `12 MiB`) and extracts cleanly in staging |
| **Local Folder or Archive** | `/path/to/my-pack` or `~/Downloads/my-pack.zip` | Safely copies or extracts into staging (supports optional **Subfolder**) |

Check **Replace existing plugin if the same plugin ID is already installed** (`overwrite=true`) when upgrading an existing local install.

### Method C — CLI (`hellsgate plugin`)
```bash
hellsgate plugin store --refresh                 # View curated + cached remote Store catalog
hellsgate plugin install desktop-accent-theme      # Install a curated pack by ID
hellsgate plugin install owner/my-plugin           # Install from GitHub shorthand
hellsgate plugin install https://github.com/owner/repo --subdir packages/my-pack --force
hellsgate plugin list                              # Inspect installed plugins, permissions & SHA-256
hellsgate plugin validate ~/.local/share/hellgate/plugins/my-plugin --json
hellsgate plugin enable my-plugin                  # Validate, pin SHA-256 & enable
hellsgate plugin disable my-plugin                 # Disable without deleting files
hellsgate plugin remove my-plugin                  # Remove folder & clear trust pin
```

### Method D — Custom Team / Enterprise Registry URLs
Teams can host their own private JSON index (`https://.../team-plugins.json`, matching the `registry/community-plugins.json` schema) and configure **Custom plugin store registry URL** inside **Settings -> Advanced companion binary paths & custom store registry** (`settings["pluginRegistryUrl"]`).

---

## Part 3: How Creators Publish a Plugin for Everyone

1. **Scaffold & Build:**
   ```bash
   hellsgate plugin init awesome-pack --name "Awesome Pack"
   ```
   Implement `hellgate-plugin.json`, `commands.json`, `plugin.py`, optional `theme.json`, and `test_plugin.py` following [Plugin Development Kit (SDK v1)](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Development-Kit).

2. **Test & Security-Audit Cleanly:**
   ```bash
   pytest -v
   hellsgate plugin validate ./awesome-pack --json
   hellsgate plugin install ./awesome-pack --force
   hellsgate plugin enable awesome-pack
   ```
   Verify zero AST warnings, clean `python -I` health/widget/theme output, and zero `HELLGATE_*` secrets assumptions.

3. **Push to a Public GitHub Repository:**
   - Place `hellgate-plugin.json` at the repo root (or record its `"subdir"` if inside a monorepo).
   - Under GitHub **About -> Topics**, add **`hellgate-plugin`** so anyone searching [`https://github.com/topics/hellgate-plugin`](https://github.com/topics/hellgate-plugin) can discover your extension immediately.
   - Document one-line install in your `README.md`:
     ```bash
     hellsgate plugin install <your-handle>/<your-repo>
     hellsgate plugin enable awesome-pack
     ```

4. **Submit a PR to the Official Store (`registry/community-plugins.json`):**
   Open a Pull Request against [`Madboy11/Hells-Gate`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json) appending your metadata entry under `"plugins"`:
   ```json
   {
     "id": "awesome-pack",
     "name": "Awesome Pack",
     "version": "0.1.0",
     "author": "YourGitHubHandle",
     "license": "MIT",
     "category": "DevOps",
     "description": "Concise summary of commands, widgets, or ui:theme presets added.",
     "permissions": ["commands:contribute", "ui:widget"],
     "tags": ["devops", "automation"],
     "sourceUrl": "https://github.com/YourGitHubHandle/hellgate-awesome-pack",
     "repoUrl": "https://github.com/YourGitHubHandle/hellgate-awesome-pack"
   }
   ```
   *(If `hellgate-plugin.json` lives inside a subfolder, include `"subdir": "path/to/plugin"`.)*
   Once merged, **every Hell'sGate user worldwide sees your plugin inside `Plugins & Store -> Plugin store`** on **Refresh online catalog**, as well as in the [Project Website Store Browser](https://madboy11.github.io/Hells-Gate/).

Next read: [Community Plugins Directory](https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory)
