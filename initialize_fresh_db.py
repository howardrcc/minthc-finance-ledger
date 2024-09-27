#!/usr/bin/env python3
"""
Fresh Database Initialization Script
Completely rebuilds the database with all tables, views, and sample data
"""
import sys
import os
import subprocess
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def initialize_fresh_database():
    """Initialize a completely fresh database with all components."""
    print("FINANCE LEDGER - FRESH DATABASE INITIALIZATION")
    print("=" * 60)

    try:
        from storage.duckdb_manager import DuckDBManager

        print("Creating fresh database connection...")
        db = DuckDBManager()
        conn = db.connect()
        print("Fresh database created successfully!")

        # Step 1: Initialize core schema (tables, sequences, etc.)
        print("\n1. Initializing core schema...")

        # Only initialize the basic schema without views first
        db.sql_manager.create_schema(conn)
        print("Core tables and sequences created!")

        # Step 2: Create tax overrides tables
        print("\n2. Creating tax override tables...")

        # Tax overrides table (with IF NOT EXISTS protection)
        try:
            conn.execute("""
                CREATE TABLE tax_overrides (
                    id INTEGER PRIMARY KEY,
                    transaction_id INTEGER,
                    override_amount DECIMAL(10,2),
                    override_rate DECIMAL(5,4),
                    override_reason VARCHAR(500),
                    created_by VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(transaction_id)
                )
            """)
        except Exception as e:
            if "already exists" not in str(e).lower():
                raise e

        # Tax override log table
        try:
            conn.execute("""
                CREATE TABLE tax_override_log (
                    id INTEGER PRIMARY KEY,
                    transaction_id INTEGER,
                    old_amount DECIMAL(10,2),
                    new_amount DECIMAL(10,2),
                    old_rate DECIMAL(5,4),
                    new_rate DECIMAL(5,4),
                    changed_by VARCHAR(100),
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    change_reason VARCHAR(500)
                )
            """)
        except Exception as e:
            if "already exists" not in str(e).lower():
                raise e

        # Create indexes
        try:
            conn.execute("CREATE INDEX idx_tax_overrides_transaction_id ON tax_overrides(transaction_id)")
        except Exception:
            pass  # Index might already exist

        try:
            conn.execute("CREATE INDEX idx_tax_override_log_transaction_id ON tax_override_log(transaction_id)")
        except Exception:
            pass  # Index might already exist

        print("Tax override tables created!")

        # Step 3: Create comprehensive reporting views
        print("\n3. Creating comprehensive reporting views...")

        # Main tax reporting view
        conn.execute("""
            CREATE OR REPLACE VIEW vw_tax_reporting AS
            SELECT
                t.id,
                t.boekings_datum,
                t.naam_rekening,
                t.omschrijving,
                t.bedrag,
                t.category,
                t.confidence,
                t.review_status,
                t.review_priority,
                t.review_flags,
                t.vat_deductible,
                t.vat_rate,

                -- Calculated tax (from business rules)
                CASE
                    WHEN t.vat_deductible THEN ABS(t.bedrag) * COALESCE(t.vat_rate, 0.21)
                    ELSE 0
                END as calculated_tax_amount,
                COALESCE(t.vat_rate, 0.21) as calculated_tax_rate,

                -- Manual overrides (if any)
                o.override_amount as manual_tax_amount,
                o.override_rate as manual_tax_rate,
                o.override_reason,
                o.created_by as override_by,
                o.created_at as override_date,

                -- Final tax amounts (manual takes precedence)
                COALESCE(o.override_amount,
                    CASE WHEN t.vat_deductible THEN ABS(t.bedrag) * COALESCE(t.vat_rate, 0.21) ELSE 0 END
                ) as final_tax_amount,
                COALESCE(o.override_rate, COALESCE(t.vat_rate, 0.21)) as final_tax_rate,

                -- Status indicators
                CASE WHEN o.id IS NOT NULL THEN 'manual_override' ELSE 'calculated' END as tax_source,

                -- Financial period identifiers for filtering
                EXTRACT(year FROM t.boekings_datum) as tax_year,
                EXTRACT(quarter FROM t.boekings_datum) as tax_quarter,
                EXTRACT(month FROM t.boekings_datum) as tax_month,
                CONCAT(EXTRACT(year FROM t.boekings_datum), '-Q', EXTRACT(quarter FROM t.boekings_datum)) as tax_period

            FROM asn_transactie t
            LEFT JOIN tax_overrides o ON t.id = o.transaction_id
            WHERE t.is_current = TRUE
        """)

        # Tax summary view
        conn.execute("""
            CREATE OR REPLACE VIEW vw_tax_summary AS
            SELECT
                tax_year,
                tax_quarter,
                tax_period,

                -- Transaction counts
                COUNT(*) as transaction_count,
                COUNT(CASE WHEN tax_source = 'manual_override' THEN 1 END) as override_count,
                COUNT(CASE WHEN review_status = 'pending' THEN 1 END) as pending_review_count,

                -- Tax amounts
                SUM(final_tax_amount) as total_tax,
                SUM(CASE WHEN tax_source = 'manual_override' THEN final_tax_amount ELSE 0 END) as manual_tax,
                SUM(CASE WHEN tax_source = 'calculated' THEN final_tax_amount ELSE 0 END) as calculated_tax,

                -- Transaction amounts
                SUM(ABS(bedrag)) as total_transaction_amount,
                SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as total_income,
                SUM(CASE WHEN bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as total_expenses,

                -- Effective tax rates
                CASE
                    WHEN SUM(ABS(bedrag)) > 0
                    THEN SUM(final_tax_amount) / SUM(ABS(bedrag)) * 100
                    ELSE 0
                END as effective_tax_rate_percent,

                -- Quality metrics
                AVG(confidence) as avg_confidence,
                COUNT(CASE WHEN confidence < 0.7 THEN 1 END) as low_confidence_count

            FROM vw_tax_reporting
            GROUP BY tax_year, tax_quarter, tax_period
            ORDER BY tax_year DESC, tax_quarter DESC
        """)

        # Enhanced review queue view
        conn.execute("""
            CREATE OR REPLACE VIEW vw_review_queue_enhanced AS
            SELECT
                tr.*,

                -- Days in queue calculation
                DATE_DIFF('day', tr.boekings_datum, CURRENT_TIMESTAMP) as days_in_queue,

                -- Risk assessment
                CASE
                    WHEN ABS(tr.bedrag) > 5000 THEN 'HIGH'
                    WHEN tr.confidence < 0.7 THEN 'MEDIUM'
                    WHEN tr.review_flags IS NOT NULL AND tr.review_flags != '' THEN 'MEDIUM'
                    WHEN tr.review_priority <= 2 THEN 'HIGH'
                    ELSE 'LOW'
                END as risk_level,

                -- Urgency score for sorting (lower = more urgent)
                (COALESCE(tr.review_priority, 5) * 10) +
                CASE
                    WHEN ABS(tr.bedrag) > 5000 THEN 0
                    WHEN ABS(tr.bedrag) > 1000 THEN 5
                    ELSE 10
                END +
                CASE
                    WHEN tr.confidence < 0.5 THEN 0
                    WHEN tr.confidence < 0.7 THEN 5
                    ELSE 10
                END as urgency_score

            FROM vw_tax_reporting tr
            WHERE tr.review_status IN ('pending', 'flagged', 'reviewing')
            ORDER BY urgency_score ASC, days_in_queue DESC, ABS(tr.bedrag) DESC
        """)

        print("Reporting views created!")

        # Step 4: Load existing data if available
        print("\n4. Loading existing transaction data...")
        import glob
        csv_files = glob.glob("data/transactie-historie*.csv")

        if csv_files:
            print(f"Found {len(csv_files)} CSV files to load...")
            total_loaded = 0

            for csv_file in csv_files:
                try:
                    print(f"Loading: {csv_file}")
                    result = db.run_full_pipeline(csv_file)

                    if result['status'] == 'success':
                        loaded = result.get('total_processed', 0)
                        total_loaded += loaded
                        print(f"  Loaded {loaded} transactions")
                    else:
                        print(f"  Error: {result.get('error', 'Unknown error')}")

                except Exception as e:
                    print(f"  Error loading {csv_file}: {e}")

            print(f"Total transactions loaded: {total_loaded}")
        else:
            print("No CSV files found in data/ directory")

        # Step 5: Verify everything works
        print("\n5. Verifying database integrity...")

        # Check tables
        tables = conn.execute("SHOW TABLES").df()
        print(f"Tables created: {len(tables)}")

        # Check views
        views = tables[tables['name'].str.startswith('vw_')]
        print(f"Views created: {len(views)}")

        # Check data
        try:
            tx_count = conn.execute("SELECT COUNT(*) FROM asn_transactie WHERE is_current = TRUE").fetchone()[0]
            print(f"Current transactions: {tx_count}")

            # Test the main reporting view
            test_result = conn.execute("SELECT COUNT(*) FROM vw_tax_reporting").fetchone()[0]
            print(f"Tax reporting view records: {test_result}")

        except Exception as e:
            print(f"Warning during verification: {e}")

        print("\n" + "=" * 60)
        print("DATABASE INITIALIZATION COMPLETE!")
        print("=" * 60)
        print("Ready for Enhanced API startup!")

        return True

    except Exception as e:
        print(f"Error during initialization: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = initialize_fresh_database()
    if not success:
        sys.exit(1)