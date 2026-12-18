# Community Plugins Directory

Curated starter and community extensions listed inside Hell'sGate's official Store registry ([`registry/community-plugins.json`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json)). Every pack passes AST security scanning, executes strictly inside an isolated `python -I` subprocess, and stays paused until you pin its SHA-256 trust digest in **Plugins & Store** (`#plugins`) or via `hellsgate plugin enable`.

Browse or search all packs interactively in the in-app **Plugins & Store** tab (`#plugins`) or on the [Project Website](https://madboy11.github.io/Hells-Gate/).

---

## All 5 Curated Store Packs

| Plugin ID | Category | Author | Permissions | What It Adds |
|---|---|---|---|---|
| `desktop-accent-theme` | Appearance & Themes | `Hell'sGate Community` | `ui:theme`, `ui:widget` | Mirrors Linux (`GTK 4`, `Matugen`, `GTK 3`, `Waybar`, `Hyprland`, `Pywal`, `GNOME gsettings`), macOS (`AppleAccentColor`), or Windows (`DWM`) accents + WCAG-clamped dark surfaces & Overview swatch card |
| `hyprland-wayland-pack` | Desktop & Wayland | `Hell'sGate Community` | `commands:contribute`, `ui:widget` | `hyprctl` monitors/clients dump, XDG Desktop Portal Hyprland restart, PipeWire/WirePlumber audio recovery & live Wayland status widget |
| `docker-ops-pack` | Containers | `Hell'sGate Community` | `commands:contribute`, `ui:widget` | Compact `docker ps` table, `docker compose logs -f --tail=120`, safe system/container/builder prune & Docker readiness card |
| `git-worktree-flow` | Git & VCS | `Hell'sGate Community` | `commands:contribute`, `ui:widget` | Parallel `git worktree` creation for concurrent agents, `git reflog` recovery, `gh pr checkout && gh pr checks` & branch hygiene widget |
| `hello-hellgate-plugin` | Starter & SDK | `MadBoy11` | `commands:contribute`, `ui:widget` | Official SDK v1 starter example demonstrating declarative `ui:widget` stats/items and cross-OS `commands.json` |

---

## Detailed Pack Guides

### 1. `desktop-accent-theme` (`v0.2.0`) — Desktop Accent Theme (`ui:theme`, `ui:widget`)
Synchronizes Hell'sGate's Threshold Ember accent, Basalt surfaces, and card borders to match your desktop environment automatically while safeguarding monotonic dark-mode readability and contrast ratios:

- **Supported Desktop Sources:**
  - **Linux:** Compares mtime cleanly across `~/.config/gtk-4.0/gtk.css` and `~/.cache/ryoku/colors.json` / `~/.config/matugen/colors.json`, then falls back across `~/.config/matugen/generated/obsidian.css`, `~/.config/gtk-3.0/gtk.css`, `~/.config/waybar/{colors,style}.css` (`@import` resolved), `~/.config/kdeglobals` / `kdeglobals-colors.conf`, `~/.config/hypr/{colors,palette,theme}.conf` & `hypr-colors.lua`, terminal palettes (`kitty`, `ghostty`), `~/.cache/wal/colors.json`, or GNOME `gsettings accent-color`.
  - **macOS:** Reads `defaults read -g AppleAccentColor` (`Graphite`–`Pink`), `AppleHighlightColor`, or Default Blue fallback.
  - **Windows:** Reads `HKCU\Software\Microsoft\Windows\DWM` (`AccentColor` / `ColorizationColor`) and `Explorer\Accent` (`AccentColorMenu`) via stdlib `winreg`.
- **Monotonic WCAG Contrast & Auto Resync:** Enforces `lum(--text) > lum(--text-2) > lum(--muted) >= 4.5:1`, harmonizes `--border` & `--border-strong`, keeps dark backgrounds clamped (`Y <= 0.08`), auto-refreshes on window focus (`Resync desktop`), and supports one-click **Update** in Plugin Store when new versions ship.
- **Two Sync Modes (`#plugins` -> Desktop Accent Theme card or `POST /api/plugins/theme-mode`):**
  - **Full desktop surfaces (`full`):** Mirrors your accent plus dark-clamped `--bg-deep`..`--surface-3`, `--border`..`--border-strong`, and `--text`..`--muted` tokens.
  - **Accent highlight only (`accent`):** Applies only the `5` accent tokens (`--accent`, `--accent-ink`, `--accent-text`, `--accent-soft`, `--border-accent`), preserving Hell'sGate's Basalt `#0c0b0b`/`#121010` surfaces.

### 2. `hyprland-wayland-pack` — Hyprland & Wayland Rice Kit (`commands:contribute`, `ui:widget`)
- **Contributed Commands (`3`):** `hyprctl monitors all && hyprctl clients -j | head -n 60`, `systemctl --user restart xdg-desktop-portal-hyprland xdg-desktop-portal`, and cross-OS audio recovery (`systemctl --user restart wireplumber pipewire pipewire-pulse` / macOS `coreaudiod` / Windows `Audiosrv`).
- **Overview Widget:** Live Wayland/Hyprland diagnostic card with instant copyable commands.

### 3. `docker-ops-pack` — Docker & Compose Ops Pack (`commands:contribute`, `ui:widget`)
- **Contributed Commands (`3`):** Clean `docker ps --format 'table ...'` table, `docker compose logs -f --tail=120`, and safe `docker system df && docker container prune && docker builder prune` cleanup (preserving named volumes).
- **Overview Widget:** Container and disk inspection quick-actions card.

### 4. `git-worktree-flow` — Git Worktree & PR Flow (`commands:contribute`, `ui:widget`)
- **Contributed Commands (`3`):** Isolated sibling `git worktree add ../wt-feature -b feat/my-change main` for concurrent AI agents, `git reflog -n 20 --date=iso` rescue, and `gh pr checkout <number> && gh pr checks`.
- **Overview Widget:** Branch hygiene and parallel worktree summary card.

### 5. `hello-hellgate-plugin` — Hello Hell'sGate (`commands:contribute`, `ui:widget`)
- Official reference implementation located in [`examples/hello-hellgate-plugin/`](https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin) demonstrating `hellgate-plugin.json`, `commands.json`, `plugin.py`, and `test_plugin.py`.

---

## Quick Install Commands

```bash
# 1. Install Desktop Accent Theme and trust-pin its SHA-256 hash
hellsgate plugin install desktop-accent-theme
hellsgate plugin enable desktop-accent-theme

# 2. Install any other curated Store pack
hellsgate plugin install docker-ops-pack
hellsgate plugin enable docker-ops-pack

# 3. Install directly from a third-party developer's GitHub repository
hellsgate plugin install <github-owner>/<plugin-repo>
hellsgate plugin list
```

Want to publish your own extension here and inside the in-app **Plugins & Store** tab? Follow [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution).
