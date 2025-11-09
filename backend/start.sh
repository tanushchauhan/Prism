#!/bin/bash

# PrisM Backend Startup Script

echo "🌟 Starting PrisM Backend..."

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
# Root directory is parent of backend
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

# Check if .env file exists in root directory
if [ ! -f "$ROOT_DIR/.env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "📝 Please create a .env file in the root directory and configure your API keys."
    echo ""
    echo "Required environment variables:"
    echo "  - GEMINI_API_KEY (for AI workflows)"
    echo "  - JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN (for Jira workflows)"
    echo ""
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    echo "📦 Creating virtual environment..."
    cd "$SCRIPT_DIR"
    python3 -m venv .venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source "$SCRIPT_DIR/.venv/bin/activate"

# Change to backend directory
cd "$SCRIPT_DIR"

# Start the server
echo "🚀 Starting FastAPI server on http://localhost:8000"
echo ""
echo "📚 API Documentation available at:"
echo "   - Swagger UI: http://localhost:8000/docs"
echo "   - ReDoc: http://localhost:8000/redoc"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run uvicorn from the backend directory (parent of app)
# Note: --reload is disabled to prevent job store loss on file changes
# For development with hot reload, use: python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
