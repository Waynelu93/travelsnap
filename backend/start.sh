#!/bin/bash

# Start script for backend

echo "Starting 补打卡 Backend..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "Error: uv is not installed. Please install it first:"
    echo "  curl -LsSf https://astral.sh/uv/install.sh | sh"
    echo "Or visit: https://github.com/astral-sh/uv"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Creating with uv..."
    uv venv
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Warning: .env file not found. Please copy .env.example to .env and configure it."
    exit 1
fi

# Install/update dependencies using uv sync
echo "Syncing dependencies with uv..."
uv sync

# Start the server (uv run handles activation automatically)
echo "Starting FastAPI server..."
echo "Logs will be saved to: backend/logs/"
echo "  - app.log (all logs)"
echo "  - error.log (errors only)"
echo "  - app_$(date +%Y-%m-%d).log (daily log)"
echo ""
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

