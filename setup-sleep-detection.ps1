# Setup script for sleep/wake detection
# Run this once in PowerShell (as your normal user, no admin needed)
#
# What it does:
# - Copies the log-sleep-wake.ps1 script to ~/.claude/scripts/
# - Creates two Windows Scheduled Tasks that fire on sleep/wake events
# - Creates the sleep-wake.log file
#
# To uninstall, run: .\setup-sleep-detection.ps1 -Uninstall

param(
    [switch]$Uninstall
)

$scriptSource = Join-Path $PSScriptRoot "log-sleep-wake.ps1"
$scriptDest = Join-Path $env:USERPROFILE ".claude\scripts\log-sleep-wake.ps1"
$logFile = Join-Path $env:USERPROFILE ".claude\sleep-wake.log"

if ($Uninstall) {
    Write-Host "Removing scheduled tasks..."
    Unregister-ScheduledTask -TaskName "Claude-LogSleep" -Confirm:$false -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName "Claude-LogWake" -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Done. Script and log file left in place (safe to delete manually)."
    exit 0
}

# Ensure scripts directory exists
$scriptsDir = Join-Path $env:USERPROFILE ".claude\scripts"
if (!(Test-Path $scriptsDir)) {
    New-Item -ItemType Directory -Path $scriptsDir -Force | Out-Null
}

# Copy script
Copy-Item $scriptSource $scriptDest -Force
Write-Host "Script copied to $scriptDest"

# Create log file if it doesn't exist
if (!(Test-Path $logFile)) {
    New-Item -ItemType File -Path $logFile -Force | Out-Null
}

# Sleep task — EventID 42 (Kernel-Power: entering sleep)
$sleepXml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <EventTrigger>
      <Subscription>&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name='Microsoft-Windows-Kernel-Power'] and EventID=42]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;</Subscription>
    </EventTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>powershell.exe</Command>
      <Arguments>-WindowStyle Hidden -ExecutionPolicy Bypass -File $scriptDest -Event SLEEP</Arguments>
    </Exec>
  </Actions>
</Task>
"@

# Wake task — EventID 131 (Kernel-Power: resume from sleep)
$wakeXml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <EventTrigger>
      <Subscription>&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name='Microsoft-Windows-Kernel-Power'] and EventID=131]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;</Subscription>
    </EventTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>powershell.exe</Command>
      <Arguments>-WindowStyle Hidden -ExecutionPolicy Bypass -File $scriptDest -Event WAKE</Arguments>
    </Exec>
  </Actions>
</Task>
"@

Write-Host "Creating scheduled tasks..."
Register-ScheduledTask -TaskName "Claude-LogSleep" -Xml $sleepXml -Force | Out-Null
Register-ScheduledTask -TaskName "Claude-LogWake" -Xml $wakeXml -Force | Out-Null

Write-Host ""
Write-Host "Setup complete!"
Write-Host "  - Claude-LogSleep: triggers on laptop sleep (EventID 42)"
Write-Host "  - Claude-LogWake: triggers on laptop wake (EventID 131)"
Write-Host "  - Log file: $logFile"
Write-Host ""
Write-Host "Test it: close your laptop lid, reopen, then check:"
Write-Host "  cat ~/.claude/sleep-wake.log"
