---
name: hyprland-rice
description: End-to-end Hyprland Wayland ricing, debugging, and customization skill covering both standard `hyprland.conf` and modular Lua configs (such as Ryoku `hyprland.lua` / `user.lua`), live `hyprctl` diagnostics, monitor/VRR/fractional scale rules, animations, blur/border/shadow styling, window rules, XDG portals, GPU env vars, `hyprlock`/`hypridle`, and `matugen` wallpaper color bridges. Activate when configuring, theming, fixing, or ricing Hyprland on Linux.
---

# Hyprland Wayland Ricing & Configuration

Use this skill whenever configuring, theming, debugging, or extending a **Hyprland** Wayland desktop on Arch/CachyOS/Fedora/Linux — both classic `hyprland.conf` setups and modular Lua setups (`hyprland.lua`, `modules/*.lua`, `user.lua`).

---

## 1. Detect Config Flavor First

Before editing anything under `~/.config/hypr/`, inspect what actually drives the session:

```bash
ls -la ~/.config/hypr/
hyprctl version
hyprctl configerrors
```

- **Standard Hyprland (`hyprland.conf`):** Uses `general {}`, `decoration {}`, `animations {}`, `windowrulev2 = ...`, `bind = ...`.
- **Modular Lua Hyprland (e.g. Ryoku `~/.config/hypr/hyprland.lua`):** Calls `require("modules.*")` and `optional("user")` last using the `hl` Lua API (`hl.window_rule(...)`, `hl.bind(...)`, etc.).
  - **Golden Rule:** Never overwrite upstream managed `modules/*.lua` when customizing personal overrides — place personal binds, overrides, and rules in **`~/.config/hypr/user.lua`** (and static display pins in **`~/.config/hypr/monitors_user.lua`**) so desktop updates never clobber your rice!

---

## 2. Live Inspection & Safe Testing (`hyprctl`)

Never guess window classes, monitor connector names, or syntax blindly:

```bash
# 1. Exact monitor connector names, modes, refresh rates & fractional scale
hyprctl monitors all

# 2. Exact window class, initialClass, title & floating state for window rules
hyprctl clients -j
hyprctl activewindow

# 3. Verify keybinds & parser errors immediately after saving
hyprctl configerrors
hyprctl reload

# 4. Test spacing/rounding/blur changes temporarily BEFORE writing to disk
hyprctl keyword general:gaps_in 6
hyprctl keyword general:gaps_out 12
hyprctl keyword decoration:rounding 10
```

---

## 3. Clean Aesthetic & Legibility Rules (`Rice Craft`)

1. **Disciplined Gaps & Radii:** Match outer corner rounding (`rounding`) cleanly with bar/window borders (`gaps_in: 6–12`, `gaps_out: 10–18`, `border_size: 2–3`). Avoid giant blurry gaps on laptop screens that waste 15% of workspace area.
2. **Dynamic Palette Cohesiveness (`matugen`):** Tie `col.active_border`, inactive borders, terminal palettes (`kitty`/`ghostty`), bar highlights (`waybar`/`quickshell`), and GTK themes back to one `matugen` wallpaper source rather than clashing RGB rainbows.
3. **Deliberate Blur Performance:**
   - Enable `blur { enabled = true; size = 6; passes = 2; }` cleanly on transparent terminals/bars, and disable blur/shadow on power-saver/battery or fullscreen games cleanly (`windowrulev2 = noblur, fullscreen:1` or Lua equivalent) to preserve battery and frame pacing.
4. **Crisp Motion Curves (`animations`):** Define snappy asymmetric cubic-bezier curves (`bezier = crisp, 0.16, 1, 0.3, 1`) keeping window open/workspace switch durations between `160ms` and `260ms` — sluggish `600ms+` animations feel laggy day-to-day.

---

## 4. Essential Subsystems Checklist

### Monitors, VRR & HiDPI Fractional Scaling

- Explicitly pin refresh rates and VRR cleanly per output:
  - Conf format: `monitor = DP-1, 2560x1440@165, 0x0, 1` (or `1.25` / `1.5` clean scales).
- For crisp XWayland apps under fractional scaling:
  `xwayland { force_zero_scaling = true }` cleanly prevents blurry legacy Electron/Steam apps.

### XDG Desktop Portals & Environment (`Screen Share / File Pickers / GPU`)

Ensure Wayland session starts cleanly with:
- `xdg-desktop-portal-hyprland` installed alongside `xdg-desktop-portal-gtk`
- Core env vars set once:
  - `XDG_CURRENT_DESKTOP=Hyprland`
  - `XDG_SESSION_TYPE=wayland`
  - `XDG_SESSION_DESKTOP=Hyprland`
  - `QT_QPA_PLATFORM=wayland;xcb`
  - `QT_QPA_PLATFORMTHEME=qt6ct`
  - `ELECTRON_OZONE_PLATFORM_HINT=auto`
- **NVIDIA specifics (when GPU is NVIDIA):** Set `LIBVA_DRIVER_NAME=nvidia`, `__GLX_VENDOR_LIBRARY_NAME=nvidia`, `NVD_BACKEND=direct`, and keep DRM KMS (`nvidia_drm.modeset=1`).

### Useful Window Rules & Scratchpad / Webapp Toggles

Float system modals, file pickers, audio controls, and picture-in-picture cleanly:
- Match `pavucontrol`, `org.gnome.FileRoller`, `xdg-desktop-portal-gtk`, Chromium/Brave `--app=` utility popups.
- Single-instance dashboard toggle pattern (`hellsgate toggle` bound to `ALT, SPACE`): moves matching window to `special:hellsgate` when visible and pulls it back cleanly onto active workspace on repeat press.

---

## 5. Screenshots, Clipboard, Lock & Idle

Standard lean Wayland toolkit:
- **Region capture to clipboard:** `grim -g "$(slurp)" - | wl-copy`
- **Wallpaper daemon:** `swww-daemon` + `swww img <wall> --transition-type grow` (or `hyprpaper`)
- **Color extraction:** `matugen image <wall> -m dark`
- **Idle & Lock:** `hypridle` + `hyprlock` (or `quickshell` lockscreen in integrated shells) with explicit screen-off timers (`dpms off`) so OLED/laptop panels sleep cleanly.

---

## 6. Verification Checklist After Editing Rice Files

1. Run `hyprctl configerrors` — must be **empty**.
2. Open a terminal (`kitty`), browser/webapp, file dialog, and workspace switch — verify zero overlapping shadows, sharp fonts (`fc-list`), working portals (screen share test), and clean focus borders.
3. Keep `user.lua` / personal overrides clean and backed up cleanly in Git or your notes vault.
