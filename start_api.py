#!/usr/bin/env python3
"""
Startup script for Finance Ledger Enhanced API
Tests database connection, applies migrations, and starts the FastAPI server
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

def apply_migrations():
    """Apply database migrations if needed."""
    try:
        from storage.duckdb_manager import DuckDBManager

        print("Checking and applying migrations...")
        db = DuckDBManager()
        conn = db.connect()

        # Check if tax_overrides table exists
        tables = conn.execute("SHOW TABLES").df()
        table_names = tables['name'].tolist() if not tables.empty else []

        if 'tax_overrides' not in table_names:
            print("Applying tax overrides migration...")

            # Apply migration
            migration_file = Path(__file__).parent / "sql" / "migrations" / "002_tax_overrides.sql"
            with open(migration_file, 'r') as f:
                migration_sql = f.read()

            # Execute migration in parts
            for statement in migration_sql.split(';'):
                statement = statement.strip()
                if statement and not statement.startswith('--'):
                    try:
                        conn.execute(statement)
                    except Exception as e:
                        if "already exists" not in str(e).lower():
                            print(f"Warning during migration: {e}")

            print("Tax overrides migration applied")
        else:
            print("Tax overrides migration already applied")

        # Apply reporting views
        print("Creating/updating reporting views...")
        views_file = Path(__file__).parent / "sql" / "views" / "tax_reporting.sql"
        with open(views_file, 'r') as f:
            views_sql = f.read()

        # Execute views in parts
        for statement in views_sql.split(';'):
            statement = statement.strip()
            if statement and not statement.startswith('--'):
                try:
                    conn.execute(statement)
                except Exception as e:
                    if "already exists" not in str(e).lower():
                        print(f"Warning: {e}")

        print("Reporting views created/updated")
        return True

    except Exception as e:
        print(f"Migration failed: {e}")
        return False

def check_api_dependencies():
    """Check if API dependencies are installed."""
    try:
        import fastapi
        import uvicorn
        import pydantic
        print("API dependencies found")
        return True
    except ImportError as e:
        print(f"Missing API dependencies: {e}")
        print("\nSOLUTION:")
        print("   Install API dependencies: pip install -r requirements-api.txt")
        return False

def start_api_server():
    """Start the FastAPI server."""
    try:
        print("Starting Enhanced Finance Ledger API...")
        print("   API Documentation: http://localhost:8000/api/docs")
        print("   ReDoc Documentation: http://localhost:8000/api/redoc")
        print("   Health Check: http://localhost:8000/api/health")
        print("   Press Ctrl+C to stop")
        print("-" * 60)

        # Import and run the API
        from api.endpoints import app
        import uvicorn

        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
            access_log=True
        )

    except KeyboardInterrupt:
        print("\n\nAPI server stopped by user")
    except Exception as e:
        print(f"Failed to start API server: {e}")
        return False

    return True

def main():
    """Main startup sequence."""
    print("FINANCE LEDGER ENHANCED API STARTUP")
    print("=" * 60)

    # Step 1: Check API dependencies
    if not check_api_dependencies():
        print("\nCannot proceed without API dependencies")
        print("\nInstall with: pip install -r requirements-api.txt")
        return False

    # Step 2: Test database connection
    if not test_database_connection():
        print("\nCannot proceed without database connection")
        print("\nTroubleshooting steps:")
        print("1. Run: python fix_database_lock.py")
        print("2. Close any Jupyter notebooks")
        print("3. Stop the Flask dashboard if running")
        return False

    # Step 3: Apply migrations
    if not apply_migrations():
        print("\nMigration issues detected")
        print("   Check database permissions and try again")
        return False

    # Step 4: Start API server
    print("\n" + "=" * 60)
    return start_api_server()

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)