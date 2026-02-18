@echo off
cd /d "%~dp0"
echo Starting Support Ticket Classifier API on http://localhost:8765
echo Use: GET http://localhost:8765/classify?description=your+text
echo.
python api.py
