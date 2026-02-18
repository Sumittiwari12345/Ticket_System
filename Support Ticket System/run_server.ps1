Set-Location $PSScriptRoot
Write-Host "Starting Support Ticket Classifier API on http://localhost:8765"
Write-Host "Use: GET http://localhost:8765/classify?description=your+text"
Write-Host ""
python api.py
