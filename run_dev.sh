#!/bin/bash
# ==============================================================================
# Callbird AI Voice Agent - Full-Stack Local Launcher
# Runs FastAPI LangGraph Backend (Port 8000) + Next.js Voice Console (Port 3000)
# ==============================================================================

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "======================================================================="
echo "🦅 Starting Callbird AI Voice Agent Platform..."
echo "======================================================================="

# Verify Python Virtual Environment
VENV_PYTHON="$PROJECT_ROOT/.venv/bin/python"
VENV_UVICORN="$PROJECT_ROOT/.venv/bin/uvicorn"

if [ ! -f "$VENV_PYTHON" ]; then
    echo "❌ Error: Virtual environment not found at .venv"
    echo "👉 Please run: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Clean up child processes on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down Callbird AI Voice Agent services..."
    if [ ! -z "$UVICORN_PID" ]; then
        kill "$UVICORN_PID" 2>/dev/null || true
    fi
    if [ ! -z "$NEXT_PID" ]; then
        kill "$NEXT_PID" 2>/dev/null || true
    fi
    echo "✅ Clean shutdown complete."
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# 1. Start FastAPI Backend (Port 8000)
echo "🚀 [1/2] Starting LangGraph FastAPI Backend on http://localhost:8000 ..."
"$VENV_UVICORN" api.app:app --host 0.0.0.0 --port 8000 --reload &
UVICORN_PID=$!

# Wait for backend to be healthy
echo "⏳ Waiting for backend health check..."
for i in {1..15}; do
    if curl -s http://localhost:8000/health >/dev/null 2>&1; then
        echo "✅ Backend API is ONLINE and HEALTHY (Port 8000)"
        break
    fi
    sleep 1
done

# 2. Start Next.js Frontend (Port 3000)
echo "🌐 [2/2] Starting Next.js Production Server on http://localhost:3000 ..."
cd "$PROJECT_ROOT/frontend"
npm run start -- -p 3000 &
NEXT_PID=$!

echo ""
echo "======================================================================="
echo "🎉 CALLBIRD AI IS LIVE!"
echo "👉 Voice Console URL:   http://localhost:3000/console"
echo "👉 Interactive API:     http://localhost:8000/docs"
echo "👉 Health Endpoint:     http://localhost:8000/health"
echo "======================================================================="
echo "Press Ctrl+C to terminate all services."

# Wait for all background processes
wait

