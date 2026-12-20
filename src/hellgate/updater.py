"""Cross-platform update checker and safe detached auto-updater for Hell'sGate."""
from __future__ import annotations

import contextlib
import importlib.metadata
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import __version__
from .config import AppPaths, atomic_write_text, ensure_app_dirs, load_settings, save_settings

PYPI_JSON_URL = "https://pypi.org/pypi/hellgate/json"
GITHUB_RELEASE_URL = "https://api.github.com/repos/Madboy11/Hells-Gate/releases/latest"
GITHUB_MAIN_COMMIT_URL = "https://api.github.com/repos/Madboy11/Hells-Gate/commits/main"
GITHUB_REPO_GIT = "git+https://github.com/Madboy11/Hells-Gate.git"
GITHUB_MAIN_ZIP = "https://github.com/Madboy11/Hells-Gate/archive/refs/heads/main.zip"
GITHUB_MAIN_TAR = "https://github.com/Madboy11/Hells-Gate/archive/refs/heads/main.tar.gz"

_LOCK_TTL_SECONDS = 600.0
_MAX_JSON_BYTES = 2 * 1024 * 1024
_CREATE_NO_WINDOW = 0x08000000
_CREATE_NEW_PROCESS_GROUP = 0x00000200

_SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:(a|b|rc|\.?post|\.?dev)(\d+))?$", re.IGNORECASE)
_STRICT_VER_RE = re.compile(r"^\d+\.\d+\.\d+(?:(?:a|b|rc)\d+|\.post\d+|\.dev\d+)?$")
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
_HOST_RE = re.compile(r"^[A-Za-z0-9._:-]+$")


def _is_windows() -> bool:
    return os.name == "nt"


def _utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _parse_iso(raw: Any) -> float:
    txt = str(raw or "").strip()
    if not txt:
        return 0.0
    try:
        dt = datetime.fromisoformat(txt.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.timestamp()
    except ValueError:
        return 0.0


def parse_version(raw: str) -> tuple[int, int, int, int, int] | None:
    """Parse a release version string into a comparable 5-tuple without external packages."""
    txt = str(raw or "").strip()
    m = _SEMVER_RE.fullmatch(txt)
    if not m:
        return None
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    tag = (m.group(4) or "").lower().lstrip(".")
    num = int(m.group(5) or 0)
    rank_map = {"dev": 0, "a": 1, "b": 2, "rc": 3, "": 4, "post": 5}
    rank = rank_map.get(tag, 4)
    return (major, minor, patch, rank, num)


def is_valid_version(raw: str) -> bool:
    return bool(_STRICT_VER_RE.fullmatch(str(raw or "").strip().lstrip("vV")))


def is_valid_sha(raw: str) -> bool:
    return bool(_SHA_RE.fullmatch(str(raw or "").strip().lower()))


def is_newer_version(remote: str, current: str) -> bool:
    """Return True when remote version strictly exceeds current version."""
    rv = parse_version(remote)
    cv = parse_version(current)
    if rv is None or cv is None:
        return False
    return rv > cv


def update_state_path(paths: AppPaths) -> Path:
    return paths.data_dir / "update-state.json"


def update_lock_path(paths: AppPaths) -> Path:
    return paths.data_dir / "update.lock"


def update_log_path(paths: AppPaths) -> Path:
    return paths.data_dir / "update.log"


def load_update_state(paths: AppPaths) -> dict[str, Any]:
    """Load persisted updater status metadata cleanly."""
    p = update_state_path(paths)
    defaults: dict[str, Any] = {
        "channel": "",
        "installedVersion": __version__,
        "installedCommit": "",
        "latestVersion": "",
        "latestCommit": "",
        "updateAvailable": False,
        "status": "idle",
        "lastCheckedAt": "",
        "lastAttemptedAt": "",
        "lastUpdatedAt": "",
        "lastError": "",
    }
    if not p.is_file():
        return defaults
    try:
        loaded = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            defaults.update(loaded)
    except (OSError, ValueError):
        pass
    return defaults


def save_update_state(paths: AppPaths, updates: dict[str, Any]) -> dict[str, Any]:
    """Persist updater metadata atomically."""
    ensure_app_dirs(paths)
    cur = load_update_state(paths)
    cur.update(updates)
    atomic_write_text(update_state_path(paths), json.dumps(cur, indent=2) + "\n")
    return cur


def _is_editable_checkout() -> bool:
    """Detect running directly from a git source checkout so auto-update never overwrites dev edits."""
    repo_root = Path(__file__).resolve().parents[2]
    if (repo_root / "pyproject.toml").is_file() and (repo_root / ".git").exists():
        return True
    with contextlib.suppress(Exception):
        dist = importlib.metadata.distribution("hellgate")
        direct = dist.read_text("direct_url.json")
        if direct:
            payload = json.loads(direct)
            if isinstance(payload, dict) and (payload.get("dir_info") or {}).get("editable"):
                return True
    return False


def _detect_source_channel_hint() -> str:
    """Infer 'main' if installed from GitHub git/archive URL, else 'stable'."""
    with contextlib.suppress(Exception):
        dist = importlib.metadata.distribution("hellgate")
        direct = dist.read_text("direct_url.json")
        if direct:
            payload = json.loads(direct)
            if isinstance(payload, dict):
                url = str(payload.get("url") or "").lower()
                if "github.com/madboy11/hells-gate" in url:
                    return "main"
    return "stable"


def detect_install_info() -> dict[str, Any]:
    """Inspect how Hell'sGate is currently installed (uv, pipx, pip, editable)."""
    exe_l = str(sys.executable or "").replace("\\", "/").lower()
    if "/uv/tools/hellgate/" in exe_l:
        method = "uv"
    elif "/pipx/venvs/hellgate/" in exe_l:
        method = "pipx"
    else:
        method = "pip"
    return {
        "method": method,
        "isEditable": _is_editable_checkout(),
        "sourceHint": _detect_source_channel_hint(),
        "python": str(sys.executable or ""),
        "currentVersion": __version__,
    }


def _fetch_json(url: str, *, timeout: float = 5.0, headers: dict[str, str] | None = None) -> dict[str, Any]:
    req_headers = {"User-Agent": f"hellsgate-updater/{__version__}", "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(_MAX_JSON_BYTES + 1)
        if len(raw) > _MAX_JSON_BYTES:
            raise ValueError("Update metadata response exceeded size limit.")
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if not isinstance(data, dict):
            raise ValueError("Invalid update metadata JSON payload.")
        return data


def _fetch_latest_stable_version(*, timeout: float = 5.0) -> tuple[str, str]:
    """Fetch latest stable version from PyPI (falling back to GitHub Releases)."""
    try:
        pypi = _fetch_json(PYPI_JSON_URL, timeout=timeout)
        ver = str((pypi.get("info") or {}).get("version") or "").strip().lstrip("vV")
        if is_valid_version(ver):
            return ver, "pypi"
    except Exception:
        pass
    rel = _fetch_json(GITHUB_RELEASE_URL, timeout=timeout)
    tag = str(rel.get("tag_name") or "").strip().lstrip("vV")
    if is_valid_version(tag):
        return tag, "github-release"
    raise ValueError("Could not resolve a valid latest release version.")


def _fetch_latest_main_commit(*, timeout: float = 5.0) -> str:
    """Fetch latest 40-char commit SHA on Madboy11/Hells-Gate main branch."""
    data = _fetch_json(GITHUB_MAIN_COMMIT_URL, timeout=timeout)
    sha = str(data.get("sha") or "").strip().lower()
    if not is_valid_sha(sha):
        raise ValueError("Could not resolve a valid GitHub main commit SHA.")
    return sha


def record_current_install(
    paths: AppPaths,
    *,
    channel: str = "main",
    commit: str = "",
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Persist install channel and current baseline commit (used by installers after fetching main)."""
    chan = channel if channel in ("stable", "main") else "stable"
    save_settings(paths, {"updateChannel": chan})
    sha = commit.strip().lower()
    if sha and not is_valid_sha(sha):
        raise ValueError("Commit SHA must be a 40-character hexadecimal string.")
    if chan == "main" and not sha:
        with contextlib.suppress(Exception):
            sha = _fetch_latest_main_commit(timeout=timeout)
    updates: dict[str, Any] = {
        "channel": chan,
        "installedVersion": __version__,
        "updateAvailable": False,
        "status": "up-to-date",
        "lastCheckedAt": _utc_now_iso(),
        "lastError": "",
    }
    if sha:
        updates["installedCommit"] = sha
        updates["latestCommit"] = sha
    return save_update_state(paths, updates)


def check_for_update(
    paths: AppPaths,
    *,
    channel: str | None = None,
    force: bool = False,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Check whether a newer Hell'sGate release (or main commit) is available."""
    settings = load_settings(paths)
    info = detect_install_info()
    state = load_update_state(paths)
    env_skip = os.environ.get("HELLGATE_NO_AUTO_UPDATE", "").strip().lower() in ("1", "true", "yes")
    eff_channel = channel or str(settings.get("updateChannel") or "stable")
    if eff_channel not in ("stable", "main"):
        eff_channel = "stable"

    base: dict[str, Any] = {
        "ok": True,
        "channel": eff_channel,
        "installMethod": info["method"],
        "isEditable": info["isEditable"],
        "currentVersion": __version__,
        "latestVersion": str(state.get("latestVersion") or ""),
        "currentCommit": str(state.get("installedCommit") or ""),
        "latestCommit": str(state.get("latestCommit") or ""),
        "updateAvailable": False,
        "status": "up-to-date",
        "lastCheckedAt": str(state.get("lastCheckedAt") or ""),
        "lastUpdatedAt": str(state.get("lastUpdatedAt") or ""),
        "source": "",
        "error": "",
    }

    if env_skip and not force:
        base["status"] = "disabled-env"
        return base

    if info["isEditable"]:
        base["status"] = "skipped-dev"
        return base

    interval_sec = max(3600.0, float(settings.get("updateCheckIntervalHours") or 6) * 3600.0)
    now = time.time()
    if not force and (now - _parse_iso(state.get("lastCheckedAt"))) < interval_sec:
        base["updateAvailable"] = bool(state.get("updateAvailable", False))
        base["status"] = "cached"
        return base

    checked_at = _utc_now_iso()
    try:
        if eff_channel == "main":
            remote_sha = _fetch_latest_main_commit(timeout=timeout)
            cur_sha = str(state.get("installedCommit") or "").strip().lower()
            if not cur_sha:
                # Establish baseline on first main-channel check so we never thrash-update on unknown SHA.
                avail = bool(force)
                save_update_state(
                    paths,
                    {
                        "channel": "main",
                        "installedVersion": __version__,
                        "installedCommit": cur_sha if avail else remote_sha,
                        "latestCommit": remote_sha,
                        "updateAvailable": avail,
                        "status": "update-available" if avail else "up-to-date",
                        "lastCheckedAt": checked_at,
                        "lastError": "",
                    },
                )
            else:
                avail = remote_sha != cur_sha
                save_update_state(
                    paths,
                    {
                        "channel": "main",
                        "installedVersion": __version__,
                        "latestCommit": remote_sha,
                        "updateAvailable": avail,
                        "status": "update-available" if avail else "up-to-date",
                        "lastCheckedAt": checked_at,
                        "lastError": "",
                    },
                )
            base.update(
                {
                    "latestCommit": remote_sha,
                    "currentCommit": cur_sha or remote_sha,
                    "updateAvailable": avail,
                    "status": "update-available" if avail else "up-to-date",
                    "lastCheckedAt": checked_at,
                    "source": "github-main",
                }
            )
            return base

        remote_ver, src = _fetch_latest_stable_version(timeout=timeout)
        avail = is_newer_version(remote_ver, __version__)
        save_update_state(
            paths,
            {
                "channel": "stable",
                "installedVersion": __version__,
                "latestVersion": remote_ver,
                "updateAvailable": avail,
                "status": "update-available" if avail else "up-to-date",
                "lastCheckedAt": checked_at,
                "lastError": "",
            },
        )
        base.update(
            {
                "latestVersion": remote_ver,
                "updateAvailable": avail,
                "status": "update-available" if avail else "up-to-date",
                "lastCheckedAt": checked_at,
                "source": src,
            }
        )
        return base
    except Exception as exc:
        err = str(exc)[:240]
        save_update_state(paths, {"status": "error", "lastCheckedAt": checked_at, "lastError": err})
        base.update({"ok": False, "status": "error", "lastCheckedAt": checked_at, "error": err})
        return base


def _ps_lit(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _build_windows_updater_script(
    *,
    parent_pid: int,
    install_method: str,
    channel: str,
    target_version: str,
    target_commit: str,
    uv_bin: str,
    pipx_bin: str,
    python_bin: str,
    host: str,
    port: int,
    state_path: Path,
    lock_path: Path,
    log_path: Path,
    self_path: Path,
) -> str:
    """Build a self-deleting Windows PowerShell script that stops locked processes before upgrading."""
    if channel == "stable":
        if not is_valid_version(target_version):
            raise ValueError(f"Invalid target version: {target_version}")
        pkg_spec = f"hellgate=={target_version}"
    else:
        pkg_spec = GITHUB_REPO_GIT
    if target_commit and not is_valid_sha(target_commit):
        raise ValueError(f"Invalid target commit SHA: {target_commit}")
    if not _HOST_RE.fullmatch(host):
        raise ValueError("Invalid bind host.")
    port_num = int(port)
    if port_num < 1 or port_num > 65535:
        raise ValueError("Port must be between 1 and 65535.")

    lines = [
        "$ErrorActionPreference = 'Continue'",
        f"$parentPid = {int(parent_pid)}",
        f"$method = {_ps_lit(install_method)}",
        f"$channel = {_ps_lit(channel)}",
        f"$targetVer = {_ps_lit(target_version)}",
        f"$targetSha = {_ps_lit(target_commit)}",
        f"$pkgSpec = {_ps_lit(pkg_spec)}",
        f"$uvBin = {_ps_lit(uv_bin)}",
        f"$pipxBin = {_ps_lit(pipx_bin)}",
        f"$pyBin = {_ps_lit(python_bin)}",
        f"$bindHost = {_ps_lit(host)}",
        f"$bindPort = {port_num}",
        f"$statePath = {_ps_lit(str(state_path))}",
        f"$lockPath = {_ps_lit(str(lock_path))}",
        f"$logPath = {_ps_lit(str(log_path))}",
        f"$selfPath = {_ps_lit(str(self_path))}",
        f"$zipUrl = {_ps_lit(GITHUB_MAIN_ZIP)}",
        "$tmpExtract = ''",
        "function Write-Log([string]$msg) {",
        "  try { Add-Content -LiteralPath $logPath -Value ('[' + (Get-Date).ToUniversalTime().ToString('o') + '] ' + $msg) -Encoding UTF8 } catch {}",
        "}",
        "function Save-State([string]$status, [string]$errMsg) {",
        "  try {",
        "    $obj = @{}",
        "    if (Test-Path -LiteralPath $statePath) {",
        "      $parsed = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json",
        "      if ($parsed) { foreach ($p in $parsed.PSObject.Properties) { $obj[$p.Name] = $p.Value } }",
        "    }",
        "    $obj['status'] = $status",
        "    $obj['channel'] = $channel",
        "    $obj['lastError'] = $errMsg",
        "    if ($status -eq 'updated') {",
        "      $obj['updateAvailable'] = $false",
        "      $obj['lastUpdatedAt'] = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss+00:00')",
        "      if ($targetVer) { $obj['installedVersion'] = $targetVer; $obj['latestVersion'] = $targetVer }",
        "      if ($targetSha) { $obj['installedCommit'] = $targetSha; $obj['latestCommit'] = $targetSha }",
        "    }",
        "    $dir = Split-Path -Parent $statePath",
        "    if ($dir) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }",
        "    ($obj | ConvertTo-Json -Depth 4) | Set-Content -LiteralPath $statePath -Encoding UTF8",
        "  } catch { Write-Log ('state-write-error: ' + $_) }",
        "}",
        "function Stop-HGProcesses {",
        "  try { & schtasks.exe /End /TN 'HellGateDashboard' *> $null } catch {}",
        "  $uvNorm = (Join-Path $env:APPDATA 'uv\\tools\\hellgate').TrimEnd('\\').ToLowerInvariant()",
        "  $targets = New-Object System.Collections.Generic.List[int]",
        "  try {",
        "    $procs = Get-CimInstance -ClassName Win32_Process -ErrorAction SilentlyContinue",
        "    foreach ($p in $procs) {",
        "      if (-not $p -or $p.ProcessId -eq $PID) { continue }",
        "      $exe = if ($p.ExecutablePath) { \"$($p.ExecutablePath)\".ToLowerInvariant() } else { '' }",
        "      $cmd = if ($p.CommandLine) { \"$($p.CommandLine)\" } else { '' }",
        "      if (($exe -and ($exe.StartsWith($uvNorm + '\\') -or $exe.EndsWith('\\hellsgate.exe') -or $exe.EndsWith('\\hellgate.exe'))) -or ($cmd -match '(?i)(-m\\s+hellgate\\b|\\bhellsgate(\\.exe)?\\s+(serve|open|toggle)\\b)')) {",
        "        $targets.Add([int]$p.ProcessId)",
        "      }",
        "    }",
        "  } catch {}",
        "  foreach ($id in ($targets | Select-Object -Unique)) {",
        "    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue",
        "  }",
        "  $deadline = (Get-Date).AddSeconds(6)",
        "  while ((Get-Date) -lt $deadline) {",
        "    $alive = $false",
        "    foreach ($id in ($targets | Select-Object -Unique)) {",
        "      if (Get-Process -Id $id -ErrorAction SilentlyContinue) { $alive = $true; break }",
        "    }",
        "    if (-not $alive) { break }",
        "    Start-Sleep -Milliseconds 250",
        "  }",
        "  Start-Sleep -Milliseconds 500",
        "}",
        "try {",
        "  Write-Log ('Starting update method=' + $method + ' channel=' + $channel + ' target=' + $pkgSpec)",
        "  Start-Sleep -Milliseconds 800",
        "  Stop-HGProcesses",
        "  $installTarget = $pkgSpec",
        "  if ($channel -eq 'main' -and (-not (Get-Command git -ErrorAction SilentlyContinue))) {",
        "    $tmpExtract = Join-Path ([System.IO.Path]::GetTempPath()) ('hellgate-upd-' + [System.Guid]::NewGuid().ToString('N'))",
        "    New-Item -ItemType Directory -Path $tmpExtract -Force | Out-Null",
        "    $zipFile = Join-Path $tmpExtract 'src.zip'",
        "    Invoke-WebRequest -Uri $zipUrl -OutFile $zipFile -UseBasicParsing",
        "    Expand-Archive -Path $zipFile -DestinationPath $tmpExtract -Force",
        "    $proj = Get-ChildItem -Path $tmpExtract -Filter 'pyproject.toml' -Recurse | Select-Object -First 1",
        "    if (-not $proj) { throw 'Downloaded archive missing pyproject.toml' }",
        "    $installTarget = $proj.DirectoryName",
        "  }",
        "  $ok = $false",
        "  $lastOut = ''",
        "  for ($i = 1; $i -le 3; $i++) {",
        "    if ($method -eq 'uv' -and $uvBin) {",
        "      $out = & $uvBin tool install --force $installTarget 2>&1",
        "    } elseif ($method -eq 'pipx' -and $pipxBin) {",
        "      $out = & $pipxBin install --force $installTarget 2>&1",
        "    } else {",
        "      $out = & $pyBin -m pip install --upgrade $installTarget 2>&1",
        "    }",
        "    $code = $LASTEXITCODE",
        "    $lastOut = ($out | Out-String).Trim()",
        "    Write-Log ('attempt ' + $i + ' exit=' + $code)",
        "    if ($code -eq 0) { $ok = $true; break }",
        "    if ($i -lt 3) { Stop-HGProcesses; Start-Sleep -Milliseconds 1500 }",
        "  }",
        "  if (-not $ok) { throw ('Upgrade failed: ' + $lastOut.Substring(0, [Math]::Min(240, $lastOut.Length))) }",
        "  $hgCmd = Get-Command hellsgate -ErrorAction SilentlyContinue",
        "  $hgBin = if ($hgCmd) { $hgCmd.Source } else { Join-Path $env:USERPROFILE '.local\\bin\\hellsgate.exe' }",
        "  if (Test-Path -LiteralPath $hgBin) {",
        "    & $hgBin install-service --host $bindHost --port \"$bindPort\" *> $null",
        "  }",
        "  Save-State 'updated' ''",
        "  Write-Log 'Update finished cleanly'",
        "} catch {",
        "  $msg = \"$_\".Trim()",
        "  if ($msg.Length -gt 240) { $msg = $msg.Substring(0, 240) }",
        "  Write-Log ('ERROR: ' + $msg)",
        "  Save-State 'error' $msg",
        "} finally {",
        "  if ($tmpExtract -and (Test-Path -LiteralPath $tmpExtract)) { Remove-Item -LiteralPath $tmpExtract -Recurse -Force -ErrorAction SilentlyContinue }",
        "  if (Test-Path -LiteralPath $lockPath) { Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue }",
        "  if (Test-Path -LiteralPath $selfPath) { Remove-Item -LiteralPath $selfPath -Force -ErrorAction SilentlyContinue }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def _build_posix_updater_script(
    *,
    install_method: str,
    channel: str,
    target_version: str,
    target_commit: str,
    uv_bin: str,
    pipx_bin: str,
    python_bin: str,
    host: str,
    port: int,
    state_path: Path,
    lock_path: Path,
    log_path: Path,
    self_path: Path,
) -> str:
    """Build a self-deleting POSIX shell updater script with strict argument escaping."""
    if channel == "stable":
        if not is_valid_version(target_version):
            raise ValueError(f"Invalid target version: {target_version}")
        pkg_spec = f"hellgate=={target_version}"
    else:
        pkg_spec = GITHUB_REPO_GIT
    if target_commit and not is_valid_sha(target_commit):
        raise ValueError(f"Invalid target commit SHA: {target_commit}")
    if not _HOST_RE.fullmatch(host):
        raise ValueError("Invalid bind host.")
    port_num = int(port)
    if port_num < 1 or port_num > 65535:
        raise ValueError("Port must be between 1 and 65535.")

    q = shlex.quote
    state_py = (
        "import json, pathlib, sys; "
        "p = pathlib.Path(sys.argv[1]); status, err, ch, ver, sha, ts = sys.argv[2:8]; "
        "d = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}; "
        "d['status'] = status; d['channel'] = ch; d['lastError'] = err; "
        "d.update({'updateAvailable': False, 'lastUpdatedAt': ts}) if status == 'updated' else None; "
        "d.update({'installedVersion': ver, 'latestVersion': ver}) if (status == 'updated' and ver) else None; "
        "d.update({'installedCommit': sha, 'latestCommit': sha}) if (status == 'updated' and sha) else None; "
        "p.parent.mkdir(parents=True, exist_ok=True); "
        "p.write_text(json.dumps(d, indent=2) + '\\n', encoding='utf-8')"
    )
    lines = [
        "#!/bin/sh",
        "set -u",
        f"STATE_PATH={q(str(state_path))}",
        f"LOCK_PATH={q(str(lock_path))}",
        f"LOG_PATH={q(str(log_path))}",
        f"SELF_PATH={q(str(self_path))}",
        f"METHOD={q(install_method)}",
        f"CHANNEL={q(channel)}",
        f"TARGET_VER={q(target_version)}",
        f"TARGET_SHA={q(target_commit)}",
        f"PKG_SPEC={q(pkg_spec)}",
        f"UV_BIN={q(uv_bin)}",
        f"PIPX_BIN={q(pipx_bin)}",
        f"PY_BIN={q(python_bin)}",
        f"BIND_HOST={q(host)}",
        f"BIND_PORT={q(str(port_num))}",
        f"TAR_URL={q(GITHUB_MAIN_TAR)}",
        "TMP_EXTRACT=''",
        "cleanup() {",
        "  [ -n \"$TMP_EXTRACT\" ] && rm -rf \"$TMP_EXTRACT\"",
        "  rm -f \"$LOCK_PATH\" \"$SELF_PATH\"",
        "}",
        "trap cleanup EXIT",
        "log() { printf '[%s] %s\\n' \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\" \"$1\" >> \"$LOG_PATH\" 2>/dev/null || true; }",
        "save_state() {",
        "  ts=\"$(date -u +%Y-%m-%dT%H:%M:%S+00:00)\"",
        f"  \"$PY_BIN\" -c {q(state_py)} \"$STATE_PATH\" \"$1\" \"$2\" \"$CHANNEL\" \"$TARGET_VER\" \"$TARGET_SHA\" \"$ts\" 2>/dev/null || true",
        "}",
        "log \"Starting update method=$METHOD channel=$CHANNEL target=$PKG_SPEC\"",
        "sleep 1",
        "INSTALL_TARGET=\"$PKG_SPEC\"",
        "if [ \"$CHANNEL\" = 'main' ] && ! command -v git >/dev/null 2>&1; then",
        "  TMP_EXTRACT=\"$(mktemp -d)\"",
        "  TAR_FILE=\"$TMP_EXTRACT/src.tar.gz\"",
        "  if command -v curl >/dev/null 2>&1; then curl -fsSL \"$TAR_URL\" -o \"$TAR_FILE\"; else \"$PY_BIN\" -c \"import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])\" \"$TAR_URL\" \"$TAR_FILE\"; fi",
        "  \"$PY_BIN\" -c \"import sys, tarfile; tf=tarfile.open(sys.argv[1], 'r:gz'); tf.extractall(sys.argv[2], filter='data'); tf.close()\" \"$TAR_FILE\" \"$TMP_EXTRACT\"",
        "  INSTALL_TARGET=\"$(find \"$TMP_EXTRACT\" -mindepth 1 -maxdepth 2 -name pyproject.toml -exec dirname {} \\; | head -n 1)\"",
        "fi",
        "if [ \"$METHOD\" = 'uv' ] && [ -n \"$UV_BIN\" ]; then",
        "  \"$UV_BIN\" tool install --force \"$INSTALL_TARGET\" >> \"$LOG_PATH\" 2>&1",
        "elif [ \"$METHOD\" = 'pipx' ] && [ -n \"$PIPX_BIN\" ]; then",
        "  \"$PIPX_BIN\" install --force \"$INSTALL_TARGET\" >> \"$LOG_PATH\" 2>&1",
        "else",
        "  \"$PY_BIN\" -m pip install --upgrade \"$INSTALL_TARGET\" >> \"$LOG_PATH\" 2>&1",
        "fi",
        "RC=$?",
        "if [ \"$RC\" -ne 0 ]; then",
        "  log \"ERROR: upgrade exited with code $RC\"",
        "  save_state 'error' \"Upgrade command exited with code $RC\"",
        "  exit \"$RC\"",
        "fi",
        "HG_BIN=\"$(command -v hellsgate || command -v hellgate || true)\"",
        "[ -z \"$HG_BIN\" ] && [ -x \"$HOME/.local/bin/hellsgate\" ] && HG_BIN=\"$HOME/.local/bin/hellsgate\"",
        "[ -n \"$HG_BIN\" ] && \"$HG_BIN\" install-service --host \"$BIND_HOST\" --port \"$BIND_PORT\" >> \"$LOG_PATH\" 2>&1 || true",
        "save_state 'updated' ''",
        "log 'Update finished cleanly'",
    ]
    return "\n".join(lines) + "\n"


def _acquire_update_lock(paths: AppPaths) -> bool:
    lock_p = update_lock_path(paths)
    ensure_app_dirs(paths)
    now = time.time()
    if lock_p.is_file():
        with contextlib.suppress(OSError):
            age = now - lock_p.stat().st_mtime
            if age < _LOCK_TTL_SECONDS:
                return False
            lock_p.unlink(missing_ok=True)
    try:
        fd = os.open(str(lock_p), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(f"{os.getpid()} {_utc_now_iso()}\n")
        return True
    except OSError:
        return False


def apply_update_detached(
    paths: AppPaths,
    check_info: dict[str, Any],
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> dict[str, Any]:
    """Spawn a detached OS helper script to safely stop locked processes, upgrade, and restart."""
    info = detect_install_info()
    if info["isEditable"]:
        return {"ok": False, "started": False, "status": "skipped-dev", "error": "Auto-update is disabled on editable source checkouts."}

    channel = str(check_info.get("channel") or "stable")
    if channel not in ("stable", "main"):
        return {"ok": False, "started": False, "status": "error", "error": f"Unsupported update channel: {channel}"}

    target_ver = str(check_info.get("latestVersion") or "").strip().lstrip("vV")
    target_sha = str(check_info.get("latestCommit") or "").strip().lower()
    if channel == "stable" and not is_valid_version(target_ver):
        return {"ok": False, "started": False, "status": "error", "error": "Missing valid target version."}
    if channel == "main" and target_sha and not is_valid_sha(target_sha):
        return {"ok": False, "started": False, "status": "error", "error": "Invalid target commit SHA."}
    if not _HOST_RE.fullmatch(host):
        return {"ok": False, "started": False, "status": "error", "error": "Invalid bind host."}

    if not _acquire_update_lock(paths):
        return {"ok": True, "started": False, "status": "already-updating"}

    state_p = update_state_path(paths)
    lock_p = update_lock_path(paths)
    log_p = update_log_path(paths)
    uv_bin = shutil.which("uv") or ""
    pipx_bin = shutil.which("pipx") or ""
    py_bin = str(sys.executable or shutil.which("python3") or shutil.which("python") or "")

    save_update_state(
        paths,
        {
            "status": "updating",
            "lastAttemptedAt": _utc_now_iso(),
            "lastError": "",
            "channel": channel,
        },
    )

    try:
        if _is_windows():
            ps_bin = shutil.which("pwsh.exe") or shutil.which("powershell.exe") or shutil.which("powershell")
            if not ps_bin:
                raise RuntimeError("PowerShell not found for Windows auto-update.")
            fd, tmp_script = tempfile.mkstemp(prefix="hellsgate-update-", suffix=".ps1")
            os.close(fd)
            script_path = Path(tmp_script)
            script_body = _build_windows_updater_script(
                parent_pid=os.getpid(),
                install_method=info["method"],
                channel=channel,
                target_version=target_ver,
                target_commit=target_sha,
                uv_bin=uv_bin,
                pipx_bin=pipx_bin,
                python_bin=py_bin,
                host=host,
                port=int(port),
                state_path=state_p,
                lock_path=lock_p,
                log_path=log_p,
                self_path=script_path,
            )
            script_path.write_text(script_body, encoding="utf-8")
            cmd = [ps_bin, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script_path)]
            subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", _CREATE_NEW_PROCESS_GROUP)
                | getattr(subprocess, "CREATE_NO_WINDOW", _CREATE_NO_WINDOW),
            )
        else:
            fd, tmp_script = tempfile.mkstemp(prefix="hellsgate-update-", suffix=".sh")
            os.close(fd)
            script_path = Path(tmp_script)
            script_body = _build_posix_updater_script(
                install_method=info["method"],
                channel=channel,
                target_version=target_ver,
                target_commit=target_sha,
                uv_bin=uv_bin,
                pipx_bin=pipx_bin,
                python_bin=py_bin,
                host=host,
                port=int(port),
                state_path=state_p,
                lock_path=lock_p,
                log_path=log_p,
                self_path=script_path,
            )
            script_path.write_text(script_body, encoding="utf-8")
            os.chmod(script_path, 0o700)
            subprocess.Popen(
                ["/bin/sh", str(script_path)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                start_new_session=True,
            )
        return {
            "ok": True,
            "started": True,
            "status": "updating",
            "channel": channel,
            "targetVersion": target_ver,
            "targetCommit": target_sha,
            "logPath": str(log_p),
        }
    except Exception as exc:
        lock_p.unlink(missing_ok=True)
        err = str(exc)[:240]
        save_update_state(paths, {"status": "error", "lastError": err})
        return {"ok": False, "started": False, "status": "error", "error": err}
