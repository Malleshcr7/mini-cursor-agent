#!/bin/bash
# start.sh - Launch both Backend and Frontend for Mini Cursor Agent

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}==================================================${NC}"
echo -e "${GREEN}       Starting Mini Cursor Agent System          ${NC}"
echo -e "${BLUE}==================================================${NC}"

# Check Python environment
if [ ! -d "backend/.venv" ]; then
    echo -e "${YELLOW}Warning: backend/.venv not found. Creating it...${NC}"
    python3 -m venv backend/.venv
    source backend/.venv/bin/activate
    pip install -r backend/requirements.txt
else
    source backend/.venv/bin/activate
fi

# Check Node modules
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}Warning: frontend/node_modules not found. Installing...${NC}"
    cd frontend && npm install && cd ..
fi

# Trap to kill background processes on exit
cleanup() {
    echo -e "\n${YELLOW}Shutting down servers...${NC}"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# Start Backend
echo -e "${GREEN}[1/2] Starting FastAPI Backend on http://localhost:8000 ...${NC}"
cd backend
PYTHONPATH=. uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Wait a moment for backend to initialize
sleep 2

# Start Frontend
echo -e "${GREEN}[2/2] Starting Vite Frontend on http://localhost:5173 ...${NC}"
cd frontend
npm run dev -- --host 0.0.0.0 &
FRONTEND_PID=$!
cd ..

echo -e "${BLUE}==================================================${NC}"
echo -e "${GREEN}Both services are running! Press Ctrl+C to stop.${NC}"
echo -e "${BLUE}Backend: http://localhost:8000${NC}"
echo -e "${BLUE}Frontend: http://localhost:5173${NC}"
echo -e "${BLUE}==================================================${NC}"

# Keep script running
wait
