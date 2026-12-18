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
    submitGuideUrl: "https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution",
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
        repoUrl: "https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory",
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
        repoUrl: "https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory",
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
        repoUrl: "https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory",
      },
      {
        id: "desktop-accent-theme",
        name: "Desktop Accent Theme",
        version: "0.1.0",
        author: "Hell'sGate Community",
        license: "MIT",
        category: "Appearance & Themes",
        description:
          "Mirrors your Linux (GTK4/Matugen/GTK3/Waybar/Hypr/Wal/GNOME), macOS, or Windows desktop accent and dark surface palette with WCAG contrast clamping.",
        permissions: ["ui:theme", "ui:widget"],
        tags: ["theme", "accent", "matugen", "gtk4", "appearance"],
        bundledPack: "desktop-accent-theme",
        repoUrl: "https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory",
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
      { label: "Theme sync (ui:theme)", value: "Mirrors Linux GTK4/Matugen/GTK3/Waybar/Hypr/Pywal/GNOME, macOS AppleAccentColor & Windows DWM" },
      { label: "Accessibility", value: "WCAG AA contrast clamping keeps dark backgrounds <= 0.08 luminance & button ink >= 4.5:1" },
      { label: "Modes & widget", value: "Switch Full desktop surfaces vs Accent highlight only in #plugins + swatch badge on #overview" },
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
      cat: "general",
      catLabel: "General & Install",
      q: "Why is the command hellsgate instead of hellgate, and does hellgate still work?",
      a: [
        "The primary CLI command, installers, help output, docs, Wiki, and website use hellsgate to match Hell'sGate directly. For convenience and existing keybindings, hellgate remains packaged as an identical compatibility alias.",
      ],
    },
    {
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "What is Hello Hell'sGate (hello-hellgate-plugin), and is it a desktop widget?",
      a: [
        "Hello Hell'sGate (hello-hellgate-plugin) is the official starter reference extension for developers learning the SDK. It contributes one cross-OS Command Dictionary entry ('Quick workspace status check') and one declarative stats card.",
        "It is NOT an OS floating desktop or wallpaper widget. In Hell'sGate, ui:widget renders strictly as a card inside Overview (#overview -> Trusted community plugin widgets) using safe DOM textContent nodes. You can Disable or Remove it anytime inside Plugins & Store (#plugins).",
      ],
    },
    {
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "Where do I browse, install, and build plugins?",
      a: [
        "Open Foundry -> Plugins & Store (#plugins) inside Hell'sGate (or click Open Plugins & Store -> inside Settings). Online, every curated pack plus the copy-ready SDK starter templates are displayed right above in #store.",
        "To build your own, run hellsgate plugin init my-pack (or use the in-app Developer kit). If you run coding AI agents after hellsgate skills install, the bundled hellsgate skill automatically guides your agent through every AST and python -I constraint.",
      ],
    },
    {
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "How does Desktop Accent Theme stay dark and readable across Linux, macOS, and Windows?",
      a: [
        "The bundled desktop-accent-theme plugin reads your Linux GTK 4, Matugen Obsidian, GTK 3, Waybar, Hyprland, Pywal, or GNOME gsettings colors (plus macOS AppleAccentColor and Windows DWM AccentColor). It clamps surface luminance at <= 0.08, enforces >= 4.5:1 button ink contrast and >= 7.0:1 primary text contrast, and lets you switch between Full desktop surfaces and Accent highlight only.",
      ],
    },
    {
      cat: "plugins",
      catLabel: "Plugins & Widgets",
      q: "Why do plugins install disabled and flip to tampered when files change?",
      a: [
        "Hell'sGate uses zero-trust SHA-256 pinning. Every newly installed pack stays disabled until you inspect its permissions and click Trust & enable (or run hellsgate plugin enable <id>). If any file changes afterward, execution stops and trustStatus becomes tampered until re-validated.",
      ],
    },
    {
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "Why do Claude Code or Codex show Not installed on this system?",
      a: [
        "Hell'sGate never fakes CLI connections. It inspects real executables on PATH (which / where.exe) or at the custom binary path you enter on that platform card, and only allows Connect & Launch when the binary exists.",
      ],
    },
    {
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "Do parallel accounts lose my skills, MCP servers, or conversation history?",
      a: [
        "No. Isolated accounts keep credentials and OAuth sessions separate while safely symlinking your shared skills, rules, and MCP configs from your primary home directory (removing an account unlinks safely without deleting shared targets). Turning on Share main history links main workspace chat history across parallel AGY accounts.",
      ],
    },
    {
      cat: "agents",
      catLabel: "Agents & Quotas",
      q: "How does AGY Auto-Failover & Reset Reclaim work when a quota runs out?",
      a: [
        "When agy-cli-manager is installed, Hell'sGate tracks 5h & weekly quotas and exposes switchMode (auto vs manual) plus 5 candidate selection strategies (balanced, highest-short, round-robin, consume-first, soonest-reset). On exhaustion or HTTP 429, execution fails over cleanly to the next ready account, skips Keyring-locked accounts without stalling, and automatically reclaims your Pro/default account once its reset timer expires.",
      ],
    },
    {
      cat: "webapp",
      catLabel: "Webapp & Study",
      q: "How does Hell'sGate stop old webapp windows from restoring or Brave update popups from appearing?",
      a: [
        "When Chromium/Brave --app= launches share your regular Profile 1 directory, Chromium writes app windows into your main browser restore history and shows profile-wide outdated-build banners. Hell'sGate defaults to Isolated webapp browser profile (webappIsolatedProfile: true in Settings), resetting exit_type/exited_cleanly/restore_on_startup and passing crash/update-nag suppression flags automatically.",
      ],
    },
    {
      cat: "webapp",
      catLabel: "Webapp & Study",
      q: "Why does Study Hub start empty instead of preloading GATE CS?",
      a: [
        "Shared repository installs ship cleanly with zero preloaded syllabus clutter so any learner can drop their own subjects immediately using Drop Syllabus (powered by your routed CLI, external API key, or offline deterministic outline parser) with optional two-way Obsidian Markdown sync.",
      ],
    },
    {
      cat: "community",
      catLabel: "Community & License",
      q: "Does Hell'sGate upload my private notes, API keys, or crash reports?",
      a: [
        "No. The server listens on 127.0.0.1 only, keys live in OS keychains (secret-tool, macOS Keychain, Windows DPAPI), workspace access is confined via realpath prefix checks, and crash logs strip usernames, home directories, emails, tokens, and API key prefixes locally before you ever inspect or open an issue.",
      ],
    },
    {
      cat: "community",
      catLabel: "Community & License",
      q: "What license applies, and how is the community Discord organized?",
      a: [
        "Hell'sGate is released under the Attribution License (MadBoy11): free for personal, academic, and internal customization; redistributing or rebranding under another author name is prohibited, and shared derivatives must retain LICENSE + NOTICE crediting MadBoy11 first. For Forum channels, Plugin Showcases, and the copy-paste Discord Server Blueprint with native GitHub Webhooks, see docs/COMMUNITY.md.",
      ],
    },
  ];

  const DOC_TOPICS = [
    {
      id: "quickstart",
      label: "Quickstart & OS Setup",
      title: "Quickstart and Cross-Platform OS Setup",
      summary:
        "Install Hell'sGate in 1 command on Linux, macOS, or Windows — missing uv, Python 3.11+, PATH entries, and the background daemon are handled automatically.",
      sections: [
        {
          heading: "1. 1-Command Auto-Setup or Manual CLI",
          paragraphs: [
            "The zero-dependency installers (scripts/install.sh and scripts/install.ps1) automatically install uv, provision managed Python 3.12 if host Python is missing or < 3.11, update PATH, register the OS service, wait for /api/health, sync the 7 bundled skills, and open the dashboard. Even on manual uv/pip installs, hellsgate open and hellsgate toggle auto-start the background daemon automatically.",
          ],
          code: {
            label: "1-Command Bootstrap & Manual CLI",
            text: [
              "# Linux & macOS (auto-installs uv, Python 3.12, PATH, skills & daemon)",
              "curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash",
              "",
              "# Windows PowerShell 5.1+ / 7+",
              "irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex",
              "",
              "# Or manual uv/pip install (hellsgate open auto-starts the daemon)",
              "uv tool install git+https://github.com/Madboy11/Hells-Gate.git && hellsgate open",
            ].join("\n"),
          },
        },
        {
          heading: "2. Native service, terminal, and keyring backends",
          table: {
            headers: ["Operating System", "Daemon Service", "Window Toggle & Terminals", "Secret Storage & Paths"],
            rows: [
              [
                "Linux (Wayland / X11)",
                "systemd --user (hellgate.service, KillMode=process)",
                "hellsgate toggle (Alt+Space on Hyprland); kitty, ghostty, alacritty, wezterm, foot",
                "D-Bus secret-tool + 0600 fallback; ~/.config/hellgate & ~/.local/share/hellgate",
              ],
              [
                "macOS",
                "LaunchAgent (~/Library/LaunchAgents/io.madboy.hellgate.plist)",
                "Chromium --app= fallback to Safari; Terminal.app & iTerm2 via osascript",
                "macOS Keychain (security CLI); ~/Library/Application Support/HellGate",
              ],
              [
                "Windows 10 & 11",
                "Scheduled Task (HellGateDashboard via pythonw.exe)",
                "Edge/Chrome/Brave --app=; Windows Terminal (wt.exe), PowerShell 7, CMD",
                "PowerShell DPAPI ProtectedData; %APPDATA%\\HellGate & %LOCALAPPDATA%\\HellGate",
              ],
            ],
          },
        },
        {
          heading: "3. Bundled AI agent skills & migration",
          bullets: [
            "hellsgate install-service syncs 7 bundled skills (hellsgate, hyprland-rice, linux-wayland-rice, self-learning, unslop, design-taste-frontend, ai-dev-pipeline) across detected agent folders.",
            "Supported skill targets include ~/.agents/skills, ~/.gemini/config/skills, ~/.claude/skills, ~/.codex/skills, and ~/.config/opencode/skills.",
            "Import existing gate-studio pathways, schedules, and Obsidian vaults idempotently via hellsgate migrate --obsidian-root \"/path/to/Obsidian Vault\".",
          ],
        },
      ],
    },
    {
      id: "study",
      label: "Study Hub & Syllabi",
      title: "Study Hub and AI Syllabus Engine",
      summary:
        "Start cleanly with zero preloaded clutter, turn any pasted subject outline into trackable SQLite + Markdown checklists, and practice with AI Tutor, Quiz, and Grader.",
      sections: [
        {
          heading: "Clean initial seed + Drop Syllabus builder",
          paragraphs: [
            "Fresh installations begin with zero hardcoded subjects while preserving existing databases automatically during upgrades. Click Drop Syllabus in #study, type your subject name and paste units/chapters — Hell'sGate builds structured topics either via your routed AI agent/API key or its zero-network deterministic local parser.",
          ],
          bullets: [
            "Two-way Obsidian / Markdown checklist sync: export any pathway into a workspace and toggle topics directly.",
            "Interactive Tutor, PYQ/Quiz Generator, and Solution Grader route cleanly through your Task Routing Matrix.",
            "Built-in interactive onboarding walkthrough teaches new users every Study Hub workflow without external docs.",
          ],
        },
      ],
    },
    {
      id: "knowledge",
      label: "Knowledge Studio & Graph",
      title: "Obsidian Workspaces, Markdown Reader, and Live Agent Graph",
      summary:
        "Connect local Markdown vaults in place, browse categorized hierarchy trees, read formatted notes with clickable [[wikilinks]], and watch active AI agents on a 60fps physics graph.",
      sections: [
        {
          heading: "Multi-workspace Explorer & Fullscreen Reader",
          bullets: [
            "Filter vault entries across All, Notes, Canvas, Logs, and Drafts without moving files out of your existing Obsidian folder.",
            "XSS-safe DOM Markdown and .canvas visualizer supporting tables, code blocks, checklists, obsidian:// deep links, and distracted-free Fullscreen mode with a persistent file sidebar.",
            "YouTube transcript & single-raw Agent-Memory/raw/ inbox ingestion keeps captured sources organized cleanly.",
          ],
        },
        {
          heading: "Live 60fps Knowledge & Agent File Graph",
          paragraphs: [
            "Inspect relationships between vault notes, running AI agent PIDs, and touched workspace files with interactive pan/zoom/drag simulation, fullscreen inspection, and chronological activity timeline pulses.",
          ],
        },
      ],
    },
    {
      id: "routine",
      label: "Routine, Habits & Chronometer",
      title: "Weekly Routine, Habits, and 60-Tick Focus Chronometer",
      summary:
        "Plan Monday-through-Sunday schedules, pin urgent directives to Overview, audit logged focus minutes, and optionally bridge Pomodoro timers to Linux Waybar / Ryoku.",
      sections: [
        {
          heading: "Execution workflows across #routine and #overview",
          bullets: [
            "Weekly Timetable with instant bulk time-slot parser (MON..SUN blocks) and live Stopwatch recording.",
            "Pinned To-Dos surface directly inside the Overview Threshold column alongside Focus 50:00 chronometer controls.",
            "Portable schedule-store.json export/import + optional Linux Ryoku bar state bridge inside linux_ryoku.py.",
          ],
        },
      ],
    },
    {
      id: "commands",
      label: "Command & Terminal Help Center",
      title: "Command & Terminal Help Center",
      summary:
        "Browse 276 everyday commands auto-filtered to your running OS plus 144 multi-stage package and desktop app playbooks (1,076 lifecycle commands across 9 categories).",
      sections: [
        {
          heading: "OS-detected filtering by default",
          paragraphs: [
            "Both the #commands view and hellsgate cmd default to --os auto, detecting Linux (272 entries), macOS (236), or Windows PowerShell (213). Unsupported commands and comment-only stubs are hidden until you select Compare all OS in the filter bar.",
          ],
          code: {
            label: "CLI search & package lookup",
            text: [
              "hellsgate cmd lsusb                      # Auto-filters to host OS",
              "hellsgate cmd \"listening ports\" --os all  # Compare Linux, macOS, PowerShell, CMD",
              "hellsgate cmd --packages                 # List all 144 package & app playbooks",
              "hellsgate cmd --pkg usbutils             # Lookup by package ID or binary (lsusb)",
            ].join("\n"),
          },
        },
        {
          heading: "Dual package UX and PATH telemetry",
          bullets: [
            "Inline expand tray: Click any package card in Packages & tools to inspect OS-relevant quick install commands and a primary daily command without leaving the grid.",
            "Dedicated package detail page (#pkg-detail-page): Open full Install, Setup, Daily, Debug, Clean, and Uninstall stages with OS install matrix switching, copyable config paths, beginner notes, and Escape/breadcrumb focus return.",
            "Installed on PC filter: Detects binaries on PATH across system utilities, dev runtimes, Wayland tools, and 18 desktop apps.",
          ],
        },
      ],
    },
    {
      id: "agents",
      label: "Multi-Account Orchestrator",
      title: "Multi-Account CLI Orchestrator and Auto-Failover",
      summary:
        "Connect only CLIs genuinely installed on your machine (agy, opencode, claude, codex, plus custom binaries), isolate accounts without losing skills or MCP configs, and prevent mid-run quota stalls.",
      sections: [
        {
          heading: "Isolated parallel profiles with shared tooling",
          bullets: [
            "Add parallel accounts under profiles/<platform>/<account>/ via #agents (+ Add & sign in account) or hellsgate agent add <platform> <acct>.",
            "Skills, rules, and MCP configurations stay linked safely from your main home directory; deleting an isolated profile unlinks symlinks without traversing target directories.",
            "Ask Launch Directory before every terminal run (askLaunchDirOnEveryLaunch) lets you target any repository per spawn.",
          ],
        },
        {
          heading: "AGY Auto-Failover & Reset Reclaim (agy-cli-manager)",
          paragraphs: [
            "When agy-cli-manager is detected, Hell'sGate exposes live 5h and weekly quota bars, switchMode (auto vs manual), 5 candidate strategies (balanced, highest-short, round-robin, consume-first, soonest-reset), and automatic Pro/default reclaim once cooldown timers expire.",
          ],
          code: {
            label: "Failover & key CLI commands",
            text: [
              "hellsgate agent auth agy workacct        # Isolated login (sets AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1)",
              "hellsgate agent share-history --enable   # Merge conversations across parallel AGY profiles",
              "hellsgate key add --label Gemini --provider gemini --model gemini-2.5-pro",
            ].join("\n"),
          },
        },
        {
          heading: "7-Slot Task Routing Matrix",
          paragraphs: [
            "Route Study Pathway generation, AI Tutor, Quiz/PYQ, Solution Grader, Notes Polish, Default Agent, and agent:agy:auto failover targets independently to connected CLIs or OS-keychain API keys.",
          ],
        },
      ],
    },
    {
      id: "sdk",
      label: "Plugin SDK v1 & ui:theme",
      title: "Plugin Development Kit (SDK v1) and ui:theme",
      summary:
        "Build cross-platform extensions contributing Command Dictionary packs, declarative Overview Widgets, and WCAG-safe dark themes under strict python -I isolation.",
      sections: [
        {
          heading: "0-to-100 authoring workflow",
          code: {
            label: "Scaffold, validate, install, and trust",
            text: [
              "hellsgate plugin init my-dev-pack --name \"My Dev Pack\"",
              "cd my-dev-pack && pytest -v",
              "hellsgate plugin validate . --json",
              "hellsgate plugin install .",
              "hellsgate plugin enable my-dev-pack",
            ].join("\n"),
          },
        },
        {
          heading: "All 5 VALID_PERMISSIONS",
          table: {
            headers: ["Permission", "Capability Granted", "Entrypoints / IPC Action"],
            rows: [
              ["commands:contribute", "Adds up to 60 static + 40 dynamic commands to #commands", "commands.json + action=\"commands\""],
              ["ui:widget", "Renders declarative stats (max 4) & items (max 8) on #overview", "panel.json + action=\"widget\""],
              ["ui:theme", "Overrides allowlisted studio CSS variables in full or accent mode", "theme.json + action=\"theme\""],
              ["hooks:readonly", "Reads non-sensitive counts (pathwayCount, connectedPlatforms, keyCount)", "Injected in stdin context"],
              ["agent:adapter", "Declares custom non-privileged CLI adapter metadata", "hellgate-plugin.json metadata"],
            ],
          },
        },
        {
          heading: "Manifest rules & python -I environment",
          bullets: [
            "Plugin IDs must match ^[a-z0-9][a-z0-9-]{1,40}$ (2 to 41 lowercase alphanumeric characters or hyphens, starting alphanumeric).",
            "Subprocesses spawn with python -I plugin.py, PYTHONNOUSERSITE=1, 5s timeout, and zero HELLGATE_CONFIG_DIR / API key variables. Only non-secret desktop paths (HOME, XDG_CONFIG_HOME, XDG_CACHE_HOME, DBUS_SESSION_BUS_ADDRESS, USERPROFILE) are forwarded.",
            "Every ui:theme token must belong to the 13 allowlisted CSS variables (5 accent tokens: --accent, --accent-ink, --accent-text, --accent-soft, --border-accent; 8 surface/text tokens: --bg-deep, --bg, --surface, --surface-2, --surface-3, --text, --text-2, --muted) validated against #RGB, #RRGGBB, #RRGGBBAA, or rgba(r, g, b, a).",
          ],
        },
      ],
    },
    {
      id: "security",
      label: "Security Sandbox Architecture",
      title: "Local-First Security and Privacy Architecture",
      summary:
        "Hell'sGate binds strictly to 127.0.0.1, separates secret storage from third-party extensions, and scrubs all telemetry locally before you ever inspect a crash report.",
      sections: [
        {
          heading: "Loopback HTTP & XSS safeguards",
          bullets: [
            "Loopback default bind (127.0.0.1:8765) prevents LAN exposure.",
            "State-changing POST routes enforce application/json (20 MB limit), Origin matching, and Sec-Fetch-Site CSRF blocking (extension origins permitted only on YouTube transcript/clipper routes).",
            "Responses set X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Referrer-Policy: no-referrer, and Content-Security-Policy. Frontend rendering builds DOM nodes via textContent with zero innerHTML.",
          ],
        },
        {
          heading: "Plugin AST audit, archive limits, and SHA-256 trust pinning",
          table: {
            headers: ["Layer", "Enforced Rule"],
            rows: [
              ["Static AST scanner", "Blocks eval(), exec(), os.system(), shell=True subprocesses, and string literals referencing secrets.json, .agy-cli-manager, .ssh, .aws, secret-tool, keyring, or HELLGATE_DATA_DIR."],
              ["Archive & path safety", "Caps archives at 12 MiB and 250 files; blocks .. traversal, backslashes, leading slashes, device nodes, and symlinks leaving plugin root."],
              ["Zero-trust pinning", "Newly installed plugins start disabled. Enabling pins a deterministic SHA-256 hash across sorted relative files; any subsequent edit flips trustStatus to tampered and halts execution."],
              ["0-PII telemetry", "telemetry.py replaces usernames, home directories, emails, query tokens, Bearer headers, and API key prefixes (AIza, sk-, ghp_) locally before saving crash_reports."],
            ],
          },
        },
      ],
    },
    {
      id: "api",
      label: "HTTP API & CLI",
      title: "Loopback HTTP REST API and CLI Reference",
      summary:
        "Every dashboard workflow maps cleanly to documented CLI subcommands and JSON endpoints on http://127.0.0.1:8765.",
      sections: [
        {
          heading: "Core CLI subcommands",
          table: {
            headers: ["Command", "Purpose"],
            rows: [
              ["serve / open / toggle", "Run loopback HTTP server, launch --app= desktop window, or toggle/focus existing window"],
              ["doctor / install-service / migrate", "Verify runtime tools, register OS daemon + 7 skills, import legacy gate-studio data"],
              ["agent ...", "List, connect, add isolated profiles, auth, import, run terminal, or share-history"],
              ["cmd ...", "Query 276 OS-filtered commands and 144 multi-stage package playbooks"],
              ["plugin ... / skills ...", "List, store (--refresh), install, init, validate, enable/disable plugins and sync AI skills"],
              ["key ... / study ... / report ...", "Manage OS-keychain API keys, inspect study progress, and preview 0-PII crash reports"],
            ],
          },
        },
        {
          heading: "HTTP API endpoint groups",
          bullets: [
            "Core & Routine: GET /api/health, GET /api/state, GET/POST /api/focus, GET /api/schedule, GET /api/schedule/export, POST /api/schedule/*, POST /api/todos, POST /api/habits",
            "Study Hub: GET /api/study/pathways, POST /api/study/pathways/{generate,save}, POST /api/study/topic/toggle, POST /api/tutor, POST /api/generate-pyq, POST /api/check-solution",
            "Agents, Failover & Keys: GET /api/platforms, GET/POST /api/agy, POST /api/agents/failover, POST /api/platforms/*, GET/POST /api/keys, GET/POST /api/routing",
            "Vaults & Commands: GET/POST /api/workspaces, GET /api/note, GET /api/graph, POST /api/{yt-transcript,clip-youtube,convert-raw,polish-drafts}, GET/POST /api/commands",
            "Plugins, Skills & Support: GET /api/plugins, GET /api/plugins/store, POST /api/plugins/{toggle,theme-mode,validate,init,install,remove}, GET/POST /api/skills/install, GET/POST /api/settings, GET/POST /api/support/*",
          ],
        },
      ],
    },
    {
      id: "troubleshooting",
      label: "Troubleshooting & Diagnostics",
      title: "Troubleshooting and Diagnostics Playbook",
      summary:
        "Diagnose missing binaries, isolated keyring sockets, active history locks, Windows PATH setup, and plugin sandbox states in seconds.",
      sections: [
        {
          heading: "First check: hellsgate doctor --json",
          code: {
            label: "Diagnostics",
            text: [
              "hellsgate doctor --json",
              "systemctl --user status hellgate.service    # Linux service health",
              "hellsgate plugin validate /path/to/pack --json",
            ].join("\n"),
          },
        },
        {
          heading: "Common fixes",
          bullets: [
            "CLI shows Not installed on this system: verify binary location (which claude or where.exe claude) and add its folder to PATH or set the exact executable path inside Agents & Keys.",
            "Headless Linux agy login keyring error: use Agents & Keys -> + Add & sign in account or hellsgate agent auth agy <name>, which injects AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1 automatically.",
            "Share main history blocked by running session: close open parallel agy terminals listed under Overview before toggling conversation symlinks.",
            "Plugin flipped to tampered after manual edits: expected integrity guard! Re-run hellsgate plugin validate and click Trust & enable (or hellsgate plugin enable <id>) to pin the updated SHA-256 hash.",
          ],
        },
      ],
    },
  ];

  const state = {
    installMode: "auto",
    shotId: "overview",
    docTopicId: "quickstart",
    docSearch: "",
    builderFile: "manifest",
    storeSearch: "",
    storePerm: "all",
    faqSearch: "",
    faqCat: "all",
    registryPlugins: FALLBACK_COMMUNITY_REGISTRY.plugins.slice(),
  };

  let toastTimer = null;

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
      img.src = spec.src;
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

  function renderDocs() {
    const tablist = document.getElementById("docs-tablist");
    const panel = document.getElementById("docs-panel");
    if (!tablist || !panel) {
      return;
    }

    const dq = (state.docSearch || "").trim().toLowerCase();
    const visibleTopics = DOC_TOPICS.filter(function (topic) {
      if (!dq) {
        return true;
      }
      const chunks = [topic.label, topic.title, topic.summary];
      for (const sec of topic.sections || []) {
        chunks.push(sec.heading || "");
        if (Array.isArray(sec.paragraphs)) {
          chunks.push(...sec.paragraphs);
        }
        if (Array.isArray(sec.bullets)) {
          chunks.push(...sec.bullets);
        }
        if (sec.code && sec.code.text) {
          chunks.push(sec.code.text);
        }
      }
      return chunks.join(" ").toLowerCase().includes(dq);
    });

    if (visibleTopics.length === 0) {
      tablist.replaceChildren(
        el("div", {
          style: "padding:12px;font-size:13px;color:var(--muted);",
          textContent: "No topics match that search.",
        })
      );
      panel.replaceChildren(
        el("h3", { className: "docs-article-title", textContent: "No matching documentation" }),
        el("p", {
          className: "docs-article-summary",
          textContent: "Clear the Docs search box to restore all 10 reference chapters.",
        })
      );
      return;
    }

    if (!visibleTopics.some(function (t) { return t.id === state.docTopicId; })) {
      state.docTopicId = visibleTopics[0].id;
    }

    const tabs = visibleTopics.map(function (topic) {
      const active = topic.id === state.docTopicId;
      return el(
        "button",
        {
          type: "button",
          className: "docs-tab",
          role: "tab",
          id: "doc-tab-" + topic.id,
          "aria-selected": active ? "true" : "false",
          "aria-controls": "docs-panel",
          dataset: { docTopic: topic.id },
          textContent: topic.label,
          onClick: function () {
            state.docTopicId = topic.id;
            renderDocs();
          },
        }
      );
    });
    tablist.replaceChildren(...tabs);

    const activeTopic = visibleTopics.find(function (t) {
      return t.id === state.docTopicId;
    }) || visibleTopics[0];

    panel.setAttribute("aria-labelledby", "doc-tab-" + activeTopic.id);

    const blocks = [
      el("h3", { className: "docs-article-title", textContent: activeTopic.title }),
      el("p", { className: "docs-article-summary", textContent: activeTopic.summary }),
    ];

    for (const sec of activeTopic.sections) {
      const secChildren = [el("h4", { textContent: sec.heading })];

      if (sec.paragraphs) {
        for (const para of sec.paragraphs) {
          secChildren.push(el("p", { textContent: para }));
        }
      }

      if (sec.bullets) {
        secChildren.push(
          el(
            "ul",
            { className: "doc-bullets" },
            sec.bullets.map(function (line) {
              return el("li", { textContent: line });
            })
          )
        );
      }

      if (sec.code) {
        const copyBtn = el(
          "button",
          {
            type: "button",
            className: "btn btn-sm",
            textContent: "Copy snippet",
            onClick: function () {
              copyText(sec.code.text, null, "Copied " + sec.code.label + " snippet");
            },
          }
        );
        secChildren.push(
          el(
            "div",
            { className: "doc-code-wrap" },
            el(
              "div",
              { className: "doc-code-bar" },
              el("span", { className: "doc-code-label", textContent: sec.code.label }),
              copyBtn
            ),
            el("pre", { className: "doc-pre" }, el("code", { textContent: sec.code.text }))
          )
        );
      }

      if (sec.table) {
        const thead = el(
          "thead",
          null,
          el(
            "tr",
            null,
            sec.table.headers.map(function (h) {
              return el("th", { scope: "col", textContent: h });
            })
          )
        );
        const tbody = el(
          "tbody",
          null,
          sec.table.rows.map(function (row) {
            return el(
              "tr",
              null,
              row.map(function (cell, idx) {
                return el("td", null, idx === 0 ? el("code", { textContent: cell }) : cell);
              })
            );
          })
        );
        secChildren.push(el("div", { className: "doc-table-wrap" }, el("table", { className: "doc-table" }, thead, tbody)));
      }

      blocks.push(el("section", { className: "doc-section" }, ...secChildren));
    }

    panel.replaceChildren(...blocks);
  }

  function setupDocs() {
    const tablist = document.getElementById("docs-tablist");
    const searchInput = document.getElementById("docs-search");
    if (!tablist) {
      return;
    }
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.docSearch = searchInput.value || "";
        renderDocs();
      });
    }
    bindTablistKeyboard(tablist, "[data-doc-topic]", function (btn) {
      state.docTopicId = btn.dataset.docTopic;
      renderDocs();
      const focused = document.getElementById("doc-tab-" + state.docTopicId);
      if (focused) {
        focused.focus();
      }
    });
    renderDocs();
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
          el("p", { textContent: "No community packs match the active search or permission filter." }),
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

      const repoLink = item.repoUrl
        ? el(
            "a",
            {
              className: "text-link",
              href: item.repoUrl,
              target: "_blank",
              rel: "noopener noreferrer",
            },
            el("span", { textContent: "Source & docs" }),
            svgUse("#i-external")
          )
        : null;

      const details = Array.isArray(PACK_DETAILS[item.id]) ? PACK_DETAILS[item.id] : [];
      const includesList = details.length > 0
        ? el(
            "ul",
            { className: "store-includes" },
            details.map(function (row) {
              return el(
                "li",
                null,
                el("strong", { textContent: row.label + ": " }),
                row.value
              );
            })
          )
        : null;

      return el(
        "article",
        { className: "store-card", dataset: { pluginId: item.id } },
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
        .fetch("./assets/community-plugins.json", { cache: "no-store" })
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
          el("p", { textContent: "No FAQ entries match the active search or category filter." }),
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

      return el(
        "details",
        { className: "faq-item", open: idx < 2 && cat === "all" && !q ? true : false },
        summary,
        el("div", { className: "faq-answer" }, ...answerChildren)
      );
    });

    listEl.replaceChildren(...nodes);
  }

  function setupFaqs() {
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
    renderFaqs();
  }

  function init() {
    setupMobileNav();
    setupInstallBox();
    setupShowcase();
    setupDocs();
    setupStore();
    setupBuilder();
    setupFaqs();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
