[CmdletBinding()]
param(
    [switch]$Force,
    [switch]$NoPush
)

$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$logDir = Join-Path $repoRoot 'logs'
$logFile = Join-Path $logDir 'auto_update_15m.log'
$lockFile = Join-Path $env:TEMP 'tvcp_auto_update_15m.lock'

if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir -Force | Out-Null
}

function Write-AutoLog {
    param([string]$Message)
    $stamp = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    $line = "[$stamp] $Message"
    Add-Content -Path $logFile -Value $line -Encoding UTF8
    if (Test-Path $logFile) {
        $lines = Get-Content -Path $logFile -Encoding UTF8
        if ($lines.Count -gt 350) {
            $lines | Select-Object -Last 300 | Set-Content -Path $logFile -Encoding UTF8
        }
    }
}

$cetTz = [System.TimeZoneInfo]::FindSystemTimeZoneById('Central European Standard Time')
$cetNow = [System.TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, $cetTz)
$cetStamp = $cetNow.ToString('yyyy-MM-dd HH:mm') + ' CET'
$isWeekday = $cetNow.DayOfWeek -in @('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday')
$cetMinutes = ($cetNow.Hour * 60) + $cetNow.Minute
$inMarketWindow = $isWeekday -and ($cetMinutes -ge 450) -and ($cetMinutes -le 1410)

if (-not $Force -and -not $inMarketWindow) {
    Write-AutoLog "SKIP: Outside EU/US market window (07:30-23:30 CET Mon-Fri). Now=$cetStamp"
    exit 0
}

if (Test-Path $lockFile) {
    $lockAge = (Get-Date) - (Get-Item $lockFile).LastWriteTime
    if ($lockAge.TotalMinutes -lt 15) {
        Write-AutoLog "SKIP: Active lockfile exists (age=$([math]::Round($lockAge.TotalMinutes, 1))m)."
        exit 0
    }
    Write-AutoLog "WARN: Removing stale lockfile (age=$([math]::Round($lockAge.TotalMinutes, 1))m)."
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
}

Set-Content -Path $lockFile -Value ("PID=$PID UTC=" + [DateTime]::UtcNow.ToString('o')) -Encoding UTF8
$pushed = $false
$pushedLocation = $false

try {
    Push-Location $repoRoot
    $pushedLocation = $true

    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCmd) {
        $uvExe = $uvCmd.Source
    } elseif (Test-Path 'C:\Users\harry\.local\bin\uv.exe') {
        $uvExe = 'C:\Users\harry\.local\bin\uv.exe'
    } else {
        throw 'uv executable not found on PATH or C:\Users\harry\.local\bin\uv.exe'
    }

    Write-AutoLog "START: 15m market refresh ($cetStamp, Force=$Force, NoPush=$NoPush)"

    $steps = @(
        @{ Name = 'update_all_prices.py'; Args = @('run', '--with', 'tzdata', 'python', 'scripts/update_all_prices.py') },
        @{ Name = 'build_rates_dashboard.py'; Args = @('run', '--with', 'tzdata', '--with', 'yfinance', 'python', 'scripts/build_rates_dashboard.py') },
        @{ Name = 'rebuild_hub.py'; Args = @('run', '--with', 'tzdata', 'python', 'scripts/rebuild_hub.py') },
        @{ Name = 'build_chat_index.py'; Args = @('run', '--with', 'tzdata', 'python', 'scripts/build_chat_index.py') },
        @{ Name = 'build_valuation_dashboard.py'; Args = @('run', '--with', 'tzdata', 'python', 'scripts/build_valuation_dashboard.py') },
        @{ Name = 'build_macro_dashboard.py'; Args = @('run', '--with', 'tzdata', 'python', 'scripts/build_macro_dashboard.py') }
    )

    foreach ($step in $steps) {
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        $stepOutput = & $uvExe @($step.Args) 2>&1
        $exitCode = $LASTEXITCODE
        $ErrorActionPreference = $prevEap
        $summaryLine = ($stepOutput | Where-Object { $_ -and $_.ToString().Trim() -ne '' } | Select-Object -Last 1)
        if ($exitCode -ne 0) {
            $errText = ($stepOutput | Out-String).Trim()
            Write-AutoLog "FAIL: $($step.Name) exited with code $exitCode. Output=$errText"
            exit $exitCode
        }
        Write-AutoLog "OK: $($step.Name) -> $summaryLine"
    }

    $dirty = git status --porcelain
    if (-not $dirty) {
        Write-AutoLog "DONE: No git changes after refresh."
        exit 0
    }

    if ($NoPush) {
        $changedCount = ($dirty | Measure-Object).Count
        Write-AutoLog "DONE (NoPush): Refreshed local files ($changedCount changed path(s))."
        exit 0
    }

    $prevGitEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    git add -A 2>&1 | Out-Null
    $rcAdd = $LASTEXITCODE
    if ($rcAdd -ne 0) {
        $ErrorActionPreference = $prevGitEap
        throw "git add failed with code $rcAdd"
    }

    $commitOut = git commit -m "chore(auto): live 15m market refresh ($cetStamp)" 2>&1
    $rcCommit = $LASTEXITCODE
    if ($rcCommit -ne 0) {
        $ErrorActionPreference = $prevGitEap
        throw "git commit failed with code ${rcCommit}: $(($commitOut | Out-String).Trim())"
    }

    $pushOut = git push origin main 2>&1
    $rcPush = $LASTEXITCODE
    $ErrorActionPreference = $prevGitEap
    if ($rcPush -ne 0) {
        throw "git push failed with code ${rcPush}: $(($pushOut | Out-String).Trim())"
    }

    $pushed = $true
    Write-AutoLog "DONE: Committed and pushed live 15m refresh ($cetStamp)."
}
catch {
    Write-AutoLog "ERROR: $($_.Exception.Message)"
    exit 1
}
finally {
    if ($pushedLocation) {
        Pop-Location
    }
    if (Test-Path $lockFile) {
        Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
    }
}
