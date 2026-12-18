"use strict";

(function () {
  const INSTALL_SNIPPETS = {
    auto: "curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash",
    uv: "uv tool install git+https://github.com/Madboy11/Hells-Gate.git && hellsgate open",
    pip: "python3 -m pip install git+https://github.com/Madboy11/Hells-Gate.git && hellsgate open",
    windows: "irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex",
  };

  const INSTALL_META = {
    auto: "Auto-installs uv, Python 3.12 (if < 3.11), PATH & daemon",
    uv: "Manual uv install · hellsgate open auto-starts daemon",
    pip: "Manual pip install · hellsgate open auto-starts daemon",
    windows: "PowerShell 5.1+/7+ · auto-installs uv, Python 3.12 & task",
  };

  const SHOWCASE_VIEWS = {
    overview: {
      src: "./assets/media/hero-overview.png",
      alt: "Hell'sGate Overview workspace showing the 60-tick focus chronometer, mastery horizon chart, study pathways, and agent status",
    },
    commands: {
      src: "./assets/media/commands-dict.png",
      alt: "Hell'sGate Command & Terminal Help Center showing host-OS auto-filtered everyday commands, search, and Switch OS selector",
    },
    plugins: {
      src: "./assets/media/plugins-store.png",
      alt: "Hell'sGate Plugins & Store Foundry view displaying the 4-step sandbox pipeline, Desktop Accent Theme, and all 5 Store packs",
    },
    agents: {
      src: "./assets/media/agents-keys.png",
      alt: "Hell'sGate Agents & Keys tab showing connected CLIs, isolated account quotas, auto-failover controls, shared history toggle, and API key routing",
    },
    graph: {
      src: "./assets/media/vault-graph.png",
      alt: "Hell'sGate Knowledge Studio showing the interactive 60fps Markdown vault graph and live agent file timeline",
    },
  };

  const FALLBACK_COMMUNITY_REGISTRY = {
    schemaVersion: 1,
    registryName: "Hell'sGate Community Plugin Store",
    updatedAt: "2026-12-17",
    submitGuideUrl: "../docs/plugin-sdk.html#publishing",
    plugins: [
      {
        id: "hello-hellgate-plugin",
        name: "Hello Hell'sGate",
        version: "0.1.0",
        author: "MadBoy11",
        license: "MIT",
        category: "Starter & SDK",
        description:
          "Official starter extension demonstrating declarative dashboard widgets and custom Command Dictionary entries.",
        permissions: ["commands:contribute", "ui:widget"],
        tags: ["starter", "sdk", "example", "widget"],
        bundledPack: "hello-hellgate-plugin",
        repoUrl: "https://github.com/Madboy11/Hells-Gate/tree/main/examples/hello-hellgate-plugin",
      },
      {
        id: "docker-ops-pack",
        name: "Docker & Compose Ops Pack",
        version: "0.1.0",
        author: "Hell'sGate Community",
        license: "MIT",
        category: "Containers",
        description:
          "Cross-OS Docker & Compose cleanup, live log tailing, volume inspection, and sandboxed readiness widget.",
        permissions: ["commands:contribute", "ui:widget"],
        tags: ["docker", "compose", "containers", "devops"],
        bundledPack: "docker-ops-pack",
        repoUrl: "../docs/plugin-sdk.html#store-packs",
      },
      {
        id: "git-worktree-flow",
        name: "Git Worktree & PR Flow",
        version: "0.1.0",
        author: "Hell'sGate Community",
        license: "MIT",
        category: "Git & VCS",
        description:
          "Parallel git worktree helpers, reflog rescue commands, PR review checkout, and branch hygiene overview widget.",
        permissions: ["commands:contribute", "ui:widget"],
        tags: ["git", "worktree", "github", "workflow"],
        bundledPack: "git-worktree-flow",
        repoUrl: "../docs/plugin-sdk.html#store-packs",
      },
      {
        id: "hyprland-wayland-pack",
        name: "Hyprland & Wayland Rice Kit",
        version: "0.1.0",
        author: "Hell'sGate Community",
        license: "MIT",
        category: "Desktop & Wayland",
        description:
          "Hyprland compositor live clients/monitors diagnostics, XDG portal reload, PipeWire recovery, and bar status card.",
        permissions: ["commands:contribute", "ui:widget"],
        tags: ["hyprland", "wayland", "linux", "rice"],
        bundledPack: "hyprland-wayland-pack",
        repoUrl: "../docs/plugin-sdk.html#store-packs",
      },
      {
        id: "desktop-accent-theme",
        name: "Desktop Accent Theme",
        version: "0.2.0",
        author: "Hell'sGate Community",
        license: "MIT",
        category: "Appearance & Themes",
        description:
          "Mirrors Linux (GTK4/Matugen/Ryoku/KDE/Waybar/Hypr/Terminals/GNOME), macOS, or Windows palettes with monotonic dark contrast & border tinting.",
        permissions: ["ui:theme", "ui:widget"],
        tags: ["theme", "accent", "matugen", "ryoku", "kde", "gtk4", "appearance"],
        bundledPack: "desktop-accent-theme",
        repoUrl: "../docs/plugin-sdk.html#ui-theme",
      },
    ],
  };

  const PACK_DETAILS = {
    "hello-hellgate-plugin": [
      { label: "Role", value: "Official SDK v1 starter reference (examples/hello-hellgate-plugin)" },
      { label: "Commands", value: "1 cross-OS sample ('Quick workspace status check': git status -sb && df -h .)" },
      { label: "Overview widget", value: "In-app card inside #overview (pathways/agents counts) — NOT a desktop overlay" },
    ],
    "docker-ops-pack": [
      { label: "Commands", value: "3 cross-OS playbooks: compact docker ps table, compose logs -f --tail=120, safe cache/container prune" },
      { label: "Overview widget", value: "Readiness card inside #overview with copyable container inspection commands" },
      { label: "Install", value: "Offline-ready Store pack; pins SHA-256 on Trust & enable" },
    ],
    "git-worktree-flow": [
      { label: "Commands", value: "3 cross-OS workflows: parallel git worktree add, git reflog -n 20 rescue, gh pr checkout && gh pr checks" },
      { label: "Overview widget", value: "Parallel branch & worktree summary card inside #overview" },
      { label: "Use case", value: "Run multiple isolated coding CLIs against sibling branches without checkout conflicts" },
    ],
    "hyprland-wayland-pack": [
      { label: "Commands", value: "3 Wayland helpers: hyprctl monitors & clients JSON dump, XDG Desktop Portal restart, PipeWire/WirePlumber reload" },
      { label: "Overview widget", value: "Live Hyprland/Wayland diagnostic quick-actions card inside #overview" },
      { label: "Cross-OS note", value: "Audio recovery maps to systemd on Linux, coreaudiod on macOS, Audiosrv on Windows" },
    ],
    "desktop-accent-theme": [
      { label: "Theme sync (v0.2.0)", value: "Mirrors Linux GTK4/Matugen/Ryoku/KDE/Waybar/Hypr/Terminals/Pywal/GNOME, macOS & Windows DWM" },
      { label: "Contrast & borders", value: "Monotonic dark text hierarchy (--text > --text-2 > --muted >= 4.5:1), border tinting & live Resync desktop" },
      { label: "Modes & widget", value: "Switch Full desktop surfaces vs Accent highlight only in #plugins + auto focus refresh & #overview badge" },
    ],
  };

  const BUILDER_FILES = {
    manifest: {
      label: "hellgate-plugin.json",
      code: [
        "{",
        '  "schemaVersion": 1,',
        '  "id": "my-dev-pack",',
        '  "name": "My Dev Pack",',
        '  "version": "0.1.0",',
        '  "minAppVersion": "0.1.0",',
        '  "author": "YourGitHubHandle",',
        '  "license": "MIT",',
        '  "description": "Cross-OS commands, widgets, and dark themes.",',
        '  "permissions": ["commands:contribute", "ui:widget", "ui:theme"],',
        '  "entrypoints": {',
        '    "python": "plugin.py",',
        '    "commands": "commands.json",',
        '    "theme": "theme.json"',
        "  }",
        "}",
      ].join("\n"),
    },
    python: {
      label: "plugin.py",
      code: [
        '"""Sandboxed plugin entrypoint executed via python -I."""',
        "import json, os, sys",
        "",
        "def handle(req: dict) -> dict:",
        '    action = req.get("action") or "health"',
        '    ctx = req.get("context") or {}',
        '    if action == "health":',
        '        pid = os.environ.get("HELLGATE_PLUGIN_ID")',
        '        return {"ok": True, "pluginId": pid, "version": "0.1.0"}',
        '    if action == "widget":',
        '        agents = str(ctx.get("connectedPlatforms", 0))',
        "        return {",
        '            "ok": True,',
        '            "widget": {',
        '                "title": "Workspace Check",',
        '                "subtitle": "In-app #overview card via textContent",',
        '                "badge": "v0.1.0",',
        '                "stats": [{"label": "Agents", "value": agents}],',
        '                "items": [{',
        '                    "title": "Run diagnostics",',
        '                    "detail": "Verify OS setup",',
        '                    "command": "hellsgate doctor --json",',
        "                }],",
        "            },",
        "        }",
        '    return {"ok": False, "error": f"Unknown: {action}"}',
        "",
        'if __name__ == "__main__":',
        '    req = json.loads(sys.stdin.read() or "{}")',
        "    print(json.dumps(handle(req)))",
      ].join("\n"),
    },
    commands: {
      label: "commands.json",
      code: [
        "[",
        "  {",
        '    "id": "my-dev-pack-ports",',
        '    "category": "DevOps Pack",',
        '    "title": "Show listening TCP/UDP sockets",',
        '    "summary": "List active listening ports and PIDs.",',
        '    "linux": "ss -tulpn",',
        '    "macos": "lsof -iTCP -sTCP:LISTEN -nP",',
        '    "windowsPs": "Get-NetTCPConnection -State Listen",',
        '    "windowsCmd": "netstat -ano | findstr LISTENING",',
        '    "flags": ["-tulpn: show TCP/UDP sockets with process IDs"],',
        '    "risk": "safe",',
        '    "tags": ["ports", "network", "sockets"]',
        "  }",
        "]",
      ].join("\n"),
    },
    theme: {
      label: "theme.json",
      code: [
        "{",
        '  "name": "Copper Twilight",',
        '  "source": "Static theme.json pack",',
        '  "tokensFull": {',
        '    "--accent": "#38bdf8",',
        '    "--accent-ink": "#0b1116",',
        '    "--accent-text": "#67d3ff",',
        '    "--accent-soft": "rgba(56, 189, 248, 0.14)",',
        '    "--border-accent": "rgba(56, 189, 248, 0.36)",',
        '    "--bg-deep": "#0b0e12",',
        '    "--bg": "#10151b",',
        '    "--surface": "#161d26",',
        '    "--surface-2": "#1f2834",',
        '    "--surface-3": "#273342",',
        '    "--text": "#edf2f7",',
        '    "--text-2": "#bac5d3",',
        '    "--muted": "#95a3b5"',
        "  },",
        '  "tokensAccent": {',
        '    "--accent": "#38bdf8",',
        '    "--accent-ink": "#0b1116",',
        '    "--accent-text": "#67d3ff",',
        '    "--accent-soft": "rgba(56, 189, 248, 0.14)",',
        '    "--border-accent": "rgba(56, 189, 248, 0.36)"',
        "  }",
        "}",
      ].join("\n"),
    },
  };

  const FAQ_ITEMS = [
    {
      id: "faq-zero-deps",
      cat: "general",
      catLabel: "General & Install",
      q: "Do I need Python 3.11+, uv, or a second command to start the dashboard?",
      a: [
        "No. Both scripts/install.sh (Linux/macOS) and scripts/install.ps1 (Windows) automatically install uv, provision managed Python 3.12 if your host Python is missing or older than 3.11, configure PATH, install hellsgate, register your background OS service, sync all 7 bundled AI skills, verify GET /api/health, and open the window.",
        "Even after manual uv tool install or pip install, running hellsgate open or hellsgate toggle checks if the daemon is reachable and auto-starts it transparently.",
      ],
      code: {
        label: "Verify installation on any OS",
        text: "hellsgate doctor --json && hellsgate toggle",
      },
    },
    {
      id: "faq-cli-name",
      cat: "general",
      catLabel: "General & Install",
      q: "Why is the command hellsgate instead of hellgate, and does hellgate still work?",
      a: [
        "The primary CLI command, installers, help output, docs, and website use hellsgate to match Hell'sGate directly. For convenience and existing keybindings, hellgate remains packaged as an identical compatibility alias.",
      ],
    },
    {
      id: "faq-starter-widget",
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "What is Hello Hell'sGate (hello-hellgate-plugin), and is it a desktop widget?",
      a: [
        "Hello Hell'sGate (hello-hellgate-plugin) is the official starter reference extension for developers learning the SDK. It contributes one cross-OS Command Dictionary entry ('Quick workspace status check') and one declarative stats card.",
        "It is NOT an OS floating desktop or wallpaper widget. In Hell'sGate, ui:widget renders strictly as a card inside Overview (#overview -> Trusted community plugin widgets) using safe DOM textContent nodes. You can Disable or Remove it anytime inside Plugins & Store (#plugins).",
      ],
    },
    {
      id: "faq-plugin-store",
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "Where do I browse, install, and build plugins?",
      a: [
        "Open Foundry -> Plugins & Store (#plugins) inside Hell'sGate (or click Open Plugins & Store -> inside Settings). Online, every curated pack plus the copy-ready SDK starter templates are right in the Plugins page.",
        "To build your own, run hellsgate plugin init my-pack (or use the in-app Developer kit). If you run coding AI agents after hellsgate skills install, the bundled hellsgate skill automatically guides your agent through every AST and python -I constraint.",
      ],
    },
    {
      id: "faq-desktop-theme",
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "How does Desktop Accent Theme stay dark and readable across Linux, macOS, and Windows?",
      a: [
        "The bundled desktop-accent-theme plugin reads your Linux GTK 4, Matugen Obsidian, GTK 3, Waybar, Hyprland, Pywal, or GNOME gsettings colors (plus macOS AppleAccentColor and Windows DWM AccentColor). It clamps surface luminance at <= 0.08, enforces >= 4.5:1 button ink contrast and >= 7.0:1 primary text contrast, and lets you switch between Full desktop surfaces and Accent highlight only.",
      ],
    },
    {
      id: "faq-sha-tamper",
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "Why do plugins install disabled and flip to tampered when files change?",
      a: [
        "Hell'sGate uses zero-trust SHA-256 pinning. Every newly installed pack stays disabled until you inspect its permissions and click Trust & enable (or run hellsgate plugin enable <id>). If any file changes afterward, execution stops and trustStatus becomes tampered until re-validated.",
      ],
    },
    {
      id: "faq-cli-detection",
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "Why do Claude Code or Codex show Not installed on this system?",
      a: [
        "Hell'sGate never fakes CLI connections. It inspects real executables on PATH (which / where.exe) or at the custom binary path you enter on that platform card, and only allows Connect & Launch when the binary exists.",
      ],
    },
    {
      id: "faq-shared-skills-history",
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "Do parallel accounts lose my skills, MCP servers, or conversation history?",
      a: [
        "No. Isolated accounts keep credentials and OAuth sessions separate while safely symlinking your shared skills, rules, and MCP configs from your primary home directory (removing an account unlinks safely without deleting shared targets). Turning on Share main history links main workspace chat history across parallel AGY accounts.",
      ],
    },
    {
      id: "faq-failover-reclaim",
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "How does AGY Auto-Failover & Reset Reclaim work when a quota runs out?",
      a: [
        "When agy-cli-manager is installed, Hell'sGate tracks 5h & weekly quotas and exposes switchMode (auto vs manual) plus 5 candidate selection strategies (balanced, highest-short, round-robin, consume-first, soonest-reset). On exhaustion or HTTP 429, execution fails over cleanly to the next ready account, skips Keyring-locked accounts without stalling, and automatically reclaims your Pro/default account once its reset timer expires.",
      ],
    },
    {
      id: "faq-webapp-isolated",
      cat: "webapp",
      catLabel: "Webapp & Study",
      q: "How does Hell'sGate stop old webapp windows from restoring or Brave update popups from appearing?",
      a: [
        "When Chromium/Brave --app= launches share your regular Profile 1 directory, Chromium writes app windows into your main browser restore history and shows profile-wide outdated-build banners. Hell'sGate defaults to Isolated webapp browser profile (webappIsolatedProfile: true in Settings), resetting exit_type/exited_cleanly/restore_on_startup and passing crash/update-nag suppression flags automatically.",
      ],
    },
    {
      id: "faq-study-clean",
      cat: "webapp",
      catLabel: "Webapp & Study",
      q: "Why does Study Hub start empty instead of preloading GATE CS?",
      a: [
        "Shared repository installs ship cleanly with zero preloaded syllabus clutter so any learner can drop their own subjects immediately using Drop Syllabus (powered by your routed CLI, external API key, or offline deterministic outline parser) with optional two-way Obsidian Markdown sync.",
      ],
    },
    {
      id: "faq-privacy",
      cat: "community",
      catLabel: "Community & License",
      q: "Does Hell'sGate upload my private notes, API keys, or crash reports?",
      a: [
        "Your notes, commands, prompts, and API keys stay strictly local (127.0.0.1 bind, OS keychains via secret-tool / macOS Keychain / Windows DPAPI, realpath workspace checks). Installers and first-run Terms confirm strictly anonymous crash diagnostics: telemetry.py strips usernames (<user>), home directories (~), hostnames (<host>), emails (<redacted-email>), tokens, and API key prefixes (<redacted-secret>) automatically, deduplicates by stack fingerprint, submits automatically with zero setup via the built-in Cloudflare Worker relay (https://hellsgate-crash-relay.vanshgamer1101.workers.dev), GITHUB_TOKEN, or gh CLI, and duplicate GitHub issues close automatically via workflow.",
      ],
    },
    {
      id: "faq-license-discord",
      cat: "community",
      catLabel: "Community & License",
      q: "What license applies, and how is the community Discord organized?",
      a: [
        "Hell'sGate is open-source under the Apache License, Version 2.0 (Apache-2.0): anyone may freely use, modify, build upon, redistribute, and commercially sell Hell'sGate or derivatives, provided LICENSE, copyright notices, and NOTICE attribution crediting Original Author MadBoy11 (https://github.com/Madboy11/Hells-Gate) remain intact on every redistribution. For Forum channels, Plugin Showcases, and the Discord Server Blueprint, see the Community page.",
      ],
    },
    {
      id: "faq-what-is",
      cat: "general",
      catLabel: "General & Install",
      q: "What is Hell'sGate?",
      a: [
        "Hell'sGate (hellsgate) is a local-first Python >=3.11 personal command studio running on http://127.0.0.1:8765/ with zero external PyPI runtime dependencies. It unifies 8 studio rooms across Threshold (Overview, Study Hub, Routine & Habits) and Foundry (Notes & Inbox, Commands, Agents & Keys, Plugins & Store, Settings).",
      ],
    },
    {
      id: "faq-os-support",
      cat: "general",
      catLabel: "General & Install",
      q: "Which operating systems and Linux compositors are supported?",
      a: [
        "Linux (Wayland & X11 with systemd --user, Chromium/Brave/Edge --app=, Hyprland Alt+Space toggle, kitty/ghostty/alacritty/wezterm/foot/konsole/xterm, secret-tool), macOS (Apple Silicon & Intel with LaunchAgent, iTerm2/Terminal.app, Keychain), and Windows 10/11 (Scheduled Task via pythonw.exe, wt.exe/pwsh/CMD, DPAPI).",
      ],
    },
    {
      id: "faq-store-packs",
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "Which plugins come in the official Community Store right now?",
      a: [
        "Five curated offline-ready packs ship in registry/community-plugins.json: desktop-accent-theme (v0.2.0, ui:theme with Ryoku v2.0+/GTK4/Matugen/KDE/macOS/Windows sync & monotonic WCAG clamping), hyprland-wayland-pack, docker-ops-pack, git-worktree-flow, and hello-hellgate-plugin.",
      ],
    },
    {
      id: "faq-build-plugin",
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "How can someone make and publish their own Hell'sGate plugin?",
      a: [
        "Run hellsgate plugin init my-pack (or use Plugins & Store -> Developer kit), implement hellgate-plugin.json plus commands.json, plugin.py, or theme.json, verify with hellsgate plugin validate . --json, push to GitHub with topic hellgate-plugin, and submit a PR adding metadata to registry/community-plugins.json.",
      ],
    },
    {
      id: "faq-launch-cwd",
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "How do I choose a different project folder before spawning a CLI terminal?",
      a: [
        "Leave Prompt for destination folder on every Launch enabled in Settings (askLaunchDirOnEveryLaunch), or pick any folder from the Dir dropdown / Browse picker in Agents & Keys or Overview before clicking Launch, Run parallel, or Relay chat.",
      ],
    },
    {
      id: "faq-existing-obsidian",
      cat: "webapp",
      catLabel: "Webapp & Study",
      q: "What happens if I have existing Obsidian Vaults?",
      a: [
        "Register any local folder in Notes & Inbox (#vaults). Hell'sGate indexes Markdown and .canvas boards in place without copying files out of your vault, resolves [[wikilinks]], supports obsidian:// deep links, and visualizes active agent file touches on the live Knowledge & Agent Graph.",
      ],
    },
    {
      id: "faq-terms-dedup",
      cat: "community",
      catLabel: "Community & License",
      q: "How do installation Terms & Conditions and duplicate crash removal work?",
      a: [
        "install.sh and install.ps1 prompt to accept TERMS.md during installation (pass --accept-terms / -AcceptTerms / HELLGATE_ACCEPT_TERMS=1 for CI); manual pip/uv installs see a one-time modal on first open. Duplicate crash reports are blocked pre-creation by the live Cloudflare Worker relay (updating a compact occurrence counter on the canonical issue) and automatically consolidated and closed by .github/workflows/crash-dedup.yml.",
      ],
    },
  ];

  const state = {
    installMode: "auto",
    shotId: "overview",
    builderFile: "manifest",
    storeSearch: "",
    storePerm: "all",
    faqSearch: "",
    faqCat: "all",
    cmdkIdx: 0,
    registryPlugins: FALLBACK_COMMUNITY_REGISTRY.plugins.slice(),
  };

  let toastTimer = null;

  function rootPrefix() {
    const raw = (document.body && document.body.getAttribute("data-root-prefix")) || ".";
    return raw.replace(/\/+$/, "") || ".";
  }

  function joinRoot(rel) {
    const clean = String(rel || "").replace(/^\/+/, "");
    return rootPrefix() + "/" + clean;
  }

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [key, val] of Object.entries(attrs)) {
        if (val === null || val === undefined || val === false) {
          continue;
        }
        if (key === "className") {
          node.className = String(val);
        } else if (key === "textContent") {
          node.textContent = String(val);
        } else if (key.startsWith("on") && typeof val === "function") {
          node.addEventListener(key.slice(2).toLowerCase(), val);
        } else if (key === "dataset" && typeof val === "object") {
          for (const [dk, dv] of Object.entries(val)) {
            node.dataset[dk] = String(dv);
          }
        } else {
          node.setAttribute(key, val === true ? "" : String(val));
        }
      }
    }
    for (const child of children) {
      if (child === null || child === undefined || child === false) {
        continue;
      }
      if (Array.isArray(child)) {
        for (const nested of child) {
          if (nested !== null && nested !== undefined && nested !== false) {
            node.appendChild(typeof nested === "string" ? document.createTextNode(nested) : nested);
          }
        }
      } else {
        node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
      }
    }
    return node;
  }

  function svgUse(symbolId, cls) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", cls || "ico");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(ns, "use");
    use.setAttribute("href", symbolId);
    svg.appendChild(use);
    return svg;
  }

  function showToast(message) {
    const toast = document.getElementById("site-toast");
    if (!toast) {
      return;
    }
    toast.textContent = message;
    toast.classList.add("is-visible");
    if (toastTimer) {
      clearTimeout(toastTimer);
    }
    toastTimer = setTimeout(function () {
      toast.classList.remove("is-visible");
    }, 2400);
  }

  function fallbackCopy(text, onDone) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      onDone();
    } catch (_err) {
      showToast("Copy blocked by browser context");
    } finally {
      document.body.removeChild(ta);
    }
  }

  function copyText(text, statusEl, customMessage) {
    const doneMsg = customMessage || "Copied to clipboard";
    function markDone() {
      if (statusEl) {
        statusEl.textContent = doneMsg;
      }
      showToast(doneMsg);
    }
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(text).then(markDone, function () {
        fallbackCopy(text, markDone);
      });
    } else {
      fallbackCopy(text, markDone);
    }
  }

  function setupMobileNav() {
    const toggleBtn = document.getElementById("nav-toggle-btn");
    const nav = document.getElementById("site-nav-links");
    if (!toggleBtn || !nav) {
      return;
    }
    function setOpen(open) {
      nav.classList.toggle("is-open", open);
      toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
    }
    toggleBtn.addEventListener("click", function () {
      setOpen(!nav.classList.contains("is-open"));
    });
    nav.addEventListener("click", function (ev) {
      if (ev.target && ev.target.closest("a")) {
        setOpen(false);
      }
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && nav.classList.contains("is-open")) {
        setOpen(false);
        toggleBtn.focus();
      }
    });
  }

  function setupDocsSidebar() {
    const btn = document.getElementById("docs-mobile-toggle");
    const sidebar = document.getElementById("docs-sidebar");
    if (!btn || !sidebar) {
      return;
    }
    btn.addEventListener("click", function () {
      const next = !sidebar.classList.contains("is-open");
      sidebar.classList.toggle("is-open", next);
      btn.setAttribute("aria-expanded", next ? "true" : "false");
    });
    sidebar.addEventListener("click", function (ev) {
      if (ev.target && ev.target.closest("a") && window.innerWidth <= 1000) {
        sidebar.classList.remove("is-open");
        btn.setAttribute("aria-expanded", "false");
      }
    });
  }

  function setupDocsTocHighlight() {
    const links = Array.from(document.querySelectorAll(".docs-toc-link[href^='#']"));
    if (links.length === 0 || typeof IntersectionObserver !== "function") {
      return;
    }
    const targetMap = new Map();
    for (const a of links) {
      const id = a.getAttribute("href").slice(1);
      const target = document.getElementById(id);
      if (target) {
        targetMap.set(target, a);
      }
    }
    if (targetMap.size === 0) {
      return;
    }
    const io = new IntersectionObserver(
      function (entries) {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            links.forEach(function (l) { l.classList.remove("is-active"); });
            const active = targetMap.get(entry.target);
            if (active) {
              active.classList.add("is-active");
            }
            break;
          }
        }
      },
      { rootMargin: "-90px 0px -65% 0px", threshold: 0.05 }
    );
    targetMap.forEach(function (_link, heading) { io.observe(heading); });
  }

  function setupStaticCopyButtons() {
    document.addEventListener("click", function (ev) {
      const btn = ev.target && ev.target.closest("[data-copy-code]");
      if (!btn) {
        return;
      }
      const wrap = btn.closest(".doc-code-wrap");
      const code = wrap && wrap.querySelector("pre code");
      const txt = btn.dataset.copyLiteral || (code ? code.textContent : "");
      if (txt) {
        copyText(txt, null, btn.dataset.copyMsg || "Copied snippet to clipboard");
      }
    });
  }

  function bindTablistKeyboard(container, selector, onSelect) {
    container.addEventListener("keydown", function (ev) {
      const tabs = Array.from(container.querySelectorAll(selector));
      const idx = tabs.indexOf(document.activeElement);
      if (idx < 0) {
        return;
      }
      let next = -1;
      if (ev.key === "ArrowRight" || ev.key === "ArrowDown") {
        next = (idx + 1) % tabs.length;
      } else if (ev.key === "ArrowLeft" || ev.key === "ArrowUp") {
        next = (idx - 1 + tabs.length) % tabs.length;
      } else if (ev.key === "Home") {
        next = 0;
      } else if (ev.key === "End") {
        next = tabs.length - 1;
      }
      if (next >= 0) {
        ev.preventDefault();
        tabs[next].focus();
        onSelect(tabs[next]);
      }
    });
  }

  function setupInstallBox() {
    const tabsWrap = document.querySelector(".install-tabs");
    const codeEl = document.getElementById("hero-install-cmd");
    const metaEl = document.getElementById("hero-install-meta");
    const copyBtn = document.getElementById("btn-copy-install");
    const statusEl = document.getElementById("install-copy-status");
    if (!tabsWrap || !codeEl || !copyBtn) {
      return;
    }

    function selectMode(mode) {
      if (!INSTALL_SNIPPETS[mode]) {
        return;
      }
      state.installMode = mode;
      codeEl.textContent = INSTALL_SNIPPETS[mode];
      if (metaEl && INSTALL_META[mode]) {
        metaEl.textContent = INSTALL_META[mode];
      }
      tabsWrap.querySelectorAll("[data-install]").forEach(function (btn) {
        btn.setAttribute("aria-selected", btn.dataset.install === mode ? "true" : "false");
      });
      if (statusEl) {
        statusEl.textContent = "";
      }
    }

    tabsWrap.addEventListener("click", function (ev) {
      const btn = ev.target && ev.target.closest("[data-install]");
      if (btn) {
        selectMode(btn.dataset.install);
      }
    });
    bindTablistKeyboard(tabsWrap, "[data-install]", function (btn) {
      selectMode(btn.dataset.install);
    });

    copyBtn.addEventListener("click", function () {
      copyText(INSTALL_SNIPPETS[state.installMode], statusEl, "Copied " + state.installMode + " install command");
    });
  }

  function setupShowcase() {
    const bar = document.querySelector(".showcase-bar");
    const img = document.getElementById("showcase-img");
    const panel = document.getElementById("showcase-panel");
    if (!bar || !img || !panel) {
      return;
    }

    function selectShot(shotId) {
      const spec = SHOWCASE_VIEWS[shotId];
      if (!spec) {
        return;
      }
      state.shotId = shotId;
      img.src = joinRoot(spec.src.replace(/^\.\//, ""));
      img.alt = spec.alt;
      bar.querySelectorAll("[data-shot]").forEach(function (btn) {
        const active = btn.dataset.shot === shotId;
        btn.setAttribute("aria-selected", active ? "true" : "false");
        if (active) {
          panel.setAttribute("aria-labelledby", btn.id);
        }
      });
    }

    bar.addEventListener("click", function (ev) {
      const btn = ev.target && ev.target.closest("[data-shot]");
      if (btn) {
        selectShot(btn.dataset.shot);
      }
    });
    bindTablistKeyboard(bar, "[data-shot]", function (btn) {
      selectShot(btn.dataset.shot);
    });
  }

  function renderStore() {
    const grid = document.getElementById("store-grid");
    const countEl = document.getElementById("store-count");
    if (!grid || !countEl) {
      return;
    }

    const q = state.storeSearch.trim().toLowerCase();
    const perm = state.storePerm;
    const all = state.registryPlugins;

    const filtered = all.filter(function (item) {
      const perms = Array.isArray(item.permissions) ? item.permissions : [];
      if (perm !== "all" && !perms.includes(perm)) {
        return false;
      }
      if (!q) {
        return true;
      }
      const haystack = [
        item.id,
        item.name,
        item.author,
        item.category,
        item.description,
        ...(Array.isArray(item.tags) ? item.tags : []),
        ...perms,
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(q);
    });

    countEl.textContent = filtered.length + " of " + all.length + " packs";

    if (filtered.length === 0) {
      const resetBtn = el("button", {
        type: "button",
        className: "btn",
        textContent: "Clear filters",
        onClick: function () {
          state.storeSearch = "";
          state.storePerm = "all";
          const input = document.getElementById("store-search");
          if (input) {
            input.value = "";
          }
          document.querySelectorAll("#store-perm-filters [data-perm]").forEach(function (btn) {
            btn.setAttribute("aria-pressed", btn.dataset.perm === "all" ? "true" : "false");
          });
          renderStore();
        },
      });
      grid.replaceChildren(
        el(
          "div",
          { className: "store-empty" },
          el("p", { textContent: "No community packs match your search or permission filter. Try 'theme', 'docker', or reset filters." }),
          resetBtn
        )
      );
      return;
    }

    const cards = filtered.map(function (item) {
      const installCmd = "hellsgate plugin install " + item.id;
      const perms = Array.isArray(item.permissions) ? item.permissions : [];

      const copyBtn = el(
        "button",
        {
          type: "button",
          className: "btn btn-sm",
          "aria-label": "Copy install command for " + item.name,
          onClick: function () {
            copyText(installCmd, null, "Copied: " + installCmd);
          },
        },
        svgUse("#i-copy"),
        el("span", { textContent: "Copy CLI" })
      );

      let repoHref = item.repoUrl || "";
      let isExternal = /^https?:\/\//i.test(repoHref);
      if (repoHref && !isExternal) {
        repoHref = joinRoot(repoHref.replace(/^\.\.\//, "").replace(/^\.\//, ""));
      } else if (repoHref.includes("wiki/Community-Plugins-Directory")) {
        repoHref = joinRoot("docs/plugin-sdk.html#store-packs");
        isExternal = false;
      }

      const repoLink = repoHref
        ? el(
            "a",
            {
              className: "text-link",
              href: repoHref,
              target: isExternal ? "_blank" : null,
              rel: isExternal ? "noopener noreferrer" : null,
            },
            el("span", { textContent: isExternal ? "Source on GitHub" : "Documentation" }),
            svgUse(isExternal ? "#i-external" : "#i-arrow-right")
          )
        : null;

      const details = Array.isArray(PACK_DETAILS[item.id]) ? PACK_DETAILS[item.id] : [];
      const includesList = details.length > 0
        ? el(
            "ul",
            { className: "store-includes" },
            details.map(function (row) {
              return el("li", null, el("strong", { textContent: row.label + ": " }), row.value);
            })
          )
        : null;

      return el(
        "article",
        { className: "store-card", id: "pack-" + item.id, dataset: { pluginId: item.id } },
        el(
          "div",
          null,
          el(
            "div",
            { className: "store-card-top" },
            el("h3", { textContent: item.name }),
            el("span", { className: "store-card-meta", textContent: (item.category || "Plugin") + " · v" + (item.version || "0.1.0") })
          ),
          el("p", { className: "store-card-desc", textContent: item.description || "" })
        ),
        includesList,
        el(
          "div",
          null,
          el(
            "div",
            { className: "store-perms" },
            perms.map(function (p) {
              return el("span", {
                className: p === "ui:theme" ? "perm-chip is-theme" : "perm-chip",
                textContent: p,
              });
            })
          )
        ),
        el(
          "div",
          null,
          el(
            "div",
            { className: "store-cmd-row" },
            el("code", { className: "store-cmd-code", textContent: installCmd }),
            copyBtn
          ),
          el(
            "div",
            { className: "store-card-links" },
            el("span", { textContent: "By " + (item.author || "Community") + " · " + (item.license || "MIT") }),
            repoLink
          )
        )
      );
    });

    grid.replaceChildren(...cards);
  }

  function setupStore() {
    const grid = document.getElementById("store-grid");
    if (!grid) {
      return;
    }
    const searchInput = document.getElementById("store-search");
    const filterWrap = document.getElementById("store-perm-filters");

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.storeSearch = searchInput.value || "";
        renderStore();
      });
    }

    if (filterWrap) {
      filterWrap.addEventListener("click", function (ev) {
        const btn = ev.target && ev.target.closest("[data-perm]");
        if (!btn) {
          return;
        }
        state.storePerm = btn.dataset.perm || "all";
        filterWrap.querySelectorAll("[data-perm]").forEach(function (item) {
          item.setAttribute("aria-pressed", item === btn ? "true" : "false");
        });
        renderStore();
      });
    }

    renderStore();

    if (typeof window.fetch === "function" && window.location && window.location.protocol !== "file:") {
      window
        .fetch(joinRoot("assets/community-plugins.json"), { cache: "no-store" })
        .then(function (resp) {
          if (!resp.ok) {
            throw new Error("HTTP " + resp.status);
          }
          return resp.json();
        })
        .then(function (data) {
          if (data && Array.isArray(data.plugins) && data.plugins.length > 0) {
            state.registryPlugins = data.plugins;
            renderStore();
          }
        })
        .catch(function () {
          // Embedded FALLBACK_COMMUNITY_REGISTRY keeps offline & file:// renders complete
        });
    }
  }

  function setupBuilder() {
    const tabsWrap = document.getElementById("builder-tablist");
    const labelEl = document.getElementById("builder-code-label");
    const preEl = document.getElementById("builder-code-pre");
    const copyBtn = document.getElementById("btn-copy-builder");
    if (!tabsWrap || !labelEl || !preEl) {
      return;
    }

    function selectFile(key) {
      const spec = BUILDER_FILES[key];
      if (!spec) {
        return;
      }
      state.builderFile = key;
      labelEl.textContent = spec.label;
      preEl.textContent = spec.code;
      tabsWrap.querySelectorAll("[data-bfile]").forEach(function (btn) {
        btn.setAttribute("aria-selected", btn.dataset.bfile === key ? "true" : "false");
      });
    }

    tabsWrap.addEventListener("click", function (ev) {
      const btn = ev.target && ev.target.closest("[data-bfile]");
      if (btn) {
        selectFile(btn.dataset.bfile);
      }
    });
    bindTablistKeyboard(tabsWrap, "[data-bfile]", function (btn) {
      selectFile(btn.dataset.bfile);
    });
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        const spec = BUILDER_FILES[state.builderFile] || BUILDER_FILES.manifest;
        copyText(spec.code, null, "Copied " + spec.label);
      });
    }
    selectFile("manifest");
  }

  function renderFaqs() {
    const listEl = document.getElementById("faq-list");
    if (!listEl) {
      return;
    }
    const q = (state.faqSearch || "").trim().toLowerCase();
    const cat = state.faqCat || "all";
    const hashId = (window.location.hash || "").replace(/^#/, "");

    const filtered = FAQ_ITEMS.filter(function (item) {
      if (cat !== "all" && item.cat !== cat) {
        return false;
      }
      if (!q) {
        return true;
      }
      const hay = [item.q, item.catLabel, ...(item.a || []), item.code ? item.code.text : ""].join(" ").toLowerCase();
      return hay.includes(q);
    });

    if (filtered.length === 0) {
      const resetBtn = el("button", {
        type: "button",
        className: "btn",
        textContent: "Clear FAQ filters",
        onClick: function () {
          state.faqSearch = "";
          state.faqCat = "all";
          const input = document.getElementById("faq-search");
          if (input) {
            input.value = "";
          }
          document.querySelectorAll("#faq-cat-filters [data-faq-cat]").forEach(function (btn) {
            btn.setAttribute("aria-pressed", btn.dataset.faqCat === "all" ? "true" : "false");
          });
          renderFaqs();
        },
      });
      listEl.replaceChildren(
        el(
          "div",
          { className: "store-empty" },
          el("p", { textContent: "No FAQ entries match. Try searching for 'widget', 'quota', 'Brave', or 'install'." }),
          resetBtn
        )
      );
      return;
    }

    const nodes = filtered.map(function (item, idx) {
      const answerChildren = (item.a || []).map(function (p) {
        return el("p", { textContent: p });
      });
      if (item.code) {
        answerChildren.push(
          el(
            "div",
            { className: "doc-code-wrap" },
            el(
              "div",
              { className: "doc-code-bar" },
              el("span", { className: "doc-code-label", textContent: item.code.label }),
              el("button", {
                type: "button",
                className: "btn btn-sm",
                textContent: "Copy",
                onClick: function () {
                  copyText(item.code.text, null, "Copied command");
                },
              })
            ),
            el("pre", { className: "doc-pre" }, el("code", { textContent: item.code.text }))
          )
        );
      }

      const summary = el(
        "summary",
        { className: "faq-summary" },
        el(
          "div",
          { className: "faq-q-wrap" },
          el("span", { className: "faq-cat-pill", textContent: item.catLabel }),
          el("span", { className: "faq-q-text", textContent: item.q })
        ),
        svgUse("#i-chevron", "ico faq-chevron")
      );

      const shouldOpen = (hashId && hashId === item.id) || (idx < 2 && cat === "all" && !q && !hashId);
      return el(
        "details",
        { className: "faq-item", id: item.id, open: shouldOpen },
        summary,
        el("div", { className: "faq-answer" }, ...answerChildren)
      );
    });

    listEl.replaceChildren(...nodes);
  }

  function setupFaqs() {
    const listEl = document.getElementById("faq-list");
    if (!listEl) {
      return;
    }
    const searchInput = document.getElementById("faq-search");
    const catWrap = document.getElementById("faq-cat-filters");
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.faqSearch = searchInput.value || "";
        renderFaqs();
      });
    }
    if (catWrap) {
      catWrap.addEventListener("click", function (ev) {
        const btn = ev.target && ev.target.closest("[data-faq-cat]");
        if (!btn) {
          return;
        }
        state.faqCat = btn.dataset.faqCat || "all";
        catWrap.querySelectorAll("[data-faq-cat]").forEach(function (pill) {
          pill.setAttribute("aria-pressed", pill === btn ? "true" : "false");
        });
        renderFaqs();
      });
    }
    window.addEventListener("hashchange", renderFaqs);
    renderFaqs();
  }

  function setupCommandSearch() {
    const dialog = document.getElementById("cmdk-dialog");
    const trigger = document.getElementById("btn-open-search");
    const input = document.getElementById("cmdk-input");
    const results = document.getElementById("cmdk-results");
    const closeBtn = document.getElementById("cmdk-close");
    if (!dialog || !input || !results) {
      return;
    }

    const baseIndex = Array.isArray(window.HELLSGATE_SEARCH_INDEX) ? window.HELLSGATE_SEARCH_INDEX : [];
    const faqEntries = FAQ_ITEMS.map(function (f) {
      return {
        title: f.q,
        desc: "FAQ · " + f.catLabel,
        kind: "FAQ",
        href: "faq/index.html#" + f.id,
        keywords: (f.a || []).join(" ").slice(0, 180),
      };
    });
    const index = baseIndex.concat(faqEntries);
    let filtered = index.slice(0, 10);

    function renderResults() {
      const q = (input.value || "").trim().toLowerCase();
      if (!q) {
        filtered = index.slice(0, 10);
      } else {
        filtered = index
          .filter(function (entry) {
            const hay = [entry.title, entry.desc, entry.kind, entry.keywords || ""].join(" ").toLowerCase();
            return hay.includes(q);
          })
          .slice(0, 14);
      }

      if (state.cmdkIdx >= filtered.length) {
        state.cmdkIdx = 0;
      }

      if (filtered.length === 0) {
        results.replaceChildren(
          el("div", {
            className: "cmdk-empty",
            textContent: "No matching docs, plugins, or FAQs. Try 'ui:theme', 'failover', 'doctor', or 'desktop widget'.",
          })
        );
        return;
      }

      results.replaceChildren(
        ...filtered.map(function (entry, idx) {
          return el(
            "a",
            {
              className: "cmdk-item",
              href: joinRoot(entry.href),
              role: "option",
              "aria-selected": idx === state.cmdkIdx ? "true" : "false",
              onClick: function () {
                dialog.close();
              },
            },
            el(
              "div",
              null,
              el("div", { className: "cmdk-item-title", textContent: entry.title }),
              el("div", { className: "cmdk-item-desc", textContent: entry.desc })
            ),
            el("span", { className: "cmdk-item-kind", textContent: entry.kind })
          );
        })
      );
    }

    function openDialog() {
      state.cmdkIdx = 0;
      input.value = "";
      renderResults();
      if (typeof dialog.showModal === "function") {
        dialog.showModal();
      } else {
        dialog.setAttribute("open", "");
      }
      input.focus();
    }

    if (trigger) {
      trigger.addEventListener("click", openDialog);
    }
    if (closeBtn) {
      closeBtn.addEventListener("click", function () { dialog.close(); });
    }
    dialog.addEventListener("click", function (ev) {
      if (ev.target === dialog) {
        dialog.close();
      }
    });
    input.addEventListener("input", function () {
      state.cmdkIdx = 0;
      renderResults();
    });
    input.addEventListener("keydown", function (ev) {
      if (filtered.length === 0) {
        return;
      }
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        state.cmdkIdx = (state.cmdkIdx + 1) % filtered.length;
        renderResults();
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        state.cmdkIdx = (state.cmdkIdx - 1 + filtered.length) % filtered.length;
        renderResults();
      } else if (ev.key === "Enter") {
        const chosen = filtered[state.cmdkIdx];
        if (chosen) {
          ev.preventDefault();
          dialog.close();
          window.location.href = joinRoot(chosen.href);
        }
      }
    });

    document.addEventListener("keydown", function (ev) {
      if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "k") {
        ev.preventDefault();
        if (dialog.open) {
          dialog.close();
        } else {
          openDialog();
        }
        return;
      }
      if (ev.key === "/" && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
        const active = document.activeElement;
        const tag = active ? active.tagName.toLowerCase() : "";
        if (tag !== "input" && tag !== "textarea" && tag !== "select" && !dialog.open) {
          ev.preventDefault();
          openDialog();
        }
      }
    });
  }

  function init() {
    setupMobileNav();
    setupDocsSidebar();
    setupDocsTocHighlight();
    setupStaticCopyButtons();
    setupInstallBox();
    setupShowcase();
    setupStore();
    setupBuilder();
    setupFaqs();
    setupCommandSearch();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
