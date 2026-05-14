#!/bin/bash
# Plasius — start backend and frontend

set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

# Verify .env exists
if [ ! -f "$ROOT/.env" ]; then
  echo "ERROR: .env file not found. Copy .env.example → .env and fill in your API keys."
  exit 1
fi

echo "Starting Plasius backend..."
cd "$ROOT"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo "Starting Plasius frontend..."
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "Plasius is running:"
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
