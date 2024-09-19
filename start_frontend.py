#!/usr/bin/env python3
"""
Frontend startup script for Finance Ledger
Checks dependencies and starts the React development server
"""
import subprocess
import sys
import os
from pathlib import Path

def check_node_installed():
    """Check if Node.js is installed."""
    try:
        result = subprocess.run(['node', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"Node.js version: {result.stdout.strip()}")
            return True
        else:
            print("Node.js is not installed or not in PATH")
            return False
    except FileNotFoundError:
        print("Node.js is not installed")
        return False

def check_npm_installed():
    """Check if npm is installed."""
    try:
        result = subprocess.run(['npm', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"npm version: {result.stdout.strip()}")
            return True
        else:
            print("npm is not installed or not in PATH")
            return False
    except FileNotFoundError:
        print("npm is not installed")
        return False

def install_dependencies():
    """Install frontend dependencies."""
    frontend_dir = Path(__file__).parent / "frontend"

    if not frontend_dir.exists():
        print("Frontend directory not found")
        return False

    print("Installing frontend dependencies...")

    try:
        os.chdir(frontend_dir)
        result = subprocess.run(['npm', 'install'], check=True)
        print("Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install dependencies: {e}")
        return False

def start_dev_server():
    """Start the Vite development server."""
    frontend_dir = Path(__file__).parent / "frontend"

    print("Starting React development server...")
    print("Frontend will be available at: http://localhost:3000")
    print("Press Ctrl+C to stop")
    print("-" * 60)

    try:
        os.chdir(frontend_dir)
        subprocess.run(['npm', 'run', 'dev'], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to start development server: {e}")
        return False
    except KeyboardInterrupt:
        print("\n\nDevelopment server stopped by user")
        return True

def main():
    """Main startup sequence."""
    print("FINANCE LEDGER FRONTEND STARTUP")
    print("=" * 60)

    # Check prerequisites
    if not check_node_installed():
        print("\nPlease install Node.js from https://nodejs.org/")
        return False

    if not check_npm_installed():
        print("\nnpm should come with Node.js installation")
        return False

    # Check if node_modules exists
    frontend_dir = Path(__file__).parent / "frontend"
    node_modules = frontend_dir / "node_modules"

    if not node_modules.exists():
        print("\nDependencies not found. Installing...")
        if not install_dependencies():
            return False
    else:
        print("Dependencies found")

    # Start development server
    print("\n" + "=" * 60)
    return start_dev_server()

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)