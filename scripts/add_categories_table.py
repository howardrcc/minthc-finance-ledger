#!/usr/bin/env python3
"""
Migration script to add the categories table to the database
Run this script to create the categories table with default categories
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from storage.duckdb_manager import DuckDBManager

def run_migration():
    """Create categories table and populate with defaults"""
    db = DuckDBManager()
    conn = db.connect()

    print("Creating categories table...")

    # Create sequence
    conn.execute("CREATE SEQUENCE IF NOT EXISTS seq_category_id START 1")

    # Create table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE,
            description VARCHAR(500),
            color VARCHAR(7),
            icon VARCHAR(50),
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by VARCHAR(100)
        )
    """)

    print("✓ Categories table created")

    # Check if we need to insert default categories
    count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]

    if count == 0:
        print("\nInserting default categories...")

        default_categories = [
            ('Income', 'Revenue and income transactions', '#52c41a'),
            ('Expense', 'General expenses', '#ff4d4f'),
            ('Office Supplies', 'Office materials and supplies', '#1890ff'),
            ('Travel', 'Travel and transportation costs', '#722ed1'),
            ('Meals & Entertainment', 'Business meals and entertainment', '#fa8c16'),
            ('Software & Subscriptions', 'Software licenses and subscriptions', '#13c2c2'),
            ('Professional Services', 'Consultants and professional services', '#eb2f96'),
            ('Rent & Utilities', 'Rent, electricity, water, internet', '#faad14'),
            ('Equipment', 'Equipment and machinery', '#2f54eb'),
            ('Insurance', 'Insurance premiums', '#fa541c'),
            ('Marketing & Advertising', 'Marketing and advertising expenses', '#a0d911'),
            ('Bank Fees', 'Bank charges and fees', '#f5222d'),
            ('Taxes', 'Tax payments', '#8c8c8c'),
            ('Other', 'Uncategorized transactions', '#d9d9d9'),
        ]

        for name, description, color in default_categories:
            next_id = conn.execute("SELECT nextval('seq_category_id')").fetchone()[0]
            conn.execute("""
                INSERT INTO categories (id, name, description, color, is_active, created_by)
                VALUES (?, ?, ?, ?, TRUE, 'system')
            """, [next_id, name, description, color])
            print(f"  ✓ Added: {name}")

        print(f"\n✓ Inserted {len(default_categories)} default categories")
    else:
        print(f"\n✓ Categories table already has {count} entries, skipping defaults")

    # Create indexes
    print("\nCreating indexes...")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_categories_active ON categories(is_active)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_categories_name ON categories(name)")
    print("✓ Indexes created")

    # Show final state
    final_count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    active_count = conn.execute("SELECT COUNT(*) FROM categories WHERE is_active = TRUE").fetchone()[0]

    print(f"\n{'='*50}")
    print("Migration completed successfully!")
    print(f"{'='*50}")
    print(f"Total categories: {final_count}")
    print(f"Active categories: {active_count}")
    print("\nYou can now manage categories in the Rules page of the frontend.")

if __name__ == '__main__':
    try:
        run_migration()
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        sys.exit(1)
