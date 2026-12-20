#!/usr/bin/env bash
# Hell'sGate one-command bootstrap installer for Linux and macOS.
# Installs uv + Python >= 3.11 if missing, installs hellsgate, configures PATH,
# optionally installs agy-cli-manager, registers the OS daemon, syncs AI skills,
# verifies /api/health, and opens the dashboard.
set -euo pipefail

REPO_DEFAULT="git+https://github.com/Madboy11/Hells-Gate.git"
AGY_MGR_URL="https://github.com/zcop/agy-cli-manager/releases/latest/download/agy-cli-manager.tar.gz"
AGY_MGR_GIT="git+https://github.com/zcop/agy-cli-manager.git"

FROM_SOURCE=""
AGY_MODE="auto"
NO_OPEN=0
NO_SERVICE=0
ACCEPT_TERMS=0
HOST="127.0.0.1"
PORT="8765"
TMP_WORK=""

usage() {
  cat <<'EOF'
Hell'sGate Bootstrap Installer (Linux & macOS)

Usage:
  install.sh [options]

Options:
  --from <source>       Install from local directory, .whl/.tar.gz, or git URL
                        (auto-detects current repo if pyproject.toml matches)
  --with-agy-manager    Force install agy-cli-manager companion tool
  --no-agy-manager      Skip installing agy-cli-manager even if agy is found
  --no-service          Skip registering/starting OS background daemon
  --no-open             Skip opening the standalone dashboard window
  --accept-terms        Accept Terms & Conditions non-interactively (CI/automation)
  --host <addr>         Bind host for service (default: 127.0.0.1)
  --port <port>         Bind port for service (default: 8765)
  -h, --help            Show this help message
EOF
}

log_info() {
  printf '[hellsgate] %s\n' "$*"
}

log_ok() {
  printf '[ok]       %s\n' "$*"
}

log_warn() {
  printf '[note]     %s\n' "$*" >&2
}

cleanup() {
  if [ -n "$TMP_WORK" ] && [ -d "$TMP_WORK" ]; then
    rm -rf "$TMP_WORK"
  fi
}
trap cleanup EXIT

while [ "$#" -gt 0 ]; do
  case "$1" in
    --from)
      [ "$#" -ge 2 ] || { echo "Missing value for --from" >&2; exit 2; }
      FROM_SOURCE="$2"
      shift 2
      ;;
    --with-agy-manager)
      AGY_MODE="yes"
      shift
      ;;
    --no-agy-manager)
      AGY_MODE="no"
      shift
      ;;
    --no-open)
      NO_OPEN=1
      shift
      ;;
    --no-service)
      NO_SERVICE=1
      shift
      ;;
    --accept-terms)
      ACCEPT_TERMS=1
      shift
      ;;
    --host)
      [ "$#" -ge 2 ] || { echo "Missing value for --host" >&2; exit 2; }
      HOST="$2"
      shift 2
      ;;
    --port)
      [ "$#" -ge 2 ] || { echo "Missing value for --port" >&2; exit 2; }
      PORT="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

case "$PORT" in
  ''|*[!0-9]*)
    echo "Invalid port: $PORT" >&2
    exit 2
    ;;
esac
if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
  echo "Port must be between 1 and 65535: $PORT" >&2
  exit 2
fi

if ! printf '%s' "$HOST" | grep -Eq '^[A-Za-z0-9._:-]+$'; then
  echo "Invalid host: $HOST" >&2
  exit 2
fi

confirm_terms() {
  cat <<'EOF'

========================================================================
  Hell'sGate Terms & Conditions & License Notice (v1.0)
========================================================================
  1. Anonymous Crash Reporting:
     Hell'sGate collects strictly anonymous, zero-PII crash reports
     (error type, scrubbed stack trace, app version, OS/arch, Python
     version, and detected CLI names) and submits them automatically
     to Madboy11/Hells-Gate on GitHub to fix and deduplicate bugs.
     Usernames, home paths, hostnames, emails, API keys, vault notes,
     and prompts are scrubbed automatically before saving or sending.
     You can inspect, clear, or toggle crash reporting anytime in
     Settings or via `hellsgate report`.

  2. Open-Source License (Apache License 2.0):
     Hell'sGate is open-source under Apache-2.0. You may use, modify,
     redistribute, and sell original or derivative works, provided
     you keep LICENSE, copyright notices, and the NOTICE attribution
     to Original Author MadBoy11 (https://github.com/Madboy11/Hells-Gate)
     intact on every redistribution or derivative display.
========================================================================
EOF

  if [ "$ACCEPT_TERMS" -eq 1 ] || [ "${HELLGATE_ACCEPT_TERMS:-}" = "1" ] || [ "${HELLGATE_ACCEPT_TERMS:-}" = "true" ]; then
    log_ok "Terms & Conditions accepted (--accept-terms / HELLGATE_ACCEPT_TERMS)"
    return 0
  fi

  ans=""
  if [ -t 0 ]; then
    printf 'Accept Terms & Conditions (including anonymous crash reporting)? [y/N]: '
    IFS= read -r ans || true
  elif (: < /dev/tty) 2>/dev/null; then
    printf 'Accept Terms & Conditions (including anonymous crash reporting)? [y/N]: ' > /dev/tty
    IFS= read -r ans < /dev/tty || true
  else
    echo "Non-interactive installation requires --accept-terms (or HELLGATE_ACCEPT_TERMS=1) to accept Terms & Conditions." >&2
    exit 1
  fi

  case "$(printf '%s' "$ans" | tr '[:upper:]' '[:lower:]')" in
    y|yes)
      log_ok "Terms & Conditions accepted"
      ;;
    *)
      echo "Installation cancelled: Terms & Conditions must be accepted to install Hell'sGate." >&2
      exit 1
      ;;
  esac
}

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

fetch_url_stdout() {
  url="$1"
  if command -v curl >/dev/null 2>&1; then
    curl -LsSf "$url"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO- "$url"
  elif command -v python3 >/dev/null 2>&1; then
    python3 -c 'import sys, urllib.request; sys.stdout.write(urllib.request.urlopen(sys.argv[1], timeout=30).read().decode("utf-8"))' "$url"
  else
    return 1
  fi
}

download_file() {
  url="$1"
  dest="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$dest"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$dest" "$url"
  elif [ -n "${PYTHON_BIN:-}" ]; then
    "$PYTHON_BIN" -c 'import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])' "$url" "$dest"
  else
    return 1
  fi
}

ensure_uv() {
  if command -v uv >/dev/null 2>&1; then
    log_ok "uv detected ($(uv --version 2>/dev/null || echo ready))"
    return 0
  fi
  log_info "Installing uv (Astral Python toolchain manager)..."
  if fetch_url_stdout "https://astral.sh/uv/install.sh" | sh; then
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  else
    echo "Failed to download/install uv. Ensure curl or wget is available." >&2
    exit 1
  fi
  if ! command -v uv >/dev/null 2>&1; then
    echo "uv installed, but was not found in ~/.local/bin or ~/.cargo/bin." >&2
    exit 1
  fi
  log_ok "Installed uv cleanly"
}

python_is_modern() {
  py_cmd="$1"
  "$py_cmd" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1
}

ensure_python() {
  UV_PYTHON_SPEC=""
  PYTHON_BIN=""
  if command -v python3 >/dev/null 2>&1 && python_is_modern "python3"; then
    PYTHON_BIN="$(command -v python3)"
    log_ok "Python >= 3.11 detected ($("$PYTHON_BIN" --version 2>/dev/null || echo ok))"
    return 0
  fi

  log_info "Python >= 3.11 not found on PATH — installing managed Python 3.12 via uv..."
  uv python install 3.12
  UV_PYTHON_SPEC="3.12"
  PYTHON_BIN="$(uv python find 3.12 2>/dev/null || true)"
  if [ -z "$PYTHON_BIN" ]; then
    echo "uv python install 3.12 finished, but managed Python binary could not be located." >&2
    exit 1
  fi
  log_ok "Managed Python 3.12 ready at $PYTHON_BIN"
}

append_path_if_missing() {
  rc_file="$1"
  line="$2"
  if [ -f "$rc_file" ] && grep -qsE '\.local/bin' "$rc_file"; then
    return 0
  fi
  mkdir -p "$(dirname "$rc_file")"
  {
    printf '\n# Added by Hell'\''sGate installer\n'
    printf '%s\n' "$line"
  } >> "$rc_file"
  log_ok "Added ~/.local/bin to $rc_file"
}

configure_shell_path() {
  case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
  esac

  uv tool update-shell >/dev/null 2>&1 || true

  if [ ! -f "$HOME/.profile" ] || ! grep -qsE '\.local/bin' "$HOME/.profile"; then
    append_path_if_missing "$HOME/.profile" 'export PATH="$HOME/.local/bin:$PATH"'
  fi

  shell_name="$(basename "${SHELL:-}")"
  if [ -f "$HOME/.bashrc" ] || [ "$shell_name" = "bash" ]; then
    append_path_if_missing "$HOME/.bashrc" 'export PATH="$HOME/.local/bin:$PATH"'
  fi
  if [ -f "$HOME/.zshrc" ] || [ "$shell_name" = "zsh" ]; then
    append_path_if_missing "$HOME/.zshrc" 'export PATH="$HOME/.local/bin:$PATH"'
  fi
  if [ -f "$HOME/.config/fish/config.fish" ] || [ "$shell_name" = "fish" ] || command -v fish >/dev/null 2>&1; then
    append_path_if_missing "$HOME/.config/fish/config.fish" 'fish_add_path -g "$HOME/.local/bin"'
  fi
}

resolve_source() {
  if [ -n "$FROM_SOURCE" ]; then
    INSTALL_SRC="$FROM_SOURCE"
  elif [ -f "./pyproject.toml" ] && grep -qs 'name = "hellgate"' ./pyproject.toml; then
    INSTALL_SRC="."
  else
    INSTALL_SRC="$REPO_DEFAULT"
  fi

  case "$INSTALL_SRC" in
    git+*)
      if ! command -v git >/dev/null 2>&1; then
        log_info "git not found — fetching source tarball via curl/python3 fallback..."
        repo_path="$(printf '%s' "$INSTALL_SRC" | sed -E 's|^git\+https?://github\.com/||; s|^git\+ssh://git@github\.com/||; s|^git\+git@github\.com:||; s|\.git$||')"
        if [ -z "$repo_path" ] || [ "$repo_path" = "$INSTALL_SRC" ]; then
          echo "git is not installed and tarball fallback only supports GitHub URLs: $INSTALL_SRC" >&2
          exit 1
        fi
        tar_url="https://github.com/${repo_path}/archive/refs/heads/main.tar.gz"
        TMP_WORK="$(mktemp -d)"
        tar_file="$TMP_WORK/hellgate-src.tar.gz"
        download_file "$tar_url" "$tar_file"
        if command -v tar >/dev/null 2>&1; then
          tar -xzf "$tar_file" -C "$TMP_WORK"
        else
          "$PYTHON_BIN" -c 'import sys, tarfile
with tarfile.open(sys.argv[1], "r:gz") as tf:
    tf.extractall(sys.argv[2], filter="data")' "$tar_file" "$TMP_WORK"
        fi
        extracted_dir="$(find "$TMP_WORK" -mindepth 1 -maxdepth 2 -name pyproject.toml -exec dirname {} \; | head -n 1)"
        if [ -z "$extracted_dir" ]; then
          echo "Extracted source archive did not contain pyproject.toml" >&2
          exit 1
        fi
        INSTALL_SRC="$extracted_dir"
        log_ok "Fetched source tarball without git"
      fi
      ;;
  esac
}

install_hellgate_tool() {
  log_info "Installing Hell'sGate from $INSTALL_SRC ..."
  if [ -n "$UV_PYTHON_SPEC" ]; then
    uv tool install --force --python "$UV_PYTHON_SPEC" "$INSTALL_SRC"
  else
    uv tool install --force "$INSTALL_SRC"
  fi

  HELLSGATE_BIN="$(command -v hellsgate || command -v hellgate || true)"
  if [ -z "$HELLSGATE_BIN" ] && [ -x "$HOME/.local/bin/hellsgate" ]; then
    HELLSGATE_BIN="$HOME/.local/bin/hellsgate"
  elif [ -z "$HELLSGATE_BIN" ] && [ -x "$HOME/.local/bin/hellgate" ]; then
    HELLSGATE_BIN="$HOME/.local/bin/hellgate"
  fi
  if [ -z "$HELLSGATE_BIN" ]; then
    echo "Installation finished, but hellsgate executable was not found in PATH or ~/.local/bin." >&2
    exit 1
  fi
  log_ok "Installed hellsgate ($HELLSGATE_BIN)"
}

install_optional_agy_manager() {
  if [ "$AGY_MODE" = "no" ]; then
    return 0
  fi
  if [ "$AGY_MODE" = "auto" ] && ! command -v agy >/dev/null 2>&1; then
    return 0
  fi
  if command -v agy-cli-manager >/dev/null 2>&1; then
    log_ok "agy-cli-manager already installed"
    return 0
  fi

  log_info "Installing agy-cli-manager for Antigravity quota failover..."
  if uv tool install --force --python 3.12 "$AGY_MGR_URL" >/dev/null 2>&1; then
    log_ok "Installed agy-cli-manager"
  elif command -v git >/dev/null 2>&1 && uv tool install --force --python 3.12 "$AGY_MGR_GIT" >/dev/null 2>&1; then
    log_ok "Installed agy-cli-manager from GitHub"
  else
    log_warn "Could not install agy-cli-manager automatically (continuing without it)"
  fi
}

client_host_for() {
  case "$1" in
    ""|"0.0.0.0"|"::") printf '127.0.0.1' ;;
    *:*) printf '[%s]' "$1" ;;
    *) printf '%s' "$1" ;;
  esac
}

wait_for_health() {
  c_host="$(client_host_for "$HOST")"
  health_url="http://${c_host}:${PORT}/api/health"
  attempts=0
  while [ "$attempts" -lt 32 ]; do
    if command -v curl >/dev/null 2>&1; then
      if curl -fsS --max-time 1 "$health_url" >/dev/null 2>&1; then
        log_ok "Health check passed: $health_url (HTTP 200)"
        return 0
      fi
    elif [ -n "$PYTHON_BIN" ]; then
      if "$PYTHON_BIN" -c 'import json, sys, urllib.request
with urllib.request.urlopen(sys.argv[1], timeout=1) as r:
    d = json.loads(r.read().decode("utf-8"))
    raise SystemExit(0 if r.status == 200 and d.get("ok") else 1)' "$health_url" >/dev/null 2>&1; then
        log_ok "Health check passed: $health_url (HTTP 200)"
        return 0
      fi
    fi
    attempts=$((attempts + 1))
    sleep 0.25
  done
  log_warn "Service started, but $health_url did not respond within 8s"
  return 1
}

start_background_service() {
  if [ "$NO_SERVICE" -eq 1 ]; then
    log_info "Skipping background service setup (--no-service)"
    return 0
  fi

  log_info "Configuring and starting background service..."
  if "$HELLSGATE_BIN" install-service --host "$HOST" --port "$PORT"; then
    wait_for_health || true
    return 0
  fi

  log_warn "OS service manager unavailable — starting detached background server..."
  nohup "$HELLSGATE_BIN" serve --host "$HOST" --port "$PORT" >/dev/null 2>&1 &
  wait_for_health || true
}

check_os_extras() {
  os_name="$(uname -s)"
  if [ "$os_name" = "Linux" ]; then
    if command -v secret-tool >/dev/null 2>&1; then
      log_ok "OS keyring ready (secret-tool)"
    else
      log_warn "Optional extra missing: secret-tool (libsecret) — using 0600 private secrets file fallback"
    fi
    found_browser=""
    for b in brave brave-browser google-chrome chromium chromium-browser microsoft-edge; do
      if command -v "$b" >/dev/null 2>&1; then
        found_browser="$b"
        break
      fi
    done
    if [ -n "$found_browser" ]; then
      log_ok "Standalone webapp browser ready ($found_browser)"
    else
      log_warn "No Chromium browser detected (brave/chrome/chromium/edge) — using default browser fallback"
    fi
  elif [ "$os_name" = "Darwin" ]; then
    log_ok "macOS Keychain integration ready (security)"
    if [ -d "/Applications/Brave Browser.app" ] || [ -d "/Applications/Google Chrome.app" ] || [ -d "/Applications/Chromium.app" ] || [ -d "/Applications/Microsoft Edge.app" ]; then
      log_ok "Standalone Chromium webapp browser detected"
    else
      log_warn "No Chromium browser detected under /Applications — using default Safari/browser fallback"
    fi
  fi
}

maybe_open_dashboard() {
  c_host="$(client_host_for "$HOST")"
  if [ "$NO_OPEN" -eq 1 ]; then
    log_info "Skipping window launch (--no-open)"
    return 0
  fi
  if [ -n "${SSH_CONNECTION:-}${SSH_TTY:-}" ] && [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    log_info "Headless SSH session detected — skipping GUI launch. Visit http://${c_host}:${PORT}/"
    return 0
  fi
  if [ "$NO_SERVICE" -eq 1 ]; then
    log_info "Skipping automatic window launch because --no-service was specified"
    return 0
  fi
  "$HELLSGATE_BIN" open --no-auto-start || true
}

confirm_terms
ensure_uv
ensure_python
configure_shell_path
resolve_source
install_hellgate_tool
"$HELLSGATE_BIN" terms accept >/dev/null 2>&1 || true
case "$INSTALL_SRC" in
  *"github.com/Madboy11/Hells-Gate"*|"$TMP_WORK"*)
    "$HELLSGATE_BIN" update --channel main --record-current >/dev/null 2>&1 || true
    ;;
esac
install_optional_agy_manager

log_info "Syncing bundled AI agent skills..."
"$HELLSGATE_BIN" skills install >/dev/null 2>&1 && log_ok "Bundled AI skills synced" || log_warn "Skipped automatic skills sync"

"$HELLSGATE_BIN" doctor || true
start_background_service
check_os_extras
maybe_open_dashboard

c_host="$(client_host_for "$HOST")"
printf '\nHell'\''sGate is ready at http://%s:%s/\n' "$c_host" "$PORT"
printf 'Quick commands (hellgate alias also works):\n'
printf '  hellsgate toggle         # Open/focus or minimize dashboard window\n'
printf '  hellsgate cmd "ports"    # Search OS-detected commands & packages\n'
printf '  hellsgate doctor         # Verify paths, terminals, browsers & CLIs\n'
