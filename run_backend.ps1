# Start the EagleStart API on http://127.0.0.1:8000 (creates and seeds the database on first run)
Set-Location $PSScriptRoot
if (-not (Test-Path .\.venv\Scripts\python.exe)) { .\setup.ps1 }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
Set-Location .\backend
& $py manage.py migrate --noinput
& $py manage.py seed
& $py manage.py runserver 127.0.0.1:8000
