<#
.SYNOPSIS
Hell'sGate one-command bootstrap installer for Windows (PowerShell 5.1+ and 7+).

.DESCRIPTION
Automatically installs uv and Python 3.12 (if Python >= 3.11 is missing),
ensures %USERPROFILE%\.local\bin is on User PATH, installs hellsgate,
optionally installs agy-cli-manager, registers Hell'sGate in Windows Startup apps
plus Start Menu & Desktop shortcuts (default toggle hotkey Ctrl+Alt+Shift+G),
verifies /api/health, syncs bundled AI skills, and opens the dashboard.
#>
[CmdletBinding()]
param(
    [string]$From = "",
    [switch]$WithAgyManager,
    [switch]$NoAgyManager,
    [switch]$NoOpen,
    [switch]$NoService,
    [switch]$NoOpenOnLogon,
    [switch]$NoDesktopShortcut,
    [string]$Hotkey = "",
    [switch]$AcceptTerms,
    [Alias("Host")]
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"

$RepoDefault = "git+https://github.com/Madboy11/Hells-Gate.git"
$AgyManagerUrl = "https://github.com/zcop/agy-cli-manager/releases/latest/download/agy-cli-manager.tar.gz"
$AgyManagerGit = "git+https://github.com/zcop/agy-cli-manager.git"

function Write-Info([string]$Message) {
    Write-Host "[hellsgate] $Message"
}

function Write-Ok([string]$Message) {
    Write-Host "[ok]       $Message" -ForegroundColor Green
}

function Write-Note([string]$Message) {
    Write-Host "[note]     $Message" -ForegroundColor Yellow
}

if ($Port -lt 1 -or $Port -gt 65535) {
    throw "Port must be between 1 and 65535."
}
if ($BindHost -notmatch '^[A-Za-z0-9._:-]+$') {
    throw "Invalid BindHost: $BindHost"
}

$LocalBin = Join-Path $env:USERPROFILE ".local\bin"
$CargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
$env:PATH = "$LocalBin;$CargoBin;$env:PATH"

function Confirm-Terms {
    Write-Host ""
    Write-Host "========================================================================" -ForegroundColor DarkGray
    Write-Host "  Hell'sGate Terms & Conditions & License Notice (v1.0)" -ForegroundColor Cyan
    Write-Host "========================================================================" -ForegroundColor DarkGray
    Write-Host "  1. Anonymous Crash Reporting:"
    Write-Host "     Hell'sGate collects strictly anonymous, zero-PII crash reports"
    Write-Host "     (error type, scrubbed stack trace, app version, OS/arch, Python"
    Write-Host "     version, and detected CLI names) and submits them automatically"
    Write-Host "     to Madboy11/Hells-Gate on GitHub to fix and deduplicate bugs."
    Write-Host "     Usernames, home paths, hostnames, emails, API keys, vault notes,"
    Write-Host "     and prompts are scrubbed automatically before saving or sending."
    Write-Host "     You can inspect, clear, or toggle crash reporting anytime in"
    Write-Host "     Settings or via 'hellsgate report'."
    Write-Host ""
    Write-Host "  2. Open-Source License (Apache License 2.0):"
    Write-Host "     Hell'sGate is open-source under Apache-2.0. You may use, modify,"
    Write-Host "     redistribute, and sell original or derivative works, provided"
    Write-Host "     you keep LICENSE, copyright notices, and the NOTICE attribution"
    Write-Host "     to Original Author MadBoy11 (https://github.com/Madboy11/Hells-Gate)"
    Write-Host "     intact on every redistribution or derivative display."
    Write-Host "========================================================================" -ForegroundColor DarkGray
    Write-Host ""

    $envFlag = "$($env:HELLGATE_ACCEPT_TERMS)".Trim().ToLowerInvariant()
    if ($AcceptTerms -or $envFlag -in @("1", "true", "yes")) {
        Write-Ok "Terms & Conditions accepted (-AcceptTerms / HELLGATE_ACCEPT_TERMS)"
        return
    }

    if (-not [Environment]::UserInteractive -or [Console]::IsInputRedirected) {
        throw "Non-interactive installation requires -AcceptTerms (or HELLGATE_ACCEPT_TERMS=1) to accept Terms & Conditions."
    }

    $answer = (Read-Host "Accept Terms & Conditions (including anonymous crash reporting)? [y/N]").Trim().ToLowerInvariant()
    if ($answer -notin @("y", "yes")) {
        throw "Installation cancelled: Terms & Conditions must be accepted to install Hell'sGate."
    }
    Write-Ok "Terms & Conditions accepted"
}

function Ensure-Uv {
    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCmd) {
        $ver = (& $uvCmd.Source --version 2>$null)
        Write-Ok "uv detected ($ver)"
        return $uvCmd.Source
    }

    Write-Info "Installing uv (Astral Python toolchain manager)..."
    $uvScript = Invoke-RestMethod -Uri "https://astral.sh/uv/install.ps1" -UseBasicParsing
    Invoke-Expression $uvScript
    $env:PATH = "$LocalBin;$CargoBin;$env:PATH"

    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if (-not $uvCmd) {
        $fallbackUv = Join-Path $LocalBin "uv.exe"
        if (Test-Path $fallbackUv) {
            return $fallbackUv
        }
        throw "uv installed, but uv.exe could not be located on PATH."
    }
    Write-Ok "Installed uv cleanly"
    return $uvCmd.Source
}

function Test-ModernPython([string]$ExePath, [string[]]$PrefixArgs = @()) {
    try {
        & $ExePath @PrefixArgs -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" *> $null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

function Ensure-Python([string]$UvBin) {
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd -and (Test-ModernPython $pyCmd.Source)) {
        $ver = (& $pyCmd.Source --version 2>&1)
        Write-Ok "Python >= 3.11 detected ($ver)"
        return ""
    }

    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher -and (Test-ModernPython $pyLauncher.Source @("-3"))) {
        $ver = (& $pyLauncher.Source -3 --version 2>&1)
        Write-Ok "Python >= 3.11 detected via py launcher ($ver)"
        return ""
    }

    Write-Info "Python >= 3.11 not found on PATH - installing managed Python 3.12 via uv..."
    & $UvBin python install 3.12
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install managed Python 3.12 via uv."
    }
    Write-Ok "Managed Python 3.12 ready"
    return "3.12"
}

function Ensure-UserPath([string]$UvBin) {
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $userPath) {
        $userPath = ""
    }
    $parts = @($userPath -split ';' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $hasLocalBin = $false
    foreach ($entry in $parts) {
        if ($entry.TrimEnd('\').Equals($LocalBin.TrimEnd('\'), [System.StringComparison]::OrdinalIgnoreCase)) {
            $hasLocalBin = $true
            break
        }
    }
    if (-not $hasLocalBin) {
        $newParts = @($LocalBin) + $parts
        [Environment]::SetEnvironmentVariable("Path", ($newParts -join ';'), "User")
        Write-Ok "Added $LocalBin to User PATH"
    } else {
        Write-Ok "User PATH already contains $LocalBin"
    }

    try {
        & $UvBin tool update-shell *> $null
    } catch {
        # Best-effort shell profile update
    }
}

function Resolve-InstallSource([string]$RawFrom, [ref]$TempDirRef) {
    if ($RawFrom) {
        $src = $RawFrom
    } elseif ((Test-Path ".\pyproject.toml") -and (Select-String -Path ".\pyproject.toml" -Pattern 'name\s*=\s*"hellgate"' -Quiet)) {
        $src = "."
    } else {
        $src = $RepoDefault
    }

    $gitCmd = Get-Command git -ErrorAction SilentlyContinue
    if ($src -like "git+*" -and (-not $gitCmd)) {
        Write-Info "git not found - downloading GitHub source archive fallback..."
        $repoSlug = $src -replace '^git\+https?://github\.com/', '' -replace '^git\+ssh://git@github\.com/', '' -replace '\.git$', ''
        if (-not $repoSlug -or $repoSlug -eq $src) {
            throw "git is missing and zip fallback only supports GitHub URLs: $src"
        }
        $zipUrl = "https://github.com/$repoSlug/archive/refs/heads/main.zip"
        $tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("hellgate-install-" + [System.Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $tmpDir -Force | Out-Null
        $TempDirRef.Value = $tmpDir
        $zipFile = Join-Path $tmpDir "src.zip"
        Invoke-WebRequest -Uri $zipUrl -OutFile $zipFile -UseBasicParsing
        Expand-Archive -Path $zipFile -DestinationPath $tmpDir -Force
        $proj = Get-ChildItem -Path $tmpDir -Filter "pyproject.toml" -Recurse | Select-Object -First 1
        if (-not $proj) {
            throw "Downloaded archive did not contain pyproject.toml"
        }
        Write-Ok "Fetched source archive without git"
        return $proj.DirectoryName
    }

    return $src
}

function Get-ClientHost([string]$Bind) {
    if ([string]::IsNullOrWhiteSpace($Bind) -or $Bind -eq "0.0.0.0" -or $Bind -eq "::") {
        return "127.0.0.1"
    }
    if ($Bind.Contains(":") -and -not $Bind.StartsWith("[")) {
        return "[$Bind]"
    }
    return $Bind
}

function Wait-Health([string]$ClientHost, [int]$TargetPort) {
    $url = "http://$ClientHost`:$TargetPort/api/health"
    for ($i = 0; $i -lt 32; $i++) {
        try {
            $resp = Invoke-WebRequest -Uri $url -TimeoutSec 1 -UseBasicParsing
            if ($resp.StatusCode -eq 200) {
                Write-Ok "Health check passed: $url (HTTP 200)"
                return $true
            }
        } catch {
            Start-Sleep -Milliseconds 250
        }
    }
    Write-Note "Service registered, but $url did not respond within 8s"
    return $false
}

function Stop-RunningHellGate {
    param([int]$TargetPort = 8765)

    try {
        & schtasks.exe /End /TN "HellGateDashboard" *> $null
    } catch {
        # Legacy task may not exist
    }

    $uvToolDir = Join-Path $env:APPDATA "uv\tools\hellgate"
    $uvNorm = $uvToolDir.TrimEnd('\').ToLowerInvariant()
    $selfPid = $PID
    $pidsToStop = New-Object System.Collections.Generic.List[int]

    try {
        $procs = Get-CimInstance -ClassName Win32_Process -ErrorAction SilentlyContinue
        foreach ($p in $procs) {
            if (-not $p -or $p.ProcessId -eq $selfPid) { continue }
            $exe = if ($p.ExecutablePath) { "$($p.ExecutablePath)".ToLowerInvariant() } else { "" }
            $cmd = if ($p.CommandLine) { "$($p.CommandLine)" } else { "" }
            $isUvTool = $exe -and ($exe.StartsWith($uvNorm + "\") -or $exe -eq $uvNorm)
            $isHgExe = $exe -and ($exe.EndsWith("\hellsgate.exe") -or $exe.EndsWith("\hellgate.exe"))
            $isHgCmd = $cmd -and ($cmd -match '(?i)(-m\s+hellgate\b|\bhellsgate(\.exe)?\s+(serve|open|toggle)\b)')
            if ($isUvTool -or $isHgExe -or $isHgCmd) {
                $pidsToStop.Add([int]$p.ProcessId)
            }
        }
    } catch {
        # Fallback if CIM is restricted
        foreach ($procName in @("hellsgate", "hellgate")) {
            Get-Process -Name $procName -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $selfPid } | ForEach-Object {
                $pidsToStop.Add([int]$_.Id)
            }
        }
    }

    if ($pidsToStop.Count -gt 0) {
        Write-Info "Stopping running Hell'sGate process(es) so Windows can replace locked files..."
        foreach ($procId in ($pidsToStop | Select-Object -Unique)) {
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
        }
        $deadline = (Get-Date).AddSeconds(6)
        while ((Get-Date) -lt $deadline) {
            $stillAlive = $false
            foreach ($procId in ($pidsToStop | Select-Object -Unique)) {
                if (Get-Process -Id $procId -ErrorAction SilentlyContinue) {
                    $stillAlive = $true
                    break
                }
            }
            if (-not $stillAlive) { break }
            Start-Sleep -Milliseconds 250
        }
        Start-Sleep -Milliseconds 500
    }
}

$tempExtractDir = ""
try {
    Confirm-Terms
    $uvBin = Ensure-Uv
    $uvPythonSpec = Ensure-Python $uvBin
    Ensure-UserPath $uvBin

    $source = Resolve-InstallSource $From ([ref]$tempExtractDir)
    Stop-RunningHellGate -TargetPort $Port

    Write-Info "Installing Hell'sGate from $source ..."
    $installOk = $false
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        if ($uvPythonSpec) {
            $installOut = & $uvBin tool install --force --python $uvPythonSpec $source 2>&1
        } else {
            $installOut = & $uvBin tool install --force $source 2>&1
        }
        $installCode = $LASTEXITCODE
        $installText = ($installOut | Out-String)
        if ($installOut) {
            $installOut | ForEach-Object { Write-Host $_ }
        }
        if ($installCode -eq 0) {
            $installOk = $true
            break
        }
        if ($attempt -lt 3 -and $installText -match '(?i)(Access is denied|os error 5|being used by another process|failed to remove directory)') {
            Write-Note "Windows file lock detected (attempt $attempt/3) - stopping lingering Hell'sGate processes and retrying..."
            Stop-RunningHellGate -TargetPort $Port
            Start-Sleep -Milliseconds 1500
            continue
        }
        break
    }
    if (-not $installOk) {
        Write-Note "Tip: If 'Access is denied (os error 5)' persists, close any open Hell'sGate window, end pythonw.exe in Task Manager (or restart), and run the installer again."
        throw "uv tool install failed for $source"
    }

    $hgCmd = Get-Command hellsgate -ErrorAction SilentlyContinue
    if (-not $hgCmd) {
        $hgCmd = Get-Command hellgate -ErrorAction SilentlyContinue
    }
    $hellsgateBin = if ($hgCmd) {
        $hgCmd.Source
    } elseif (Test-Path (Join-Path $LocalBin "hellsgate.exe")) {
        Join-Path $LocalBin "hellsgate.exe"
    } else {
        Join-Path $LocalBin "hellgate.exe"
    }
    if (-not (Test-Path $hellsgateBin)) {
        throw "hellsgate.exe was not found in $LocalBin after install."
    }
    Write-Ok "Installed hellsgate ($hellsgateBin)"

    try {
        & $hellsgateBin terms accept *> $null
    } catch {
        # Best-effort settings write
    }

    if (-not $From -or $From -like "*github.com/Madboy11/Hells-Gate*") {
        try {
            & $hellsgateBin update --channel main --record-current *> $null
        } catch {
            # Best-effort update baseline tracking
        }
    }

    $hasAgy = [bool](Get-Command agy -ErrorAction SilentlyContinue)
    if (-not $NoAgyManager -and ($WithAgyManager -or $hasAgy)) {
        if (-not (Get-Command agy-cli-manager -ErrorAction SilentlyContinue)) {
            Write-Info "Installing agy-cli-manager for Antigravity quota failover..."
            & $uvBin tool install --force --python 3.12 $AgyManagerUrl *> $null
            if ($LASTEXITCODE -ne 0 -and (Get-Command git -ErrorAction SilentlyContinue)) {
                & $uvBin tool install --force --python 3.12 $AgyManagerGit *> $null
            }
            if ($LASTEXITCODE -eq 0) {
                Write-Ok "Installed agy-cli-manager"
            } else {
                Write-Note "Could not install agy-cli-manager automatically (continuing without it)"
            }
        }
    }

    Write-Info "Syncing bundled AI agent skills..."
    & $hellsgateBin skills install *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Ok "Bundled AI skills synced"
    }

    & $hellsgateBin doctor

    $clientHost = Get-ClientHost $BindHost
    if (-not $NoService) {
        Write-Info "Registering Windows Startup app, Start Menu shortcut & global toggle hotkey..."
        $svcArgs = @("install-service", "--host", $BindHost, "--port", "$Port")
        if ($NoOpenOnLogon) {
            $svcArgs += "--no-open-on-logon"
        }
        if ($NoDesktopShortcut) {
            $svcArgs += "--no-desktop-shortcut"
        }
        if ($Hotkey) {
            $svcArgs += @("--hotkey", $Hotkey)
        }
        & $hellsgateBin @svcArgs
        if ($LASTEXITCODE -ne 0) {
            Write-Note "Windows Startup shortcut setup failed - launching detached background server..."
            $uvPyw = Join-Path $env:APPDATA "uv\tools\hellgate\Scripts\pythonw.exe"
            if (Test-Path -LiteralPath $uvPyw) {
                Start-Process -FilePath $uvPyw -ArgumentList @("-m", "hellgate", "serve", "--host", $BindHost, "--port", "$Port") -WindowStyle Hidden
            } else {
                Start-Process -FilePath $hellsgateBin -ArgumentList @("serve", "--host", $BindHost, "--port", "$Port") -WindowStyle Hidden
            }
        }
        [void](Wait-Health $clientHost $Port)
    } else {
        Write-Info "Skipping Windows Startup app & shortcut setup (-NoService)"
    }

    if (Get-Command wt.exe -ErrorAction SilentlyContinue) {
        Write-Ok "Windows Terminal (wt.exe) detected"
    } else {
        Write-Note "Windows Terminal (wt.exe) not found - PowerShell/CMD fallback ready"
    }

    if (-not $NoOpen -and -not $NoService) {
        & $hellsgateBin open --no-auto-start
    }

    $displayHotkey = if ($Hotkey) { $Hotkey } else { "Ctrl+Alt+Shift+G" }
    Write-Host ""
    Write-Host "Hell'sGate is ready at http://$clientHost`:$Port/" -ForegroundColor Green
    if (-not $NoService) {
        Write-Host "Windows launch options (no terminal needed):"
        Write-Host "  Startup app:   Task Manager -> Startup apps -> Hell'sGate"
        Write-Host "  Start Menu:    Press Win and search 'Hell'sGate' (pin to Start/Taskbar)"
        Write-Host "  Toggle hotkey: $displayHotkey (avoids Windows Alt+Space System Menu)"
    }
    Write-Host "Quick commands (hellgate alias also works):"
    Write-Host "  hellsgate toggle         # Focus/restore or minimize dashboard window"
    Write-Host "  hellsgate cmd 'ports'    # Search Windows PowerShell/CMD commands & packages"
    Write-Host "  hellsgate doctor         # Verify startup entry, paths, terminal, browser & CLIs"
} finally {
    if ($tempExtractDir -and (Test-Path $tempExtractDir)) {
        Remove-Item -Path $tempExtractDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
