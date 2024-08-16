#!/usr/bin/env python3
"""
Quick fix script to add review columns to existing database.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def fix_schema():
    """Fix the database schema by adding missing review columns."""
    print("🔧 FIXING DATABASE SCHEMA")
    print("=" * 40)

    try:
        from storage.connection_manager import DuckDBConnectionManager

        print("📡 Connecting to database...")
        conn_manager = DuckDBConnectionManager()
        conn = conn_manager.get_connection()

        print("🏗️  Adding review columns...")

        # Add the review columns directly
        review_columns = [
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_status VARCHAR DEFAULT 'pending'",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_priority INTEGER DEFAULT 5",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS reviewed_by VARCHAR",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMP",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_notes TEXT",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS tax_override_amount DECIMAL(12,2)",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS tax_override_rate DECIMAL(4,3)",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS tax_override_reason VARCHAR",
            "ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_flags TEXT"
        ]

        for sql in review_columns:
            try:
                conn.execute(sql)
                print(f"✅ {sql.split()[5]}")  # Extract column name
            except Exception as e:
                if "already exists" in str(e).lower():
                    print(f"⏭️  {sql.split()[5]} (already exists)")
                else:
                    print(f"❌ {sql.split()[5]}: {e}")

        print("\n🔍 Adding indexes...")
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_int_review_status ON asn_transactie(review_status)",
            "CREATE INDEX IF NOT EXISTS idx_int_review_priority ON asn_transactie(review_priority)",
            "CREATE INDEX IF NOT EXISTS idx_int_reviewed_at ON asn_transactie(reviewed_at)"
        ]

        for sql in indexes:
            try:
                conn.execute(sql)
                print(f"✅ {sql.split()[5]}")  # Extract index name
            except Exception as e:
                if "already exists" in str(e).lower():
                    print(f"⏭️  {sql.split()[5]} (already exists)")
                else:
                    print(f"❌ {sql.split()[5]}: {e}")

        print("\n🎯 Testing schema...")
        # Test if we can query the new columns
        result = conn.execute("SELECT review_status, review_priority FROM asn_transactie LIMIT 1").fetchone()
        print("✅ Schema fix successful!")

        print("\n📊 Next steps:")
        print("   1. Run: python start_dashboard.py")
        print("   2. Or: python manage_schema.py --validate")

        return True

    except Exception as e:
        print(f"❌ Schema fix failed: {e}")

        if "already open" in str(e) or "being used by another process" in str(e):
            print("\n🔧 Database is locked. Run first:")
            print("   python fix_database_lock.py")

        return False

if __name__ == "__main__":
    success = fix_schema()
    if not success:
        sys.exit(1)