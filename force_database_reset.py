#!/usr/bin/env python3
"""
Force database reset - nuclear option for persistent locks.
This will completely reset the database connection state.
"""
import sys
import os
import time
import psutil
import subprocess
from pathlib import Path

def kill_python_processes():
    """Kill all Python processes that might be holding database locks."""
    print("Finding Python processes...")

    current_pid = os.getpid()
    killed_count = 0

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if proc.info['name'] and 'python' in proc.info['name'].lower():
                if proc.info['pid'] != current_pid:
                    cmdline = ' '.join(proc.info['cmdline'] or [])

                    # Kill if it mentions our project or DuckDB
                    if any(keyword in cmdline.lower() for keyword in ['finance-ledger', 'duckdb', 'app.py', 'jupyter']):
                        print(f"Killing process {proc.info['pid']}: {cmdline[:80]}...")
                        proc.terminate()
                        killed_count += 1

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if killed_count > 0:
        print(f"Waiting for {killed_count} processes to terminate...")
        time.sleep(3)

        # Force kill any remaining
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['name'] and 'python' in proc.info['name'].lower():
                    if proc.info['pid'] != current_pid:
                        cmdline = ' '.join(proc.info['cmdline'] or [])
                        if any(keyword in cmdline.lower() for keyword in ['finance-ledger', 'duckdb', 'app.py', 'jupyter']):
                            print(f"Force killing stubborn process {proc.info['pid']}")
                            proc.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    return killed_count

def remove_database_files():
    """Remove database files to force clean state."""
    print("Removing database files...")

    db_paths = [
        Path("data/asn_transacties.duckdb"),
        Path("data/asn_transacties.duckdb.wal"),
        Path("data/asn_transacties.duckdb.tmp"),
        Path("asn_transacties.duckdb"),
        Path("asn_transacties.duckdb.wal"),
        Path("asn_transacties.duckdb.tmp")
    ]

    removed_count = 0
    for db_path in db_paths:
        if db_path.exists():
            try:
                db_path.unlink()
                print(f"Removed: {db_path}")
                removed_count += 1
            except Exception as e:
                print(f"Could not remove {db_path}: {e}")

    return removed_count

def clear_temp_files():
    """Clear any temporary files that might be holding locks."""
    print("Clearing temporary files...")

    import tempfile
    temp_dir = Path(tempfile.gettempdir())

    cleared_count = 0
    for temp_file in temp_dir.glob("*duckdb*"):
        try:
            if temp_file.is_file():
                temp_file.unlink()
                cleared_count += 1
        except Exception:
            pass

    return cleared_count

def restart_database():
    """Initialize a fresh database."""
    print("Initializing fresh database...")

    # Add src to path
    sys.path.insert(0, str(Path(__file__).parent / "src"))

    try:
        from storage.duckdb_manager import DuckDBManager

        # Create new database
        db = DuckDBManager()
        conn = db.connect()

        # Initialize schema
        success = db.sql_manager.initialize_database(conn)

        if success['success']:
            print("Fresh database initialized successfully")

            # Quick test
            result = conn.execute("SELECT COUNT(*) FROM asn_transactie").fetchone()
            print(f"Database contains {result[0]} transactions")

            return True
        else:
            print("Failed to initialize fresh database")
            return False

    except Exception as e:
        print(f"Database restart failed: {e}")
        return False

def main():
    """Main reset sequence."""
    print("FORCE DATABASE RESET")
    print("=" * 50)
    print("WARNING: This will kill Python processes and remove database files!")
    print("Make sure you have backups of important data!")
    print()

    # Ask for confirmation
    response = input("Continue? (type 'YES' to confirm): ")
    if response != 'YES':
        print("Aborted by user")
        return False

    print("\nStarting force reset...")

    # Step 1: Kill processes
    killed = kill_python_processes()
    print(f"Killed {killed} Python processes")

    # Step 2: Remove database files
    removed = remove_database_files()
    print(f"Removed {removed} database files")

    # Step 3: Clear temp files
    cleared = clear_temp_files()
    print(f"Cleared {cleared} temporary files")

    # Step 4: Wait a moment
    print("Waiting for system to stabilize...")
    time.sleep(2)

    # Step 5: Restart database
    if restart_database():
        print("\nForce reset completed successfully!")
        print("\nNext steps:")
        print("1. Run: python start_dashboard.py")
        print("2. Import your CSV files again if needed")
        return True
    else:
        print("\nReset completed but database restart failed")
        print("Manual steps:")
        print("1. Check if any files are still locked")
        print("2. Restart your computer if needed")
        print("3. Run: python manage_schema.py --init")
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)