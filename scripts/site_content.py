"""Declarative multi-page documentation content for Hell'sGate website generator."""
from __future__ import annotations

from typing import Any

DOC_PAGES: list[dict[str, Any]] = [
    {
        "slug": "index.html",
        "id": "overview",
        "group": "Getting Started",
        "title": "Documentation & Quickstart",
        "nav_title": "Overview & Quickstart",
        "icon": "#i-book",
        "lead": (
            "Hell'sGate (`hellsgate`) unifies an OS-filtered Command & Terminal Help Center, Study Hub, Weekly Routine, "
            "Knowledge Vaults & Live Agent Graph, Multi-Account CLI Orchestrator with Auto-Failover, External API Key Vault, "
            "and SHA-256 Community Plugin Store inside one local loopback studio (`127.0.0.1:8765`)."
        ),
        "sections": [
            {
                "id": "why-hellsgate",
                "heading": "What Hell'sGate provides",
                "paragraphs": [
                    "Developers and technical learners constantly switch between terminal cheat sheets, Obsidian vaults, Pomodoro timers, "
                    "study checklists, and multiple AI coding CLIs (`agy`, `opencode`, `claude`, `codex`). Hell'sGate puts every surface in one "
                    "fast local studio running cleanly on Python `>=3.11` stdlib with zero external PyPI runtime dependencies.",
                ],
                "bullets": [
                    "**1-Command Auto-Bootstrap:** `scripts/install.sh` and `scripts/install.ps1` automatically provision `uv`, Python `3.12` (when `< 3.11`), user `PATH`, background service, `7` bundled AI skills, and open the standalone window.",
                    "**Zero Cloud Lock-In:** Binds strictly to `127.0.0.1`, stores API keys inside OS keyrings (`secret-tool`, macOS Keychain, Windows DPAPI), and never transmits private notes, prompts, or secrets off your machine.",
                    "**Clean Multi-Page Documentation:** Every feature reference, CLI flag, REST endpoint, SDK schema, and diagnostic fix lives directly inside this `docs/` portal without forcing you off-site.",
                ],
                "callout": {
                    "tone": "info",
                    "title": "Primary CLI Command: `hellsgate`",
                    "body": "The primary CLI binary, installers, and docs use `hellsgate`. For backward compatibility with existing scripts and keybinds, `hellgate` remains packaged as an identical alias.",
                },
            },
            {
                "id": "one-line-install",
                "heading": "Install in one command",
                "paragraphs": [
                    "Pick the command matching your OS. Both bootstrap scripts detect an existing clone if run locally (or pull `main` cleanly) and verify `/api/health` before returning.",
                ],
                "code": {
                    "label": "Linux, macOS & Windows 1-Command Setup",
                    "text": "\n".join([
                        "# Linux & macOS (auto-installs uv, Python 3.12 if needed, PATH, daemon & skills)",
                        "curl -fsSL https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.sh | bash",
                        "",
                        "# Windows PowerShell 5.1+ / 7+",
                        "irm https://raw.githubusercontent.com/Madboy11/Hells-Gate/main/scripts/install.ps1 | iex",
                        "",
                        "# Or manual uv install (hellsgate open/toggle auto-starts the daemon cleanly)",
                        "uv tool install git+https://github.com/Madboy11/Hells-Gate.git && hellsgate open",
                    ]),
                },
            },
            {
                "id": "platform-support",
                "heading": "Cross-platform backend matrix",
                "table": {
                    "headers": ["OS", "Background Daemon", "Webapp & Window Toggle", "Interactive Terminals", "Secret Storage"],
                    "rows": [
                        [
                            "`Linux` (Wayland / X11)",
                            "`systemd --user` (`KillMode=process`)",
                            "Brave/Chrome/Chromium `--app=` (`Alt+Space` toggle on Hyprland)",
                            "`kitty`, `ghostty`, `alacritty`, `wezterm`, `foot`, `konsole`, `xterm`",
                            "`secret-tool` (D-Bus) + `0600` private fallback",
                        ],
                        [
                            "`macOS` (Apple Silicon & Intel)",
                            "`LaunchAgent` (`io.madboy.hellgate.plist`)",
                            "Chrome/Brave/Edge `--app=` or Safari fallback",
                            "`Terminal.app`, `iTerm2` via `osascript`",
                            "macOS Keychain (`security` CLI) + `0600` fallback",
                        ],
                        [
                            "`Windows` (10 & 11)",
                            "Startup app + Start Menu/Desktop `.lnk` (`pythonw.exe`)",
                            "Edge/Chrome/Brave `--app=` (`Ctrl+Alt+Shift+G` toggle)",
                            "`wt.exe`, `pwsh`, PowerShell, CMD",
                            "PowerShell DPAPI `ProtectedData` + ACL fallback",
                        ],
                    ],
                },
            },
            {
                "id": "day-to-day-commands",
                "heading": "Essential day-to-day CLI workflow",
                "code": {
                    "label": "Daily commands",
                    "text": "\n".join([
                        "hellsgate toggle                         # Open/focus or minimize dashboard window",
                        "hellsgate doctor --json                  # Audit Python, DB, browser, terminals & CLIs",
                        "hellsgate cmd \"listening ports\"          # Auto-filtered to your running OS (--os auto)",
                        "hellsgate cmd --pkg lsusb                # Open full multi-stage playbook (resolves usbutils)",
                        "hellsgate agent add agy work             # Authenticate isolated parallel AGY profile",
                        "hellsgate agent share-history --enable   # Share main conversations cleanly across AGY",
                        "hellsgate plugin store --refresh         # Inspect curated & online Community Store packs",
                        "hellsgate plugin install desktop-accent-theme && hellsgate plugin enable desktop-accent-theme",
                    ]),
                },
            },
        ],
    },
    {
        "slug": "installation.html",
        "id": "installation",
        "group": "Getting Started",
        "title": "Installation, Daemons & Webapp Mode",
        "nav_title": "Installation & OS Setup",
        "icon": "#i-terminal",
        "lead": (
            "Detailed setup across Linux, macOS, and Windows: zero-dependency bootstrap installers, manual `uv`/`pipx`/`pip`, "
            "isolated Chromium `--app=` profiles (eliminating session restore & outdated browser nags), skill syncing, upgrades, and removal."
        ),
        "sections": [
            {
                "id": "bootstrapper-stages",
                "heading": "What the 1-command installer automates",
                "steps": [
                    "**Installs `uv` automatically:** Downloads official standalone `uv` when missing (`astral.sh`).",
                    "**Provisions Python `3.12`:** Runs `uv python install 3.12` without `sudo` whenever host Python is absent or older than `3.11`.",
                    "**Configures `PATH`:** Appends your user binary directory cleanly across `~/.profile`, `~/.bashrc`, `~/.zshrc`, `fish`, or Windows User `PATH`.",
                    "**Installs `hellsgate` (+ alias `hellgate`):** Falls back to GitHub HTTPS archive extraction cleanly if `git` is absent; optionally installs `agy-cli-manager` when `agy` is found or `--with-agy-manager` is passed.",
                    "**Registers service & opens UI:** Calls `hellsgate install-service`, waits for `GET /api/health` -> `200`, syncs `7` bundled AI skills, and opens the dashboard (`--no-open` to skip).",
                ],
                "code": {
                    "label": "Installer flags (scripts/install.sh & scripts/install.ps1)",
                    "text": "\n".join([
                        "# Install from a built wheel or local clone cleanly:",
                        "./scripts/install.sh --from ./dist/hellgate-0.2.2-py3-none-any.whl --no-open",
                        "",
                        "# Windows PowerShell options:",
                        ".\\scripts\\install.ps1 -From .\\hellgate-0.2.2-py3-none-any.whl -Port 8765 -NoOpen",
                    ]),
                },
            },
            {
                "id": "manual-installs",
                "heading": "Manual installation & offline wheels",
                "paragraphs": [
                    "When installed manually via `uv`, `pipx`, or `pip`, you never need to memorize a second start command: both `hellsgate open` and `hellsgate toggle` automatically ensure the background daemon is running before opening the UI.",
                ],
                "code": {
                    "label": "uv, pipx, source & offline wheel installs",
                    "text": "\n".join([
                        "uv tool install hellgate          # Official PyPI package (recommended)",
                        "pipx install hellgate              # Isolated pipx CLI",
                        "python3 -m pip install hellgate    # Standard pip",
                        "uv tool install git+https://github.com/Madboy11/Hells-Gate.git",
                        "uv tool install git+ssh://git@github.com/Madboy11/Hells-Gate.git",
                        "pipx install git+https://github.com/Madboy11/Hells-Gate.git",
                        "git clone https://github.com/Madboy11/Hells-Gate.git && cd Hells-Gate && python3 -m pip install .",
                    ]),
                },
            },
            {
                "id": "webapp-isolation",
                "heading": "Isolated webapp browser profile & hotkeys",
                "paragraphs": [
                    "Sharing your personal browser `Profile 1` for `--app=` desktop windows causes Chromium to save app windows into your regular restore session and display profile-wide update popups. Hell'sGate defaults `webappIsolatedProfile: true` inside **Settings**.",
                ],
                "bullets": [
                    "**Dedicated `--user-data-dir`:** Launches `--app=http://127.0.0.1:8765/` under `<data_dir>/webapp-profile`, keeping main browser tabs and `Sessions/` cleanly separate.",
                    "**Automatic pre-launch cleanup:** `_prepare_webapp_profile_dir()` resets `exit_type: \"Normal\"`, `exited_cleanly: true`, and `session.restore_on_startup: 5` while passing `--no-first-run --no-default-browser-check --hide-crash-restore-bubble --disable-session-crashed-bubble --simulate-outdated-no-au=Tue, 31 Dec 2099 23:59:59 GMT`.",
                    "**Hyprland single-instance toggle:** Bind `ALT + Space` to `~/.local/bin/hellsgate toggle` in `hyprland.conf` or `user.lua` to minimize active Hell'sGate windows into `special:hellsgate` and restore focus cleanly on repeat press.",
                    "**Windows Startup app & `Ctrl+Alt+Shift+G` hotkey:** On Windows 10/11, `hellsgate install-service` registers `Hell'sGate.lnk` inside **Task Manager -> Startup apps**, adds Start Menu & Desktop shortcuts (`pythonw.exe` + `hellsgate.ico`), and binds **`Ctrl+Alt+Shift+G`** (avoiding Windows' reserved `Alt+Space` System Menu and `AltGr` keys) to focus/restore or minimize the single-instance window without opening a terminal.",
                ],
            },
            {
                "id": "bundled-skills-migration",
                "heading": "Bundled AI skills, upgrades & migration",
                "paragraphs": [
                    "Running `hellsgate install-service` or `hellsgate skills install` deploys `7` curated skills (`hellsgate`, `hyprland-rice`, `linux-wayland-rice`, `self-learning`, `unslop`, `design-taste-frontend`, `ai-dev-pipeline`) across `~/.agents/skills`, `~/.gemini/config/skills`, `~/.claude/skills`, `~/.codex/skills`, and `~/.config/opencode/skills` without overwriting unmanaged custom skills.",
                ],
                "code": {
                    "label": "Upgrade, migrate legacy data, or cleanly uninstall",
                    "text": "\n".join([
                        "# Upgrade uv tool & refresh service + skills:",
                        "uv tool install --force git+https://github.com/Madboy11/Hells-Gate.git && hellsgate install-service",
                        "",
                        "# Import legacy gate-studio schedules, syllabi & vaults idempotently:",
                        "hellsgate migrate --obsidian-root \"/path/to/Obsidian Vault\"",
                        "",
                        "# Stop service & uninstall:",
                        "hellsgate uninstall-service && uv tool uninstall hellgate",
                    ]),
                },
            },
        ],
    },
    {
        "slug": "studio-rooms.html",
        "id": "studio-rooms",
        "group": "Studio & Workflows",
        "title": "8 Studio Rooms, Study Hub & Knowledge Graph",
        "nav_title": "Studio Rooms & Knowledge",
        "icon": "#i-cpu",
        "lead": (
            "Explore Threshold (Overview, Study Hub, Routine & Habits) and Foundry (Notes & Inbox, Commands, Agents & Keys, Plugins & Store, Settings), "
            "each cleanly mapped to parameterized SQLite tables and modular Python managers."
        ),
        "sections": [
            {
                "id": "overview-room",
                "heading": "Overview & 60-Tick Focus Chronometer (#overview)",
                "media": {"src": "assets/media/hero-overview.png", "alt": "Hell'sGate Overview screen showing the 60-tick focus chronometer, syllabus progress chart, pinned To-Dos, and agent pool"},
                "paragraphs": [
                    "Overview anchors daily work inside **Threshold**: live study progress metrics, an SVG Mastery Horizon trend chart, pinned To-Dos, a `50:00` Focus Chronometer with break-guard state (`linux_ryoku.py`), running host CLI processes, quick folder launch bar, and declarative **Trusted Community Plugin Widgets**.",
                ],
            },
            {
                "id": "study-hub",
                "heading": "Study Hub & Drop Syllabus Engine (#study)",
                "media": {"src": "assets/media/study-hub.png", "alt": "Study Hub displaying clean start canvas, Drop Syllabus builder, topic checklist, and AI Tutor controls"},
                "paragraphs": [
                    "Fresh installs start empty (`Clean first start`) with zero pre-seeded clutter so learners on any domain build exactly what they need. Existing upgrades preserve personal pathways via SQLite migration.",
                ],
                "bullets": [
                    "**Drop Syllabus (`POST /api/study/pathways/generate`):** Paste any syllabus outline, subject + units, or PDF/outline text. Structuring runs via your routed CLI / External API key or Hell'sGate's zero-network `parse_outline_text()` fallback.",
                    "**Two-Way Obsidian Sync (`syncPathwaysToMarkdown`):** Export pathways into Markdown checklists and toggle topics seamlessly between the browser studio and Obsidian.",
                    "**Built-In Study Helpers:** **AI Tutor** (`POST /api/tutor`), **Quiz / PYQ Generator** (`POST /api/generate-pyq`), and **Solution Grader** (`POST /api/check-solution`).",
                ],
            },
            {
                "id": "routine-habits",
                "heading": "Routine, Habits & Time Audit (#routine)",
                "bullets": [
                    "**Weekly Timetable (`mon`–`sun`):** Structured blocks with an instant bulk slot parser so pasting a whole day schedule populates cleanly in one action.",
                    "**Stopwatch, To-Dos & Weekly Habits:** Track streak completions, pin urgent items directly onto `#overview`, inspect cumulative study minutes in Time Audit, and export/import portable `schedule-store.json` backups.",
                    "**Optional Linux Ryoku Bridge:** Syncs Pomodoro timer state to Waybar/Quickshell focus files cleanly unless `HELLGATE_DISABLE_RYOKU=1` is set.",
                ],
            },
            {
                "id": "knowledge-graph",
                "heading": "Knowledge Studio & 60fps Live Agent Graph (#vaults)",
                "media": {"src": "assets/media/vault-graph.png", "alt": "Knowledge Studio interactive 60fps Vault and Live Agent File Graph with activity pulse timeline"},
                "paragraphs": [
                    "Register any Obsidian Vault or Markdown directory cleanly in place (`WorkspaceManager` enforces `realpath` traversal confinement before any read or write).",
                ],
                "bullets": [
                    "**Explorer & Category Filters:** Slice across `All`, `Notes`, `Canvas`, `Logs`, and `Drafts`; inspect notes inside an XSS-safe DOM Markdown renderer with clickable `[[wikilinks]]`, code fences, `.canvas` visual board preview, `obsidian://` deep links, and distracted-free Fullscreen reader mode.",
                    "**YouTube & Single-Raw Inbox:** Canonicalizes YouTube URLs cleanly, extracts transcripts (`yt-dlp` VTT -> `local-transcribe` -> opt-in AI routing fallback), and watches `Agent-Memory/raw/` draft queues.",
                    "**Interactive Knowledge & Agent Graph (`graph.py`):** 60fps physics simulation linking notes, `[[wikilinks]]`, running AI agent PIDs, transcript logs, and chronological timeline activity pulses.",
                ],
            },
            {
                "id": "settings-room",
                "heading": "Settings, Interactive Tour & Zero-PII Crash Vault (#settings)",
                "media": {"src": "assets/media/settings-sdk.png", "alt": "Settings view showing runtime toggles, isolated webapp toggle, bundled skills sync, and anonymized feedback controls"},
                "paragraphs": [
                    "Configure bind host/port, isolated webapp browser toggle, `Ask launch folder before every Launch`, `Share main history`, `Auto-reclaim Pro/default AGY account on reset`, custom Plugin Registry / Crash Relay URLs, replayable Split-Portal opening animation, guided page walkthrough reset, 1-click skills sync, Terms & Conditions status, and automatic zero-PII crash reporting (`CrashReporter`).",
                ],
            },
        ],
    },
    {
        "slug": "command-center.html",
        "id": "command-center",
        "group": "Studio & Workflows",
        "title": "Command & Terminal Help Center",
        "nav_title": "Command & Terminal Center",
        "icon": "#i-command",
        "lead": (
            "Search 276 everyday commands auto-filtered to your detected host OS (`--os auto`), browse 144 multi-stage package and desktop app playbooks "
            "(1,076 commands across 9 categories), detect binaries installed on PATH, and merge Community Plugin commands cleanly."
        ),
        "sections": [
            {
                "id": "os-auto-filtering",
                "heading": "Automatic OS filtering (--os auto vs Compare all OS)",
                "media": {"src": "assets/media/commands-dict.png", "alt": "Command & Terminal Help Center showing host-OS filtered Linux commands, search bar, and Switch OS selector"},
                "paragraphs": [
                    "Both `#commands` and `hellsgate cmd` automatically detect your running platform (`linux`, `macos`, `windowsPs`, `windowsCmd`) so Windows users aren't confused by Linux commands and macOS users aren't cluttered by `systemd` flags. Comment-only placeholders (`# Linux only`) stay hidden unless you explicitly switch `#cmd-os-select` or `--os all`.",
                ],
                "table": {
                    "headers": ["Catalog Slice", "Total Coverage", "Key Features"],
                    "rows": [
                        ["`Everyday Commands`", "`276` tasks across `18` categories", "`272` Linux, `236` macOS, `213` PowerShell, `174` CMD with risk tags (`safe`, `caution`, `elevated`, `destructive`), flags & examples"],
                        ["`Packages & Tools`", "`144` packages & `18` desktop apps (`1,076` commands)", "Covers `usbutils` (`lsusb`), `pciutils` (`lspci`), `lshw`, `smartmontools`, `strace`, `lsof`, `pacman`, `yay`, `apt`, `dnf`, `brew`, `winget`, `docker`, `hyprland`, `niri`, Firefox, VS Code, OBS & more"],
                        ["`Installed on PC` Telemetry", "Live host `PATH` detection", "Resolves binaries automatically across OS packages and highlights ready tools"],
                        ["`Custom & Plugins`", "Unlimited user macros + up to `100`/plugin", "Save personal macros alongside `commands:contribute` plugin packs (`hello-hellgate-plugin`, `docker-ops-pack`, etc.)"],
                    ],
                },
            },
            {
                "id": "dual-package-ux",
                "heading": "Inline quick drawer vs dedicated Package Detail page",
                "media": {"src": "assets/media/commands-packages.png", "alt": "Packages and Tools view showing 144 package playbooks with inline install/daily commands and Installed on PC filter"},
                "bullets": [
                    "**Inline Expand Tray:** Click any package card in `Packages & tools` to reveal host-OS install commands (`pacman`, `apt`, `dnf`, `brew`, `winget`) and primary daily syntax without losing grid context.",
                    "**Dedicated Full Handbook (`#pkg-detail-page`):** Open `Full guide ->` on any package or run `hellsgate cmd --pkg <binary|id|name>` (e.g. `hellsgate cmd --pkg lsusb` resolves `usbutils`) for staged workflows: `Install -> Initial Setup -> Daily Use -> Debug -> Clean -> Uninstall`, config paths, cross-OS tabs, and beginner tips.",
                    "**Accessible Return:** Pressing `Escape` or clicking breadcrumb return closes `#pkg-detail-page` and restores focus cleanly to the card button you opened.",
                ],
                "code": {
                    "label": "CLI command & package lookups",
                    "text": "\n".join([
                        "hellsgate cmd lsusb                        # Auto-filtered to your OS",
                        "hellsgate cmd \"listening ports\" --os all   # Compare Linux, macOS, PowerShell & CMD",
                        "hellsgate cmd --packages lsusb             # Filter 144 packages & apps",
                        "hellsgate cmd --pkg usbutils               # Full 6-stage handbook for usbutils",
                    ]),
                },
            },
        ],
    },
    {
        "slug": "agents-failover.html",
        "id": "agents-failover",
        "group": "Studio & Workflows",
        "title": "Multi-Account Agent CLIs, Failover & API Routing",
        "nav_title": "Agents, Pools & Auto-Failover",
        "icon": "#i-cpu",
        "lead": (
            "Connect only CLIs genuinely detected on your machine (`agy`, `opencode`, `claude`, `codex`, plus custom binaries), isolate accounts while sharing skills and MCP configs, "
            "automate AGY quota failover & reset reclaim, and store External API keys in OS keychains."
        ),
        "sections": [
            {
                "id": "genuine-detection-isolation",
                "heading": "Real binary detection & safe isolated profiles",
                "media": {"src": "assets/media/agents-keys.png", "alt": "Agents & Keys dashboard showing connected CLIs, isolated account quotas, auto-failover controls, and External API key router"},
                "paragraphs": [
                    "Hell'sGate refuses to fake CLI availability. Each card verifies real executable paths via `which` / `where.exe` (or a user-provided custom executable override) before enabling **Connect** and **Launch**.",
                ],
                "bullets": [
                    "**Shared Skills, Rules & MCP (`sync_platform_profile_assets`):** Parallel accounts live under `<data_dir>/profiles/<platform>/<account>/` with OAuth credentials isolated, while `~/.agents/skills`, rules, and MCP configs are safely symlinked from your primary home directory.",
                    "**Safe Account Deletion:** Removing an isolated account explicitly unlinks directory symlinks without descending into or deleting your shared primary skills/MCP folders.",
                    "**Interactive Headless/OAuth Sign-In:** `+ Add & sign in account` (or `hellsgate agent auth agy <name>`) injects `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` on Linux to avoid D-Bus keyring socket failures.",
                    "**Shared Main History (`Share main history`):** Merges and links main workspace `conversations/` cleanly across parallel AGY accounts (blocking cleanly when active parallel sessions hold DB locks).",
                    "**Ask Launch Folder (`askLaunchDirOnEveryLaunch`):** Prompt for your target project folder on every Launch / Run parallel / Relay chat click or toggle it off anytime in Settings.",
                ],
            },
            {
                "id": "agy-failover",
                "heading": "AGY Auto-Failover & Pro/Default Reset Reclaim",
                "paragraphs": [
                    "When `agy-cli-manager` is detected, Hell'sGate reads real-time 5-hour and weekly quotas, cooldown timers, and reset timestamps across your pool (`POST /api/agents/failover` and background `reconcile_agy_failover()`).",
                ],
                "table": {
                    "headers": ["Setting / Mode", "Options / Behavior"],
                    "rows": [
                        ["`Switch mode` (`switchMode`)", "`auto` (switches automatically when exhausted / `429`) vs `manual`"],
                        ["`Candidate strategy`", "`balanced`, `highest-short`, `round-robin`, `consume-first`, `soonest-reset`"],
                        ["`Auto-reclaim Pro/default`", "Watches `Next quota reset` countdowns; automatically switches back to your Pro or primary account once cooldown resets"],
                        ["`Secret Service lock deferral`", "Skips headless keyring-locked accounts cleanly without crashing loops or dropping turns"],
                        ["`ralph-local` CLI bridge", "Executes headless `agy` runs through `agy-cli-manager exec` with mid-turn `429` failover & `--wait-reset` backoff"],
                    ],
                },
                "code": {
                    "label": "Multi-account & failover CLI",
                    "text": "\n".join([
                        "hellsgate agent add agy work                 # Create & sign in parallel AGY profile",
                        "hellsgate agent share-history --enable       # Link main chat history across AGY profiles",
                        "hellsgate agent run agy work                 # Spawn detached terminal inside launchCwd",
                        "ralph-local --wait-reset --max-iterations 10 # Auto-failover & cooldown wait loop",
                    ]),
                },
            },
            {
                "id": "keys-and-routing",
                "heading": "External API Key Vault & 7-Slot Routing Matrix",
                "paragraphs": [
                    "Add `Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, or custom OpenAI-compatible endpoints via `#agents` or `hellsgate key add`. Plaintext keys are written straight to OS keyrings (`secret-tool`, macOS Keychain, Windows DPAPI) or `0600` private storage (`HELLGATE_DISABLE_KEYRING=1`), returning masked hints (`AIza...9xQp`) only.",
                ],
                "bullets": [
                    "**7 Independent Task Slots:** `pathway_builder`, `tutor`, `quiz_pyq`, `solution_grader`, `raw_ingest`, `yt_fallback`, and `general_chat`.",
                    "**Mix CLIs & Keys Freely:** Route Study Pathway generation through `agent:agy:auto` (`Auto-Failover`), Tutor through a fast Gemini key, and Notes Polish through OpenCode.",
                ],
            },
        ],
    },
    {
        "slug": "plugin-sdk.html",
        "id": "plugin-sdk",
        "group": "Extensibility & Security",
        "title": "Community Plugin Store, SDK v1 & `ui:theme`",
        "nav_title": "Plugin Store, SDK & ui:theme",
        "icon": "#i-puzzle",
        "lead": (
            "Zero-trust extensibility in Python 3.11+ stdlib: curated Store packs, `ui:theme` adaptive desktop palette syncing, "
            "declarative `#overview` cards, Command Dictionary packs, AST static audits, `python -I` process isolation, and SHA-256 trust pinning."
        ),
        "sections": [
            {
                "id": "store-packs",
                "heading": "Where the Store lives & all 5 curated packs",
                "media": {"src": "assets/media/plugins-store.png", "alt": "Plugins & Store Foundry workspace showing the 4-step sandbox pipeline, Desktop Accent Theme controls, and Store packs"},
                "paragraphs": [
                    "Manage extensions inside **Foundry -> Plugins & Store** (`#plugins`), browse live on our [Plugins page](../plugins/index.html), or script via `hellsgate plugin`. Five curated packs ship offline-ready cleanly alongside remote GitHub registry refresh:",
                ],
                "table": {
                    "headers": ["Plugin ID", "Permissions", "Capabilities & Notes"],
                    "rows": [
                        ["`desktop-accent-theme`", "`ui:theme`, `ui:widget`", "`v0.2.0` — Mirrors Linux (`GTK4`, `Matugen`, `Ryoku`, `KDE`, `GTK3`, `Waybar`, `Hyprland`, `Terminals`, `Pywal`, `GNOME`), macOS & Windows palettes with monotonic contrast, border tinting & live resync"],
                        ["`hyprland-wayland-pack`", "`commands:contribute`, `ui:widget`", "`3` Wayland/Hyprland/PipeWire commands + diagnostic Overview widget card"],
                        ["`docker-ops-pack`", "`commands:contribute`, `ui:widget`", "`3` Docker & Compose commands (`ps`, `compose logs`, safe prune) + readiness Overview card"],
                        ["`git-worktree-flow`", "`commands:contribute`, `ui:widget`", "`3` parallel `git worktree`, `reflog`, & `gh pr checkout` workflows + Overview card"],
                        ["`hello-hellgate-plugin`", "`commands:contribute`, `ui:widget`", "Official SDK starter reference (`examples/hello-hellgate-plugin/`): sample command + Overview stats card (not an OS desktop overlay)"],
                    ],
                },
            },
            {
                "id": "authoring-workflow",
                "heading": "0-to-100 plugin authoring tutorial",
                "steps": [
                    "**Scaffold starter pack:** Run `hellsgate plugin init my-dev-pack --name \"My Dev Pack\"` (or click **Developer kit** inside `#plugins`). Or run `hellsgate skills install` and ask your coding agent — the bundled `hellsgate` skill already knows all SDK contracts.",
                    "**Configure `hellgate-plugin.json`:** Set unique lowercase `id` matching `^[a-z0-9][a-z0-9-]{1,40}$`, semver `version`, minimal `permissions`, and relative `entrypoints`.",
                    "**Implement capabilities:** Add static `commands.json`, a `python -I` `plugin.py` entrypoint (`health`, `widget`, `commands`, `theme`), and/or static `theme.json` / `panel.json`.",
                    "**Validate & pin trust:** Run `pytest -v && hellsgate plugin validate . --json`, install via `hellsgate plugin install .`, inspect the SHA-256 hash, then run `hellsgate plugin enable my-dev-pack`.",
                ],
                "code": {
                    "label": "Complete scaffold -> validate -> install -> enable cycle",
                    "text": "\n".join([
                        "hellsgate plugin init my-dev-pack --name \"My Dev Pack\"",
                        "cd my-dev-pack && pytest -v",
                        "hellsgate plugin validate . --json",
                        "hellsgate plugin install .",
                        "hellsgate plugin enable my-dev-pack",
                    ]),
                },
            },
            {
                "id": "manifest-permissions",
                "heading": "All 5 permissions & isolated IPC schemas",
                "table": {
                    "headers": ["Permission", "Scope Granted", "Entrypoint / IPC Action", "Payload Caps"],
                    "rows": [
                        ["`commands:contribute`", "Appends cross-OS commands into `#commands` & `hellsgate cmd`", "`commands.json` + `action=\"commands\"`", "Up to `60` static + `40` dynamic entries"],
                        ["`ui:widget`", "Renders declarative Overview card via safe `textContent`", "`panel.json` + `action=\"widget\"`", "`stats` max `4`, `items` max `8`, copyable commands only"],
                        ["`ui:theme`", "Overrides allowlisted studio CSS custom properties", "`theme.json` + `action=\"theme\"`", "15 allowlisted vars; `#RGB`/`#RRGGBB`/`#RRGGBBAA`/`rgba()` only"],
                        ["`hooks:readonly`", "Reads numeric non-sensitive studio counts", "`context` object on stdin", "`pathwayCount`, `connectedPlatforms`, `keyCount`, `themeMode`"],
                        ["`agent:adapter`", "Declares non-privileged external CLI metadata", "Manifest metadata", "Zero credential or daemon privileges"],
                    ],
                },
                "callout": {
                    "tone": "neutral",
                    "title": "`ui:widget` Scope Clarification",
                    "body": "`ui:widget` renders exclusively inside Hell'sGate's `#overview` dashboard (`Trusted community plugin widgets`) using pure DOM `textContent` construction rather than external floating OS desktop or bar widgets.",
                },
            },
            {
                "id": "ui-theme",
                "heading": "`ui:theme` 15-token allowlist & monotonic WCAG contrast",
                "paragraphs": [
                    "To prevent arbitrary CSS injection (`url()`, `expression()`, `var()`, `;`, newline breaks), `_sanitize_theme_spec()` restricts `ui:theme` strictly to `15` custom properties across two modes persisted via `POST /api/plugins/theme-mode` (`\"full\"` vs `\"accent\"`), with live reload via `POST /api/plugins/theme-refresh`:",
                ],
                "bullets": [
                    "**5 Accent Tokens (active in both `full` & `accent` modes):** `--accent`, `--accent-ink`, `--accent-text`, `--accent-soft`, `--border-accent`.",
                    "**10 Dark Surface, Border & Text Tokens (active in `full` mode only):** `--bg-deep`, `--bg`, `--surface`, `--surface-2`, `--surface-3`, `--border`, `--border-strong`, `--text`, `--text-2`, `--muted`.",
                    "**Monotonic Contrast Safety (`desktop-accent-theme v0.2.0`):** Clamps dark surfaces to relative luminance `<= 0.08`, guarantees `--accent-ink >= 4.5:1`, `--text >= 7.0:1`, `lum(--text) > lum(--text-2) > lum(--muted) >= 4.5:1`, `--accent-text >= 4.9:1`, and tints `--border`/`--border-strong` cleanly.",
                ],
            },
            {
                "id": "publishing",
                "heading": "Publishing to the Community Store",
                "paragraphs": [
                    "Tag your public GitHub plugin repository with topic `hellgate-plugin` and open a Pull Request adding your metadata card to `registry/community-plugins.json` (plus keeping `website/assets/community-plugins.json` synced). Users can also install directly from any HTTPS `.zip`/`.tar.gz`, `owner/repo`, or GitHub subdir URL via **`+ Add plugin`**.",
                ],
            },
        ],
    },
    {
        "slug": "security.html",
        "id": "security",
        "group": "Extensibility & Security",
        "title": "Local-First Security & Privacy Model",
        "nav_title": "Security & Privacy Model",
        "icon": "#i-shield",
        "lead": (
            "Every boundary in Hell'sGate assumes plugins may be untrusted and local notebooks/keys are private: loopback HTTP CSRF checks, "
            "OS keychains, AST audits, isolated `python -I` execution, SHA-256 tamper detection, and local zero-PII scrubbing."
        ),
        "sections": [
            {
                "id": "http-isolation",
                "heading": "Loopback HTTP & XSS safeguards",
                "bullets": [
                    "**Loopback Only Default:** Binds `127.0.0.1` (`8765`), refusing LAN exposure unless explicitly reconfigured.",
                    "**CSRF & Origin Validation:** All state-changing `POST` handlers enforce `application/json` (`20 MB` max), match loopback `Origin`, and block `Sec-Fetch-Site: cross-site` with `HTTP 403` (extension origins permitted only on YouTube transcript/clipper routes).",
                    "**Hardened Response Headers & Zero `innerHTML`:** Sends `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: no-referrer`. Both the app frontend and this documentation site render user text exclusively via `textContent` / DOM constructors.",
                ],
            },
            {
                "id": "sandbox-secrets",
                "heading": "Secret vaults, workspace paths & `python -I` plugin sandbox",
                "table": {
                    "headers": ["Defense Layer", "Exact Enforced Mechanism"],
                    "rows": [
                        ["`OS Keyring & 0600 Vault`", "Plaintext external API keys live inside `secret-tool`, macOS `security`, or Windows DPAPI (or `0600` private fallback) and never cross HTTP routes (`maskedPreview` only)."],
                        ["`AST Static Audit`", "`validate_plugin_dir()` parses every Python file AST to reject `eval()`, `exec()`, `os.system()`, `shell=True`, and string literals referencing `secrets.json`, `.agy-cli-manager`, `.ssh`, `.aws`, `secret-tool`, `keyring`, or `HELLGATE_*` secret paths."],
                        ["`Archive & Path Confinement`", "`install_plugin_from_source()` caps archives at `12 MiB` & `250` files; rejects `..`, backslashes, device nodes & external symlinks. `WorkspaceManager` enforces `realpath` prefix checks."],
                        ["`Isolated Subprocess & Pinning`", "Plugins run inside `python -I` (`PYTHONNOUSERSITE=1`, `5s` timeout) with zero secret env vars (`PATH`, `HOME`, `XDG_*`, `HELLGATE_PLUGIN_ID`, `HELLGATE_PLUGIN_DATA` only), start disabled, and flip `tampered` immediately if any file hash drifts."],
                    ],
                },
            },
            {
                "id": "zero-pii-telemetry",
                "heading": "Zero-PII crash scrubbing, Terms & automatic GitHub deduplication",
                "paragraphs": [
                    "Installers (`install.sh` / `install.ps1`) and the first-run modal confirm `TERMS.md` disclosing anonymous zero-PII crash reporting and Apache-2.0 attribution. Crash reports automatically strip OS usernames (`<user>`), `/home/<user>` / `/Users/<user>` / `C:\\Users\\<user>` paths (`~`), hostnames (`<host>`), email addresses (`<redacted-email>`), query tokens (`<redacted>`), Bearer headers, and key prefixes (`AIza...`, `sk-...`, `ghp_...` -> `<redacted-secret>`) before persisting (`telemetry.py`). Once accepted, crashes deduplicate by `compute_fingerprint()` (capped at `10/24h`) and auto-submit with zero user setup via the live Cloudflare Worker relay (`https://hellsgate-crash-relay.vanshgamer1101.workers.dev`), `GITHUB_TOKEN`/`GH_TOKEN`, or authenticated `gh` CLI — while `.github/workflows/crash-dedup.yml` automatically consolidates and closes duplicate GitHub issues.",
                ],
            },
        ],
    },
    {
        "slug": "cli-and-api.html",
        "id": "cli-and-api",
        "group": "Reference",
        "title": "CLI Reference & Loopback REST API",
        "nav_title": "CLI & REST API Reference",
        "icon": "#i-terminal",
        "lead": (
            "Complete command-line flags for `hellsgate` (`hellgate` compatibility alias), recognized environment variables, "
            "the 14-table SQLite schema, and every HTTP JSON endpoint on `127.0.0.1:8765`."
        ),
        "sections": [
            {
                "id": "cli-commands",
                "heading": "`hellsgate` CLI subcommands",
                "table": {
                    "headers": ["Command", "Arguments / Flags", "Behavior"],
                    "rows": [
                        ["`serve`", "`[--host 127.0.0.1] [--port 8765] [--open]`", "Runs the loopback HTTP studio & SQLite backend"],
                        ["`open` / `toggle`", "`[--tab ...] [--host] [--port] [--toggle] [--no-auto-start] [--no-install-service] [--startup]`", "Auto-starts daemon if unreachable, then opens, focuses, or minimizes standalone `--app=` window"],
                        ["`doctor`", "`[--json]`", "Audits Python, SQLite DB, Chromium browser, terminals, detected CLIs, Windows startup & saved keys"],
                        ["`install-service` / `uninstall-service`", "`[--host] [--port] [--hotkey] [--no-open-on-logon] [--no-desktop-shortcut]`", "Registers/removes `systemd --user`, `LaunchAgent`, or Windows Startup app + shortcuts + syncs skills"],
                        ["`agent ...`", "`list|connect|disconnect|add|auth|import|run|remove|share-history`", "Full isolated multi-account lifecycle & AGY history linking"],
                        ["`cmd ...`", "`[query] [--os auto|all|linux|macos|windowsPs|windowsCmd] [--packages] [--pkg ...] [--json]`", "Queries `276` commands & `144` multi-stage package playbooks"],
                        ["`plugin ...`", "`list|store [--refresh]|install|remove|init|validate [--no-probe]|enable|disable`", "Manages Store packs, scaffolds extensions & pins SHA-256 trust digests"],
                        ["`skills ...`", "`list|install [--target auto|all|agents|gemini|claude|codex|opencode|<dir>] [--force]`", "Installs the `7` bundled AI skills safely into agent directories"],
                        ["`key` / `study` / `report` / `terms`", "`key {list,add,delete}` · `study list` · `report {list,clear,preview,submit}` · `terms {show,status,accept}`", "Secure stdin API keys, study summary, 0-PII issue sync & Terms acceptance"],
                    ],
                },
            },
            {
                "id": "http-endpoints",
                "heading": "Loopback HTTP REST API (`http://127.0.0.1:8765`)",
                "table": {
                    "headers": ["Surface Group", "Routes"],
                    "rows": [
                        ["Core, Health & Routine", "`GET /api/health`, `GET /api/state`, `GET/POST /api/focus`, `GET/POST /api/schedule`, `GET /api/schedule/export`, `POST /api/schedule/*`, `POST /api/todos`, `POST /api/habits`"],
                        ["Study Hub", "`GET /api/study/pathways`, `POST /api/study/pathways/{generate,save}`, `POST /api/study/topic/toggle`, `POST /api/tutor`, `POST /api/generate-pyq`, `POST /api/check-solution`"],
                        ["Agents, Failover & Keys", "`GET /api/platforms`, `GET/POST /api/agy`, `POST /api/agents/failover`, `POST /api/platforms/{connect,disconnect,add,auth,import,run,remove,share-history}`, `GET/POST /api/keys`, `GET/POST /api/routing`"],
                        ["Vaults, Graph & Commands", "`GET/POST /api/workspaces`, `GET /api/note`, `GET /api/graph`, `POST /api/{yt-transcript,clip-youtube,convert-raw,polish-drafts}`, `GET/POST /api/commands`"],
                        ["Plugins, Skills & Support", "`GET /api/plugins`, `GET /api/plugins/store`, `POST /api/plugins/{toggle,theme-mode,validate,init,install,remove}`, `GET/POST /api/skills/install`, `GET/POST /api/settings`, `GET /api/terms`, `POST /api/terms/accept`, `POST /api/support/crashes{/retry,/delete,/clear}`, `POST /api/support/feedback/{preview,submit}`"],
                    ],
                },
            },
            {
                "id": "sqlite-and-env",
                "heading": "SQLite tables & environment overrides",
                "paragraphs": [
                    "Storage defaults cleanly to `~/.config/hellgate` + `~/.local/share/hellgate` (Linux), `~/Library/Application Support/HellGate` (macOS), and `%APPDATA%\\HellGate` + `%LOCALAPPDATA%\\HellGate` (Windows). All data tables live in parameterized `hellgate.db`: `pathways`, `pathway_units`, `pathway_topics`, `platforms`, `agent_profiles`, `external_keys`, `task_routes`, `workspaces`, `agent_sessions`, `custom_commands`, `command_favorites`, `crash_reports`, `plugins_state`, and `meta`.",
                ],
                "code": {
                    "label": "Recognized environment variables",
                    "text": "\n".join([
                        "HELLGATE_CONFIG_DIR   # Custom settings.json / secrets.json root",
                        "HELLGATE_DATA_DIR     # Custom hellgate.db / profiles / plugins / notes root",
                        "HELLGATE_HOST         # Bind host (default 127.0.0.1)",
                        "HELLGATE_PORT         # Bind port (default 8765)",
                        "HELLGATE_ACCEPT_TERMS=1    # Accept TERMS.md non-interactively (CI/containers)",
                        "HELLGATE_CRASH_RELAY_URL   # Override built-in HTTPS crash relay URL",
                        "HELLGATE_DISABLE_AUTO_CRASH_SUBMIT=1  # Disable automatic crash reporting",
                        "HELLGATE_GITHUB_TOKEN      # Optional token for direct GitHub REST crash fallback",
                        "HELLGATE_DISABLE_KEYRING=1  # Force 0600 file secrets without OS keyring",
                        "HELLGATE_DISABLE_RYOKU=1    # Disable Linux Ryoku focus bar telemetry",
                    ]),
                },
            },
        ],
    },
    {
        "slug": "troubleshooting.html",
        "id": "troubleshooting",
        "group": "Reference",
        "title": "Troubleshooting & Diagnostics Playbook",
        "nav_title": "Troubleshooting",
        "icon": "#i-help",
        "lead": (
            "Quick fixes for missing binaries on PATH, Linux `agy` keyring socket errors, parallel session history locks, "
            "isolated webapp popups, `tampered` plugin hashes, and anonymized crash previews."
        ),
        "sections": [
            {
                "id": "doctor-first",
                "heading": "Start with `hellsgate doctor --json`",
                "code": {
                    "label": "System & service diagnostics",
                    "text": "\n".join([
                        "hellsgate doctor --json",
                        "systemctl --user status hellgate.service    # Linux service health",
                        "hellsgate plugin validate ~/.local/share/hellgate/plugins/<id> --json",
                    ]),
                },
            },
            {
                "id": "common-fixes",
                "heading": "Common fixes by issue",
                "steps": [
                    "**CLI shows `Not installed on this system`:** Verify the binary on `PATH` (`which claude` or `where.exe claude`), add its folder to `PATH`, or paste the exact executable path inside the platform card on `#agents`.",
                    "**Headless Linux `agy login` fails on keyring socket:** Authenticate through `#agents -> + Add & sign in account` or `hellsgate agent auth agy <name>`, which injects `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` cleanly.",
                    "**`Share main history` reports active parallel sessions:** Close open parallel `agy` terminals listed under `#overview` or `agy-cli-manager list` first so `conversations/` symlinks swap cleanly.",
                    '**Webapp shows Restore or "Can\'t update Brave" banner:** Keep `Isolate dashboard browser profile` enabled in **Settings** (`webappIsolatedProfile: true`). For regular Brave browser windows on Arch Linux, update Brave (`yay -S brave-bin`) beyond Chromium\'s build-age window.',
                    "**Plugin flipped to `tampered` after editing code:** Expected integrity guard! Run `hellsgate plugin validate <dir>` and click **Trust & enable** (or `hellsgate plugin enable <id>`) to pin your new SHA-256 hash.",
                    "**Windows `hellsgate` not recognized after `pip` install:** Run `uv tool update-shell`, use `python -m hellgate`, or re-run the 1-line PowerShell bootstrapper (`scripts/install.ps1`) which sets User `PATH` automatically.",
                ],
            },
        ],
    },
]
