Write-Host "Starting DevPilot Backend (FastAPI)..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Check if .env file exists
if (-Not (Test-Path ".env")) {
    Write-Host "Warning: .env file not found!" -ForegroundColor Red
    Write-Host "Please create a .env file with:" -ForegroundColor Yellow
    Write-Host "  GEMINI_API_KEY=your_key" -ForegroundColor Yellow
    Write-Host "  GROQ_API_KEY=your_key" -ForegroundColor Yellow
    Write-Host "  JIRA_DOMAIN=your_domain.atlassian.net" -ForegroundColor Yellow
    Write-Host "  JIRA_EMAIL=your_email" -ForegroundColor Yellow
    Write-Host "  JIRA_API_TOKEN=your_token" -ForegroundColor Yellow
    Write-Host "  JIRA_PROJECT_KEY=your_project_key" -ForegroundColor Yellow
    exit 1
}

# Check if virtual environment exists
if (-Not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Install requirements if needed
if (-Not (Test-Path "venv\.installed")) {
    Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    New-Item -Path "venv\.installed" -ItemType File -Force | Out-Null
}

Write-Host "Starting FastAPI server on http://localhost:8000" -ForegroundColor Green
Write-Host "API Documentation available at http://localhost:8000/docs" -ForegroundColor Green

# Run the FastAPI application
python -m uvicorn src.dev_pilot.api.fastapi_app:app --reload --host 0.0.0.0 --port 8000
