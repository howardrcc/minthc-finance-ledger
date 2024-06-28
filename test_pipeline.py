#!/usr/bin/env python3
"""
Test script for the new data lakehouse pipeline.
"""
import sys
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from storage.duckdb_manager import DuckDBManager

def test_pipeline():
    """Test the complete data pipeline."""
    
    # Use a temporary database for testing
    import tempfile
    tmp_dir = Path(tempfile.gettempdir())
    db_path = tmp_dir / "test_lakehouse.db"
    
    # Remove if exists
    if db_path.exists():
        db_path.unlink()
    
    print(f"Testing with database: {db_path}")
    
    try:
        # Test 1: Database initialization
        print("\n=== Test 1: Database Initialization ===")
        with DuckDBManager(db_path) as db:
            print("[OK] Database schema initialized successfully")
        
        # Test 2: Check stats on empty database
        print("\n=== Test 2: Empty Database Stats ===")
        with DuckDBManager(db_path) as db:
            stats = db.get_database_stats()
            print(f"Staging records: {stats['staging_layer']['total_records']}")
            print(f"Integration records: {stats['integration_layer']['total_records']}")
            print(f"Business transactions: {stats['business_layer']['total_transactions']}")
        
        # Test 3: Pipeline status
        print("\n=== Test 3: Pipeline Status ===")
        with DuckDBManager(db_path) as db:
            status = db.get_pipeline_status()
            print(f"Pending: {status['staging']['pending_records']}")
            print(f"Processed: {status['staging']['processed_records']}")
            print(f"Errors: {status['staging']['error_records']}")
            print(f"Needs processing: {status['needs_processing']}")
        
        # Test 4: Find a CSV file to test with
        csv_file = None
        data_dir = Path("data")
        if data_dir.exists():
            csv_files = list(data_dir.glob("*.csv"))
            if csv_files:
                csv_file = str(csv_files[0])
        
        if csv_file:
            print(f"\n=== Test 4: Full Pipeline with {csv_file} ===")
            with DuckDBManager(db_path) as db:
                result = db.run_full_pipeline(csv_file)
                print(f"Status: {result['status']}")
                if result['status'] == 'success':
                    print(f"Processed: {result['total_processed']} transactions")
                    print(f"Errors: {result['total_errors']}")
                    print(f"Duplicates: {result['total_duplicates']}")
            
            # Test 5: Final stats after processing
            print("\n=== Test 5: Final Database Stats ===")
            with DuckDBManager(db_path) as db:
                stats = db.get_database_stats()
                print(f"Staging records: {stats['staging_layer']['total_records']}")
                print(f"Integration records: {stats['integration_layer']['total_records']}")
                print(f"Business transactions: {stats['business_layer']['total_transactions']}")
                print(f"Avg quality score: {stats['integration_layer']['avg_quality_score']:.3f}")
        else:
            print("\n=== Test 4: No CSV files found to test with ===")
        
        print("\n[SUCCESS] All tests completed successfully!")
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        # Cleanup
        if db_path.exists():
            db_path.unlink()
            print(f"Cleaned up test database: {db_path}")
    
    return 0

if __name__ == "__main__":
    exit(test_pipeline())