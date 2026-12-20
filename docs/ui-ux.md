# UI, Design System & Interaction Language

Hell'sGate's frontend is crafted with pure, zero-bundler HTML/CSS/JS under [`src/hellgate/static/`](../src/hellgate/static/) refined through **Impeccable** and **unslop** design standards: self-hosted editorial typography (`Newsreader` + `IBM Plex Sans`), warm Basalt neutrals, Chalk Bone ink, a single Threshold Ember signal accent, flat hairline-divided layout cards, tabular alignment, and keyboard-first responsiveness.

---

## 1. Visual Hierarchy, Typography & Color System

Full token and logo specs live in [`docs/BRANDING.md`](BRANDING.md). Summary:

- **Self-Hosted Editorial & UI Typography (`src/hellgate/static/fonts/`):** Served locally with zero external CDN requests — `--display: "Newsreader"` (`400`/`500`) for balanced display headlines, `--sans: "IBM Plex Sans"` (`400`/`600`) for body copy & high-legibility controls, and `--mono: "JetBrains Mono"` / local monospace fallbacks (`font-variant-numeric: tabular-nums`) for telemetry, paths, and quotas.
- **Obsidian & Basalt Surfaces:** `#0C0B0B` sidebar rail (`--bg-deep`), `#121010` canvas (`--bg`), `#191716` elevated cards (`--surface`), `#23201E` interactive inputs/hover states (`--surface-2`).
- **High-Contrast Text & Single Accent:** `#EFEAE4` Chalk Bone (`--text`), `#BDB5AD` secondary text (`--text-2`), `#EA622C` Threshold Ember (`--accent`), `#F3885C` AA-accessible Ember eyebrow text (`--accent-text`), `#48B884` / `#6CD09E` Jade success, `#DF6159` / `#F2948E` Crimson danger/cooldown.
- **Craft Floor & Zero AI Slop:** Zero pulsing gradient borders, zero blurred glowing blobs, zero side-stripe callouts, zero cards-inside-cards (using clean hairline dividers instead), minimum `11px` functional UI text, balanced headings (`text-wrap: balance`), and zero `innerHTML` HTML-string assembly on user notes or plugin widgets.
- **Adaptive `ui:theme` Syncing (`#plugins`):** Plugins declaring `ui:theme` (such as `desktop-accent-theme`) can override up to 13 strictly validated CSS custom properties (`--accent*`, `--bg*`, `--surface*`, `--text*`, `--muted`) in either **Full desktop surfaces** or **Accent highlight only** mode (`POST /api/plugins/theme-mode`), clamped to WCAG AA contrast floors and reverted cleanly on disable.

---

## 2. Cold-Launch Opening Animation (`gate-boot.js` + `styles.css`)

Opening a fresh Hell'sGate window plays the three-act **Split-Portal** reveal (~`2.86s` using `--cinematic: cubic-bezier(0.16, 1, 0.3, 1)`):

1. Pre-paint script [`gate-boot.js`](../src/hellgate/static/gate-boot.js) evaluates immediately before first paint so there is zero flash of unstyled content.
2. It skips the animation cleanly whenever:
   - **`?nointro=1`** is in the URL,
   - `prefers-reduced-motion: reduce` is enabled on the OS, or
   - **`Play Hell'sGate door opening animation on cold launch`** (`gateIntroEnabled`, synced to `localStorage.hg_gate_intro`) is unchecked in **Settings**.
3. While animating, pressing `Esc`, `Space`, `Enter`, or clicking anywhere on the veil skips immediately into the studio. Use **`Replay gate opening`** in Settings to preview anytime.

---

## 3. Responsive Layout Guarantees

- Tested across desktop wide (`1440×900`), half-screen/medium (`920×1004` & `1024×900`), and compact mobile (`390×844`) viewports with **`0` horizontal page overflow** (`document.documentElement.scrollWidth - window.innerWidth === 0`).
- `overflow-x: clip` (paired with `min-width: 0` on `main`, grid columns, and `.platform-card`), fluid `.platform-grid` (`minmax(min(100%, 360px), 1fr)`), and `.table-wrap` horizontal table containers prevent table spill even inside narrow tiled windows.

---

## 4. Interactive Guided Tour & Settings Toggles

- **Interactive Walkthrough & Target Spotlighting (`renderPageGuide`, `spotlightTarget`):** Every dashboard room (`Overview`, `Study Hub`, `Routine`, `Notes`, `Commands`, `Agents`, `Plugins`, `Settings`) provides an interactive 3-step onboarding walkthrough with live setup progress bars (`N/24 workspace ready`), clickable cross-room tour pills, manual **`Mark done`** step checks alongside auto-detected readiness, **`Prev` / `Next ->` / `Highlight target`** spotlight rings on live UI controls, and 1-click **`Fill sample syllabus`** template loading. Toggle per page cleanly from the header **`Guide` / `Get started`** button or **Settings -> Show all page guides / Hide all page guides**.
- **Dedicated `Plugins & Store` Foundry Tab (`#tab-plugins`):** Shows the 4-step sandbox pipeline (`Store / + Add plugin` -> `AST & archive pre-scan` -> `Isolated python -I subprocess` -> `SHA-256 Trust Pinning & Live Capabilities`), **Desktop Accent Theme** live controls + swatch previews, searchable 5-pack **Plugin Store**, **Installed** SHA-256 review list, and **Developer kit** starter generator — paired with a quick shortcut card inside `#tab-settings`.
- **Command & Terminal Help Center (`#tab-commands`):** Defaults strictly to the detected host OS via `#cmd-os-select` (`Host OS: Linux (detected)` / `Linux` / `macOS` / `Win PowerShell` / `Win CMD` / `Compare all OS`) so cards display one clean copyable command line instead of cross-OS noise. In **Packages & tools**, clicking any card expands a borderless inline quick-install drawer (`.pkg-inline-drawer`) with 1-click Copy and **`Open package page ->`**, transitioning into the full-width **`#pkg-detail-page`** view with **`<- Back to all packages`**, OS **Quick install** matrix, interactive lifecycle stage tabs (`All stages`..`Uninstall`), copyable config paths, beginner notes, and related commands. All mobile controls meet `>=44px` hit-target sizing.
- **Runtime Toggles (`settings.json`):** Isolate dashboard webapp container (`webappIsolatedProfile`, default on — uses `<data_dir>/webapp-profile` and clears crash-restore/outdated-browser banners cleanly so normal browser Restore never reopens old webapp windows), prompt for launch directory on every terminal launch (`askLaunchDirOnEveryLaunch`), share main AGY conversation history (`shareAgentHistory`), cold-launch gate intro (`gateIntroEnabled`), Study Markdown sync (`syncPathwaysToMarkdown`), Obsidian deep-links (`obsidianMode`), remember active tab (`rememberLastTab` via `localStorage.hg_last_tab`), and local anonymized crash capture (`crashCollectionEnabled`).

---

## 5. Keyboard Shortcuts

| Context | Key | Action |
|---|---|---|
| OS Global (Linux Hyprland, configured) | `Alt + Space` | Minimize/reopen single-instance Hell'sGate webapp (`hellsgate toggle`) |
| OS Global (Windows Start Menu shortcut) | `Ctrl + Alt + Shift + G` (configurable) | Focus/restore or minimize single-instance Hell'sGate window (avoids Windows `Alt + Space` System Menu & `AltGr`) |
| **Study Hub** & **Commands** | `/` | Focus topic or command fuzzy search input cleanly |
| Modal / Gate Intro / Fullscreen Reader / Fullscreen Graph / Package Detail | `Esc` | Skip intro veil, close `#cwd-modal` / `#acct-modal` / modals cleanly, exit Fullscreen mode, or return from `#pkg-detail-page` |
| `#cwd-modal` path bar | `Enter` | Navigate directly to the entered folder path |
| **Agents & Keys -> Profile / Add CLI inputs** | `Tab` / `Space` | Full keyboard focus ring & accessible controls |
