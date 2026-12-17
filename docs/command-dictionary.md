# Cross-OS Command Dictionary

The **Command Dictionary** (`#commands`, [`src/hellgate/commands.py`](../src/hellgate/commands.py), `hellgate cmd`) provides instant lookup across **Linux**, **macOS**, **Windows PowerShell**, and **Windows CMD** side-by-side — plus risk warnings, Stars/Favorites, custom snippets, and Community Plugin command packs.

<img src="media/commands-dict.png" alt="Hell'sGate Cross-OS Command Dictionary comparing Linux, macOS, PowerShell, and Windows CMD" width="100%" />

---

## 1. Built-In Coverage (58 Recipes Across 16 Categories)

Loaded cleanly from package data ([`src/hellgate/data/commands_dictionary.json`](../src/hellgate/data/commands_dictionary.json)):

| Category | Covers |
|---|---|
| `Files & Navigation` | Listing, permissions trees, recursive search, size totals, symlinks |
| `Text, Search & Diff` | `rg`/`grep`/`Select-String`, streaming tails, diffs, structured extraction |
| `Permissions & Ownership` | `chmod`, `chown`, ACLs, executable bits across POSIX & `icacls` |
| `Processes & Services` | Top CPU/memory tasks, killing PIDs cleanly, systemd / launchctl / Services |
| `Networking, Ports & DNS` | Listening sockets (`ss`/`lsof`/`Get-NetTCPConnection`), DNS lookup, HTTP probes |
| `Disk, Storage & Mounts` | Filesystem capacity (`df`), largest directories, SMART/block devices |
| `Archives & Sync` | `.tar.gz`/`.zip`, `rsync`/`robocopy` mirror verification |
| `Package Managers` | `pacman`, `apt`, `brew`, `winget`, `uv`, `npm` |
| `Git & GitHub CLI` | Branch worktrees, bisect, clean rebase, `gh pr` / `gh run` checks |
| `Containers & Virtualization` | Docker/Podman logs, cleanup, inspect, buildx |
| `SSH, Keys & Tunnels` | Ed25519 keygen, local/SOCKS port forwarding, agent forwarding |
| `System Info & Logs` | OS hardware/kernel info, `journalctl` / `log show` / Event Log |
| `Environment & Shells` | `PATH` inspection, shell profile debugging, env expansion |
| `Scheduling & Startup` | `crontab` / `systemd --user` timers / `schtasks` |
| `Security, TLS & Checksums` | SHA-256 verification, OpenSSL cert expiry checks, loopback audits |
| `Python, Dev & AI CLIs` | Virtualenvs, `uv`, `pytest`, `ruff`, `agy` / `opencode` checks |

---

## 2. Filtering, Risk Tags & Flag Notes

- **OS Shell Filter:** Switch cleanly between `All OS`, `Linux`, `macOS`, `PowerShell`, and `Win CMD`. Selecting your current OS highlights its command row with a subtle ember indicator.
- **Category & Search:** Click any category chip or press `/` anywhere on the tab to fuzzy-search command titles, descriptions, flags, and tags.
- **Risk Badges (`VALID_RISKS`):**
  - `safe` — Read-only inspection or non-destructive local checks.
  - `elevated` — Modifies services, installs packages, or requires elevated/sudo rights.
  - `destructive` — Deletes/overwrites files or terminates processes — double-check flags before executing.
- **Per-Flag Explanations:** Every built-in recipe lists concise parameter pills (`-lah`, `-Force`, `/A`, etc.) right underneath so you understand every switch before clicking **Copy**.

---

## 3. Favorites, Custom Snippets & Plugin Command Packs

- **Starred Only / Favorites (`POST /api/commands/favorite`):** Star high-frequency recipes into SQLite (`command_favorites`) and filter to **Starred only**.
- **Add Custom Command (`POST /api/commands`):** Save your own personal cross-OS commands (`custom_commands` table) with title, category, description, risk level, tags, and commands for Linux/macOS/PowerShell/CMD. Delete custom items cleanly via `POST /api/commands/delete`.
- **Community Plugin Packs:** Verified enabled plugins declaring `"permissions": ["commands:contribute"]` contribute their entries alongside built-in recipes (tagged with the source plugin badge). See [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md).

---

## 4. Searching from the Terminal (`hellgate cmd`)

```bash
hellgate cmd "listening port"
hellgate cmd archive --os linux
hellgate cmd firewall --os windowsPs
hellgate cmd git --cat "Git & GitHub CLI" --json
```
