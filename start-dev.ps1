# PowerShell script to start Finance Ledger development environment
# Usage: .\start-dev.ps1 [frontend|backend|both]

param(
    [Parameter(Position=0)]
    [ValidateSet("frontend", "backend", "both", "")]
    [string]$Component = "both"
)

Write-Host "Finance Ledger Development Starter" -ForegroundColor Green
Write-Host "===================================" -ForegroundColor Green

function Test-Command {
    param([string]$Command)
    try {
        Get-Command $Command -ErrorAction Stop | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

function Start-Backend {
    Write-Host "`n🐍 Starting Backend API..." -ForegroundColor Yellow

    # Check Python
    if (-not (Test-Command "python")) {
        Write-Host "❌ Python not found. Please install Python 3.8+" -ForegroundColor Red
        return $false
    }

    # Check if virtual environment exists
    if (-not (Test-Path ".\venv")) {
        Write-Host "📦 Creating virtual environment..." -ForegroundColor Cyan
        python -m venv venv
    }

    # Activate virtual environment
    Write-Host "🔧 Activating virtual environment..." -ForegroundColor Cyan
    & ".\venv\Scripts\Activate.ps1"

    # Install dependencies
    if (-not (Test-Path ".\venv\Lib\site-packages\fastapi")) {
        Write-Host "📦 Installing Python dependencies..." -ForegroundColor Cyan
        pip install -r requirements-api.txt
    }

    Write-Host "🚀 Starting API server on http://localhost:8000" -ForegroundColor Green
    Write-Host "   📖 API Docs: http://localhost:8000/api/docs" -ForegroundColor Blue
    Write-Host "   🔍 Health: http://localhost:8000/api/health" -ForegroundColor Blue
    Write-Host ""

    python start_api.py
}

function Start-Frontend {
    Write-Host "`n⚛️  Starting Frontend..." -ForegroundColor Yellow

    # Check Node.js
    if (-not (Test-Command "node")) {
        Write-Host "❌ Node.js not found. Please install Node.js 18+" -ForegroundColor Red
        return $false
    }

    # Check npm
    if (-not (Test-Command "npm")) {
        Write-Host "❌ npm not found. Should come with Node.js" -ForegroundColor Red
        return $false
    }

    Set-Location frontend

    # Install dependencies
    if (-not (Test-Path ".\node_modules")) {
        Write-Host "📦 Installing frontend dependencies..." -ForegroundColor Cyan
        npm install
    }

    Write-Host "🚀 Starting React dev server on http://localhost:3000" -ForegroundColor Green
    Write-Host "   🔧 Vite dev tools available" -ForegroundColor Blue
    Write-Host "   🔄 API proxy to http://localhost:8000" -ForegroundColor Blue
    Write-Host ""

    npm run dev
}

function Start-Both {
    Write-Host "`n🔄 Starting both Frontend and Backend..." -ForegroundColor Yellow
    Write-Host "Note: Backend will start first, then frontend in a new window" -ForegroundColor Cyan

    # Start backend in background
    Start-Job -Name "Backend" -ScriptBlock {
        Set-Location $using:PWD
        python start_api.py
    } | Out-Null

    Write-Host "⏳ Waiting for backend to start..." -ForegroundColor Cyan
    Start-Sleep -Seconds 5

    # Test backend health
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8000/api/health" -TimeoutSec 10
        Write-Host "✅ Backend is running" -ForegroundColor Green
    }
    catch {
        Write-Host "⚠️  Backend may still be starting..." -ForegroundColor Yellow
    }

    # Start frontend in new PowerShell window
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; .\start-dev.ps1 frontend"

    Write-Host "`n🎉 Both services starting!" -ForegroundColor Green
    Write-Host "   🐍 Backend: http://localhost:8000" -ForegroundColor Blue
    Write-Host "   ⚛️  Frontend: http://localhost:3000" -ForegroundColor Blue
    Write-Host "`nPress Ctrl+C to stop backend, close frontend window separately" -ForegroundColor Yellow

    # Keep backend running
    Get-Job -Name "Backend" | Receive-Job -Wait
}

# Main execution
switch ($Component) {
    "frontend" {
        Start-Frontend
    }
    "backend" {
        Start-Backend
    }
    "both" {
        Start-Both
    }
    default {
        Start-Both
    }
}

Write-Host "`n👋 Development session ended" -ForegroundColor Green