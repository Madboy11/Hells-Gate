# Plugin Store & Publishing Plugins on the Internet

Hell'sGate uses a **zero-server, Git-backed distribution architecture** (similar to VS Code / Obsidian / Homebrew taps): developers host plugins on GitHub, list them in [`registry/community-plugins.json`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json), and end users discover & install them directly inside **Settings -> Community plugins, Store & SDK** or the CLI.

---

## Part 1: How Users Find & Install Plugins

### Method A — In-App Community Plugin Store (`Settings -> Plugin store`)
1. Open **Settings -> Community plugins, Store & SDK -> Plugin store**.
2. Browse starter and community packs or click **Refresh online catalog** to fetch the latest registry index from GitHub.
3. Click **Install** -> Hell'sGate downloads/extracts into a temporary sandbox, runs AST & `python -I` health checks, and saves it **disabled** in your plugins folder.
4. Switch to **Installed**, inspect the **permissions** and **SHA-256 hash**, and click **Trust & enable**.

### Method B — `+ Add plugin` Button (Install Any GitHub Repo, Archive, or Folder)
1. Click **`+ Add plugin`** inside **Settings -> Community plugins, Store & SDK**.
2. Paste any supported source:
   - GitHub shorthand: `username/my-hellgate-plugin`
   - Full GitHub URL (or subfolder tree URL): `https://github.com/username/repo`
   - Direct archive URL: `https://.../plugin.zip` or `.tar.gz`
   - Local folder or archive path on your computer
3. Optionally enter a **Subfolder** if `hellgate-plugin.json` lives inside a subdirectory, then click **Validate & install**.

### Method C — CLI (`hellgate plugin`)
```bash
hellgate plugin store --refresh                 # View curated + online registry catalog
hellgate plugin install username/my-plugin      # Install from GitHub or .zip/.tar.gz URL
hellgate plugin enable my-plugin                # Inspect & trust SHA-256 digest
hellgate plugin remove my-plugin                # Uninstall cleanly
```

### Method D — Discover Plugins Across GitHub
- Browse repositories tagged with the GitHub topic **`hellgate-plugin`**: [`https://github.com/topics/hellgate-plugin`](https://github.com/topics/hellgate-plugin)
- Check the [Community Plugins Directory](https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory) on this Wiki.
- Teams/organizations can host their own private JSON index URL (`https://...json`) and set **Custom plugin store registry URL** inside **Settings -> Advanced companion binary paths & custom store registry**.

---

## Part 2: How Creators Publish a Plugin for Everyone

1. **Scaffold & Build:**
   ```bash
   hellgate plugin init awesome-pack --name "Awesome Pack"
   ```
   Customize `hellgate-plugin.json`, `commands.json`, and `plugin.py`.

2. **Test & Verify Cleanly:**
   ```bash
   hellgate plugin validate ./awesome-pack --json
   pytest
   ```

3. **Push to a Public GitHub Repository:**
   - Ensure `hellgate-plugin.json` sits at the repository root (or document the subfolder).
   - Under GitHub **About -> Topics**, add **`hellgate-plugin`** so users find your repo globally on GitHub.
   - Include a clear `README.md` with install command: `hellgate plugin install <your-handle>/<your-repo>`.

4. **Submit to the Official In-App Store (`registry/community-plugins.json`):**
   Open a Pull Request against [`Madboy11/Hells-Gate`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json) appending your plugin metadata:
   ```json
   {
     "id": "awesome-pack",
     "name": "Awesome Pack",
     "version": "0.1.0",
     "author": "YourGitHubHandle",
     "license": "MIT",
     "category": "DevOps",
     "description": "Short 1-line summary of commands or widgets added.",
     "permissions": ["commands:contribute", "ui:widget"],
     "tags": ["devops", "automation"],
     "sourceUrl": "https://github.com/YourGitHubHandle/hellgate-awesome-pack",
     "repoUrl": "https://github.com/YourGitHubHandle/hellgate-awesome-pack"
   }
   ```
   Once merged, **every Hell'sGate user worldwide sees your plugin automatically inside Settings -> Plugin store** when they click **Refresh online catalog**.
