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
    storeSearch: "",
    storePerm: "all",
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

    const tabs = DOC_TOPICS.map(function (topic) {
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

    const activeTopic = DOC_TOPICS.find(function (t) {
      return t.id === state.docTopicId;
    }) || DOC_TOPICS[0];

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
    if (!tablist) {
      return;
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

  function init() {
    setupMobileNav();
    setupInstallBox();
    setupShowcase();
    setupDocs();
    setupStore();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
