# Clean per-user uninstaller for AI Agents Launcher
param(
    [switch]$RemoveSettings
)
$ErrorActionPreference = "Stop"

$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\AIAgentsLauncher"
$SettingsDir = Join-Path $env:LOCALAPPDATA "AIAgentsLauncher"
$StartMenuShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\AI Agents Launcher.lnk"
$StartupShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\AI Agents Launcher.lnk"

# Stop running instance if present
Get-Process -Name "AIAgentsLauncher" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 300

foreach ($path in @($StartupShortcut, $StartMenuShortcut)) {
    if (Test-Path $path) {
        Remove-Item -Force -Path $path
        Write-Host "Removed shortcut: $path" -ForegroundColor Yellow
    }
}

if (Test-Path $InstallDir) {
    Remove-Item -Recurse -Force -Path $InstallDir
    Write-Host "Removed install folder: $InstallDir" -ForegroundColor Yellow
}

if ($RemoveSettings -and (Test-Path $SettingsDir)) {
    Remove-Item -Recurse -Force -Path $SettingsDir
    Write-Host "Removed settings folder: $SettingsDir" -ForegroundColor Yellow
} elseif (Test-Path $SettingsDir) {
    Write-Host "Kept settings at: $SettingsDir (re-run with -RemoveSettings to delete)" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Uninstall complete. Existing shortcuts in C:\Tyn\AI Agents ★ were not touched." -ForegroundColor Green
