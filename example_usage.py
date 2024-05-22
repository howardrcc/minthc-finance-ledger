"""
Example usage of the professional ingestion system.
"""
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from ingestion import TransactionIngestionManager, ASNParser, TransactionValidator


def main():
    """Demonstrate the ingestion system."""
    
    # Set up the ingestion manager
    manager = TransactionIngestionManager()
    
    # Register the ASN parser
    asn_parser = ASNParser()
    manager.register_parser(asn_parser)
    
    # Set up validator
    validator = TransactionValidator()
    
    # Example: Process a file from the data directory
    data_dir = Path("data")
    if not data_dir.exists():
        print("Data directory not found. Please ensure CSV files are in the 'data' directory.")
        return
    
    # Find CSV files
    csv_files = list(data_dir.glob("*.csv"))
    if not csv_files:
        print("No CSV files found in data directory.")
        return
    
    # Process the most recent file (based on filename)
    latest_file = max(csv_files, key=lambda f: f.name)
    print(f"Processing file: {latest_file}")
    
    # Ingest the file
    result = manager.ingest_file(latest_file, bank_name="asn")
    
    if not result.success:
        print(f"Ingestion failed with errors: {result.errors}")
        return
    
    print(f"Successfully ingested {result.total_count} transactions")
    
    # Validate the data
    enhanced_result, validation_results = validator.validate_ingestion_result(result)
    
    # Print validation summary
    print("\nValidation Results:")
    for val_result in validation_results:
        status = "PASS" if val_result.passed else "WARN"
        print(f"{status} {val_result.rule.name}: {val_result.message}")
    
    # Show sample transactions
    print(f"\nSample transactions:")
    for i, tx in enumerate(result.transactions[:5]):  # Show first 5
        print(f"{i+1}. {tx.booking_date.strftime('%Y-%m-%d')} | {tx.amount:>10.2f} | {tx.description[:50]}")
    
    if len(result.transactions) > 5:
        print(f"... and {len(result.transactions) - 5} more transactions")


if __name__ == "__main__":
    main()