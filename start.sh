#!/usr/bin/env bash
# start.sh - Orchestrates local development processes using uv

set -e

# Export current working directory so Python resolves the 'src' package
export PYTHONPATH=.

# Load environment variables if .env exists
if [ -f .env ]; then
    export $(cat .env | xargs)
fi

echo "1. Booting database containers from root docker-compose..."
docker compose up -d redis neo4j elasticsearch

echo "2. Starting FastAPI Webhook in background..."
uv run uvicorn src.ingestion.webhook:app --port 8080 --reload &
API_PID=$!

echo "3. Starting Background Ingestion Worker..."
uv run python run_worker.py &
WORKER_PID=$!

# Cleanup trap for background processes
cleanup() {
    echo ""
    echo "Stopping API (PID $API_PID) and Worker (PID $WORKER_PID)..."
    kill $API_PID $WORKER_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "================================================="
echo "Sentinel Platform Running!"
echo "API: http://localhost:8080"
echo "Press Ctrl+C to stop all services."
echo "================================================="

wait