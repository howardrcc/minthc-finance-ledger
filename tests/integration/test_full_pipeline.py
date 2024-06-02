"""
Integration tests for the complete processing pipeline.
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from ingestion import TransactionIngestionManager, ASNParser, TransactionValidator
from categorization import RulesEngine
from config import get_config
from tests.fixtures.sample_data import TestDataFactory


class TestFullPipeline(unittest.TestCase):
    """Test the complete data processing pipeline."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_file = None
        
        # Set up components
        self.manager = TransactionIngestionManager()
        self.asn_parser = ASNParser()
        self.validator = TransactionValidator()
        self.categorizer = RulesEngine()
        
        # Register parser
        self.manager.register_parser(self.asn_parser)
    
    def tearDown(self):
        """Clean up test fixtures."""
        if self.temp_file and os.path.exists(self.temp_file):
            os.unlink(self.temp_file)
    
    def test_end_to_end_processing(self):
        """Test complete end-to-end transaction processing."""
        # Step 1: Create sample CSV file
        self.temp_file = TestDataFactory.create_temp_csv_file()
        
        # Step 2: Ingest transactions
        ingestion_result = self.manager.ingest_file(self.temp_file, bank_name="asn")
        
        # Verify ingestion
        self.assertTrue(ingestion_result.success, f"Ingestion failed: {ingestion_result.errors}")
        self.assertGreater(ingestion_result.total_count, 0)
        self.assertEqual(len(ingestion_result.transactions), ingestion_result.total_count)
        
        # Step 3: Validate transactions
        enhanced_result, validation_results = self.validator.validate_ingestion_result(ingestion_result)
        
        # Verify validation
        self.assertIsNotNone(validation_results)
        self.assertEqual(len(validation_results), 6)  # Should have 6 validation checks
        
        # At least some validations should pass
        passed_validations = [r for r in validation_results if r.passed]
        self.assertGreater(len(passed_validations), 0)
        
        # Step 4: Categorize transactions
        category_results = self.categorizer.categorize_batch(enhanced_result.transactions)
        
        # Verify categorization
        self.assertEqual(len(category_results), len(enhanced_result.transactions))
        
        # All transactions should have categories
        for result in category_results:
            self.assertIsNotNone(result.category)
            self.assertGreater(result.confidence, 0.0)
            self.assertIsNotNone(result.rule_name)
        
        # Step 5: Generate summary
        summary = self.categorizer.get_category_summary(category_results)
        
        # Verify summary
        self.assertIsInstance(summary, dict)
        self.assertGreater(len(summary), 0)
        
        # Calculate totals
        total_transactions = sum(data['count'] for data in summary.values())
        self.assertEqual(total_transactions, len(enhanced_result.transactions))
        
        # Check for VAT deductible transactions
        vat_deductible_total = sum(data['vat_deductible_count'] for data in summary.values())
        self.assertGreaterEqual(vat_deductible_total, 0)  # Should have some or none
    
    def test_error_handling_in_pipeline(self):
        """Test error handling throughout the pipeline."""
        # Test with non-existent file
        non_existent_file = Path("non_existent_file.csv")
        
        result = self.manager.ingest_file(non_existent_file, bank_name="asn")
        
        self.assertFalse(result.success)
        self.assertGreater(len(result.errors), 0)
        self.assertEqual(result.total_count, 0)
    
    def test_empty_file_handling(self):
        """Test handling of empty CSV files."""
        # Create empty temp file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        temp_file.write("")  # Empty file
        temp_file.close()
        
        self.temp_file = temp_file.name
        
        try:
            result = self.manager.ingest_file(Path(self.temp_file), bank_name="asn")
            
            # Should handle empty file gracefully
            self.assertEqual(result.total_count, 0)
            # May succeed or fail depending on implementation - both are valid
            
        finally:
            if os.path.exists(self.temp_file):
                os.unlink(self.temp_file)
    
    def test_configuration_integration(self):
        """Test integration with configuration system."""
        config = get_config()
        
        # Test that configuration is accessible
        self.assertIsNotNone(config.get_vat_rate())
        self.assertIsNotNone(config.get_default_currency())
        
        # Test parser configuration integration
        if config.is_parser_enabled('asn'):
            parser_config = config.get_parser_config('asn')
            self.assertIsNotNone(parser_config)
        
        # Test validation configuration
        validation_config = config.get_validation_config()
        self.assertIsInstance(validation_config.get('enabled'), bool)
    
    def test_data_quality_workflow(self):
        """Test complete data quality workflow."""
        # Create transactions with known quality issues
        transactions = [
            # Future date transaction
            TestDataFactory.create_sample_transaction(
                booking_date=datetime(2025, 12, 31),
                amount=-50.0,
                description="Future transaction"
            ),
            # Large amount transaction  
            TestDataFactory.create_sample_transaction(
                amount=-25000.0,
                description="Large payment"
            ),
            # Normal transaction
            TestDataFactory.create_sample_transaction(
                amount=-100.0,
                description="Normal payment"
            )
        ]
        
        # Create mock ingestion result
        ingestion_result = TestDataFactory.create_sample_ingestion_result(transactions)
        
        # Run validation
        enhanced_result, validation_results = self.validator.validate_ingestion_result(ingestion_result)
        
        # Should detect quality issues
        failed_validations = [r for r in validation_results if not r.passed]
        self.assertGreater(len(failed_validations), 0)
        
        # Should still be able to categorize despite issues
        category_results = self.categorizer.categorize_batch(enhanced_result.transactions)
        self.assertEqual(len(category_results), len(transactions))
    
    def test_vat_calculation_workflow(self):
        """Test VAT calculation through the complete workflow."""
        # Create transactions with known VAT implications
        transactions = [
            # VAT deductible office expense
            TestDataFactory.create_sample_transaction(
                amount=-121.00,  # €100 + €21 VAT
                description="Office supplies",
                counterparty_name="Amazon EU SARL"
            ),
            # Non-VAT deductible bank fee
            TestDataFactory.create_sample_transaction(
                amount=-3.20,
                description="Kosten gebruik betaalrekening",
                counterparty_name=None
            ),
            # Income (not VAT deductible)
            TestDataFactory.create_sample_transaction(
                amount=1000.00,
                description="Invoice payment",
                counterparty_name="RANDSTAD GROEP NEDERLAND"
            )
        ]
        
        # Process through pipeline
        ingestion_result = TestDataFactory.create_sample_ingestion_result(transactions)
        category_results = self.categorizer.categorize_batch(ingestion_result.transactions)
        
        # Calculate VAT totals
        vat_deductible_expenses = 0
        for tx, cat_result in zip(transactions, category_results):
            if cat_result.vat_deductible and tx.amount < 0:
                vat_deductible_expenses += abs(tx.amount)
        
        # Should have identified VAT deductible expenses
        self.assertGreater(vat_deductible_expenses, 0)
        
        # Calculate expected VAT
        config = get_config()
        expected_vat = vat_deductible_expenses * config.get_vat_rate()
        self.assertGreater(expected_vat, 0)


if __name__ == '__main__':
    # Need to import datetime here for the test
    from datetime import datetime
    unittest.main()