# One-time setup: creates the project's virtual environment in .venv and installs everything into it.
# Run from the project folder:  .\setup.ps1
Set-Location $PSScriptRoot
if (-not (Test-Path .\.venv\Scripts\python.exe)) {
    Write-Host "Creating virtual environment in .venv ..."
    python -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r frontend\requirements.txt
Write-Host "Done. Start the app with .\run_backend.ps1 and then .\run_frontend.ps1"
