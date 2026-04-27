#!/bin/bash

echo "🚀 Starting DevPilot Frontend (Next.js)..."
echo "========================================"

cd devpilot-ui

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

echo "✅ Starting development server on http://localhost:3000"
npm run dev
