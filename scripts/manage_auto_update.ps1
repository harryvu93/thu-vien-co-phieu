[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('Status', 'RunNow', 'RunRRGNow', 'Pause', 'Resume', 'Remove')]
    [string]$Action
)

$ErrorActionPreference = 'Stop'
$task15m = 'TVCP_AutoUpdate_15m'
$taskRRG = 'TVCP_RRG_Weekly'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$auto15mScript = Join-Path $scriptDir 'auto_update_15m.ps1'
$autoRrgScript = Join-Path $scriptDir 'auto_update_rrg_weekly.ps1'
$log15mFile = Join-Path $repoRoot 'logs\auto_update_15m.log'
$logRrgFile = Join-Path $repoRoot 'logs\auto_update_rrg_weekly.log'

function Show-TaskStatus {
    param([string]$Name)
    Write-Host "=== Scheduled Task: $Name ==="
    $out = schtasks /query /TN $Name /FO LIST /V 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Task '$Name' is NOT registered."
    } else {
        $out | Select-String -Pattern 'TaskName:|Status:|Next Run Time:|Last Run Time:|Last Result:|Task To Run:|Repeat: Every:|Schedule Type:|Days:|Start Time:' | ForEach-Object { $_.Line }
    }
}

switch ($Action) {
    'Status' {
        Show-TaskStatus -Name $task15m
        Write-Host ""
        Show-TaskStatus -Name $taskRRG
        Write-Host ""
        Write-Host "=== Recent 15m Logs ($log15mFile) ==="
        if (Test-Path $log15mFile) {
            Get-Content -Path $log15mFile -Tail 10 -Encoding UTF8
        } else {
            Write-Host "(No log file yet)"
        }
        Write-Host ""
        Write-Host "=== Recent Weekly RRG Logs ($logRrgFile) ==="
        if (Test-Path $logRrgFile) {
            Get-Content -Path $logRrgFile -Tail 10 -Encoding UTF8
        } else {
            Write-Host "(No log file yet)"
        }
    }
    'RunNow' {
        Write-Host "Running 15m market refresh immediately (-Force)..."
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $auto15mScript -Force
        exit $LASTEXITCODE
    }
    'RunRRGNow' {
        Write-Host "Running weekly Sector Rotation RRG refresh immediately..."
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $autoRrgScript
        exit $LASTEXITCODE
    }
    'Pause' {
        schtasks /change /TN $task15m /DISABLE
        $rc1 = $LASTEXITCODE
        schtasks /change /TN $taskRRG /DISABLE
        $rc2 = $LASTEXITCODE
        if ($rc1 -ne 0) { exit $rc1 }
        exit $rc2
    }
    'Resume' {
        schtasks /change /TN $task15m /ENABLE
        $rc1 = $LASTEXITCODE
        schtasks /change /TN $taskRRG /ENABLE
        $rc2 = $LASTEXITCODE
        if ($rc1 -ne 0) { exit $rc1 }
        exit $rc2
    }
    'Remove' {
        schtasks /delete /TN $task15m /F
        $rc1 = $LASTEXITCODE
        schtasks /delete /TN $taskRRG /F
        $rc2 = $LASTEXITCODE
        if ($rc1 -ne 0) { exit $rc1 }
        exit $rc2
    }
}
