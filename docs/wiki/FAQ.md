# Frequently Asked Questions (FAQ)

Everything new users, power users, and plugin authors ask about **Hell'sGate** (`hellsgate`). For source references on `main`, see [`docs/FAQ.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/FAQ.md).

---

## General & Installation

### Do I need Python, `uv`, or separate commands after installing?
No. The 1-command installers ([Getting Started & Install](https://github.com/Madboy11/Hells-Gate/wiki/Getting-Started-and-Install)) automatically install `uv`, provision managed Python `3.12` (when host Python `< 3.11`), add `PATH`, install `hellsgate`, start the OS background daemon, sync 7 bundled AI skills, and open the dashboard. Even on manual `uv` / `pip` installs, `hellsgate open` and `hellsgate toggle` auto-start the daemon whenever `http://127.0.0.1:8765/api/health` is offline.

### Does Hell'sGate upload my files or API keys, and how does auto crash reporting work?
Private **vault files, prompts, and API keys** never upload automatically — Hell'sGate binds strictly to `127.0.0.1`, stores API keys inside OS keychains (`secret-tool`, macOS Keychain, Windows DPAPI), and enforces `realpath` containment across workspaces. For **crash diagnostics**, Hell'sGate strips usernames, home directories, hostnames, emails, tokens, and API key prefixes (`AIza`, `sk-`, `ghp_`) locally, deduplicates by stack fingerprint, and can **auto-submit 0-PII crash reports** (`autoSubmitCrashReports: true` default, toggleable in **Settings**) automatically in the background via a configured HTTPS relay (`crashRelayUrl`) or authenticated local `gh` CLI (`queued_no_auth` locally if neither is configured).

---

## Plugins, Store & `Hello Hell'sGate` Widget

### What is `Hello Hell'sGate` (`hello-hellgate-plugin`) and is it a desktop widget?
`Hello Hell'sGate` is the **official starter example extension** (`examples/hello-hellgate-plugin/`).
- **Not a desktop overlay:** `ui:widget` renders a declarative stats & command card inside **Hell'sGate -> Overview (`#overview` -> Trusted community plugin widgets)** via DOM `textContent` — never a floating OS desktop or wallpaper widget outside the browser window.
- **`commands:contribute`:** Adds a starter `Quick workspace status check` entry (`git status -sb && df -h .`) to **Commands (`#commands`)** so developers can copy the pattern.
- **Optional to keep enabled:** Disable or remove it anytime inside **Plugins & Store** (`#plugins`), or use it as reference alongside `hellsgate plugin init`.

### Where is the Plugin Store and how do the 5 curated packs work?
Open **Foundry -> Plugins & Store** (`#plugins`) in-app, browse online at **[Community Plugin Store](https://madboy11.github.io/Hells-Gate/#store)**, or read [Community Plugins Directory](https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory):
- **`desktop-accent-theme`** (`ui:theme`, `ui:widget`): Syncs Linux (`GTK 4`, `Matugen`, `GTK 3`, `Waybar`, `Hyprland`, `Pywal`, `GNOME`), macOS (`AppleAccentColor`), or Windows (`DWM`) accents with WCAG AA clamping (`full` vs `accent` mode).
- **`hyprland-wayland-pack`**, **`docker-ops-pack`**, **`git-worktree-flow`**, and **`hello-hellgate-plugin`**: Add cross-OS Command Dictionary playbooks + declarative Overview status cards.

### Why do plugins start disabled and mark themselves `tampered` if edited?
Every external plugin passes AST static auditing (`eval`/`exec`/`shell=True`/secret path blocking), runs in an isolated `python -I` subprocess with zero secret env vars, and pins a SHA-256 hash when enabled. Any unverified file edit sets `trustStatus = tampered` until you run `hellsgate plugin validate` and re-trust it.

---

## Multi-Account Agents, Webapp & Licensing

### Why do `claude` or `codex` show `Not installed on this system`?
Hell'sGate strictly checks live host binaries (`PATH` or custom executable override) rather than faking connections. Install the CLI or point to its binary inside **Agents & Keys (`#agents`)**.

### How do parallel accounts keep skills, MCP tools, and chat history?
Skills and MCP directories are symlinked safely from your primary home directory into isolated profiles (deleting a profile unlinks without traversing shared files). Turn on **`Share main history`** in **Agents & Keys** (`hellsgate agent share-history --enable`) to share main conversations across parallel AGY accounts, and enable **Auto-Failover & Reset Reclaim** (`auto` mode + reclaim Pro/default on reset) to avoid quota stalls.

### How does Hell'sGate prevent Brave `"Can't update Brave"` and restored old webapp windows?
Enabling **Isolated webapp browser profile** in **Settings** (enabled by default) launches `--app=` windows under a dedicated webapp `--user-data-dir`, resets `exit_type: Normal` + `restore_on_startup: 5`, and passes Chromium update/crash bubble suppression flags so old dashboard windows never re-spawn alongside your normal browser restore.

### What license applies to Hell'sGate and how can I contribute?
Released under the **Hell'sGate Source-Available & Attribution License** ([`LICENSE`](https://github.com/Madboy11/Hells-Gate/blob/main/LICENSE)): free for personal, academic, and internal use/modification, while prohibiting rebranding or redistribution without crediting **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`) first. Join development via [`CONTRIBUTING.md`](https://github.com/Madboy11/Hells-Gate/blob/main/CONTRIBUTING.md) and [Community & Discord Setup](https://github.com/Madboy11/Hells-Gate/wiki/Community-and-Discord).
