#!/usr/bin/env python3
"""
Database connection diagnostics and cleanup utilities.
"""
import sys
import os
import psutil
import duckdb
from pathlib import Path
from typing import List, Dict, Any

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_config


def find_database_locks() -> List[Dict[str, Any]]:
    """Find all processes that have the database file open."""
    config = get_config()
    db_path = config.get_database_path()

    locks = []

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            # Check if process has the database file open
            for file in proc.open_files():
                if str(db_path) in file.path:
                    locks.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'cmdline': ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else '',
                        'file_path': file.path
                    })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    return locks


def kill_database_locks(force: bool = False) -> int:
    """Kill processes holding database locks."""
    locks = find_database_locks()
    killed = 0

    for lock in locks:
        pid = lock['pid']
        name = lock['name']

        print(f"Found lock: PID {pid} ({name})")

        if force or input(f"Kill process {pid} ({name})? (y/N): ").lower() == 'y':
            try:
                proc = psutil.Process(pid)
                proc.terminate()
                proc.wait(timeout=5)
                print(f"✅ Terminated PID {pid}")
                killed += 1
            except psutil.TimeoutExpired:
                try:
                    proc.kill()
                    print(f"✅ Force killed PID {pid}")
                    killed += 1
                except Exception as e:
                    print(f"❌ Failed to kill PID {pid}: {e}")
            except Exception as e:
                print(f"❌ Failed to terminate PID {pid}: {e}")

    return killed


def test_database_connection() -> bool:
    """Test if we can connect to the database."""
    config = get_config()
    db_path = config.get_database_path()

    try:
        print(f"Testing connection to: {db_path}")

        # Test if file exists
        if not db_path.exists():
            print(f"❌ Database file does not exist: {db_path}")
            return False

        # Test if we can connect
        conn = duckdb.connect(str(db_path))
        conn.execute("SELECT 1")
        conn.close()

        print("✅ Database connection successful")
        return True

    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


def cleanup_database_connections():
    """Emergency cleanup of all database connections."""
    print("🧹 Cleaning up database connections...")

    # Import here to avoid circular imports
    from storage.duckdb_manager import DuckDBManager

    # Force disconnect all connections
    DuckDBManager.force_disconnect_all()

    # Force garbage collection
    import gc
    gc.collect()

    print("✅ Cleanup completed")


def database_health_check() -> Dict[str, Any]:
    """Comprehensive database health check."""
    config = get_config()
    db_path = config.get_database_path()

    health = {
        'database_exists': db_path.exists(),
        'database_size_mb': 0,
        'can_connect': False,
        'active_locks': [],
        'recommendations': []
    }

    # Check file size
    if health['database_exists']:
        health['database_size_mb'] = db_path.stat().st_size / (1024 * 1024)

    # Check for locks
    health['active_locks'] = find_database_locks()

    # Test connection
    if not health['active_locks']:
        health['can_connect'] = test_database_connection()

    # Generate recommendations
    if health['active_locks']:
        health['recommendations'].append("Kill active database locks before connecting")

    if not health['database_exists']:
        health['recommendations'].append("Database file missing - initialize schema")

    if health['database_size_mb'] > 1000:  # > 1GB
        health['recommendations'].append("Large database - consider archiving old data")

    if not health['can_connect'] and not health['active_locks']:
        health['recommendations'].append("Connection issues - check file permissions")

    return health


def print_health_report():
    """Print comprehensive health report."""
    print("🔍 DATABASE HEALTH CHECK")
    print("=" * 50)

    health = database_health_check()

    print(f"📄 Database file: {get_config().get_database_path()}")
    print(f"📊 File exists: {'✅' if health['database_exists'] else '❌'}")
    print(f"📏 File size: {health['database_size_mb']:.1f} MB")
    print(f"🔗 Can connect: {'✅' if health['can_connect'] else '❌'}")

    if health['active_locks']:
        print(f"\n🔒 ACTIVE LOCKS ({len(health['active_locks'])}):")
        for lock in health['active_locks']:
            print(f"   • PID {lock['pid']}: {lock['name']}")
            print(f"     Command: {lock['cmdline'][:80]}...")
    else:
        print("\n🔓 No active locks found")

    if health['recommendations']:
        print(f"\n💡 RECOMMENDATIONS:")
        for rec in health['recommendations']:
            print(f"   • {rec}")

    print("\n" + "=" * 50)


def main():
    """Main diagnostic interface."""
    import argparse

    parser = argparse.ArgumentParser(description="Database connection diagnostics")
    parser.add_argument('--locks', action='store_true', help='Show database locks')
    parser.add_argument('--kill', action='store_true', help='Kill database locks')
    parser.add_argument('--force-kill', action='store_true', help='Force kill database locks')
    parser.add_argument('--test', action='store_true', help='Test database connection')
    parser.add_argument('--cleanup', action='store_true', help='Emergency cleanup')
    parser.add_argument('--health', action='store_true', help='Full health check')

    args = parser.parse_args()

    if args.health or not any(vars(args).values()):
        print_health_report()

    if args.locks:
        locks = find_database_locks()
        if locks:
            print(f"\n🔒 Found {len(locks)} database locks:")
            for lock in locks:
                print(f"   PID {lock['pid']}: {lock['name']} - {lock['cmdline'][:50]}...")
        else:
            print("🔓 No database locks found")

    if args.kill or args.force_kill:
        killed = kill_database_locks(force=args.force_kill)
        print(f"🔪 Killed {killed} processes")

    if args.test:
        test_database_connection()

    if args.cleanup:
        cleanup_database_connections()


if __name__ == "__main__":
    main()