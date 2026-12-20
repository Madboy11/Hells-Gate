# Accessibility Statement

**Hell'sGate** (`hellsgate`) is committed to making both the local web dashboard (`127.0.0.1:8765`) and CLI usable across keyboard, screen-reader, and responsive touch workflows. We target **WCAG 2.1 Level AA** as our ongoing design baseline.

## What Is Implemented Today

- **Keyboard Navigation & Focus Visibility:**
  - Skip-to-content link (`.skip-link` → `#main-content`) at the top of the document.
  - Visible `:focus-visible` focus rings across buttons, inputs, selects, textareas, links, and `[tabindex]` elements.
  - Keyboard shortcuts: `/` focuses Study Hub or Command search, `Esc` dismisses modals/gate veil/fullscreen views or returns from package details, and `Ctrl+Alt+Shift+G` (Windows) / `Alt+Space` (Linux Hyprland) toggles the standalone window.
- **Semantic Structure & Forms:**
  - Semantic `<nav>`, `<main>`, `<button>`, and `<label for="...">` form bindings across all 8 dashboard rooms and modals.
  - Tabular numerals (`tabular-nums`) for timers, counts, and progress metrics.
- **Contrast, Motion & Touch Targets:**
  - High-contrast Basalt (`#0C0B0B` / `#121010`) & Chalk Bone (`#EFEAE4`) palette, with `desktop-accent-theme` enforcing `>= 4.5:1` / `>= 7.0:1` WCAG contrast clamping when syncing OS accents.
  - `@media (prefers-reduced-motion: reduce)` support for animations and the cold-launch gate reveal (which can also be turned off in **Settings**).
  - Minimum `44px` hit targets on mobile viewports (`390px`) with zero horizontal overflow.

## Supported Environments

- **Web Dashboard:** Chromium-based browsers (Brave, Google Chrome, Chromium, Microsoft Edge) in `--app=` mode, plus standard Firefox/Safari browsers.
- **CLI:** Full plain-text and `--json` output across Linux, macOS, and Windows terminals (`wt.exe`, PowerShell, CMD, `kitty`, `alacritty`, Terminal.app, iTerm2).

## Known Limitations

- **Knowledge & Agent Graph (`#vaults`):** Rendered on an HTML `<canvas>` element; all underlying notes, tasks, and agent states remain accessible through the keyboard-navigable **Explorer & Reader** tree and CLI (`hellsgate doctor`, `hellsgate agent list`).
- **Windows Global Shortcut:** Standard `.lnk` hotkeys require `Ctrl` + (`Alt` or `Shift`) + a key; users who prefer a different chord can customize or disable it in **Settings -> Windows global toggle hotkey**.

## Reporting Accessibility Barriers

If you run into any keyboard trap, missing ARIA label, low-contrast state, or assistive-technology issue:

1. Open an issue at [`github.com/Madboy11/Hells-Gate/issues/new/choose`](https://github.com/Madboy11/Hells-Gate/issues/new/choose) and apply the **`accessibility`** label (include your OS, browser/screen reader, and the dashboard tab or CLI command).
2. Or ask in [Discord (`discord.gg/Rteh3WXXph`)](https://discord.gg/Rteh3WXXph) or [GitHub Discussions](https://github.com/Madboy11/Hells-Gate/discussions).
