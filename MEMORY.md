# MEMORY.md — HellGate

> Architecture map, module inventory, environment quirks, and migration notes.

## Package Layout (`src/hellgate/`)
- `config.py` — Cross-platform OS directories (`AppData`/`Application Support`/`XDG`), JSON config load/save, workspace/vault registration, legacy `gate-studio` migration paths.
- `db.py` — Parameterized SQLite schema & thread-safe connection factory (`pathways`, `pathway_units`, `pathway_topics`, `platforms`, `agent_profiles`, `external_keys`, `task_routes`, `jobs`, `meta`).
- `secrets.py` — Cross-platform secret storage (`SecretService` / macOS `security` / Windows DPAPI via PowerShell / `0600` key file fallback) returning only masked previews externally.
- `keys.py` — External LLM providers (`gemini`, `openai`, `anthropic`, `openrouter`, `openai-compatible`), connectivity testing, structured prompt execution, and Task Routing Matrix resolution.
- `platforms.py` — Connect/disconnect state, binary discovery (`agy`, `opencode`, `claude`, `codex`, custom), isolated profile dirs & env vars, `agy-cli-manager` bridge, and parallel launch specs.
- `study.py` — Built-in GATE CS 2027 338-topic seed, progress syncing (including legacy `syllabus-progress.json` import), AI Pathway generation (via routed CLI/API + deterministic structural parser), AI Tutor, PYQ/Quiz generator, and Mistake/Solution checker.
- `schedule.py` — Routine tracker, weekly templates, recurring/one-time tasks, bulk ingest parser, stopwatch, hierarchy metrics, To-Dos, and Habits (migrated cleanly from `schedule-store.json`).
- `vaults.py` — Multi-workspace file listing, `realpath`-guarded note/canvas preview, Raw Inbox discovery, and Obsidian/OS file opening.
- `media.py` — YouTube URL normalization, `yt-dlp` / `local-transcribe` / routed Gemini fallback (`/api/yt-transcript`, `/api/clip-youtube`), keeping Web Clipper extension compatibility.
- `linux_ryoku.py` — Optional Arch/Hyprland/Ryoku focus bar & Focus Guard integration (`GATE Focus` state files + `hyprctl` guard, safe no-op off Linux).
- `terminal.py` — Cross-platform interactive terminal launcher (`kitty`/`wezterm`/`alacritty`/`gnome-terminal` on Linux, `Terminal`/`iTerm` on macOS, `wt`/PowerShell/`cmd` on Windows).
- `webapp.py` — Cross-platform `--app=` Chromium/Brave/Edge launcher with browser fallback.
- `service.py` — Cross-platform background service installer (`systemd --user`, macOS `LaunchAgent`, Windows Scheduled Task).
- `server.py` — Modular HTTP + REST JSON server (`127.0.0.1:8765` default).
- `cli.py` — Console script `hellgate` (`serve`, `open`, `doctor`, `install-service`, `uninstall-service`, `migrate`, `agent`, `key`, `study`).
- `static/` — `index.html`, `styles.css`, `app.js`, `favicon.svg` (bundled cleanly via `package-data`).

## Local Host Quirks (`/home/mbg`)
- `obsidian-web-clipper-custom` posts to `http://127.0.0.1:8765/api/yt-transcript` and `/api/clip-youtube`.
- `Alt + Space` and `Super + Alt + D` in `~/.config/hypr/user.lua` launch `brave --profile-directory="Profile 1" --app=http://127.0.0.1:8765/`.
- Ryoku bar widget (`gate-focus`) syncs via `~/.local/state/ryoku/plugins/gate-focus/{progress,live,cmd}.json`.
