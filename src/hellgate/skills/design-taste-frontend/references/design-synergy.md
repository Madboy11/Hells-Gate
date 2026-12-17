# Companion Design Skills & Runtime Integration

Coordinate `design-taste-frontend` (`tasteskill 2.5`) with the rest of your installed design suite so each task uses the sharpest workflow instead of forcing a single template.

## 1. Mode Router

| Surface / Request | Lead Skill | Supporting Skills & Tools |
|---|---|---|
| Marketing site, product page, studio/agency portfolio, game launch page, cafe/hotel/shop site from scratch | **`design-taste-frontend`** (`start.mjs`, `deal.mjs`, `moments.mjs`, `gate.mjs`) | **`logo-design`** when brand needs a geometric SVG mark/favicon first (`export_variants.py --web-icons` -> feed hexes into `start.mjs brand`) |
| Existing dashboard, web app, SaaS workspace, or dense control tool (React, Tailwind, vanilla HTML/CSS/JS) | **`unslop`** (9-pass surgical refactor: Spacing -> Color -> Icons -> Copy -> Type -> Layout -> Details -> Visuals -> Motion; preserve existing product architecture & CC-BY-4.0 credit) | **`design-taste-frontend`** verification (`copy-lint.mjs`, `perf.mjs`, headless screenshot inspection) + **`logo-design`** for sidebar mark & `favicon.svg` |
| Brand identity, logotype, monogram, emblem, app icon, favicon kit, or brand guidelines | **`logo-design`** (`svg_audit.py`, `render_png.py`, `preview_sheet.py`, `concept_sheet.py`, `export_variants.py`) | Hand off locked brand HEX (`#bg`, `#ink`, `#accent`) directly into **`design-taste-frontend`** (`start.mjs brand`) or **`unslop`** CSS tokens |
| Game HUD, pause/settings menu, controller/gamepad navigation, safe-area or ultrawide scaling | **`game-ui-ux`** (anchors, event-driven state, focus stack, 1280x720 / 2560x1080 / 1080x2340 sweep) | **`unslop`** for surface restraint; engine UI skill (`godot-ui-control`, `roblox-ui`, etc.) |

## 2. Integrated Logo -> Web Handoff

Avoid placeholder circle/letter SVG stubs in `wordmark|initial|arc|ring|stack|dots`:
1. Construct the `256x256` mark via `logo-design` (`references/svg-construction.md`, `svg_audit.py`, `render_png.py`).
2. Generate favicon + web manifest assets with `python3 ~/.agents/skills/logo-design/scripts/export_variants.py <mark.svg> --web-icons ...`.
3. Pass the locked brand colours directly to `design-taste-frontend` (`node <skill>/scripts/start.mjs brand --bg "#..." --ink "#..." --accent "#..." ...`) or into your app's CSS root tokens (`unslop`).

## 3. Existing App & Dashboard Hybrid Audit (`unslop` + `taste-skill`)

When polishing an existing interactive app or dashboard (`Hell'sGate`, admin panels, developer workspaces):
- **Do not flatten the app into a marketing landing page** or discard working routes/components for `starter.html`.
- Run **`unslop`'s 9 passes** to align spacing on a 4px grid, quiet neutral surfaces, one deliberate accent, tabular-nums alignment, and non-overflowing panels (`overflow-wrap: anywhere` / constrained tables).
- Run static linting (`node <skill>/scripts/copy-lint.mjs <entry.html>`), JS syntax checks (`node --check`), and multi-width headless screenshots (`1440x900` + `390x844`) to catch visual regressions before finishing.

## 4. Browser Compatibility & Pitfalls (Linux / Brave)

- **Headless browser detection in kit scripts:** `shoot.mjs`, `perf.mjs`, `moments.mjs`, `consistency.mjs`, and `assets/layout/check.mjs` look for `CHROME_PATH` (defaulting to `/usr/bin/google-chrome` / `/usr/bin/chromium`), while `effects.mjs` checks `CHROME`.
- On hosts where **Brave** (`/usr/bin/brave`) is the installed Chromium binary (e.g., Arch Linux setups without `google-chrome`), prefix kit runs cleanly without modifying the kit files:
  ```bash
  CHROME_PATH=/usr/bin/brave CHROME=/usr/bin/brave node <skill>/scripts/gate.mjs index.html
  ```
- **Local HTML module loading:** Always serve local pages over `http://127.0.0.1:<port>` (never `file://`), and keep `--profile` inside `/tmp/` or `.taste-skill/chrome-*` (never `../`).
