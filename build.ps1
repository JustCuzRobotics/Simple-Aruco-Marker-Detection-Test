# Builds dist\ArucoLidCamTest.exe (single file, no console window).
# Run from the project folder in PowerShell:  .\build.ps1
$ErrorActionPreference = "Stop"
if (-not (Test-Path .venv)) { py -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed `
    --name ArucoLidCamTest --collect-submodules pygrabber aruco_detect.py
Write-Host "Built dist\ArucoLidCamTest.exe"
