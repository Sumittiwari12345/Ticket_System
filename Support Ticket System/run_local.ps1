# Run backend and frontend locally (no Docker). Use two terminals or run backend in background.
$root = $PSScriptRoot
Write-Host "=== Backend (Django) ===" -ForegroundColor Cyan
Write-Host "  cd backend && set USE_SQLITE=1 && pip install -r requirements.txt && python manage.py migrate && python manage.py runserver 0.0.0.0:8000"
Write-Host "=== Frontend (React) ===" -ForegroundColor Cyan
Write-Host "  cd frontend && npm install && npm run dev"
Write-Host ""
Write-Host "Then open http://localhost:3000" -ForegroundColor Green
