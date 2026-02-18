# Start Backend and Frontend (no Docker). Run this script, then open http://localhost:3000
$root = $PSScriptRoot

Write-Host "Starting Backend (Django) on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; `$env:USE_SQLITE='1'; python manage.py runserver 0.0.0.0:8000"

Start-Sleep -Seconds 3

Write-Host "Starting Frontend (React) on http://localhost:3000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"

Write-Host ""
Write-Host "Backend:  http://localhost:8000/api/" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Green
Write-Host "Open http://localhost:3000 in your browser." -ForegroundColor Yellow
