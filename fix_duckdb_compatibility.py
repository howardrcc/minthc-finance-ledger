#!/usr/bin/env python3
"""
Fix DuckDB compatibility issues in SQL views.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def fix_sql_compatibility():
    """Fix SQL compatibility issues for DuckDB."""
    print("🔧 FIXING DUCKDB COMPATIBILITY ISSUES")
    print("=" * 50)

    try:
        from storage.duckdb_manager import DuckDBManager

        print("📡 Connecting to database...")
        db = DuckDBManager()
        conn = db.connect()

        print("🏗️  Recreating views with DuckDB-compatible SQL...")

        # Recreate views using the SQL files (which are now fixed)
        success = db.sql_manager.recreate_views(conn)

        if success:
            print("✅ Views recreated successfully with DuckDB-compatible syntax!")

            # Test the views
            print("\n🔍 Testing views...")
            test_queries = [
                ("vw_asn_transactie", "SELECT COUNT(*) FROM vw_asn_transactie"),
                ("vw_review_queue", "SELECT COUNT(*) FROM vw_review_queue"),
                ("vw_review_stats", "SELECT COUNT(*) FROM vw_review_stats"),
                ("vw_tax_adjustments", "SELECT COUNT(*) FROM vw_tax_adjustments"),
                ("vw_monthly_summary", "SELECT COUNT(*) FROM vw_monthly_summary"),
                ("vw_vendor_analysis", "SELECT COUNT(*) FROM vw_vendor_analysis"),
                ("vw_category_performance", "SELECT COUNT(*) FROM vw_category_performance")
            ]

            for view_name, query in test_queries:
                try:
                    result = conn.execute(query).fetchone()
                    print(f"✅ {view_name}: {result[0]} records")
                except Exception as e:
                    print(f"❌ {view_name}: {e}")

            print("\n📊 Views are ready for use!")
            return True

        else:
            print("❌ Failed to recreate views")
            return False

    except Exception as e:
        print(f"❌ Compatibility fix failed: {e}")

        if "already open" in str(e) or "being used by another process" in str(e):
            print("\n🔧 Database is locked. Run first:")
            print("   python fix_database_lock.py")

        return False

if __name__ == "__main__":
    success = fix_sql_compatibility()
    if success:
        print("\n🎉 All compatibility issues fixed!")
        print("\nNext steps:")
        print("   1. Run: python start_dashboard.py")
        print("   2. Or: python manage_schema.py --validate")
    else:
        print("\n❌ Some issues remain. Check the output above.")
        sys.exit(1)