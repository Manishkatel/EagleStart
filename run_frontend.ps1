# Start the EagleStart Kivy app (the backend must be running)
Set-Location $PSScriptRoot
if (-not (Test-Path .\.venv\Scripts\python.exe)) { .\setup.ps1 }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
Set-Location .\frontend
& $py main.py
