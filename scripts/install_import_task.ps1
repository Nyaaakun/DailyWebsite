param([int]$EveryMinutes = 5, [switch]$Remove)

$ErrorActionPreference = 'Stop'
$taskName = 'DailyWebsite Inbox Import'

if ($Remove) {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Host "Removed scheduled task '$taskName'."
    return
}

$root = Split-Path $PSScriptRoot -Parent
$pythonw = Join-Path $root 'backend\.venv\Scripts\pythonw.exe'
$script = Join-Path $PSScriptRoot 'import_inbox.py'
if (-not (Test-Path $pythonw)) { throw "Python venv not found: $pythonw" }

$action = New-ScheduledTaskAction -Execute $pythonw -Argument "-I `"$script`"" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes $EveryMinutes)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Scheduled task '$taskName' runs every $EveryMinutes minutes."
Write-Host "Log: $(Join-Path $root 'inbox\import.log')"
