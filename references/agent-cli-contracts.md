# Agent CLI Contracts — HellGate

Verified CLI contracts and environment isolation boundaries for supported agentic platforms.

## 1. Installed & Verified Locally
### `agy` (Antigravity CLI, verified v1.5.32)
- Interactive initial prompt: `agy [--add-dir <dir>] -i <prompt>`
- Headless structured/text prompt: `agy -p <prompt>` (supports `--output-format json|text`, `--json-schema`, `--dangerously-skip-permissions`)
- Multi-account manager (`agy-cli-manager` when installed):
  - `agy-cli-manager list --usage --json`
  - `agy-cli-manager run <account> -- [agy_args...]`
  - `agy-cli-manager relay run`
  - `agy-cli-manager exec --print <prompt>`
  - Isolated env fallback (`HOME=<profile_dir>`, `XDG_*`, `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1`, `DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/agy-cli-manager-isolated-no-keyring` on Linux)

### `opencode` (verified via `opencode --help` & `opencode run --help`)
- Interactive directory prompt: `opencode [--standalone] [--prompt <prompt>] <dir>`
- Headless / one-shot prompt: `opencode run [--standalone] [--auto] <prompt>`
- Multi-account profile isolation: `HOME=<profile_dir>`, `XDG_CONFIG_HOME=<profile_dir>/.config`, `XDG_DATA_HOME=<profile_dir>/.local/share`, `XDG_STATE_HOME=<profile_dir>/.local/state`, `OPENCODE_CONFIG_DIR=<profile_dir>/.config/opencode`

## 2. Optional User-Installed Platforms
### `claude` (Claude Code CLI — checked via `shutil.which("claude")`)
- Profile isolation env: `CLAUDE_CONFIG_DIR=<profile_dir>`, `HOME=<profile_dir>`
- Interactive launch: `claude [prompt]`
- Non-interactive prompt: `claude -p <prompt>`

### `codex` (OpenAI Codex CLI — checked via `shutil.which("codex")`)
- Profile isolation env: `CODEX_HOME=<profile_dir>`, `HOME=<profile_dir>`
- Interactive launch: `codex [prompt]`
- Non-interactive prompt: `codex exec <prompt>` (fallback `codex -q <prompt>`)

## 3. Custom Platform Adapters
Users may connect custom CLI providers with custom binary path, interactive args template, and headless args template (`{prompt}`, `{cwd}`). Execution always builds argument arrays with `shell=False`.
