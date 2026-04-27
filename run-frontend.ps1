Write-Host "Starting DevPilot Frontend (Next.js)..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Set-Location devpilot-ui

# Check if node_modules exists
if (-Not (Test-Path "node_modules")) {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    npm install
}

Write-Host "Starting development server on http://localhost:3000" -ForegroundColor Green
npm run dev
