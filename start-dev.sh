#!/bin/bash
# Bash script to start Finance Ledger development environment
# Usage: ./start-dev.sh [frontend|backend|both]

set -e

COMPONENT=${1:-both}

echo -e "\033[32mFinance Ledger Development Starter\033[0m"
echo -e "\033[32m===================================\033[0m"

check_command() {
    command -v "$1" >/dev/null 2>&1
}

start_backend() {
    echo -e "\n\033[33m🐍 Starting Backend API...\033[0m"

    # Check Python
    if ! check_command python && ! check_command python3; then
        echo -e "\033[31m❌ Python not found. Please install Python 3.8+\033[0m"
        return 1
    fi

    # Use python3 if available, otherwise python
    PYTHON_CMD="python"
    if check_command python3; then
        PYTHON_CMD="python3"
    fi

    # Check if virtual environment exists
    if [ ! -d "venv" ]; then
        echo -e "\033[36m📦 Creating virtual environment...\033[0m"
        $PYTHON_CMD -m venv venv
    fi

    # Activate virtual environment
    echo -e "\033[36m🔧 Activating virtual environment...\033[0m"
    source venv/bin/activate

    # Install dependencies
    if [ ! -f "venv/lib/python*/site-packages/fastapi" ] && [ ! -d "venv/lib/python*/site-packages/fastapi" ]; then
        echo -e "\033[36m📦 Installing Python dependencies...\033[0m"
        pip install -r requirements-api.txt
    fi

    echo -e "\033[32m🚀 Starting API server on http://localhost:8000\033[0m"
    echo -e "\033[34m   📖 API Docs: http://localhost:8000/api/docs\033[0m"
    echo -e "\033[34m   🔍 Health: http://localhost:8000/api/health\033[0m"
    echo ""

    $PYTHON_CMD start_api.py
}

start_frontend() {
    echo -e "\n\033[33m⚛️  Starting Frontend...\033[0m"

    # Check Node.js
    if ! check_command node; then
        echo -e "\033[31m❌ Node.js not found. Please install Node.js 18+\033[0m"
        return 1
    fi

    # Check npm
    if ! check_command npm; then
        echo -e "\033[31m❌ npm not found. Should come with Node.js\033[0m"
        return 1
    fi

    cd frontend

    # Install dependencies
    if [ ! -d "node_modules" ]; then
        echo -e "\033[36m📦 Installing frontend dependencies...\033[0m"
        npm install
    fi

    echo -e "\033[32m🚀 Starting React dev server on http://localhost:3000\033[0m"
    echo -e "\033[34m   🔧 Vite dev tools available\033[0m"
    echo -e "\033[34m   🔄 API proxy to http://localhost:8000\033[0m"
    echo ""

    npm run dev
}

start_both() {
    echo -e "\n\033[33m🔄 Starting both Frontend and Backend...\033[0m"
    echo -e "\033[36mNote: Backend will start first, then frontend in a new terminal\033[0m"

    # Start backend in background
    start_backend &
    BACKEND_PID=$!

    echo -e "\033[36m⏳ Waiting for backend to start...\033[0m"
    sleep 5

    # Test backend health
    if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
        echo -e "\033[32m✅ Backend is running\033[0m"
    else
        echo -e "\033[33m⚠️  Backend may still be starting...\033[0m"
    fi

    # Start frontend in new terminal if possible
    if check_command gnome-terminal; then
        gnome-terminal -- bash -c "cd '$PWD'; ./start-dev.sh frontend; exec bash"
    elif check_command xterm; then
        xterm -e "cd '$PWD'; ./start-dev.sh frontend; exec bash" &
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        osascript -e "tell application \"Terminal\" to do script \"cd '$PWD'; ./start-dev.sh frontend\""
    else
        echo -e "\033[33m⚠️  Could not open new terminal. Please run './start-dev.sh frontend' in another terminal\033[0m"
    fi

    echo -e "\n\033[32m🎉 Backend started!\033[0m"
    echo -e "\033[34m   🐍 Backend: http://localhost:8000\033[0m"
    echo -e "\033[34m   ⚛️  Frontend: http://localhost:3000 (in separate terminal)\033[0m"
    echo -e "\033[33m\nPress Ctrl+C to stop backend\033[0m"

    # Wait for backend process
    wait $BACKEND_PID
}

# Cleanup function
cleanup() {
    echo -e "\n\033[33m🧹 Cleaning up...\033[0m"
    jobs -p | xargs -r kill
    echo -e "\033[32m👋 Development session ended\033[0m"
}

# Set up cleanup on script exit
trap cleanup EXIT

# Main execution
case $COMPONENT in
    "frontend")
        start_frontend
        ;;
    "backend")
        start_backend
        ;;
    "both")
        start_both
        ;;
    *)
        start_both
        ;;
esac