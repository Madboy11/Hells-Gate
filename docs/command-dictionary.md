# Command & Terminal Help Center

The **Command & Terminal Help Center** (`#commands`, [`src/hellgate/commands.py`](../src/hellgate/commands.py), `hellsgate cmd`) provides OS-aware lookup across **276 everyday & sysadmin shell commands** (`272` Linux, `236` macOS, `213` Windows PowerShell, `174` Windows CMD across `18` categories) **and 144 clickable Package, CLI Utility & Desktop App Playbooks** (`1,076` lifecycle steps across `9` categories) — defaulting strictly to your detected host OS (`--os auto`) to eliminate cross-platform clutter.

<table>
  <tr>
    <td width="50%"><img src="media/commands-dict.png" alt="Hell'sGate Command & Terminal Help Center showing single-OS Linux everyday commands and Switch OS selector" width="100%" /><br /><sub><b>OS-Filtered Commands.</b> Defaults to detected host OS with Switch OS dropdown, examples, tips, risk tags &amp; 1-click copy.</sub></td>
    <td width="50%"><img src="media/commands-packages.png" alt="Hell'sGate Packages and Tools catalog showing inline quick-install expansion and Desktop Apps" width="100%" /><br /><sub><b>Packages &amp; Apps.</b> Inline quick-install drawer + dedicated Package Detail Page across Install, Setup, Daily, Debug, Clean &amp; Uninstall.</sub></td>
  </tr>
</table>

---

## 1. Two Browsing Modes: Commands vs Packages & Tools

- **Commands (`276` entries across `18` categories):** Search across everyday shell essentials (`pwd`, `cd`, `ls`, `cp`, `mv`, `rm`, `mkdir`, `touch`, `ln -s`, `cat`/`head`/`tail`/`less`, `wc`, `sort`, `uniq`, `cut`, `tr`, `awk`, `sed`, `diff`, `tee`, `xargs`, `find`, `which`, `history`, `alias`, `export`, `env`), hardware & storage (`uptime`, `free`, `df`, `du`, `lsblk`, `blkid`, `uname`, `lscpu`, `lsusb`, `lspci`), permissions (`chmod`, `chown`), processes & services (`ps`, `pgrep`, `pkill`, `kill`, `nohup`, `jobs`, `lsof`, `systemctl`, `journalctl`), networking (`ss`, `ip`, `ping`, `dig`, `curl`, `wget`, `scp`, `rsync`), archives (`tar`, `zip`, `unzip`, `sha256sum`), Wayland rice (`hyprctl`, `niri`, `matugen`, `grim`/`slurp`, `wl-copy`), and dev CLIs (`git`, `gh`, `uv`). Click **`Examples & tips`** on any card to expand practical examples and jump straight to its related package page.
- **Packages & Tools (`144` multi-stage playbooks across `9` categories):** Switch cleanly to **Packages & tools** (`packages_directory.json`) to browse system suites, CLI diagnostic tools (`usbutils` / `lsusb`, `pciutils` / `lspci`, `lshw`, `dmidecode`, `lm_sensors`, `smartmontools`, `nvme-cli`, `lsof`, `strace`, `iotop`), Wayland utilities, dev runtimes, package managers, and **`18` major desktop apps** (`Firefox`, `Brave Browser`, `Chromium`, `Visual Studio Code`, `Zed`, `Obsidian`, `VLC Media Player`, `mpv`, `OBS Studio`, `GIMP`, `Krita`, `Inkscape`, `Blender`, `LibreOffice`, `Thunderbird`, `Bitwarden`, `KeePassXC`, `Discord / Vesktop`).

### Command Categories (`18`)
| Category | Covers |
|---|---|
| `Files & Navigation` | Directory listing, recursive copy/move/remove, symlinks, `realpath`, tree views |
| `Text, Search & Diff` | `rg`/`grep`, `fd`/`find`, `awk`, `sed`, `cut`, `tr`, `sort`, `uniq`, `wc`, `diff`, streaming tails |
| `Permissions & Ownership` | `chmod`, `chown`, `chgrp`, ACLs, executable bits, Windows `icacls` |
| `Processes & Services` | `ps`, `pgrep`, `pkill`, `kill`, `nohup`, `jobs`, `lsof`, `systemctl`, `launchctl`, Services |
| `Networking, Ports & DNS` | Listening sockets (`ss`/`lsof`/`Get-NetTCPConnection`), `ip`, `ping`, `dig`, `curl`, `wget` |
| `Disk, Storage & Mounts` | `df`, `du`, `lsblk`, `blkid`, `mount`, `findmnt`, SMART/NVMe disk inspection |
| `Archives & Sync` | `.tar.gz`, `.tar.zst`, `.zip`/`unzip`, `rsync`/`robocopy` mirror verification |
| `Package Managers` | `pacman`, `yay`/`paru`, `flatpak`, `apt`, `dnf`, `brew`, `winget`, `uv`, `npm` |
| `Git & GitHub CLI` | Branch worktrees, bisect, rebase, `git status`/`log`/`diff`, `gh pr`/`run` checks |
| `Containers & Virtualization` | Docker/Podman logs, cleanup, inspect, Compose/buildx |
| `SSH, Keys & Tunnels` | Ed25519 keygen, local/SOCKS port forwarding, `ssh-agent` |
| `System Info & Logs` | `uname`, `lscpu`, `lsusb`, `lspci`, `free`, `uptime`, `dmesg`, `journalctl` / Event Log |
| `Environment & Shells` | `PATH` inspection, `which`/`command -v`, `export`, `alias`, `history`, shell debugging |
| `Scheduling & Startup` | `crontab`, `systemd --user` timers, `schtasks` |
| `Security, TLS & Checksums` | `sha256sum`, OpenSSL cert expiry checks, `gpg`, loopback audits |
| `Python, Dev & AI CLIs` | Virtualenvs, `uv`, `pytest`, `ruff`, `agy` / `opencode` checks |
| `Linux Essentials & Beginners` | Safe deletion (`gio trash`), paging (`cat`/`less`), `tee`, `watch`, `Ctrl+R` recall |
| `Desktop & Wayland Rice` | `hyprctl` live diagnostics, `niri`, `matugen` palettes, `kitty`, `grim`/`slurp`, `wl-copy`, `fc-cache` |

### Package & App Categories (`9` categories · `144` playbooks)
| Category | Count | Highlights |
|---|---|---|
| `Hardware & Diagnostics` | 12 | `usbutils` (`lsusb`), `pciutils` (`lspci`), `lshw`, `dmidecode`, `lm_sensors`, `smartmontools`, `nvme-cli`, `hdparm`, `ethtool`, `util-linux`, `powertop`, Bootloaders |
| `Processes & Monitoring` | 13 | `systemd`, `cron & systemd Timers`, `procps-ng`, `psmisc`, `sysstat`, `lsof`, `strace`, `iotop`, `htop`, `btop`, `fastfetch`, `tealdeer`, `man-db` |
| `Storage & Sync` | 11 | `ncdu`, `duf`, `dust`, `parted / GParted`, `e2fsprogs`, `dosfstools`, `btrfs-progs & snapper`, `cryptsetup`, `rsync`, `rclone`, `aria2` |
| `Networking & Security` | 24 | `iproute2`, `iputils`, `bind` (`dig`), `traceroute`, `mtr`, `nmap`, `tcpdump`, `Wireshark`, `socat`, `netcat`, `whois`, `curl`, `wget`, `openssh`, `OpenSSL & GnuPG`, `tailscale`, `wireguard-tools`, `ufw`, `firewalld`, `fail2ban`, `certbot`, `nmcli`, `bluez`, `bandwhich` |
| `Package Managers & Stores` | 9 | `pacman`, `yay / paru (AUR)`, `flatpak`, `apt`, `dnf`, `Homebrew (brew)`, `winget`, `Nix`, `snapd` |
| `Terminals, Shells & Editors` | 13 | `Neovim`, `Vim`, `Nano`, `Emacs`, `kitty`, `Ghostty`, `Alacritty`, `WezTerm`, `Zsh + Starship`, `Fish`, `Bash`, `tmux`, `GNU Screen` |
| `Desktop & Wayland Rice` | 11 | `Hyprland`, `niri`, `Waybar`, `Rofi / Wofi / Fuzzel`, `PipeWire & WirePlumber`, `Dunst / SwayNC`, `swww / awww`, `grim + slurp`, `wl-clipboard + cliphist`, `hyprlock + hypridle`, `SDDM / Greetd` |
| `Dev Tools & Runtimes` | 33 | `git`, `gh`, `lazygit`, `git-delta`, `Python`, `uv`, `Node.js`, `Rust / rustup`, `Go`, `GCC / Clang`, `CMake`, `GDB`, `docker`, `podman`, `kubectl`, `k9s`, `SQLite3`, `PostgreSQL`, `Redis / Valkey`, `nginx`, `Caddy`, `ripgrep & fd`, `fzf`, `bat`, `eza`, `zoxide`, `jq`, `yq`, `7zip & zstd`, `ffmpeg`, `ImageMagick`, `yt-dlp`, `Hugo` |
| `Desktop Apps` | 18 | `Firefox`, `Brave Browser`, `Chromium`, `Visual Studio Code`, `Zed`, `Obsidian`, `VLC Media Player`, `mpv`, `OBS Studio`, `GIMP`, `Krita`, `Inkscape`, `Blender`, `LibreOffice`, `Thunderbird`, `Bitwarden`, `KeePassXC`, `Discord / Vesktop` |

---

## 2. OS-Detected Filtering, Dual Package UX & Relevance Ranking

- **OS-Detected Default (`#cmd-os-select`):** Automatically detects the running host OS (`linux`, `macos`, or `windowsPs`) and displays **only** commands supported on that OS by default (suppressing unsupported comment placeholders). Use the compact **`Target operating system`** dropdown (`Host OS: Linux (detected)`, `Linux`, `macOS`, `Win PowerShell`, `Win CMD`, or `Compare all OS`) whenever you need cross-OS comparison.
- **Inline Package Quick-Install Drawer:** Clicking any package card toggles an accessible inline drawer (`.pkg-inline-drawer`) showing the host-relevant install command (`arch`, `aur`, `debian`, `fedora`, `flatpak`, `macos`, `windows`) with 1-click **Copy**, a primary `Daily` / `Setup` / `Debug` command, **`Star`** toggle, and **`Open package page ->`**.
- **Dedicated Package Detail Page (`#pkg-detail-page`):** Clicking **`Open package page ->`** (or a command's `pkgRef` link) transitions into a full-width package page with **`<- Back to all packages`** (`Esc` shortcut restores card focus), **`Star`**, binary PATH status pill (`Installed (<bin>)` / `Not on host PATH`), OS **Quick install** matrix (with **`Show all OSes`** / **`Active OS only`** toggle), interactive lifecycle stage tabs (**`All stages`** | **`Install`** | **`Setup`** | **`Daily`** | **`Debug`** | **`Clean`** | **`Uninstall`**), copyable **Config paths**, **Beginner notes & pitfalls**, and OS-filtered **Related commands**.
- **Exact Binary & Relevance Search + `Installed on PC`:** Pressing `/` searches command titles, binaries, flags, and tags with exact-match boosting (`lsusb` surfaces `sys-lsusb` and `usbutils` first). In **Packages & tools** mode, click **`Installed on PC`** to filter down to binaries detected on your `PATH`.
- **Risk Badges (`VALID_RISKS`):**
  - `safe` — Read-only inspection or non-destructive local checks.
  - `elevated` — Modifies services, installs packages, or requires elevated/sudo rights.
  - `destructive` — Deletes/overwrites files or terminates processes — double-check flags before executing.

---

## 3. Favorites, Custom Snippets & Plugin Command Packs

- **Starred Only / Favorites (`POST /api/commands/favorite`):** Star high-frequency commands or packages into SQLite (`command_favorites`) and filter to **`Starred only`**.
- **Add Custom Command (`POST /api/commands`):** Save your own personal cross-OS commands (`custom_commands` table) with title, category, description, risk level, tags, and commands for Linux/macOS/PowerShell/CMD. Delete custom items cleanly via `POST /api/commands/delete`.
- **Community Plugin Packs:** Verified enabled plugins declaring `"permissions": ["commands:contribute"]` contribute their entries alongside built-in recipes (tagged with the source plugin badge). See [`docs/PLUGIN_SDK.md`](PLUGIN_SDK.md).

---

## 4. Searching from the Terminal (`hellsgate cmd`)

```bash
# Default: filters automatically to your detected host OS (--os auto)
hellsgate cmd "listening port"
hellsgate cmd lsusb

# Override OS filter explicitly
hellsgate cmd archive --os linux
hellsgate cmd firewall --os windowsPs
hellsgate cmd tar --os all
hellsgate cmd git --cat "Git & GitHub CLI" --json

# List all 144 Package & App Playbooks cleanly (with host PATH detection)
hellsgate cmd --packages
hellsgate cmd --packages lsusb

# Print the full Install -> Setup -> Daily -> Debug -> Clean -> Uninstall handbook
# Matches package ID, display name, or binary name (e.g., lsusb -> usbutils)
hellsgate cmd --pkg lsusb
hellsgate cmd --pkg usbutils
hellsgate cmd --pkg pacman
hellsgate cmd --pkg firefox
```
