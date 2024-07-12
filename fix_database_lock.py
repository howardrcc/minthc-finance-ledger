#!/usr/bin/env python3
"""
Quick fix for database lock issues.
"""
import sys
import os
import subprocess
from pathlib import Path

def find_python_processes():
    """Find all Python processes that might be using the database."""
    try:
        # Use tasklist on Windows
        result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe', '/FO', 'CSV'],
                              capture_output=True, text=True)

        processes = []
        lines = result.stdout.strip().split('\n')

        for line in lines[1:]:  # Skip header
            if line.strip():
                parts = line.split('","')
                if len(parts) >= 2:
                    name = parts[0].strip('"')
                    pid = parts[1].strip('"')
                    processes.append({'name': name, 'pid': pid})

        return processes
    except Exception as e:
        print(f"Error finding processes: {e}")
        return []

def kill_process(pid):
    """Kill a process by PID."""
    try:
        subprocess.run(['taskkill', '/PID', pid, '/F'], check=True)
        return True
    except Exception as e:
        print(f"Error killing process {pid}: {e}")
        return False

def main():
    print("🔧 FINANCE LEDGER - DATABASE LOCK FIXER")
    print("=" * 50)

    # The specific PID from your error message
    blocking_pid = "26168"

    print(f"Looking for blocking process PID {blocking_pid}...")

    # Try to kill the specific blocking process
    print(f"Attempting to kill process {blocking_pid}...")
    if kill_process(blocking_pid):
        print(f"✅ Successfully killed process {blocking_pid}")
    else:
        print(f"❌ Could not kill process {blocking_pid} (it may have already closed)")

    # Find all Python processes
    python_processes = find_python_processes()

    if python_processes:
        print(f"\n🐍 Found {len(python_processes)} Python processes:")
        for proc in python_processes:
            print(f"   • {proc['name']} (PID: {proc['pid']})")

        print("\nOptions:")
        print("1. Kill all Python processes")
        print("2. Kill specific processes")
        print("3. Skip")

        choice = input("\nEnter choice (1-3): ").strip()

        if choice == "1":
            print("Killing all Python processes...")
            for proc in python_processes:
                if kill_process(proc['pid']):
                    print(f"✅ Killed {proc['name']} (PID: {proc['pid']})")
                else:
                    print(f"❌ Failed to kill {proc['name']} (PID: {proc['pid']})")

        elif choice == "2":
            for proc in python_processes:
                response = input(f"Kill {proc['name']} (PID: {proc['pid']})? (y/N): ")
                if response.lower() == 'y':
                    if kill_process(proc['pid']):
                        print(f"✅ Killed {proc['name']} (PID: {proc['pid']})")
                    else:
                        print(f"❌ Failed to kill {proc['name']} (PID: {proc['pid']})")
    else:
        print("✅ No other Python processes found")

    print("\n🧹 Cleanup completed!")
    print("\nNext steps:")
    print("1. Try running your web dashboard again")
    print("2. If issues persist, restart your computer")
    print("3. Make sure to close Jupyter notebooks when done")

    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()