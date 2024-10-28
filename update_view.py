#!/usr/bin/env python3
"""
Update the tax_reporting view with the new calculation logic
Run this after stopping the backend server
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'src'))

from storage.duckdb_manager import DuckDBManager

def update_view():
    db = DuckDBManager()
    conn = db.connect()

    # Read and execute the view SQL
    view_sql = Path('sql/views/tax_reporting.sql').read_text()
    conn.execute(view_sql)

    print("✓ tax_reporting view updated successfully")
    print("✓ Tax amounts will now be calculated for all transactions with vat_rate")

    # Verify the update
    result = conn.execute("SELECT COUNT(*) as count, SUM(final_tax_amount) as total_tax FROM vw_tax_reporting WHERE final_tax_amount > 0").fetchone()
    print(f"✓ Verified: {result[0]} transactions with tax amounts totaling €{result[1]:.2f}")

if __name__ == '__main__':
    update_view()
