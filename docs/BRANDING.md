# Hell'sGate Brand System & Core Logo Guide

**Original Author:** **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`)

## 1. Core Brand Mark — The Split Portal

The Hell'sGate mark evolves directly from the split threshold door on the launch veil:
- **Left Pillar — Basalt Chalk (`#EFEAE4` / `#121010` on light grounds):** Structural ground, local filesystem clarity, and quiet documentation.
- **Right Pillar — Threshold Ember (`#EA622C`):** Execution energy, multi-agent orchestration, and active signal.
- **Center Keystone (`#EA622C`):** 45-degree chamfered bridge matching the outer pylon bevels.

### Master Vector & Web Icon Kit (`src/hellgate/static/brand/`)
| Asset | Use | Background Rule |
|---|---|---|
| `hellsgate-mark.svg` | Core symbol (dark UI, sidebar, hero) | Dark basalt/obsidian (`#0C0B0B`–`#191716`) |
| `hellsgate-mark-light.svg` | Core symbol for light surfaces | Crisp white / paper surfaces |
| `hellsgate-lockup-dark.svg` | Horizontal symbol + geometric wordmark | README dark mode, dark headers |
| `hellsgate-lockup-light.svg` | Horizontal lockup (light surface) | Light docs, print, README light mode |
| `hellsgate-stacked-dark.svg` / `-light.svg` | Centered tall lockup | Square / vertical cards, release covers |
| `hellsgate-mark-black.svg` / `-white.svg` | Strict 1-color stencil / monochrome | Embossed, monochrome print, badges |
| `hellsgate-app-icon.svg` / `favicon.svg` | 56px-radius rounded tile (`rx="56"`) | Browser tab, `--app=` titlebar, OS launcher |
| `favicon.ico`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` | Raster app icons (`16px`–`512px`) | Chromium PWA / desktop integration |

---

## 2. Official Color Palette (Basalt & Split Ember)

| Role | CSS Token | HEX | Usage Rules |
|---|---|---|---|
| Deep Basalt | `--bg-deep` | `#0C0B0B` | Left navigation rail, app shell floor |
| Obsidian Studio | `--bg` | `#121010` | Primary viewport canvas, app-icon base |
| Raised Basalt | `--surface` | `#191716` | Primary cards and studio panes |
| Forged Stone | `--surface-2` | `#23201E` | Inputs, secondary hover surfaces |
| Chalk Bone | `--text` | `#EFEAE4` | Left logo pillar, primary copy, active outlines |
| Muted Ash | `--text-2` / `--muted` | `#BDB5AD` / `#9F968E` | Body meta, path breadcrumbs, axes |
| Threshold Ember | `--accent` | `#EA622C` | Right logo pillar, primary CTA fills, focus indicators |
| Ember Text (AA) | `--accent-text` | `#F3885C` | Accessible orange inline labels/eyebrows on dark surfaces |
| Signal Jade | `--ok` / `--ok-text` | `#48B884` / `#6CD09E` | Connected CLIs, authenticated accounts, passing states |
| Caution Crimson | `--warn` / `--warn-text` | `#DF6159` / `#F2948E` | Destructive warnings, errors, cooldowns |

---

## 3. Clear Space, Scale & Usage Rules

- **Minimum clear space:** Maintain at least `0.25×` of the mark width around all sides.
- **Minimum size:** `16 × 16 px` for the standalone portal symbol; `140 px` wide for horizontal lockups (use stacked or standalone symbol in tight spaces).
- **Color discipline:** Keep the left pylon chalk white (`#EFEAE4` dark / `#121010` light) and the right pylon Ember orange (`#EA622C`) on all brand-primary surfaces. Never apply rainbow gradients, drop shadows, blurs, or rotated skews to the symbol.
- **Typography:** Self-hosted `Newsreader` (`--display`) for editorial titles paired with `IBM Plex Sans` (`--sans`) for studio UI and `JetBrains Mono` / monospace fallbacks (`--mono`) for paths, metrics, and commands (`SIL OFL 1.1` subsets bundled in `src/hellgate/static/fonts/`).
- **Source attribution:** Redistributed modifications, commercial offerings, or derivative UI themes must retain attribution to **MadBoy11** (`NOTICE`) and the full `LICENSE` (Apache-2.0) text.
