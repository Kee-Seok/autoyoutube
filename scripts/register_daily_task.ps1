param(
    [string]$PythonPath = "C:\Users\tlsrl_5m\AppData\Local\Programs\Python\Python312\python.exe",
    [string]$ProjectRoot = "C:\Users\tlsrl_5m\Desktop\autoyoutube",
    [string]$Time = "08:00"
)

$taskName = "AutoYouTubeDailyEconomyShorts"
$scriptPath = Join-Path $ProjectRoot "scripts\run_daily.ps1"

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`" -PythonPath `"$PythonPath`" -ProjectRoot `"$ProjectRoot`""
$trigger = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host "Registered task '$taskName' at $Time"

