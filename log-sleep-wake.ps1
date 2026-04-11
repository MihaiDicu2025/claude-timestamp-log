param(
    [string]$Event
)

$logFile = "$env:USERPROFILE\.claude\sleep-wake.log"
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

Add-Content -Path $logFile -Value "$timestamp $Event"
