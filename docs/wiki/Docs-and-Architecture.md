# Documentation & Subsystem Map

Every subsystem in Hell'sGate is documented end-to-end inside [`docs/`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/README.md) on the `main` branch.

---

## Core User & Feature Guides

| Area | Guide | Key Capabilities |
|---|---|---|
| Architecture & Philosophy | [`docs/hellsgate.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/hellsgate.md) | Zero-dependency design, local-first storage, loopback boundaries |
| Study Hub & Roadmaps | [`docs/study-hub.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/study-hub.md) | Clean start, Drop-Syllabus AI & local parser, Markdown checklist sync, Tutor, Quiz & Solution Grader |
| Agents & Multi-Account Pool | [`docs/agents-and-accounts.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/agents-and-accounts.md) | Installed-only CLI detection, isolated OAuth (`agy-cli-manager`), shared skills/MCP, shared main chat history & per-launch folder prompt |
| API Keys & Task Routing | [`docs/api-keys-and-routing.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/api-keys-and-routing.md) | OS keyring vault (`secret-tool`, Keychain, DPAPI) + 7-slot workflow routing |
| Knowledge Studio & Graph | [`docs/knowledge-studio.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/knowledge-studio.md) | Obsidian & Markdown vaults, Explorer tree, DOM reader, Fullscreen mode, YouTube/raw inbox & interactive 60fps Agent Graph |
| Command & Terminal Help Center | [`docs/command-dictionary.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/command-dictionary.md) | 276 OS-detected Linux/macOS/PowerShell/CMD commands (`--os auto`) + 144 Package & Desktop App Playbooks (`usbutils`/`lsusb`, `pciutils`, `strace`, `pacman`, Firefox, VS Code, etc.) with inline expand & dedicated package page |
| Routine & Focus Timer | [`docs/routine-and-timers.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/routine-and-timers.md) | Weekly blocks (`mon`–`sun`), stopwatch, To-Dos, weekly habits, 60-tick Pomodoro chronometer & Ryoku bar sync |

---

## Developer, UI, Security & Maintainer Docs

| Topic | Documentation |
|---|---|
| CLI Reference (`hellgate`) | [`docs/cli.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/cli.md) |
| Community Plugin SDK (`v1`) | [Plugin Development Kit Wiki](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Development-Kit) · [`docs/PLUGIN_SDK.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/PLUGIN_SDK.md) |
| Source Layout & SQLite Schema | [`docs/structure.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/structure.md) |
| UI System, Fonts & Shortcuts | [`docs/ui-ux.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/ui-ux.md) · [`docs/BRANDING.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/BRANDING.md) |
| Security & Threat Model | [`docs/SECURITY.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/SECURITY.md) · [`SECURITY.md`](https://github.com/Madboy11/Hells-Gate/blob/main/SECURITY.md) |
| Development, Troubleshooting & Setup | [`docs/development.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/development.md) · [`docs/troubleshooting.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/troubleshooting.md) · [`docs/GITHUB_SETUP.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/GITHUB_SETUP.md) |
| Engineering Roadmap & ADRs | [`docs/roadmap.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/roadmap.md) · [`DECISIONS.md`](https://github.com/Madboy11/Hells-Gate/blob/main/DECISIONS.md) |
