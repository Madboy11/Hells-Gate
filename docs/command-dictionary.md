# Cross-OS Command Dictionary

The **Command & Package Directory** (`#commands`, [`src/hellgate/commands.py`](../src/hellgate/commands.py), `hellgate cmd`) provides instant lookup across **88+ cross-OS shell commands** (`Linux`, `macOS`, `Windows PowerShell`, `Windows CMD`) **and 33 clickable Package & Tool Playbooks** — covering complete install-to-uninstall workflows for Linux newcomers and developers alike.

<table>
  <tr>
    <td width="50%"><img src="media/commands-dict.png" alt="Hell'sGate Cross-OS Command Dictionary comparing Linux, macOS, PowerShell, and Windows CMD" width="100%" /><br /><sub><b>OS Commands.</b> Expandable examples, tips, risk flags &amp; cross-OS copy.</sub></td>
    <td width="50%"><img src="media/commands-packages.png" alt="Hell'sGate Packages and Tool Suites Playbook grid" width="100%" /><br /><sub><b>Packages &amp; Tools.</b> Click any package to view Install, Setup, Daily, Debug &amp; Uninstall stages.</sub></td>
  </tr>
</table>

---

## 1. Two Browsing Modes: All Commands vs Packages & Tools

- **Commands (`88+` entries across `18` categories):** Search across **Linux Essentials & Beginners** (`pwd`, `cd`, `ln -s`, `cat`/`less`, `rm`/Trash, `tee`, `watch`, `history`), **Permissions**, **System Info & Logs** (`lscpu`, `free`, `dmesg`, `zram`), **Desktop & Wayland Rice** (`hyprctl`, `niri`, `matugen`, `grim`/`slurp`, `wl-copy`, `fc-cache`), **Package Managers**, **Networking**, **Git**, **Containers**, **SSH**, and **Security**. Click **`Examples & tips`** on any card to expand practical examples and jump straight to its related package playbook.
- **Packages & Tools (`33` interactive multi-stage playbooks):** Switch cleanly to **Packages & tools** (`packages_directory.json`) and click any package card (`pacman`, `yay`/`paru`, `apt`, `dnf`, `flatpak`, `systemd`, `hyprland`, `niri`, `kitty`, `git`, `gh`, `docker`, `podman`, `tmux`, `openssh`, `ufw`, `nmcli`, `btrfs`/`snapper`, `pipewire`, `ffmpeg`, `yt-dlp`, `rsync`, `ripgrep`/`fd`, `jq`, `uv`, `nodejs`/`npm`, `neovim`, `nginx`, `tailscale`, `openssl`/`gpg`, `lsblk`/`smartctl`, `cron`/timers, `grub`/`limine`) to open its complete **Install -> Setup -> Daily Usage -> Debug & Logs -> Clean & Uninstall** modal.

| Category | Covers |
|---|---|
| `Linux Essentials & Beginners` | Navigation (`cd`, `pwd`, `realpath`), symlinks (`ln -s`), paging (`cat`/`less`), safe delete (`gio trash`), `tee`/`watch`, command recall (`Ctrl+R`, `history`) |
| `Package Managers & AUR` | End-to-end `pacman`, `yay`/`paru`, `apt`, `dnf`, `flatpak` playbooks (sync, inspect, orphans, clean cache, purge) |
| `Desktop & Wayland Rice` | `hyprctl` live diagnostics, `niri`, `matugen` palettes, `kitty`, `grim`/`slurp`, `wl-copy`, `xdg-mime`, `fc-cache` |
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

# List all 33 Package & Tool Playbooks cleanly
hellgate cmd --packages

# Print the full Install -> Usage -> Debug -> Clean -> Uninstall handbook for a package
hellgate cmd --pkg pacman
hellgate cmd --pkg hyprland
```
