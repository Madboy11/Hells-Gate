# UI, Design System & Interaction Language

Hell'sGate's frontend is crafted with pure, zero-bundler HTML/CSS/JS under [`src/hellgate/static/`](../src/hellgate/static/) following strict **unslop** design principles: warm Basalt neutrals, Chalk Bone ink typography, a single Threshold Ember signal accent, tabular alignment, and keyboard-first responsiveness.

---

## 1. Visual Hierarchy & Color System

Full token and logo specs live in [`docs/BRANDING.md`](BRANDING.md). Summary:

- **Obsidian & Basalt Surfaces:** `#0C0B0B` sidebar rail (`--bg-deep`), `#121010` canvas (`--bg`), `#191716` elevated cards (`--surface`), `#23201E` interactive inputs/hover states (`--surface-2`).
- **High-Contrast Text & Single Accent:** `#EFEAE4` Chalk Bone (`--text`), `#BDB5AD` secondary text (`--text-2`), `#EA622C` Threshold Ember (`--accent`), `#F3885C` AA-accessible Ember eyebrow text (`--accent-text`), `#48B884` / `#6CD09E` Jade success, `#DF6159` / `#F2948E` Crimson danger/cooldown.
- **No AI Slop:** Zero pulsing gradient borders, zero blurred glowing blobs, zero emoji labels in UI chrome, zero `innerHTML` HTML-string assembly on user notes or plugin widgets.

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

## 4. Onboarding Guides & Settings Toggles

- **Per-Page Get Started Guides (`dismissedGuides`):** Every dashboard section (`overview`, `study`, `routine`, `vaults`, `commands`, `agents`, `settings`) offers a 3-step contextual guide with readiness pills and direct quick-action buttons. Dismiss individual guides or toggle them globally from the header **`Guide` / `Get started`** button or **Settings -> Show all page guides / Hide all page guides**.
- **Runtime Toggles (`settings.json`):** Prompt for launch directory on every terminal launch (`askLaunchDirOnEveryLaunch`), share main AGY conversation history (`shareAgentHistory`), cold-launch gate intro (`gateIntroEnabled`), Study Markdown sync (`syncPathwaysToMarkdown`), Obsidian deep-links (`obsidianMode`), remember active tab (`rememberLastTab` via `localStorage.hg_last_tab`), and local anonymized crash capture (`crashCollectionEnabled`).

---

## 5. Keyboard Shortcuts

| Context | Key | Action |
|---|---|---|
| OS Global (when configured) | `Alt + Space` | Minimize/reopen single-instance Hell'sGate webapp (`hellgate toggle`) |
| **Study Hub** & **Commands** | `/` | Focus topic or command fuzzy search input cleanly |
| Modal / Gate Intro / Fullscreen Reader / Fullscreen Graph | `Esc` | Skip intro veil, close `#cwd-modal` / `#acct-modal` / modals cleanly, or exit Fullscreen mode |
| `#cwd-modal` path bar | `Enter` | Navigate directly to the entered folder path |
| **Agents & Keys -> Profile / Add CLI inputs** | `Tab` / `Space` | Full keyboard focus ring & accessible controls |
