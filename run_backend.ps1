# Start the EagleStart API on http://127.0.0.1:8000 (creates and seeds the database on first run)
Set-Location $PSScriptRoot\backend
python manage.py migrate --noinput
python manage.py seed
python manage.py runserver 127.0.0.1:8000
