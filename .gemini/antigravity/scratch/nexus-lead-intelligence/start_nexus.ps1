# Launch both NEXUS Backend (port 8000) and Frontend (port 5173)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; python -m uvicorn app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"
Write-Host "NEXUS Backend starting on http://localhost:8000 and Frontend on http://localhost:5173" -ForegroundColor Cyan
