#!/bin/bash

echo "🚀 Starting DevPilot Backend (FastAPI)..."
echo "========================================"

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "Please create a .env file with:"
    echo "  GEMINI_API_KEY=your_key"
    echo "  GROQ_API_KEY=your_key"
    echo "  JIRA_DOMAIN=your_domain.atlassian.net"
    echo "  JIRA_EMAIL=your_email"
    echo "  JIRA_API_TOKEN=your_token"
    echo "  JIRA_PROJECT_KEY=your_project_key"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install requirements if needed
if [ ! -f "venv/.installed" ]; then
    echo "📦 Installing Python dependencies..."
    pip install -r requirements.txt
    touch venv/.installed
fi

echo "✅ Starting FastAPI server on http://localhost:8000"
echo "📚 API Documentation available at http://localhost:8000/docs"

# Run the FastAPI application
python -m uvicorn src.dev_pilot.api.fastapi_app:app --reload --host 0.0.0.0 --port 8000
