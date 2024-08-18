#!/usr/bin/env python3
"""
Simple connection test without Unicode issues.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def main():
    print("Testing database connection...")

    try:
        from storage.connection_manager import DuckDBConnectionManager

        conn_manager = DuckDBConnectionManager()
        conn = conn_manager.get_connection()

        # Test simple query
        result = conn.execute("SELECT 1 as test").fetchone()

        if result and result[0] == 1:
            print("SUCCESS: Database connection working")
            return True
        else:
            print("FAILED: Database connection test failed")
            return False

    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)