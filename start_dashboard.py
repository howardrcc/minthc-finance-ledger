#!/usr/bin/env python3
"""
Startup script for Finance Ledger web dashboard.
Tests database connection and provides clear error messages.
"""
import sys
import os
import subprocess
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_database_connection():
    """Test if we can connect to the database."""
    try:
        from storage.connection_manager import DuckDBConnectionManager

        print("Testing database connection...")

        # Try to get connection
        conn_manager = DuckDBConnectionManager()
        conn = conn_manager.get_connection()

        # Test simple query
        result = conn.execute("SELECT 1 as test").fetchone()

        if result and result[0] == 1:
            print("Database connection successful")
            return True
        else:
            print("Database connection test failed")
            return False

    except Exception as e:
        print(f"Database connection failed: {e}")

        if "already open" in str(e) or "being used by another process" in str(e):
            print("\nSOLUTION:")
            print("   Database is locked by another process.")
            print("   Run: python fix_database_lock.py")

        return False

def check_schema():
    """Check if database schema exists."""
    try:
        from storage.duckdb_manager import DuckDBManager

        print("Checking database schema...")

        db = DuckDBManager()
        validation = db.sql_manager.validate_schema(db.connect())

        if validation['valid']:
            print("Database schema is valid")
            return True
        else:
            print("Database schema issues detected")
            print("   Run: python manage_schema.py --init")
            return False

    except Exception as e:
        print(f"Schema check failed: {e}")
        print("   Run: python manage_schema.py --init")
        return False

def start_web_server():
    """Start the Flask web server."""
    try:
        print("Starting web dashboard...")
        print("   URL: http://localhost:5000")
        print("   Press Ctrl+C to stop")
        print("-" * 50)

        # Import and run Flask app directly in same process
        from web.app import app
        app.run(host='0.0.0.0', port=5000, debug=False)

    except KeyboardInterrupt:
        print("\n\nWeb server stopped by user")
    except Exception as e:
        print(f"Failed to start web server: {e}")
        return False

    return True

def main():
    """Main startup sequence."""
    print("FINANCE LEDGER DASHBOARD STARTUP")
    print("=" * 50)

    # Step 1: Test database connection
    if not test_database_connection():
        print("\nCannot proceed without database connection")
        print("\nTroubleshooting steps:")
        print("1. Run: python fix_database_lock.py")
        print("2. Close any Jupyter notebooks")
        print("3. Restart your computer if needed")
        return False

    # Step 2: Check schema
    if not check_schema():
        print("\nSchema issues detected, attempting to fix...")

        # Try to fix schema issues automatically
        try:
            print("Running schema fix...")
            import subprocess
            result = subprocess.run([sys.executable, "fix_schema.py"],
                                  capture_output=True, text=True, timeout=30)

            if result.returncode == 0:
                print("Schema fix completed")
            else:
                print("Schema fix had issues, but continuing...")

        except Exception as e:
            print(f"Could not auto-fix schema: {e}")
            print("   Manual fix: python fix_schema.py")

    # Step 3: Start web server
    print("\n" + "=" * 50)
    return start_web_server()

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)