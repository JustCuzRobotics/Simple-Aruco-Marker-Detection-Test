# Builds dist\ArucoLidCamTest.exe (single file, no console window).
# Run from the project folder in PowerShell:  .\build.ps1
# (Exit codes are checked instead of $ErrorActionPreference = "Stop", because
#  PyInstaller logs to stderr, which Windows PowerShell 5.1 treats as an error.)
if (-not (Test-Path .venv)) { py -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed `
    --name ArucoLidCamTest --collect-submodules pygrabber aruco_detect.py 2>&1 |
    ForEach-Object { "$_" }
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
Write-Host "Built dist\ArucoLidCamTest.exe"
