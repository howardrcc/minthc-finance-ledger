#!/usr/bin/env python3
"""
Script to add/update emojis for categories
Updates all default categories with appropriate emoji icons
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from storage.duckdb_manager import DuckDBManager

def update_emojis():
    """Add emojis to categories"""
    db = DuckDBManager()
    conn = db.connect()

    # Map categories to suitable emojis
    category_emojis = {
        'Income': '💰',
        'Expense': '💸',
        'Office Supplies': '📎',
        'Travel': '✈️',
        'Meals & Entertainment': '🍽️',
        'Software & Subscriptions': '💻',
        'Professional Services': '👔',
        'Rent & Utilities': '🏠',
        'Equipment': '🔧',
        'Insurance': '🛡️',
        'Marketing & Advertising': '📢',
        'Bank Fees': '🏦',
        'Taxes': '📊',
        'Other': '📁'
    }

    print("Updating categories with emojis...\n")

    for name, emoji in category_emojis.items():
        conn.execute("""
            UPDATE categories
            SET icon = ?, updated_at = CURRENT_TIMESTAMP
            WHERE name = ?
        """, [emoji, name])
        print(f"✓ {emoji}  {name}")

    print(f"\n✅ Updated {len(category_emojis)} categories with emojis")

    # Verify the changes
    print("\n" + "="*50)
    print("Current categories with emojis:")
    print("="*50)

    categories = conn.execute("""
        SELECT name, icon, color
        FROM categories
        WHERE is_active = TRUE
        ORDER BY name
    """).fetchall()

    for name, icon, color in categories:
        icon_display = icon if icon else "  "
        print(f"{icon_display}  {name:30} {color}")

if __name__ == '__main__':
    try:
        update_emojis()
    except Exception as e:
        print(f"✗ Failed to update emojis: {e}")
        sys.exit(1)
