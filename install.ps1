# Per-user installer for AI Agents Launcher (no admin rights required)
$ErrorActionPreference = "Stop"

$SourceExe = Join-Path $PSScriptRoot "dist\AIAgentsLauncher.exe"
if (-not (Test-Path $SourceExe)) {
    throw "Executable not found at '$SourceExe'. Run .\build.ps1 first."
}

$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\AIAgentsLauncher"
$InstalledExe = Join-Path $InstallDir "AIAgentsLauncher.exe"
$StartMenuShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\AI Agents Launcher.lnk"
$StartupShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\AI Agents Launcher.lnk"

# Stop running instance if present
Get-Process -Name "AIAgentsLauncher" -ErrorAction SilentlyContinue | Stop-Process -Force

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Copy-Item -Force -Path $SourceExe -Destination $InstalledExe

$WshShell = New-Object -ComObject WScript.Shell

# Start Menu shortcut (easy to right-click -> Pin to taskbar)
$sm = $WshShell.CreateShortcut($StartMenuShortcut)
$sm.TargetPath = $InstalledExe
$sm.WorkingDirectory = $InstallDir
$sm.Description = "Centralized launcher for AI development tools"
$sm.IconLocation = "$InstalledExe,0"
$sm.Save()

# Startup shortcut (launches minimized at sign-in)
$st = $WshShell.CreateShortcut($StartupShortcut)
$st.TargetPath = $InstalledExe
$st.Arguments = "--minimized"
$st.WorkingDirectory = $InstallDir
$st.Description = "Start AI Agents Launcher minimized in the background"
$st.IconLocation = "$InstalledExe,0"
$st.WindowStyle = 7
$st.Save()

Write-Host ""
Write-Host "Installed AI Agents Launcher to: $InstalledExe" -ForegroundColor Green
Write-Host "Start Menu shortcut created. Open Start, search 'AI Agents Launcher', right-click -> Pin to taskbar." -ForegroundColor Cyan
Write-Host "Auto-start enabled in your per-user Startup folder (no admin rights used)." -ForegroundColor Cyan
