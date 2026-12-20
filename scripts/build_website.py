#!/usr/bin/env python3
"""Generate and validate the multi-page static Hell'sGate website under website/."""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from site_content import DOC_PAGES  # noqa: E402

SVG_SYMBOLS = """<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">
  <symbol id="i-copy" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
  </symbol>
  <symbol id="i-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>
  </symbol>
  <symbol id="i-external" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M7 17 17 7"/><path d="M7 7h10v10"/>
  </symbol>
  <symbol id="i-menu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M4 7h16"/><path d="M4 12h16"/><path d="M4 17h16"/>
  </symbol>
  <symbol id="i-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="m6 9 6 6 6-6"/>
  </symbol>
  <symbol id="i-arrow-left" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>
  </symbol>
  <symbol id="i-arrow-right" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>
  </symbol>
  <symbol id="i-coffee" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M4 10h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5v-5Z"/>
    <path d="M16 11h2a2.5 2.5 0 0 1 0 5h-2"/>
    <path d="M8 6.5c0-1.2 1-1.5 1-2.5"/><path d="M12 6.5c0-1.2 1-1.5 1-2.5"/>
  </symbol>
  <symbol id="i-book" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>
  </symbol>
  <symbol id="i-terminal" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <polyline points="4 17 10 11 4 5"/><line x1="12" x2="20" y1="19" y2="19"/>
  </symbol>
  <symbol id="i-cpu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/>
    <path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>
  </symbol>
  <symbol id="i-command" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M15 6v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3"/>
  </symbol>
  <symbol id="i-puzzle" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M19.439 7.85c-.049.322.059.648.289.878l1.568 1.568c.47.47.706 1.087.706 1.704s-.235 1.233-.706 1.704l-1.611 1.611a.98.98 0 0 1-.837.276c-.47-.07-.802-.48-.968-.925a2.501 2.501 0 1 0-3.214 3.214c.446.166.855.497.925.968a.979.979 0 0 1-.276.837l-1.61 1.61a2.404 2.404 0 0 1-1.705.707 2.402 2.402 0 0 1-1.704-.706l-1.568-1.568a1.026 1.026 0 0 0-.877-.29c-.493.074-.84.504-1.02.968a2.5 2.5 0 1 1-3.237-3.237c.464-.18.894-.527.967-1.02a1.026 1.026 0 0 0-.289-.877l-1.568-1.568A2.402 2.402 0 0 1 1.998 12c0-.617.236-1.234.706-1.704L4.23 8.77c.24-.24.581-.353.917-.303.515.077.877.528 1.073 1.01a2.5 2.5 0 1 0 3.259-3.259c-.482-.196-.933-.558-1.01-1.073-.05-.336.062-.676.303-.917l1.525-1.525A2.402 2.402 0 0 1 12 1.998c.617 0 1.234.236 1.704.706l1.568 1.568c.23.23.556.338.877.29.493-.074.84-.504 1.02-.968a2.5 2.5 0 1 1 3.237 3.237c-.464.18-.894.527-.967 1.02Z"/>
  </symbol>
  <symbol id="i-shield" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>
  </symbol>
  <symbol id="i-help" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>
  </symbol>
  <symbol id="i-users" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>
  </symbol>
  <symbol id="i-info" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>
  </symbol>
  <symbol id="i-x" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M18 6 6 18"/><path d="m6 6 12 12"/>
  </symbol>
</svg>"""

BRAND_MARK_SVG = """<svg viewBox="0 0 256 256" width="{size}" height="{size}" aria-hidden="true">
  <path fill="#efeae4" d="M 28 60 L 64 24 H 92 V 232 H 28 Z"/>
  <path fill="#ea622c" d="M 164 24 H 192 L 228 60 V 232 H 164 Z"/>
  <polygon fill="#ea622c" points="128,108 148,128 128,148 108,128"/>
</svg>"""


def inline_md(text: str) -> str:
    """Convert inline `code`, **bold**, and [label](href) safely with HTML escaping."""
    tokens: list[str] = []

    def _stash(raw_html: str) -> str:
        idx = len(tokens)
        tokens.append(raw_html)
        return f"\x00TOK{idx}\x00"

    def _repl_code(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(1))}</code>")

    def _repl_link(m: re.Match[str]) -> str:
        lbl = html.escape(m.group(1))
        href = html.escape(m.group(2), quote=True)
        if href.startswith(("http://", "https://")):
            return _stash(f'<a href="{href}" target="_blank" rel="noopener noreferrer">{lbl}</a>')
        return _stash(f'<a href="{href}">{lbl}</a>')

    def _repl_bold(m: re.Match[str]) -> str:
        return _stash(f"<strong>{html.escape(m.group(1))}</strong>")

    work = re.sub(r"`([^`]+)`", _repl_code, text)
    work = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _repl_link, work)
    work = re.sub(r"\*\*([^*]+)\*\*", _repl_bold, work)
    escaped = html.escape(work)
    for idx, val in enumerate(tokens):
        escaped = escaped.replace(f"\x00TOK{idx}\x00", val)
    return escaped


def render_shell(
    *,
    prefix: str,
    active_nav: str,
    title: str,
    description: str,
    body_html: str,
) -> str:
    nav_items = [
        ("home", "Home", f"{prefix}/index.html"),
        ("docs", "Docs", f"{prefix}/docs/index.html"),
        ("plugins", "Plugins", f"{prefix}/plugins/index.html"),
        ("faq", "FAQ", f"{prefix}/faq/index.html"),
        ("community", "Community", f"{prefix}/community/index.html"),
    ]
    nav_links = []
    for key, label, href in nav_items:
        cur = ' aria-current="page"' if active_nav == key else ""
        nav_links.append(f'      <a class="nav-link" href="{href}"{cur}>{html.escape(label)}</a>')
    nav_links.append(
        '      <a class="nav-link" href="https://github.com/Madboy11/Hells-Gate" target="_blank" rel="noopener noreferrer">GitHub</a>'
    )
    nav_links.append(f'      <a class="nav-cta" href="{prefix}/index.html#hero-install-box">Install CLI</a>')

    return f"""<!doctype html>
<html lang="en" data-type="software">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="description" content="{html.escape(description, quote=True)}">
  <meta name="theme-color" content="#0c0b0b">
  <meta name="page-type" content="software">
  <meta name="site-kind" content="software">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description" content="{html.escape(description, quote=True)}">
  <meta property="og:image" content="https://madboy11.github.io/Hells-Gate/assets/media/hero-overview.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title, quote=True)}">
  <meta name="twitter:description" content="{html.escape(description, quote=True)}">
  <meta name="twitter:image" content="https://madboy11.github.io/Hells-Gate/assets/media/hero-overview.png">
  <title>{html.escape(title)}</title>
  <link rel="icon" type="image/svg+xml" href="{prefix}/assets/brand/hellsgate-app-icon.svg">
  <link rel="icon" href="{prefix}/assets/brand/favicon.ico" sizes="32x32">
  <link rel="apple-touch-icon" href="{prefix}/assets/brand/apple-touch-icon.png">
  <link rel="stylesheet" href="{prefix}/styles.css">
</head>
<body id="top" data-root-prefix="{html.escape(prefix, quote=True)}">
<a class="skip-link" href="#main-content">Skip to content</a>

{SVG_SYMBOLS}

<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand-link" href="{prefix}/index.html">
      {BRAND_MARK_SVG.format(size=26)}
      <span class="brand-name">Hell'sGate</span>
      <span class="brand-version">v0.2.1</span>
    </a>

    <div class="header-controls">
      <button type="button" class="search-trigger" id="btn-open-search" aria-label="Search documentation, plugins, and FAQs">
        <svg class="ico" aria-hidden="true"><use href="#i-search"/></svg>
        <span class="search-trigger-label">Search</span>
        <kbd class="kbd">Ctrl K</kbd>
      </button>

      <button type="button" class="nav-toggle" id="nav-toggle-btn" aria-expanded="false" aria-controls="site-nav-links" aria-label="Toggle navigation menu">
        <svg class="ico" aria-hidden="true"><use href="#i-menu"/></svg>
        <span>Menu</span>
      </button>
    </div>

    <nav class="site-nav" id="site-nav-links" aria-label="Primary">
{chr(10).join(nav_links)}
    </nav>
  </div>
</header>

<main id="main-content" tabindex="-1">
{body_html}
</main>

<footer class="site-footer" id="footer">
  <div class="wrap footer-inner">
    <div class="footer-brand">
      {BRAND_MARK_SVG.format(size=24)}
      <div>
        <div class="footer-title">Built by MadBoy11</div>
        <div class="footer-sub">Hell'sGate local-first Python command studio</div>
      </div>
    </div>

    <div class="footer-links">
      <a class="footer-link" href="{prefix}/docs/index.html">Docs</a>
      <a class="footer-link" href="{prefix}/plugins/index.html">Plugins</a>
      <a class="footer-link" href="{prefix}/faq/index.html">FAQ</a>
      <a class="footer-link" href="{prefix}/community/index.html">Community</a>
      <a class="footer-link" href="https://discord.gg/Rteh3WXXph" target="_blank" rel="noopener noreferrer">Discord</a>
      <a class="footer-link" href="https://github.com/Madboy11/Hells-Gate/issues" target="_blank" rel="noopener noreferrer">Issues</a>
      <a class="footer-link" href="https://github.com/Madboy11/Hells-Gate/blob/main/TERMS.md" target="_blank" rel="noopener noreferrer">Terms</a>
      <a class="footer-link" href="https://github.com/Madboy11/Hells-Gate/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">Apache-2.0</a>
      <a class="footer-link" href="https://github.com/Madboy11/Hells-Gate" target="_blank" rel="noopener noreferrer">GitHub</a>
      <a class="coffee-link" id="footer-coffee-link" href="https://buymeacoffee.com/Madboy11" target="_blank" rel="noopener noreferrer">
        <svg class="ico" aria-hidden="true"><use href="#i-coffee"/></svg>
        <span>Buy Me a Coffee</span>
      </a>
    </div>
  </div>
</footer>

<dialog class="cmdk-dialog" id="cmdk-dialog" aria-labelledby="cmdk-input">
  <div class="cmdk-head">
    <svg class="ico" aria-hidden="true"><use href="#i-search"/></svg>
    <input type="search" class="cmdk-input" id="cmdk-input" placeholder="Search documentation, Store plugins, or FAQs..." autocomplete="off">
    <button type="button" class="btn btn-sm" id="cmdk-close" aria-label="Close search">
      <svg class="ico" aria-hidden="true"><use href="#i-x"/></svg>
    </button>
  </div>
  <div class="cmdk-results" id="cmdk-results" role="listbox" aria-label="Search results"></div>
  <div class="cmdk-foot">
    <span>Use arrow keys + Enter to navigate</span>
    <span><kbd class="kbd">Esc</kbd> to close</span>
  </div>
</dialog>

<div class="toast" id="site-toast" role="status" aria-live="polite"></div>
<script src="{prefix}/assets/search-index.js"></script>
<script src="{prefix}/app.js"></script>
</body>
</html>
"""


def render_home_html() -> str:
    body = """  <section class="hero-section" id="hero">
    <div class="wrap hero-grid">
      <div class="hero-copy">
        <h1 class="hero-title">Local command studio, without cloud lock-in</h1>
        <p class="hero-lead">
          Hell'sGate runs locally at 127.0.0.1:8765 on pure Python 3.11+ with zero runtime dependencies — missing Python 3.11+, uv, and background daemon setup are handled automatically. Unify 276 OS-filtered commands, 144 package playbooks, study pathways, multi-account CLI pools, Obsidian vaults, and SHA-256 plugins.
        </p>

        <div id="install">
          <div class="install-box" id="hero-install-box">
            <div class="install-head">
              <div class="install-tabs" role="tablist" aria-label="Install method">
                <button type="button" class="seg-btn" role="tab" aria-selected="true" data-install="auto" id="tab-install-auto">One-line (Auto)</button>
                <button type="button" class="seg-btn" role="tab" aria-selected="false" data-install="uv" id="tab-install-uv">uv</button>
                <button type="button" class="seg-btn" role="tab" aria-selected="false" data-install="pip" id="tab-install-pip">pip</button>
                <button type="button" class="seg-btn" role="tab" aria-selected="false" data-install="windows" id="tab-install-windows">Windows (PS)</button>
              </div>
              <span class="install-meta" id="hero-install-meta">Auto-installs uv, Python 3.12 (if &lt; 3.11), PATH &amp; daemon</span>
            </div>

            <div class="install-cmd-row">
              <code class="install-code" id="hero-install-cmd">curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash</code>
              <button type="button" class="btn btn-sm" id="btn-copy-install">
                <svg class="ico" aria-hidden="true"><use href="#i-copy"/></svg>
                <span>Copy</span>
              </button>
            </div>
            <div class="copy-feedback" id="install-copy-status" aria-live="polite"></div>
            <div class="install-meta" style="padding:0 16px 12px;">Installers confirm <a href="https://github.com/Madboy11/Hells-Gate/blob/main/TERMS.md" target="_blank" rel="noopener noreferrer">TERMS.md</a> (0-PII anonymous crash reporting &amp; Apache-2.0 attribution; pass <code class="mono">--accept-terms</code> / <code class="mono">-AcceptTerms</code> for CI).</div>
          </div>
        </div>

        <div class="hero-actions">
          <a class="btn btn-primary" href="./docs/index.html">Read Documentation</a>
          <a class="btn" href="./plugins/index.html">Browse Plugin Store</a>
        </div>
      </div>

      <div class="showcase-frame" id="hero-showcase">
        <div class="showcase-bar" role="tablist" aria-label="Studio screenshot views">
          <button type="button" class="showcase-tab" role="tab" aria-selected="true" data-shot="overview" id="shot-tab-overview">Overview</button>
          <button type="button" class="showcase-tab" role="tab" aria-selected="false" data-shot="commands" id="shot-tab-commands">Command &amp; Terminal Help Center</button>
          <button type="button" class="showcase-tab" role="tab" aria-selected="false" data-shot="plugins" id="shot-tab-plugins">Plugins &amp; Store</button>
          <button type="button" class="showcase-tab" role="tab" aria-selected="false" data-shot="agents" id="shot-tab-agents">Agents &amp; Keys</button>
          <button type="button" class="showcase-tab" role="tab" aria-selected="false" data-shot="graph" id="shot-tab-graph">Knowledge Graph</button>
        </div>
        <div class="showcase-viewport" role="tabpanel" id="showcase-panel" aria-labelledby="shot-tab-overview">
          <img
            class="showcase-img"
            id="showcase-img"
            src="./assets/media/hero-overview.png"
            alt="Hell'sGate Overview workspace showing the 60-tick focus chronometer, mastery horizon chart, study pathways, and agent status"
            width="1440"
            height="900"
          >
        </div>
      </div>
    </div>
  </section>

  <section class="section-band" id="architecture">
    <div class="wrap">
      <div class="section-head">
        <div>
          <h2 class="section-title">Eight studio rooms across Threshold and Foundry</h2>
          <p class="section-lead">
            Every UI room maps to isolated domain modules backed by a 14-table parameterized SQLite database, OS-native keyrings, and an explicit OS adapter boundary. Select any card to read its full documentation.
          </p>
        </div>
        <a class="btn" href="./docs/studio-rooms.html">
          <span>All Studio Docs</span>
          <svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg>
        </a>
      </div>

      <div class="arch-group">
        <h3 class="arch-group-title">Threshold: daily execution</h3>
        <div class="arch-list">
          <a class="arch-item" href="./docs/studio-rooms.html#overview-room">
            <div>
              <div class="arch-item-head">
                <h4>Overview</h4>
                <span class="arch-route">#overview</span>
              </div>
              <p class="arch-desc">Command gate combining the 60-tick focus chronometer, optional Ryoku sync, mastery horizon chart, pinned To-Dos, and plugin widgets.</p>
            </div>
            <div class="arch-mod">linux_ryoku.py, server.py</div>
          </a>
          <a class="arch-item" href="./docs/studio-rooms.html#study-hub">
            <div>
              <div class="arch-item-head">
                <h4>Study Hub</h4>
                <span class="arch-route">#study</span>
              </div>
              <p class="arch-desc">Clean first-run canvas with Drop Syllabus (AI or deterministic local parser), two-way Markdown checklists, Tutor, Quiz, and Grader.</p>
            </div>
            <div class="arch-mod">study.py</div>
          </a>
          <a class="arch-item" href="./docs/studio-rooms.html#routine-habits">
            <div>
              <div class="arch-item-head">
                <h4>Routine &amp; Habits</h4>
                <span class="arch-route">#routine</span>
              </div>
              <p class="arch-desc">Monday-through-Sunday weekly blocks, bulk slot importer, stopwatch, habits tracker, time audit, and portable JSON backup.</p>
            </div>
            <div class="arch-mod">schedule.py</div>
          </a>
        </div>
      </div>

      <div class="arch-group">
        <h3 class="arch-group-title">Foundry: knowledge, terminals, agents, and plugins</h3>
        <div class="arch-list arch-list-foundry">
          <a class="arch-item" href="./docs/studio-rooms.html#knowledge-graph">
            <div>
              <div class="arch-item-head">
                <h4>Notes &amp; Inbox</h4>
                <span class="arch-route">#vaults</span>
              </div>
              <p class="arch-desc">Multi-vault Markdown and Canvas viewer with clickable wikilinks, YouTube/raw clipping inbox, and live 60fps agent file graph.</p>
            </div>
            <div class="arch-mod">vaults.py, graph.py, media.py</div>
          </a>
          <a class="arch-item" href="./docs/command-center.html">
            <div>
              <div class="arch-item-head">
                <h4>Commands</h4>
                <span class="arch-route">#commands</span>
              </div>
              <p class="arch-desc">OS-filtered 276-command dictionary plus 144 multi-stage package and desktop app playbooks with inline drawers and detail pages.</p>
            </div>
            <div class="arch-mod">commands.py</div>
          </a>
          <a class="arch-item" href="./docs/agents-failover.html">
            <div>
              <div class="arch-item-head">
                <h4>Agents &amp; Keys</h4>
                <span class="arch-route">#agents</span>
              </div>
              <p class="arch-desc">Installed-only CLI detection, parallel isolated accounts, AGY auto-failover with reset reclaim, OS-keychain API keys, and 7-slot routing.</p>
            </div>
            <div class="arch-mod">platforms.py, keys.py, router.py</div>
          </a>
          <a class="arch-item" href="./docs/plugin-sdk.html">
            <div>
              <div class="arch-item-head">
                <h4>Plugins &amp; Store</h4>
                <span class="arch-route">#plugins</span>
              </div>
              <p class="arch-desc">Curated offline Store, remote GitHub registry sync, python -I isolation, ui:theme desktop accent sync, and SHA-256 trust pinning.</p>
            </div>
            <div class="arch-mod">plugins.py</div>
          </a>
          <a class="arch-item" href="./docs/studio-rooms.html#settings-room">
            <div>
              <div class="arch-item-head">
                <h4>Settings</h4>
                <span class="arch-route">#settings</span>
              </div>
              <p class="arch-desc">Loopback host/port config, custom plugin registry URL, 7 bundled AI skills installer, and 0-PII crash log review.</p>
            </div>
            <div class="arch-mod">skills.py, telemetry.py, migrate.py</div>
          </a>
        </div>
      </div>

      <div class="adapter-strip">
        <div class="adapter-strip-title">Cross-Platform OS Adapter Layer</div>
        <div class="adapter-strip-list">
          <span><code class="mono">config.py</code> native paths</span>
          <span><code class="mono">secrets.py</code> secret-tool / Keychain / DPAPI</span>
          <span><code class="mono">terminal.py</code> kitty / wt.exe / Terminal.app</span>
          <span><code class="mono">service.py</code> systemd / LaunchAgent / Win Startup</span>
          <span><code class="mono">webapp.py</code> isolated --app= &amp; Hyprland/Win32 toggle</span>
        </div>
      </div>
    </div>
  </section>

  <section class="section-pad" id="explore">
    <div class="wrap">
      <div class="section-head">
        <div>
          <h2 class="section-title">Explore documentation, plugins, FAQs, and community</h2>
          <p class="section-lead">
            Every section lives on a dedicated multi-page portal inside this site — press <kbd class="kbd">Ctrl K</kbd> or <kbd class="kbd">/</kbd> anytime to search across all chapters.
          </p>
        </div>
      </div>

      <div class="pillar-grid">
        <a class="pillar-card" id="docs" href="./docs/index.html">
          <div>
            <div class="pillar-icon-row">
              <span>9 Chapters</span>
              <svg class="ico" aria-hidden="true"><use href="#i-book"/></svg>
            </div>
            <h3>Documentation Hub</h3>
            <p>Full 0-to-100 open-source reference: installation, isolated webapps, Study Hub, Commands, AGY failover, Plugin SDK v1, Security &amp; REST API.</p>
          </div>
          <span class="text-link"><span>Open Docs</span><svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg></span>
        </a>

        <a class="pillar-card" id="store" href="./plugins/index.html">
          <div>
            <div class="pillar-icon-row">
              <span>5 Curated Packs</span>
              <svg class="ico" aria-hidden="true"><use href="#i-puzzle"/></svg>
            </div>
            <h3>Plugin Store &amp; SDK</h3>
            <p>Inspect every Store pack including Desktop Accent Theme, understand the python -I sandbox, and copy 4-file starter templates.</p>
          </div>
          <span class="text-link"><span>Browse Store</span><svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg></span>
        </a>

        <a class="pillar-card" id="faq" href="./faq/index.html">
          <div>
            <div class="pillar-icon-row">
              <span>20 Answers</span>
              <svg class="ico" aria-hidden="true"><use href="#i-help"/></svg>
            </div>
            <h3>Project FAQs</h3>
            <p>Clear answers on 1-line setup, Terms &amp; crash reporting, Hello Hell'sGate vs desktop widgets, Brave webapp isolation, and Apache-2.0 licensing.</p>
          </div>
          <span class="text-link"><span>Read FAQs</span><svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg></span>
        </a>

        <a class="pillar-card" id="community" href="./community/index.html">
          <div>
            <div class="pillar-icon-row">
              <span>Discord &amp; PRs</span>
              <svg class="ico" aria-hidden="true"><use href="#i-users"/></svg>
            </div>
            <h3>Community &amp; Discord Kit</h3>
            <p>Copy-paste Discord server blueprint with Forum triage, role colors &amp; /github webhooks, Store PR workflows, and Apache-2.0 attribution rules.</p>
          </div>
          <span class="text-link"><span>Open Community</span><svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg></span>
        </a>
      </div>
    </div>
  </section>"""

    return render_shell(
        prefix=".",
        active_nav="home",
        title="Hell'sGate | Local Command Studio, Docs & Plugin SDK",
        description=(
            "Hell'sGate is a local-first Python 3.11+ command studio uniting an OS-detected Command Dictionary, "
            "Study Hub, Multi-Account Agent Orchestrator, API Key Vault, Knowledge Studio, and SHA-256 Plugin Store."
        ),
        body_html=body,
    )


def render_plugins_html() -> str:
    body = """  <section class="page-intro">
    <div class="wrap">
      <h1 class="page-title">Community Plugin Store &amp; SDK Workbench</h1>
      <p class="page-lead">
        Zero-trust extensions written in Python 3.11+ stdlib: inspect every curated pack shipped offline with Hell'sGate, explore our 4-step <code class="mono">python -I</code> security sandbox, or scaffold your own plugin below.
      </p>
    </div>
  </section>

  <section class="section-pad" id="store">
    <div class="wrap">
      <div class="section-head">
        <div>
          <h2 class="section-title">Curated Plugin Catalog</h2>
          <p class="section-lead">
            Filter packs by name, capability tag, or permission scope. Install directly inside Hell'sGate (<code class="mono">Plugins &amp; Store</code>) or from any terminal.
          </p>
        </div>
        <div class="store-count" id="store-count">Loading packs...</div>
      </div>

      <div class="store-toolbar">
        <div class="store-search-wrap">
          <label class="sr-only" for="store-search">Filter community plugins</label>
          <svg class="ico store-search-icon" aria-hidden="true"><use href="#i-search"/></svg>
          <input
            type="search"
            class="store-search-input"
            id="store-search"
            placeholder="Filter by name, tag, author, or ID"
            autocomplete="off"
          >
        </div>

        <div class="store-filters" role="group" aria-label="Filter by permission" id="store-perm-filters">
          <button type="button" class="filter-pill" data-perm="all" aria-pressed="true">All permissions</button>
          <button type="button" class="filter-pill" data-perm="ui:theme" aria-pressed="false">ui:theme</button>
          <button type="button" class="filter-pill" data-perm="ui:widget" aria-pressed="false">ui:widget</button>
          <button type="button" class="filter-pill" data-perm="commands:contribute" aria-pressed="false">commands:contribute</button>
        </div>
      </div>

      <div class="store-grid" id="store-grid"></div>

      <div class="sandbox-strip" aria-label="Four-stage security pipeline">
        <div class="sandbox-step">
          <h3>1. Store or GitHub Source</h3>
          <p>Install curated IDs, <code class="mono">owner/repo</code>, or HTTPS archives (<code class="mono">12 MiB</code> &amp; <code class="mono">250</code> file cap).</p>
        </div>
        <div class="sandbox-step">
          <h3>2. AST &amp; Path Pre-Scan</h3>
          <p>Rejects <code class="mono">eval</code>, <code class="mono">exec</code>, <code class="mono">shell=True</code>, external symlinks, and credential string probes.</p>
        </div>
        <div class="sandbox-step">
          <h3>3. Isolated python -I</h3>
          <p>Executes inside <code class="mono">PYTHONNOUSERSITE=1</code> with a 5s timeout and zero host API secrets in env.</p>
        </div>
        <div class="sandbox-step">
          <h3>4. SHA-256 Trust Pinning</h3>
          <p>New packs stay disabled until enabled; any unapproved edit flips <code class="mono">tampered</code> and blocks execution.</p>
        </div>
      </div>

      <section class="builder-band" id="store-builder" aria-labelledby="builder-heading">
        <div class="builder-copy">
          <h3 id="builder-heading">How to build and publish a Hell'sGate plugin</h3>
          <p class="builder-lead">
            Every extension lives in a self-contained folder using Python <code class="mono">3.11+</code> stdlib only. Create packs manually or run <code class="mono">hellsgate skills install</code> so Claude, Codex, OpenCode, or Gemini reads the bundled <code class="mono">hellsgate</code> SDK skill for you.
          </p>
          <ol class="builder-steps">
            <li>
              <strong>Scaffold starter files:</strong> Run <code class="mono">hellsgate plugin init my-pack</code> (or click <strong>Developer kit</strong> inside in-app <strong>Plugins &amp; Store</strong>) to generate manifest, commands, isolated Python handler, and test suite.
            </li>
            <li>
              <strong>Declare minimal permissions:</strong> Choose from <code class="mono">commands:contribute</code>, <code class="mono">ui:widget</code> (in-app Overview cards via DOM <code class="mono">textContent</code>, not desktop overlays), or <code class="mono">ui:theme</code> (15 allowlisted CSS tokens).
            </li>
            <li>
              <strong>Audit &amp; trust pin:</strong> Verify locally with <code class="mono">hellsgate plugin validate . --json</code>, install via <code class="mono">hellsgate plugin install .</code>, and approve SHA-256 trust with <code class="mono">hellsgate plugin enable my-pack</code>.
            </li>
            <li>
              <strong>Publish to Community Store:</strong> Push your repository with topic <code class="mono">hellgate-plugin</code> and open a PR adding your entry to <code class="mono">registry/community-plugins.json</code>.
            </li>
          </ol>
          <div class="builder-actions">
            <a class="btn btn-primary" href="../docs/plugin-sdk.html">
              <span>Full SDK v1 Documentation</span>
              <svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg>
            </a>
            <a class="btn" href="https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin" target="_blank" rel="noopener noreferrer">
              <span>Reference Pack on GitHub</span>
              <svg class="ico" aria-hidden="true"><use href="#i-external"/></svg>
            </a>
          </div>
        </div>

        <div class="builder-code-panel">
          <div class="builder-tabs" role="tablist" aria-label="Starter plugin file templates" id="builder-tablist">
            <button type="button" class="seg-btn" role="tab" aria-selected="true" data-bfile="manifest" id="btab-manifest">hellgate-plugin.json</button>
            <button type="button" class="seg-btn" role="tab" aria-selected="false" data-bfile="python" id="btab-python">plugin.py</button>
            <button type="button" class="seg-btn" role="tab" aria-selected="false" data-bfile="commands" id="btab-commands">commands.json</button>
            <button type="button" class="seg-btn" role="tab" aria-selected="false" data-bfile="theme" id="btab-theme">theme.json</button>
          </div>
          <div class="doc-code-wrap builder-code-wrap">
            <div class="doc-code-bar">
              <span class="doc-code-label" id="builder-code-label">hellgate-plugin.json</span>
              <button type="button" class="btn btn-sm" id="btn-copy-builder">Copy starter file</button>
            </div>
            <pre class="doc-pre"><code id="builder-code-pre"></code></pre>
          </div>
        </div>
      </section>
    </div>
  </section>"""

    return render_shell(
        prefix="..",
        active_nav="plugins",
        title="Plugin Store & SDK Workbench | Hell'sGate",
        description="Browse Hell'sGate's 5 curated Community Store plugins including Desktop Accent Theme, inspect the python -I sandbox, and scaffold extensions.",
        body_html=body,
    )


def render_faq_html() -> str:
    body = """  <section class="page-intro">
    <div class="wrap">
      <div class="section-head" style="margin-bottom:0;">
        <div>
          <h1 class="page-title">Frequently asked questions</h1>
          <p class="page-lead">
            Straight answers covering 1-command installation, <code class="mono">hello-hellgate-plugin</code> vs OS desktop widgets, <code class="mono">ui:theme</code> contrast guards, multi-account CLIs &amp; auto-failover, webapp isolation, and licensing.
          </p>
        </div>
        <a class="btn" href="https://github.com/Madboy11/Hells-Gate/blob/main/docs/FAQ.md" target="_blank" rel="noopener noreferrer">
          <span>View Markdown Source</span>
          <svg class="ico" aria-hidden="true"><use href="#i-external"/></svg>
        </a>
      </div>
    </div>
  </section>

  <section class="section-pad" id="faq">
    <div class="wrap">
      <div class="store-toolbar">
        <div class="store-search-wrap">
          <label class="sr-only" for="faq-search">Search FAQs</label>
          <svg class="ico store-search-icon" aria-hidden="true"><use href="#i-search"/></svg>
          <input
            type="search"
            class="store-search-input"
            id="faq-search"
            placeholder="Search questions (e.g. desktop widget, Brave, quota, install)"
            autocomplete="off"
          >
        </div>

        <div class="store-filters" role="group" aria-label="Filter FAQs by category" id="faq-cat-filters">
          <button type="button" class="filter-pill" data-faq-cat="all" aria-pressed="true">All FAQs</button>
          <button type="button" class="filter-pill" data-faq-cat="general" aria-pressed="false">General &amp; Install</button>
          <button type="button" class="filter-pill" data-faq-cat="plugins" aria-pressed="false">Plugins &amp; Widgets</button>
          <button type="button" class="filter-pill" data-faq-cat="agents" aria-pressed="false">Agents &amp; Quotas</button>
          <button type="button" class="filter-pill" data-faq-cat="webapp" aria-pressed="false">Webapp &amp; Study</button>
          <button type="button" class="filter-pill" data-faq-cat="community" aria-pressed="false">Community &amp; License</button>
        </div>
      </div>

      <div class="faq-list" id="faq-list"></div>
    </div>
  </section>"""

    return render_shell(
        prefix="..",
        active_nav="faq",
        title="Frequently Asked Questions | Hell'sGate",
        description="Answers on Hell'sGate installation, Terms & crash reporting, Hello Hell'sGate widget scope, Desktop Accent Theme, multi-account CLI pools, Brave webapp isolation, and Apache-2.0 License.",
        body_html=body,
    )


def render_community_html() -> str:
    discord_welcome = "\n".join([
        "Welcome to Hell'sGate — MadBoy11's local-first Python command center, Command Dictionary, Multi-Account Agent Orchestrator, Knowledge Studio & SHA-256 Plugin Store.",
        "",
        "Start Here:",
        "• Docs & Portal: https://madboy11.github.io/Hells-Gate/docs/",
        "• Plugin Store & SDK: https://madboy11.github.io/Hells-Gate/plugins/",
        "• Project FAQs: https://madboy11.github.io/Hells-Gate/faq/",
        "• Support MadBoy11: https://buymeacoffee.com/Madboy11",
        "",
        "Community Rules:",
        "1. Be constructive (follow CODE_OF_CONDUCT.md).",
        "2. Never share API keys, OAuth tokens, or unredacted logs — use hellsgate report preview first.",
        "3. Preserve Apache-2.0 LICENSE and NOTICE attribution to MadBoy11 on all redistributions & derivatives.",
        "4. Include `hellsgate doctor --json` inside #help-install-and-os forum threads.",
    ])

    body = f"""  <section class="page-intro">
    <div class="wrap">
      <div class="section-head" style="margin-bottom:0;">
        <div>
          <h1 class="page-title">Community, Discord Blueprint &amp; Governance</h1>
          <p class="page-lead">
            Structured channels for plugin creators, Linux/macOS/Windows power users, Study Hub learners, and contributors — plus a ready-to-deploy Discord server layout with GitHub Webhooks.
          </p>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          <a class="btn btn-primary" href="https://discord.gg/Rteh3WXXph" target="_blank" rel="noopener noreferrer">
            <span>Join Discord Server</span>
            <svg class="ico" aria-hidden="true"><use href="#i-external"/></svg>
          </a>
          <a class="btn" href="https://github.com/Madboy11/Hells-Gate/blob/main/docs/COMMUNITY.md" target="_blank" rel="noopener noreferrer">
            <span>Full Guide on GitHub</span>
            <svg class="ico" aria-hidden="true"><use href="#i-external"/></svg>
          </a>
        </div>
      </div>
    </div>
  </section>

  <section class="section-pad" id="community">
    <div class="wrap">
      <div class="section-head">
        <div>
          <h2 class="section-title">Ways to participate &amp; contribute</h2>
          <p class="section-lead">Choose a contribution track below or set up your team server using our blueprint.</p>
        </div>
      </div>
      <div class="community-grid">
        <article class="community-card">
          <div>
            <h3>Submit Store plugins &amp; OS playbooks</h3>
            <p>
              Tag pure-Python <code class="mono">python -I</code> packs with <code class="mono">hellgate-plugin</code> and submit PRs to <code class="mono">registry/community-plugins.json</code>, or contribute missing <code class="mono">linux</code>, <code class="mono">macos</code>, and <code class="mono">windowsPs</code> commands.
            </p>
          </div>
          <a class="text-link" href="../plugins/index.html#store-builder">
            <span>Open Plugin Workbench</span>
            <svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg>
          </a>
        </article>

        <article class="community-card">
          <div>
            <h3>Share Study Pathways &amp; desktop rices</h3>
            <p>
              Share Drop-Syllabus roadmaps for engineering, CS, and cloud certifications via Discussions, alongside GTK4/Matugen/Hyprland screenshots powered by <code class="mono">desktop-accent-theme</code> and <code class="mono">hyprland-wayland-pack</code>.
            </p>
          </div>
          <a class="text-link" href="https://github.com/Madboy11/Hells-Gate/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener noreferrer">
            <span>Read CONTRIBUTING.md</span>
            <svg class="ico" aria-hidden="true"><use href="#i-external"/></svg>
          </a>
        </article>

        <article class="community-card">
          <div>
            <h3>Zero-PII bug triage &amp; Apache-2.0 License</h3>
            <p>
              Preview redacted bug drafts cleanly via <code class="mono">hellsgate report preview</code>. Open-source under Apache-2.0 (free to use, modify &amp; sell) while preserving mandatory credit to <strong>MadBoy11</strong> in <code class="mono">NOTICE</code>.
            </p>
          </div>
          <a class="text-link" href="https://github.com/Madboy11/Hells-Gate/issues/new/choose" target="_blank" rel="noopener noreferrer">
            <span>Open GitHub Issues</span>
            <svg class="ico" aria-hidden="true"><use href="#i-external"/></svg>
          </a>
        </article>
      </div>

      <div class="doc-prose" style="margin-top:44px;max-width:78ch;">
        <h2>Discord Server Setup Blueprint (5-Minute Setup)</h2>
        <p>
          Discord server creation requires your personal Discord login, 2FA, and interactive hCaptcha verification. Use the verified blueprint below inside Discord (<strong>Community Mode enabled</strong> for searchable Forum threads) and connect GitHub Releases/PRs without any bot code.
        </p>

        <div class="doc-table-wrap">
          <table class="doc-table">
            <thead>
              <tr><th>Category</th><th>Channels</th><th>Purpose</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>Threshold</strong></td><td><code>#welcome-and-rules</code>, <code>#announcements</code>, <code>#github-feed</code>, <code>#faq-and-quickstart</code></td><td>License rules, releases &amp; native GitHub Webhook feed</td></tr>
              <tr><td><strong>Support Desk</strong></td><td>Forum <code>#help-install-and-os</code>, Forum <code>#help-agents-and-quotas</code>, <code>#help-study-and-vaults</code></td><td>Tag threads by Linux / macOS / Windows with <code>hellsgate doctor</code> output</td></tr>
              <tr><td><strong>Foundry &amp; Plugins</strong></td><td>Forum <code>#plugin-store-showcase</code>, <code>#plugin-sdk-dev</code>, <code>#setups-and-rice</code>, <code>#command-suggestions</code></td><td>AST/SDK reviews, desktop theme showcases &amp; missing command requests</td></tr>
              <tr><td><strong>Study &amp; Voice</strong></td><td><code>#focus-accountability</code>, <code>#study-pathways</code>, <code>Pomodoro Silent Cowork</code></td><td>50/10 focus sessions &amp; community syllabus templates</td></tr>
            </tbody>
          </table>
        </div>

        <h3>Copy-ready #welcome-and-rules post</h3>
        <div class="doc-code-wrap">
          <div class="doc-code-bar">
            <span class="doc-code-label">Discord #welcome-and-rules template</span>
            <button type="button" class="btn btn-sm" data-copy-code="1" data-copy-msg="Copied Discord welcome template">Copy rules</button>
          </div>
          <pre class="doc-pre"><code>{html.escape(discord_welcome)}</code></pre>
        </div>

        <h3>Connect GitHub releases &amp; PRs natively via Webhook</h3>
        <ol class="doc-steps">
          <li>In Discord, open <strong>#github-feed &rarr; Edit Channel &rarr; Integrations &rarr; Webhooks &rarr; New Webhook</strong> and copy the URL.</li>
          <li>On GitHub (<strong>Settings &rarr; Webhooks &rarr; Add webhook</strong>), paste the Discord URL with <code>/github</code> appended at the end (<code class="mono">https://discord.com/api/webhooks/&lt;id&gt;/&lt;token&gt;/github</code>), set content type <code>application/json</code>, and subscribe to <strong>Releases</strong>, <strong>Pull requests</strong>, <strong>Issues</strong>, and <strong>Discussions</strong>.</li>
          <li>Official permanent invite link wired across the repo: <a href="https://discord.gg/Rteh3WXXph" target="_blank" rel="noopener noreferrer"><code>https://discord.gg/Rteh3WXXph</code></a>.</li>
        </ol>
      </div>
    </div>
  </section>"""

    return render_shell(
        prefix="..",
        active_nav="community",
        title="Community & Discord Blueprint | Hell'sGate",
        description="Hell'sGate community growth tracks, Contribution guidelines, Apache-2.0 attribution policy, and copy-paste Discord Server Blueprint with GitHub webhooks.",
        body_html=body,
    )


def render_doc_block(sec: dict[str, Any]) -> str:
    sid = html.escape(sec["id"], quote=True)
    parts = [f'<h2 id="{sid}">{inline_md(sec["heading"])}</h2>']

    if sec.get("media"):
        m = sec["media"]
        parts.append(
            f'<div class="doc-media-frame"><img src="../{html.escape(m["src"], quote=True)}" alt="{html.escape(m["alt"], quote=True)}" loading="lazy" width="1440" height="900"></div>'
        )

    for p in sec.get("paragraphs", []):
        parts.append(f"<p>{inline_md(p)}</p>")

    if sec.get("bullets"):
        lis = "\n".join(f"  <li>{inline_md(item)}</li>" for item in sec["bullets"])
        parts.append(f'<ul class="doc-bullets">\n{lis}\n</ul>')

    if sec.get("steps"):
        lis = "\n".join(f"  <li>{inline_md(item)}</li>" for item in sec["steps"])
        parts.append(f'<ol class="doc-steps">\n{lis}\n</ol>')

    if sec.get("callout"):
        c = sec["callout"]
        tone = c.get("tone", "accent")
        cls = "doc-callout" + (f" is-{tone}" if tone in ("info", "neutral") else "")
        parts.append(
            f'<aside class="{cls}">\n'
            f'  <div class="doc-callout-head"><svg class="ico" aria-hidden="true"><use href="#i-info"/></svg><span>{inline_md(c["title"])}</span></div>\n'
            f'  <p>{inline_md(c["body"])}</p>\n'
            "</aside>"
        )

    if sec.get("code"):
        cd = sec["code"]
        parts.append(
            '<div class="doc-code-wrap">\n'
            f'  <div class="doc-code-bar"><span class="doc-code-label">{html.escape(cd["label"])}</span>'
            '<button type="button" class="btn btn-sm" data-copy-code="1">Copy snippet</button></div>\n'
            f'  <pre class="doc-pre"><code>{html.escape(cd["text"])}</code></pre>\n'
            "</div>"
        )

    if sec.get("table"):
        tb = sec["table"]
        ths = "".join(f'<th scope="col">{inline_md(h)}</th>' for h in tb["headers"])
        trs = []
        for row in tb["rows"]:
            tds = "".join(f"<td>{inline_md(cell)}</td>" for cell in row)
            trs.append(f"<tr>{tds}</tr>")
        parts.append(
            '<div class="doc-table-wrap"><table class="doc-table">'
            f"<thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody>"
            "</table></div>"
        )

    return "\n".join(parts)


def render_docs_sidebar(current_slug: str) -> str:
    groups: list[tuple[str, list[dict[str, Any]]]] = []
    seen_groups: dict[str, list[dict[str, Any]]] = {}
    for page in DOC_PAGES:
        grp = page["group"]
        if grp not in seen_groups:
            seen_groups[grp] = []
            groups.append((grp, seen_groups[grp]))
        seen_groups[grp].append(page)

    chunks = []
    for grp_name, items in groups:
        lis = []
        for item in items:
            cur = ' aria-current="page"' if item["slug"] == current_slug else ""
            lis.append(
                f'        <li><a class="docs-side-link" href="./{html.escape(item["slug"], quote=True)}"{cur}>'
                f'<svg class="ico" aria-hidden="true"><use href="{html.escape(item["icon"], quote=True)}"/></svg>'
                f'<span>{html.escape(item["nav_title"])}</span></a></li>'
            )
        chunks.append(
            f'    <div class="docs-group">\n      <div class="docs-group-label">{html.escape(grp_name)}</div>\n'
            f'      <ul class="docs-side-list">\n{chr(10).join(lis)}\n      </ul>\n    </div>'
        )

    chunks.append(
        '    <hr class="docs-side-divider">\n'
        '    <div class="docs-group">\n'
        '      <div class="docs-group-label">Portal &amp; Resources</div>\n'
        '      <ul class="docs-side-list">\n'
        '        <li><a class="docs-side-link" href="../plugins/index.html"><svg class="ico" aria-hidden="true"><use href="#i-puzzle"/></svg><span>Plugin Store &amp; Builder</span></a></li>\n'
        '        <li><a class="docs-side-link" href="../faq/index.html"><svg class="ico" aria-hidden="true"><use href="#i-help"/></svg><span>FAQ</span></a></li>\n'
        '        <li><a class="docs-side-link" href="../community/index.html"><svg class="ico" aria-hidden="true"><use href="#i-users"/></svg><span>Community &amp; Discord Kit</span></a></li>\n'
        '        <li><a class="docs-side-link" href="https://github.com/Madboy11/Hells-Gate/wiki" target="_blank" rel="noopener noreferrer"><svg class="ico" aria-hidden="true"><use href="#i-external"/></svg><span>GitHub Wiki Mirror</span></a></li>\n'
        "      </ul>\n    </div>"
    )
    return "\n".join(chunks)


def render_doc_page(idx: int) -> str:
    page = DOC_PAGES[idx]
    prev_page = DOC_PAGES[idx - 1] if idx > 0 else None
    next_page = DOC_PAGES[idx + 1] if idx + 1 < len(DOC_PAGES) else None

    toc_items = "\n".join(
        f'        <li><a class="docs-toc-link" href="#{html.escape(sec["id"], quote=True)}">{html.escape(sec["heading"].replace("`", ""))}</a></li>'
        for sec in page["sections"]
    )

    pager_links = []
    if prev_page:
        pager_links.append(
            f'<a class="doc-pager-link" href="./{html.escape(prev_page["slug"], quote=True)}">'
            f'<span class="doc-pager-dir"><svg class="ico" aria-hidden="true"><use href="#i-arrow-left"/></svg> Previous</span>'
            f'<span class="doc-pager-title">{html.escape(prev_page["nav_title"])}</span></a>'
        )
    else:
        pager_links.append("<div></div>")
    if next_page:
        pager_links.append(
            f'<a class="doc-pager-link is-next" href="./{html.escape(next_page["slug"], quote=True)}">'
            f'<span class="doc-pager-dir">Next <svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg></span>'
            f'<span class="doc-pager-title">{html.escape(next_page["nav_title"])}</span></a>'
        )

    blocks_html = "\n\n".join(render_doc_block(sec) for sec in page["sections"])

    body = f"""  <div class="docs-mobile-bar">
    <button type="button" class="docs-mobile-toggle" id="docs-mobile-toggle" aria-expanded="false" aria-controls="docs-sidebar">
      <span>In Docs: {html.escape(page["nav_title"])}</span>
      <svg class="ico" aria-hidden="true"><use href="#i-chevron"/></svg>
    </button>
  </div>

  <div class="wrap wrap-docs docs-layout">
    <aside class="docs-sidebar" id="docs-sidebar" aria-label="Documentation chapters">
{render_docs_sidebar(page["slug"])}
    </aside>

    <article class="docs-main doc-prose">
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="../index.html">Home</a>
        <span aria-hidden="true">/</span>
        <a href="./index.html">Docs</a>
        <span aria-hidden="true">/</span>
        <span>{html.escape(page["group"])}</span>
        <span aria-hidden="true">/</span>
        <span>{html.escape(page["nav_title"])}</span>
      </nav>

      <h1 class="doc-h1">{inline_md(page["title"])}</h1>
      <p class="doc-lead">{inline_md(page["lead"])}</p>

{blocks_html}

      <nav class="doc-pager" aria-label="Adjacent documentation chapters">
        {"".join(pager_links)}
      </nav>
    </article>

    <aside class="docs-toc" aria-label="On this page">
      <div class="docs-toc-title">On this page</div>
      <ul class="docs-toc-list">
{toc_items}
      </ul>
      <div class="docs-toc-meta">
        <a class="text-link" href="../plugins/index.html#store-builder"><span>Plugin Starter Files</span><svg class="ico" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>
        <a class="text-link" href="https://github.com/Madboy11/Hells-Gate/issues/new/choose" target="_blank" rel="noopener noreferrer"><span>Report Doc Issue</span><svg class="ico" aria-hidden="true"><use href="#i-external"/></svg></a>
      </div>
    </aside>
  </div>"""

    return render_shell(
        prefix="..",
        active_nav="docs",
        title=f"{page['nav_title']} | Hell'sGate Docs",
        description=page["lead"].replace("`", ""),
        body_html=body,
    )


def build_search_index(root: Path) -> str:
    items: list[dict[str, str]] = [
        {"title": "Home & 1-Command Installer", "desc": "Install Hell'sGate on Linux, macOS, or Windows in one command", "kind": "Page", "href": "index.html", "keywords": "install curl powershell uv pip"},
        {"title": "Community Plugin Store & SDK Workbench", "desc": "Browse all 5 Store packs, sandbox security, and 4 starter file templates", "kind": "Plugins", "href": "plugins/index.html", "keywords": "plugin store ui:theme desktop-accent-theme hello-hellgate-plugin"},
        {"title": "Frequently Asked Questions (FAQ)", "desc": "Answers about installs, Hello Hell'sGate vs desktop widgets, quotas & Brave webapp", "kind": "FAQ", "href": "faq/index.html", "keywords": "desktop widget brave restore update quota failover license"},
        {"title": "Community & Discord Server Blueprint", "desc": "Discord setup layout, welcome rules, webhook config & contributing tracks", "kind": "Community", "href": "community/index.html", "keywords": "discord webhook community license rules"},
    ]

    for page in DOC_PAGES:
        items.append({
            "title": f"Docs: {page['title'].replace('`', '')}",
            "desc": page["lead"].replace("`", "")[:140],
            "kind": "Docs",
            "href": f"docs/{page['slug']}",
            "keywords": page["group"],
        })
        for sec in page["sections"]:
            items.append({
                "title": sec["heading"].replace("`", ""),
                "desc": f"{page['nav_title']} · {page['group']}",
                "kind": "Section",
                "href": f"docs/{page['slug']}#{sec['id']}",
                "keywords": " ".join(sec.get("paragraphs", []) + sec.get("bullets", []))[:180],
            })

    reg_path = root / "registry" / "community-plugins.json"
    if reg_path.is_file():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        for p in reg.get("plugins", []):
            items.append({
                "title": f"Plugin: {p['name']} ({p['id']})",
                "desc": p.get("description", "")[:140],
                "kind": "Store",
                "href": f"plugins/index.html#pack-{p['id']}",
                "keywords": " ".join(p.get("permissions", []) + p.get("tags", [])),
            })

    return f'"use strict";\nwindow.HELLSGATE_SEARCH_INDEX = {json.dumps(items, indent=2)};\n'


def compute_expected_files(root: Path) -> dict[Path, str]:
    web = root / "website"
    files: dict[Path, str] = {
        web / "index.html": render_home_html(),
        web / "plugins" / "index.html": render_plugins_html(),
        web / "faq" / "index.html": render_faq_html(),
        web / "community" / "index.html": render_community_html(),
        web / "assets" / "search-index.js": build_search_index(root),
    }
    for idx, page in enumerate(DOC_PAGES):
        files[web / "docs" / page["slug"]] = render_doc_page(idx)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or verify Hell'sGate multi-page static website.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if any generated file is stale or missing.")
    args = parser.parse_args(argv)

    expected = compute_expected_files(ROOT)
    if args.check:
        stale = []
        for path, content in expected.items():
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                stale.append(str(path.relative_to(ROOT)))
        if stale:
            print(f"Stale or missing generated website files: {stale}", file=sys.stderr)
            return 1
        print(f"All {len(expected)} multi-page website files are up to date.")
        return 0

    for path, content in expected.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"Generated {len(expected)} multi-page website files cleanly under website/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
