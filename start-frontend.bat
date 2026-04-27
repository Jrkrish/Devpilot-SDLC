@echo off
title DevPilot Frontend (Next.js)
echo ========================================
echo   Starting DevPilot Frontend (Next.js)
echo ========================================
echo.

cd /d "%~dp0\devpilot-ui"

:: Check if node_modules exists
if not exist "node_modules" (
    echo Installing Node.js dependencies...
    npm install
)

echo.
echo [FRONTEND] Next.js dev server starting on http://localhost:3000
echo.

npm run dev
pause
