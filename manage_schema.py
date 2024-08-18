#!/usr/bin/env python3
"""
Schema management tool for Finance Ledger.
Provides command-line interface for database schema operations.
"""
import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from storage.duckdb_manager import DuckDBManager
from storage.sql_schema_manager import SQLSchemaManager


def init_schema():
    """Initialize database schema from SQL files."""
    print("🏗️  Initializing database schema...")

    try:
        db = DuckDBManager()
        result = db.initialize_schema()

        print(f"\n📊 SCHEMA INITIALIZATION RESULTS:")
        print(f"   • Schema created: {'✅' if result['schema_created'] else '❌'}")
        print(f"   • Views created: {'✅' if result['views_created'] else '❌'}")
        print(f"   • Schema files processed: {result['schema_files_count']}")
        print(f"   • View files processed: {result['view_files_count']}")

        if result['errors']:
            print(f"\n❌ ERRORS:")
            for error in result['errors']:
                print(f"   • {error}")
        else:
            print(f"\n✅ Schema initialization completed successfully!")

    except Exception as e:
        print(f"❌ Schema initialization failed: {e}")
        return False

    return True


def validate_schema():
    """Validate current database schema."""
    print("🔍 Validating database schema...")

    try:
        db = DuckDBManager()
        validation = db.sql_manager.validate_schema(db.connect())

        print(f"\n📊 SCHEMA VALIDATION RESULTS:")
        print(f"   Overall status: {'✅ VALID' if validation['valid'] else '❌ INVALID'}")

        print(f"\n📋 TABLES:")
        for table, info in validation['tables'].items():
            status = "✅" if info['exists'] else "❌"
            count = f" ({info['count']} records)" if info.get('count') is not None else ""
            print(f"   {status} {table}{count}")

        print(f"\n👁️  VIEWS:")
        for view, info in validation['views'].items():
            status = "✅" if info['exists'] else "❌"
            count = f" ({info['count']} records)" if info.get('count') is not None else ""
            print(f"   {status} {view}{count}")

        print(f"\n🔢 SEQUENCES:")
        for seq, info in validation['sequences'].items():
            status = "✅" if info['exists'] else "❌"
            print(f"   {status} {seq}")

        if validation['errors']:
            print(f"\n❌ ERRORS:")
            for error in validation['errors']:
                print(f"   • {error}")

        return validation['valid']

    except Exception as e:
        print(f"❌ Schema validation failed: {e}")
        return False


def recreate_views():
    """Recreate all database views."""
    print("🔄 Recreating database views...")

    try:
        db = DuckDBManager()
        success = db.sql_manager.recreate_views(db.connect())

        if success:
            print("✅ Views recreated successfully!")
        else:
            print("❌ Failed to recreate views")

        return success

    except Exception as e:
        print(f"❌ View recreation failed: {e}")
        return False


def show_schema_info():
    """Show information about SQL schema files."""
    print("📄 SQL Schema Files Information:")

    try:
        sql_manager = SQLSchemaManager()
        info = sql_manager.get_schema_info()

        print(f"\n📁 DIRECTORIES:")
        print(f"   • SQL directory: {info['sql_directory']}")
        print(f"   • Schema directory: {info['schema_directory']}")
        print(f"   • Views directory: {info['views_directory']}")

        print(f"\n🏗️  SCHEMA FILES ({len(info['schema_files'])}):")
        for file_info in info['schema_files']:
            if 'error' in file_info:
                print(f"   ❌ {file_info['name']}: {file_info['error']}")
            else:
                print(f"   ✅ {file_info['name']} ({file_info['lines']} lines, {file_info['size']} chars)")

        print(f"\n👁️  VIEW FILES ({len(info['view_files'])}):")
        for file_info in info['view_files']:
            if 'error' in file_info:
                print(f"   ❌ {file_info['name']}: {file_info['error']}")
            else:
                print(f"   ✅ {file_info['name']} ({file_info['lines']} lines, {file_info['size']} chars)")

    except Exception as e:
        print(f"❌ Failed to get schema info: {e}")


def reset_database():
    """Reset database (drop all tables and recreate schema)."""
    print("⚠️  WARNING: This will delete ALL data in the database!")
    response = input("Are you sure you want to reset the database? (yes/NO): ")

    if response.lower() != 'yes':
        print("❌ Database reset cancelled")
        return False

    print("🗑️  Resetting database...")

    try:
        db = DuckDBManager()
        conn = db.connect()

        # Drop existing tables and views
        print("Dropping existing objects...")
        try:
            conn.execute("DROP VIEW IF EXISTS vw_asn_transactie")
            conn.execute("DROP VIEW IF EXISTS vw_review_queue")
            conn.execute("DROP VIEW IF EXISTS vw_review_stats")
            conn.execute("DROP VIEW IF EXISTS vw_tax_adjustments")
            conn.execute("DROP VIEW IF EXISTS vw_monthly_summary")
            conn.execute("DROP VIEW IF EXISTS vw_vendor_analysis")
            conn.execute("DROP VIEW IF EXISTS vw_category_performance")
            conn.execute("DROP TABLE IF EXISTS asn_transactie")
            conn.execute("DROP TABLE IF EXISTS asn_transactie_stg")
            conn.execute("DROP SEQUENCE IF EXISTS asn_transactie_id_seq")
            print("✅ Dropped existing objects")
        except Exception as e:
            print(f"⚠️  Warning during cleanup: {e}")

        # Recreate schema
        result = db.initialize_schema()

        if result['schema_created'] and result['views_created']:
            print("✅ Database reset completed successfully!")
            return True
        else:
            print("❌ Database reset failed")
            return False

    except Exception as e:
        print(f"❌ Database reset failed: {e}")
        return False


def run_migrations():
    """Run database migrations."""
    print("🔄 Running database migrations...")

    try:
        db = DuckDBManager()
        sql_manager = db.sql_manager
        result = sql_manager.run_migrations(db.connect())

        print(f"\n📊 MIGRATION RESULTS:")
        print(f"   • Migrations run: {result['migrations_run']}")
        print(f"   • Migrations skipped: {result['migrations_skipped']}")

        if result['errors']:
            print(f"\n❌ ERRORS:")
            for error in result['errors']:
                print(f"   • {error}")
            return False
        else:
            print(f"\n✅ Migrations completed successfully!")
            return True

    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False


def main():
    """Main command-line interface."""
    parser = argparse.ArgumentParser(
        description="Finance Ledger Schema Management Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python manage_schema.py --init                # Initialize schema
  python manage_schema.py --validate           # Validate current schema
  python manage_schema.py --recreate-views     # Recreate all views
  python manage_schema.py --info              # Show schema file info
  python manage_schema.py --reset             # Reset database (DANGEROUS!)
        """
    )

    parser.add_argument('--init', action='store_true',
                       help='Initialize database schema from SQL files')
    parser.add_argument('--validate', action='store_true',
                       help='Validate current database schema')
    parser.add_argument('--recreate-views', action='store_true',
                       help='Recreate all database views')
    parser.add_argument('--info', action='store_true',
                       help='Show information about SQL files')
    parser.add_argument('--reset', action='store_true',
                       help='Reset database (drops all data!)')
    parser.add_argument('--migrate', action='store_true',
                       help='Run database migrations')

    args = parser.parse_args()

    print("🔧 FINANCE LEDGER SCHEMA MANAGER")
    print("=" * 50)

    # If no arguments, show help
    if not any(vars(args).values()):
        parser.print_help()
        return

    success = True

    if args.info:
        show_schema_info()

    if args.validate:
        success &= validate_schema()

    if args.reset:
        success &= reset_database()

    if args.init:
        success &= init_schema()

    if args.migrate:
        success &= run_migrations()

    if args.recreate_views:
        success &= recreate_views()

    if success:
        print(f"\n✅ All operations completed successfully!")
    else:
        print(f"\n❌ Some operations failed. Check the output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()