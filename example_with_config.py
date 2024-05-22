"""
Example usage of the professional system with configuration management.
"""
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from config import get_config, setup_logging
from ingestion import TransactionIngestionManager, ASNParser, TransactionValidator
from categorization import RulesEngine


def main():
    """Demonstrate the system with configuration management."""
    
    # Setup logging based on config
    logger = setup_logging()
    logger.info("Starting finance ledger example with configuration management")
    
    # Get configuration
    config = get_config()
    
    # Show some config values
    print("Configuration Summary:")
    print(f"  Database path: {config.get_database_path()}")
    print(f"  Data directory: {config.get_data_directory()}")
    print(f"  Default VAT rate: {config.get_vat_rate()}")
    print(f"  Validation enabled: {config.get('validation.enabled')}")
    print()
    
    # Set up the ingestion manager
    manager = TransactionIngestionManager()
    
    # Register parsers based on config
    if config.is_parser_enabled('asn'):
        asn_parser = ASNParser()
        manager.register_parser(asn_parser)
        print("[OK] ASN parser registered")
    
    # Set up validator and categorization engine
    validator = TransactionValidator()
    categorizer = RulesEngine()
    
    # Find CSV files in configured data directory
    data_dir = config.get_data_directory()
    if not data_dir.exists():
        print(f"Data directory not found: {data_dir}")
        print("Please ensure CSV files are in the configured data directory.")
        return
    
    csv_files = list(data_dir.glob("*.csv"))
    if not csv_files:
        print("No CSV files found in data directory.")
        return
    
    # Process the most recent file
    latest_file = max(csv_files, key=lambda f: f.name)
    print(f"Processing file: {latest_file}")
    
    # Ingest the file
    result = manager.ingest_file(latest_file, bank_name="asn")
    
    if not result.success:
        print(f"Ingestion failed with errors: {result.errors}")
        logger.error(f"Ingestion failed: {result.errors}")
        return
    
    print(f"Successfully ingested {result.total_count} transactions")
    logger.info(f"Ingested {result.total_count} transactions from {latest_file}")
    
    # Validate the data if enabled
    if config.get('validation.enabled', True):
        enhanced_result, validation_results = validator.validate_ingestion_result(result)
        
        print("\nValidation Results:")
        for val_result in validation_results:
            status = "PASS" if val_result.passed else "WARN"
            print(f"  {status} {val_result.rule.name}: {val_result.message}")
        
        # Use enhanced result
        result = enhanced_result
    
    # Categorize transactions
    print("\nCategorizing transactions...")
    category_results = categorizer.categorize_batch(result.transactions)
    
    # Show categorization summary
    summary = categorizer.get_category_summary(category_results)
    print("\nCategorization Summary:")
    for category, data in sorted(summary.items()):
        confidence_pct = data['avg_confidence'] * 100
        vat_info = f" ({data['vat_deductible_count']} VAT deductible)" if data['vat_deductible_count'] > 0 else ""
        print(f"  {category}: {data['count']} transactions (avg confidence: {confidence_pct:.1f}%){vat_info}")
        
        if data['flags']:
            print(f"    Flags: {', '.join(data['flags'])}")
    
    # Show sample categorized transactions
    print(f"\nSample categorized transactions:")
    for i, (tx, cat_result) in enumerate(zip(result.transactions[:5], category_results[:5])):
        vat_info = f" (VAT deductible)" if cat_result.vat_deductible else ""
        print(f"{i+1}. {tx.booking_date.strftime('%Y-%m-%d')} | {tx.amount:>10.2f} | {cat_result.category}{vat_info}")
        print(f"   {tx.description[:60]}...")
    
    if len(result.transactions) > 5:
        print(f"... and {len(result.transactions) - 5} more transactions")
    
    # Calculate tax-relevant totals
    print("\nTax Summary:")
    vat_deductible_total = sum(
        tx.amount for tx, cat in zip(result.transactions, category_results) 
        if cat.vat_deductible and tx.amount < 0  # Only expenses
    )
    
    total_vat = abs(vat_deductible_total) * config.get_vat_rate()
    
    print(f"  Total deductible expenses: €{abs(vat_deductible_total):,.2f}")
    print(f"  Estimated VAT to reclaim: €{total_vat:,.2f}")
    
    logger.info("Processing completed successfully")


if __name__ == "__main__":
    main()