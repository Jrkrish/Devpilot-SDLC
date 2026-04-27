@echo off
title DevPilot Backend (FastAPI)
echo ========================================
echo   Starting DevPilot Backend (FastAPI)
echo ========================================
echo.

cd /d "%~dp0"

:: Check if .env file exists
if not exist ".env" (
    echo [ERROR] .env file not found!
    echo Please create a .env file with:
    echo   GEMINI_API_KEY=your_key
    echo   GROQ_API_KEY=your_key
    echo   JIRA_DOMAIN=your_domain.atlassian.net
    echo   JIRA_EMAIL=your_email
    echo   JIRA_API_TOKEN=your_token
    echo   JIRA_PROJECT_KEY=your_project_key
    pause
    exit /b 1
)

:: Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

:: Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

:: Install requirements if needed
if not exist "venv\.installed" (
    echo Installing Python dependencies...
    pip install -r requirements.txt
    echo. > venv\.installed
)

echo.
echo [BACKEND] FastAPI server starting on http://localhost:8000
echo [BACKEND] API docs available at http://localhost:8000/docs
echo.

python -m uvicorn src.dev_pilot.api.fastapi_app:app --reload --host 0.0.0.0 --port 8000
pause
