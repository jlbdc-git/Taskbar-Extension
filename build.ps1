# Build script for AI Agents Launcher (Windows 11)
# Run in PowerShell from the project root directory.
$ErrorActionPreference = "Stop"

Write-Host "==> Creating virtual environment (.venv) if needed..." -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

$py = Join-Path (Resolve-Path ".venv").Path "Scripts\python.exe"
$pip = Join-Path (Resolve-Path ".venv").Path "Scripts\pip.exe"

Write-Host "==> Installing dependencies..." -ForegroundColor Cyan
& $py -m pip install --upgrade pip
& $pip install -r requirements.txt

Write-Host "==> Generating icon assets..." -ForegroundColor Cyan
& $py launcher\icon_gen.py

Write-Host "==> Running unit tests..." -ForegroundColor Cyan
& $py -m unittest discover -s tests -v

Write-Host "==> Building standalone executable with PyInstaller..." -ForegroundColor Cyan
& $py -m PyInstaller --noconfirm --clean ai_agents_launcher.spec

Write-Host ""
Write-Host "Build complete! Output: dist\AIAgentsLauncher.exe" -ForegroundColor Green
Write-Host "Run .\install.ps1 to install per-user with Windows startup registration." -ForegroundColor Green
