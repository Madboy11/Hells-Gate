# Agentic Platforms & Isolated Multi-Account Pool

**Agents & Keys** (`#agents`, [`src/hellgate/platforms.py`](../src/hellgate/platforms.py)) connects local coding agent CLIs, runs multiple accounts in parallel with shared skills & MCP tools, manages Antigravity quotas and shared history, and prompts cleanly for target working directories before launch.

<img src="media/agents-keys.png" alt="Agents & Keys showing installed CLIs, isolated account pool, quotas, and Share main history" width="100%" />

---

## 1. Strict Installed-Only Guard

Hell'sGate checks the system proactively via `find_binary()` across `PATH`, `~/.local/bin`, `~/.npm-global/bin`, `~/.cargo/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, Windows `AppData` installs, and custom user paths:

- Built-in specs cover **Antigravity CLI (`agy`)**, **OpenCode CLI (`opencode`)**, **Claude Code CLI (`claude`)**, and **OpenAI Codex CLI (`codex`)**, plus unlimited **Custom CLIs** added from the bottom form (`POST /api/platforms/custom`).
- **Only installed binaries can be connected or launched.** Missing CLIs stay clearly separated inside *Not installed on this system* with a **Check path** field (`POST /api/platforms/toggle` rejects uninstalled binaries with `HTTP 400`).
- Disconnecting an installed platform removes it immediately from launch cards and **Task Routing Matrix** selectors without deleting its saved account profiles.

---

## 2. How Parallel Account Isolation Preserves Skills & MCP

Creating extra accounts under a platform creates isolated home containers inside `<data_dir>/profiles/<platform>/<account>/`:

- Isolated environment variables passed only to the agent command (`PROFILE_ENV_KEYS` in [`terminal.py`](../src/hellgate/terminal.py)):
  - `HOME`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`
  - `CLAUDE_CONFIG_DIR` (`claude`)
  - `CODEX_HOME` (`codex`)
  - `OPENCODE_CONFIG_DIR` (`opencode`)
  - `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` (prevents headless Linux D-Bus keyring failures on isolated profiles)
- **`sync_platform_profile_assets()`** automatically shares your primary setup across every isolated account without touching OAuth/auth tokens:
  - Symlinks (or copies on Windows without Developer Mode symlink rights) `~/.agents`, `~/.gemini/config/{skills,rules,plugins,commands,agents,mcp_config.json}`, `~/.claude/{skills,commands,agents}`, `~/.codex/skills`, `~/.config/opencode/{skills,commands,agents}`, and merges missing config keys cleanly.
- **`delete_profile()`** safely unlinks profile-owned directories without ever following symlinks back into your host home directory.

---

## 3. Adding, Signing In & Importing Accounts (`+ Add & sign in account`)

Click **`+ Add & sign in account`** on any connected CLI card (`#acct-modal`) — or use `hellsgate agent` — to choose from three workflows:

1. **Interactive Browser / CLI Sign-In (Recommended):**
   Opens an isolated terminal session running `hellsgate agent auth <platform> <account>` (with `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1` on Linux so keyring prompts never crash isolated flows), completes real OAuth login, and automatically syncs into `agy-cli-manager`.
   - CLI equivalent: `hellsgate agent add agy work` (append `--no-browser` for headless/URL copy-paste login).
2. **Import Active Login (`POST /api/platforms/profile/import`):**
   Clones your currently active host session into `<account>` (`agy-cli-manager import-current` for Antigravity, or profile copy for other CLIs).
   - CLI equivalent: `hellsgate agent import agy work`.
3. **Create Profile Only (Sign in later):**
   Creates the synced profile container with a `Needs sign-in` indicator and a 1-click **`Sign in`** button beside the row (`--no-login`).

---

## 4. Deep Antigravity (`agy`) Multi-Account & Quota Pool

When [`agy-cli-manager`](https://zcop.github.io/agy-cli-manager/) is detected alongside `agy`, Hell'sGate renders the unified Antigravity pool card with:

- Real-time **5h quota** and **Weekly quota** meters and cooldown/standby/active state (`GET /api/agy`, **Refresh AGY quotas**).
- **`Run parallel`**: opens a detached terminal running `agy-cli-manager run <account>` inside your selected working directory.
- **`Relay chat`**: launches multi-account failover chat (`agy-cli-manager relay run`).
- **`TUI dashboard`**: opens `agy-cli-manager` inside a terminal window.
- **`Set default`**: switches active default profile (`agy-cli-manager use <account>`).

### Automatic Quota Failover & Reset Reclaim

When `agy-cli-manager` is present, the **Auto-Failover & Reset Reclaim** bar inside the Antigravity pool card (`POST /api/agents/failover`) prevents mid-run quota stalls:

- **Auto-switch on quota/reset:** Toggles `switchMode` (`auto` vs `manual`) via `agy-cli-manager switch-mode`.
- **Candidate strategy:** Choose between `balanced`, `highest-short`, `round-robin`, `consume-first`, and `soonest-reset`.
- **Auto-reclaim Pro/default after reset (`autoQuotaReclaimOnReset`):** Periodically checks (`autoQuotaCheckIntervalSec`, default `90s`, min `30s`) and automatically switches back to your preferred Pro/default account once its quota cooldown resets — deferring safely without crashing if an active parallel `agy` TUI holds a Linux Secret Service lock.
- **Headless failover target (`agent:agy:auto`):** Assign any Task Routing slot to `Antigravity Auto-Failover` to execute unattended jobs through `agy-cli-manager exec -- -p <prompt>`.

### Sharing Main Conversation History Across Parallel Accounts

By default, `agy-cli-manager` isolates both auth tokens **and** chat history across accounts (`conversations/`). To share main conversation threads across all existing and future parallel AGY accounts while still keeping logins isolated:

- Click **`Share main history`** on the Antigravity card (changes to **`History shared`** when active),
- Toggle **`Share main conversation history across parallel accounts`** inside **Settings**, or
- Run from CLI:
  ```bash
  hellsgate agent share-history --enable   # Link & merge across accounts
  hellsgate agent share-history --disable  # Restore strict per-account history isolation
  ```

> **Important Lock Rule:** `agy-cli-manager share-history --apply` refuses to swap conversation symlinks while any parallel `agy` terminal session is currently running (preventing database corruption). Close active parallel `agy` sessions first, then enable **Share main history**.

---

## 5. Toggleable Per-Launch Destination Prompt

Every time you click **Launch**, **Run parallel**, **Relay chat**, or **TUI dashboard**, Hell'sGate asks where the terminal should open (`Launch destination · <target>`) using `#cwd-modal`:

- Pick quick roots (`Home (~)`, `Projects`, Obsidian vaults), type any path, toggle hidden folders, and click **`Launch terminal here`** (`--add-dir <dir>` passed automatically to `agy` when non-home).
- Uncheck **`Ask every time`** inside the dialog (or disable **`Prompt for destination folder on every Launch`** in **Settings**) to skip the prompt and launch immediately using the header directory picker.

---

## 6. Terminal Longevity & OS Isolation (`terminal.py`)

- **Linux:** `hellgate.service` sets `KillMode=process` and `spawn_terminal()` wraps interactive terminals in `systemd-run --user --scope --quiet --collect`, preserving Wayland/X11 GUI variables while keeping `PROFILE_ENV_KEYS` scoped inside the spawned shell only. When an agent command exits, an interactive prompt (`[Enter] to close, [r] to relaunch, or [s] for interactive shell`) keeps the terminal alive until you choose.
- **macOS & Windows:** Uses detached `osascript` (Terminal.app / iTerm2) and Windows Terminal (`wt.exe`) / PowerShell with `pause` keepalive.
