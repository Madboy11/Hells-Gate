---
name: linux-wayland-rice
description: End-to-end Linux Wayland desktop ricing skill covering multi-compositor theming (`niri` KDL, Wayfire, Hyprland), status bars (`Waybar`, `Quickshell`), `matugen` wallpaper-to-app color pipelines, terminals (`kitty`, `ghostty`, `alacritty`), GTK/Qt6ct/Obsidian/btop/cava styling, cursors, Nerd Fonts, and non-destructive rice override workflows (including Ryoku `rice.json` / `user_edits`). Activate when ricing terminals, bars, launchers, palettes, or Wayland dotfiles.
---

# Linux Wayland Desktop, Bar & Terminal Ricing

Use this skill whenever building, refining, or troubleshooting cohesive Linux Wayland rices across compositors (**Hyprland**, **niri**, **Wayfire**), status bars (**Waybar**, **Quickshell**), terminals (**kitty**, **ghostty**, **alacritty**, **fish**/**starship**), palettes (**matugen**), or system themes (**GTK3/4**, **Qt6ct**, cursors, fonts).

---

## 1. The Cohesive Rice Architecture

A great Linux rice shares **one visual spine** instead of manually hardcoding mismatched hex codes across 14 dotfiles:

1. **Single Wallpaper -> Palette Generator (`matugen`):** Pick dark/light polarity (`-m dark` / `-m light`), contrast, and scheme (`scheme-tonal-spot`, `scheme-fidelity`, `scheme-monochrome`) from one source image, generating theme includes cleanly into `~/.cache/` or `~/.config/*/colors.*`.
2. **Override Layer Discipline (Never Edit Vendor Files Directly):**
   - Keep generated theme files separate (`current-theme.conf`, `colors.css`, `colors.kdl`, `settings.lua`) from user personal overrides (`user.lua`, `user.kdl`, `custom.css`).
   - On modular systems like **Ryoku**, user overrides live under `~/.config/ryoku/user_edits/` and saved snapshots live cleanly in `~/.config/ryoku/rices/<slug>/rice.json`.
3. **Typography & Icon Cohesiveness:**
   - Standardize **one UI/serif or grotesque sans** (e.g., *Inter*, *Space Grotesk*, *Plus Jakarta Sans*) + **one Nerd Font Mono** (e.g., *JetBrainsMono Nerd Font* / *Maple Mono NF*).
   - Rebuild font cache anytime new fonts land: `fc-cache -fv` and verify via `fc-list : family | sort -u`.

---

## 2. Compositor Quick Checks

### Scrollable-Tiling `niri` (`~/.config/niri/*.kdl`)

- Always validate syntax before reloading:
  ```bash
  niri validate
  niri msg outputs
  niri msg windows
  niri msg action reload-config
  ```
- Structure cleanly via ordered `include "..."` layers in `config.kdl` (`binds.kdl`, `layout.kdl`, `user.kdl` last) so missing optional files degrade cleanly without crashing startup.

### Classic `Waybar` (`~/.config/waybar/{config.jsonc,style.css}`)

- Restart fast during CSS tweaking without dropping windows:
  ```bash
  pkill -SIGUSR2 waybar || (pkill waybar; waybar &)
  ```
- Launch interactively with debug CSS inspector anytime: `GTK_DEBUG=interactive waybar` to inspect box padding, font baselines, and icon widths directly.
- Set `tabular-nums` / fixed `min-width` on clocks, battery, CPU, and workspaces so the bar never shifts horizontally every second!

### `Quickshell` QML Shells (e.g. Ryoku `orpheus`, `qsbar`, `sumi`)

- Always check QML syntax cleanly if `qmllint` is installed, verify there are zero duplicate property declarations on QML components, and test shell updates cleanly in dev mode (`dev-run.sh` / `qs -p ...`) before replacing `~/.config/` permanently.

---

## 3. Terminals, Prompt & TUI Ecosystem Styling

- **kitty (`~/.config/kitty/kitty.conf`):**
  - Import generated colors cleanly: `include current-theme.conf`
  - Enable crisp Ligatures/Nerd glyphs, `confirm_os_window_close 0` (when desired), comfortable `window_padding_width 12 16`, and live reload via `Ctrl+Shift+F5` or `kill -SIGUSR1 $(pidof kitty)`.
- **fish / zsh + `starship` + `fastfetch`:**
  - Keep prompt latency `< 15ms` (avoid synchronous git status / python calls on huge monorepos in prompt hooks).
  - Match `fastfetch` logo/key colors to the active theme palette cleanly (`colors` ANSI 0–15 slots rather than hardcoded neon hexes).
- **Cursor Consistency (`Bibata-Modern-Ice` / `XCURSOR_SIZE`):**
  - Set cursor both in compositor config, `~/.icons/default/index.theme`, GTK3/4 `settings.ini`, and `gsettings set org.gnome.desktop.interface cursor-theme 'Bibata-Modern-Ice'` so Chromium/GTK4/Electron/Qt apps never flip back to huge default black Adwaita cursors!

---

## 4. Matching Hell'sGate to Any Rice

When pairing Hell'sGate (`hellsgate toggle`) cleanly on a riced Linux setup:
- Bind `Alt + Space` cleanly to `~/.local/bin/hellsgate toggle` inside your compositor binds file so the dashboard slides cleanly between active workspace and scratchpad.
- Configure Chromium/Brave `--app=` dark mode flags (`--enable-features=WaylandWindowDecorations --ozone-platform-hint=auto`) so the Split-Portal Foundry UI renders razor-sharp under fractional scaling!

---

## 5. Verification Checklist

1. Verify compositor config cleanly (`hyprctl configerrors` or `niri validate`).
2. Test dark/light polarity contrast across bar, launcher, terminal (`btop`, `nvim`), GTK file dialog (`nautilus`/`xdg-desktop-portal`), and Qt6 (`qt6ct`).
3. Verify zero blurry XWayland windows or mismatched cursor sizes on screen-share / multi-monitor hotplugs.
