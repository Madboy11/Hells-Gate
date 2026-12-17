---
name: design-taste-frontend
description: >-
  tasteskill 2.5.1, the anti-slop frontend skill upgraded with unslop, logo-design, and game-ui-ux
  workflows. Builds company, product, SaaS, gaming, studio, and local-place sites with real UI,
  licensed photography, SVG marks, and automated headless Chromium verification gates, plus hybrid
  routing to unslop for existing dashboards/apps.
hooks:
  Stop:
    - hooks:
        - type: command
          command: 'for f in ${CLAUDE_SKILL_DIR:+"$CLAUDE_SKILL_DIR/scripts/gate.mjs"} ${CLAUDE_PLUGIN_ROOT:+"$CLAUDE_PLUGIN_ROOT/scripts/gate.mjs" "$CLAUDE_PLUGIN_ROOT/skills/taste-skill/scripts/gate.mjs"} ${CLAUDE_PROJECT_DIR:+"$CLAUDE_PROJECT_DIR/.claude/skills/design-taste-frontend/scripts/gate.mjs" "$CLAUDE_PROJECT_DIR/.agents/skills/design-taste-frontend/scripts/gate.mjs"} ${HOME:+"$HOME/.claude/skills/design-taste-frontend/scripts/gate.mjs" "$HOME/.agents/skills/design-taste-frontend/scripts/gate.mjs"}; do if [ -f "$f" ]; then exec node "$f" --hook claude; fi; done; if [ -d .taste-skill ]; then printf "%s gate.mjs not found; CLAUDE_PLUGIN_ROOT=%s CLAUDE_PROJECT_DIR=%s HOME=%s\n" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${CLAUDE_PLUGIN_ROOT-}" "${CLAUDE_PROJECT_DIR-}" "${HOME-}" > .taste-skill/gate-hook-missing.txt 2>/dev/null; fi; for d in .taste-skill */.taste-skill; do if [ -f "$d/build.json" ]; then echo "tasteskill gate: gate.mjs not found (CLAUDE_PLUGIN_ROOT=${CLAUDE_PLUGIN_ROOT-}); the build in $d is not checked" >&2; break; fi; done; exit 0'
          timeout: 600
---

# tasteskill 2.5 (Integrated Design Edition)

Build the website or interface a great product team would ship: plain copy in a voice of its own, real product UI or verified photography, crisp geometry, equal edges, and browser-enforced finish quality.

`<skill>` is the directory containing this `SKILL.md` (`~/.agents/skills/design-taste-frontend` or bundled Hell'sGate skills folder). Requires Node 22+ and Chrome, Edge, Chromium, or Brave (`ffmpeg` optional).

## Companion Design Skills & Mode Router

Route each task to the right lead skill (full guide: `references/design-synergy.md`):

- **Full website from scratch** (company, SaaS/AI/devtool landing, product, gaming, studio, cafe/shop/hotel): run the **`design-taste-frontend`** pipeline below (`deal.mjs`, `start.mjs`, `moments.mjs`, `gate.mjs`).
- **Existing app or dashboard UI polish** (React/Tailwind/vanilla HTML+CSS+JS workspace where routes and widgets already exist): lead with **`unslop`** (`~/.agents/skills/unslop/SKILL.md`, 9 passes in order: Spacing -> Color -> Icons -> Copy -> Type -> Layout -> Details -> Visuals -> Motion) without replacing the app with `starter.html`, then optionally run `copy-lint.mjs` / `perf.mjs` / multi-width browser screenshots.
- **Custom brand mark, emblem, wordmark, or web favicon/app icons**: use **`logo-design`** (`~/.agents/skills/logo-design/SKILL.md`, `svg_audit.py`, `render_png.py`, `export_variants.py --web-icons`), then feed the brand HEX palette directly into `start.mjs brand` or app CSS variables.
- **Game HUDs, overlays, controller focus stacks, safe areas**: pair with **`game-ui-ux`** (`~/.gemini/config/skills/game-ui-ux/SKILL.md`).
- **Brave / non-standard Chromium path:** Kit scripts check `CHROME_PATH` (and `CHROME` in `effects.mjs`). On Arch Linux / systems with Brave instead of `google-chrome`, prefix commands with:
  ```bash
  CHROME_PATH=/usr/bin/brave CHROME=/usr/bin/brave
  ```

## House Rules

These nine win over everything else in marketing/product page builds:

1. **No caption or description under any image, render or visual.** Licence credits go in one footer line.
2. **Every visual renders cleanly (never an empty ground)** at `1440`, `1024`, `768`, and `390`.
3. **One section per screen:** hero alone on first screen; each section 1-2 screens tall at `1440x900` with no next heading peeking in (exception: `photo-chapters`, 3-4 screens).
4. **Equal left and right content edges.**
5. **Measured hover & entrance motion:** linked cards lift `2px`, photos zoom `1.02-1.03` inside clipped frames, buttons step cleanly, hero enters once on load (`data-enter`), 1-2 dealt moments per page (no tilt, carousels, or timed tabs).
6. **Real photographs and custom product visuals** over abstract filler; better grounds, heroes, and typography pairings.
7. **Real brand/tool icons** (`scripts/icons.mjs`) rather than naive placeholders; small structured diagram visuals (`hub`, `lanes`, `pulses`) in technical cards.
8. **Tech-only effects discipline:** shaders, scenes, loops, CSS grounds, and dark tech pages are for `software`, `gaming`, and `tech`; local `place` / non-tech `product` & `service` sites lead with real photographs and flat surfaces.
9. **Sanitized synthetic contacts:** street and district only (no house number, postcode, coordinates, VAT/company numbers, or real phone formats); use `.example` domains until client supplies real details.

## 1. Kind Classification

Write the kind on line 1 of the plan and declare it via `<html data-type>`, `<meta name="page-type">`, `<meta name="site-kind">`, and `<meta name="page-kind" content="place">` for places (`start.mjs` / `moments.mjs` / `consistency.mjs` read these):

| Brief | `page-type` | `site-kind` | `kind` |
|---|---|---|---|
| App, SaaS, AI, developer tool, fintech, software studio | `software` | `software` | `software` |
| Game or game launch site | `software` | `gaming` | `gaming` |
| Hardware or tech device | `product` | `tech` | `tech` |
| Non-tech consumer/industrial product | `product` | `other` | `product` |
| Agency, clinic, law firm, trade service | `service` | `other` | `service` |
| Cafe, bar, bakery, hotel, retail shop, gym, local venue | `place` | `other` | `place` |

"Tech" below means `software`, `gaming`, or `tech`; "other" is `product`, `service`, `place`.

## 2. Page Plan by Kind

Read `references/sections.md` for full deal lists and section ordering:

- **Place:** Lead with photographs (12-20 full page, 8-12 compact); hero photo whenever framed, visit block on screen 2, varied compositions, one large type moment, flat grounds, no effects/diagrams/loops/tabs (`sections.md` §4).
- **Product & Service (`other`):** Show real or searched stand-in photography (`photos.mjs search`), flat grounds + one brand band, still diagram at most, 3D renders only if asked (`assets/objects/product-render`). Whole product at clear scale, fresh angle per section, live swatches toggle real frames, no duplicate facts or photos (`sections.md`, Product).
- **Tech (`software`, `gaming`, `tech`):** Software leads with live HTML product UI (`app-frame`) — never generic dashboard noise; hardware leads with product photography; games lead with full-bleed world key art + headline (`sections.md`, Gaming). Keep `60-80` words/screen outside UI frames (`copy.md`), at most one hero/visual shader effect, 1-2 moments, and <= 4 WebGL contexts (`effects-usage.md`). Reserve clean named slots for missing client media (`sections-library.md`).

## 3. Asset Map

Read the referenced guide before mounting any asset family (`-` means avoid for that kind):

| Need | Assets / Scripts | Software, Gaming | Hardware | Product, Service | Place | Reference |
|---|---|---|---|---|---|---|
| Layout, heroes, height | `system.css`, `assets/layout` | dealt hero | dealt hero | dealt hero | place hero | `layout-v4.md` |
| Section structure | `starter.html` | yes | product plan | yes | place plan | `sections.md`, `sections-library.md` |
| Tokens, grid, controls | `system.css`, `system.js` | yes | yes | yes | place tokens | `system.md` |
| Copy & lint rules | `scripts/copy-lint.mjs` | yes | yes | yes | yes | `copy.md`, `copy-voice.md` |
| Interaction & loops | `assets/motion`, `assets/ui` | yes | yes | entrance/hover | entrance/hover | `motion.md`, `cards.md` |
| Photography | `scripts/photos.mjs` | team / world setting | lead | lead | lead (12-20) | `photos.md` |
| Brand & UI icons | `scripts/icons.mjs`, `logo-design` | yes | yes | used tools | - | `icons.md` |
| Diagrams | `assets/diagrams` | 0-2 pulsing | 0-2 pulsing | 0-1 still | - | `diagrams.md` |
| Backgrounds & shaders | `assets/backgrounds`, `assets/effects` | 0-2 grounds, 1 effect | 0-2 grounds, 1 effect | flat | flat | `backgrounds.md`, `effects-usage.md` |
| Custom fx, objects, moments, scenes | `assets/{components,objects,moments,scenes}` | yes | yes | still/photo/type | still/photo/type | `effects-*.md`, `moments.md`, `scenes.md` |
| Speed budget | `scripts/perf.mjs` | yes | yes | yes | yes | `perf.md` |

## 4. Build & Verify Execution Workflow

Read `copy.md`, `copy-voice.md`, `system.md`, `layout-v4.md`, and `sections.md` before authoring a full marketing site.

0. **Stack:** Static sites copy `<skill>/assets` alongside `assets/starter.html`. Frameworks (`Vite`/`Next`/`Astro`) copy the kit into `public/assets` and target `--start http://localhost:5173/` or `--start dist/index.html --root dist`.
1. **Brief & Arm Gate:** Identify kind, buyer, primary CTA verb+object, real client assets, then arm the finish gate:
   ```bash
   node <skill>/scripts/gate.mjs --start index.html --kind <kind> --category "<what is sold>" --primary "<main action>"
   ```
2. **Copy First:** Draft all text before layout (`copy-voice.md`, `copy-registers.md`, `copy-moves.md`, `copy.md`), marking inferred hours/prices on places `data-assumed`.
3. **Screen Plan:** List line 1 (`kind`), line 2 (dealt aesthetic/palette rationale), and 1 line per section (id, core idea, visual, height `1|2` screens, moment, photos selected via `photos.md`, card recipes via `sections-library.md`).
4. **Deal Deterministically:** Run from the project directory (never guess tokens blindly; avoid violet/lavender):
   ```bash
   node <skill>/assets/layout/deal.mjs --type <page type> --has <photo,ui,film,object,setting> --history .taste-skill/layout-history.json
   node <skill>/scripts/start.mjs deal --page <kind> --trade <trade> --history .taste-skill/history.json
   node <skill>/scripts/start.mjs css --page <kind> --palette <id> --type <id> --radius soft --history .taste-skill/history.json
   # Or lock bespoke brand / logo-design colours instead of css:
   node <skill>/scripts/start.mjs brand --page <kind> --bg "#.." --ink "#.." --accent "#.." [--surface "#.."] [--muted "#.."] --type <id> --radius soft
   node <skill>/scripts/moments.mjs pick --page <kind> --count 1|2 --fits section,statement --photo --history .taste-skill/history.json
   ```
   Pick remaining structure tags (`nav`, `footer`, `close`, `rhythm`, `buttons`, `mark`) per `sections.md` §2-3 and record exact dealt choices in a `<body>` comment. Use `sharp` radii for dev tools/fintech, `soft` default, `round` consumer apps, square on places.
5. **Build Cleanly:** Populate `<html lang data-type data-radius data-buttons data-motion>`, meta tags, dealt hero section from `assets/layout/hero-<id>.html`, `starter.html` close/footer templates, `data-diagram` presets, `icons.mjs scan index.html --out assets/icons --colour` (or custom `logo-design` SVG mark/web-icons), footer photo credits (`photos.mjs credits`), and `share.jpg`. Keep each section inside `main > section > .wrap`.
6. **Verify in Real Headless Browser:** Set `CHROME_PATH` / `CHROME` if needed (e.g. Brave on Linux). Never open `file://` directly or pass `../` `--profile` paths:
   ```bash
   node <skill>/scripts/copy-lint.mjs index.html --kind <kind>
   node <skill>/scripts/consistency.mjs index.html --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 --profile .taste-skill/chrome-check --page <kind> --category "<what is sold>" --primary "<main action>"
   node <skill>/assets/layout/check.mjs --url index.html --profile .taste-skill/chrome-check --sizes 1440x900,1024x768,820x1180,768x1024,390x844 --shots shots/layout
   node <skill>/scripts/shoot.mjs --url index.html --w 1440 --out shots/1440.png --profile .taste-skill/chrome-shoot
   node <skill>/scripts/perf.mjs index.html --profile .taste-skill/chrome-perf
   node <skill>/scripts/gate.mjs index.html
   ```
   Iterate fixes (up to 3 rounds with `consistency.mjs --quick --widths 1440,390` + re-shoot `1024`/`820`/`768`/`390`) until `gate.mjs` prints `GATE: PASS` (or record justified waivers in `.taste-skill/waivers.json`; never edit `assets/` or `scripts/` to game checks). See `references/gate-checklist.md` for all check IDs.
7. **Report:** Start with the `GATE:` line, list waivers/open FAILs, dealt design plan + rationale, copy-lint notes, layout/perf results, image credits/slots to replace, and anything unverified.

## 5. Never

- Scroll fade-ins on every card/section, parallax on text, scroll-jacking, or random pulsing/blinking.
- Passing stock photos as client property/people or repeating the client's mark/photo redundantly.
- Generic drawn fake logos (escalate to `logo-design`), fabricated reviews/metrics/numbers, or violet/lavender tints on the site's chrome.
- Editing kit `assets/` or `scripts/*.mjs` files to silence automated failures.

## References

- Core audit IDs: `references/gate-checklist.md`
- Cross-skill integration & Brave Linux setup: `references/design-synergy.md`
- Domain refs: `references/sections.md`, `sections-library.md`, `layout-v4.md`, `system.md`, `copy.md`, `copy-voice.md`, `motion.md`, `cards.md`, `photos.md`, `icons.md`, `diagrams.md`, `backgrounds.md`, `effects-usage.md`, `moments.md`, `perf.md`, `gate.md`.
