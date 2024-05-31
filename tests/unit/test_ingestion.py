"""
Unit tests for the ingestion module.
"""
import unittest
import tempfile
import os
from datetime import datetime
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from ingestion.base import StandardTransaction, TransactionType, TransactionIngestionManager
from ingestion.asn_parser import ASNParser
from ingestion.validators import TransactionValidator
from tests.fixtures.sample_data import TestDataFactory, TestScenarios


class TestStandardTransaction(unittest.TestCase):
    """Test the StandardTransaction dataclass."""
    
    def test_create_transaction(self):
        """Test creating a standard transaction."""
        tx = TestDataFactory.create_sample_transaction()
        
        self.assertEqual(tx.amount, -100.0)
        self.assertEqual(tx.description, "Test transaction")
        self.assertEqual(tx.counterparty_name, "Test Merchant")
        self.assertEqual(tx.transaction_type, TransactionType.DEBIT)
        self.assertEqual(tx.currency, "EUR")
    
    def test_transaction_type_debit(self):
        """Test debit transaction type."""
        tx = TestDataFactory.create_sample_transaction(amount=-50.0)
        self.assertEqual(tx.transaction_type, TransactionType.DEBIT)
    
    def test_transaction_type_credit(self):
        """Test credit transaction type."""
        tx = TestDataFactory.create_sample_transaction(amount=50.0)
        self.assertEqual(tx.transaction_type, TransactionType.CREDIT)


class TestASNParser(unittest.TestCase):
    """Test the ASN bank parser."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.parser = ASNParser()
        self.temp_file = None
    
    def tearDown(self):
        """Clean up test fixtures."""
        if self.temp_file and os.path.exists(self.temp_file):
            os.unlink(self.temp_file)
    
    def test_parser_properties(self):
        """Test parser basic properties."""
        self.assertEqual(self.parser.bank_name, "ASN")
        self.assertTrue(len(self.parser.expected_columns) > 0)
        self.assertIn('boekings_datum', self.parser.expected_columns)
        self.assertIn('bedrag', self.parser.expected_columns)
    
    def test_date_parsing(self):
        """Test date parsing functionality."""
        # Test DD-MM-YYYY format (ASN format)
        date1 = self.parser._parse_date("15-01-2024")
        self.assertEqual(date1, datetime(2024, 1, 15))
        
        # Test fallback to YYYY-MM-DD
        date2 = self.parser._parse_date("2024-01-15")
        self.assertEqual(date2, datetime(2024, 1, 15))
    
    def test_amount_parsing(self):
        """Test amount parsing functionality."""
        self.assertEqual(self.parser._parse_amount("100.50"), 100.50)
        self.assertEqual(self.parser._parse_amount("-50.25"), -50.25)
        self.assertEqual(self.parser._parse_amount("0"), 0.0)
        self.assertEqual(self.parser._parse_amount(""), 0.0)
    
    def test_parse_sample_csv(self):
        """Test parsing a sample CSV file."""
        # Create temporary CSV file
        self.temp_file = TestDataFactory.create_temp_csv_file()
        
        # Parse the file
        result = self.parser.parse_file(self.temp_file)
        
        # Verify results
        self.assertTrue(result.success)
        self.assertGreater(result.total_count, 0)
        self.assertEqual(len(result.transactions), result.total_count)
        
        # Check first transaction
        first_tx = result.transactions[0]
        self.assertIsInstance(first_tx, StandardTransaction)
        self.assertIsNotNone(first_tx.booking_date)
        self.assertIsNotNone(first_tx.amount)
        self.assertIsNotNone(first_tx.description)
    
    def test_parse_row(self):
        """Test parsing individual transaction row."""
        sample_row = {
            'boekings_datum': '15-01-2024',
            'rekening_nr_self': 'NL97ASNB8831419706',
            'rekening_nr': 'NL86INGB0002445588',
            'naam_rekening': 'Test Merchant',
            'adres': '',
            'postcode': '',
            'plaats': '',
            'valuta_rekening': 'EUR',
            'saldo_voor_mutatie': '5000.00',
            'valuta_mutatie': 'EUR',
            'bedrag': '-100.50',
            'journaal_datum': '15-01-2024',
            'valuta_datum': '15-01-2024',
            'transactie_code': '9806',
            'transactie_afk': 'IDE',
            'transactie_volgnr': '12345',
            'betalingskenmerk': 'REF123',
            'omschrijving': 'Test transaction',
            'afschriftnr': '1',
            'categorie_asn': 'Test Category'
        }
        
        tx = self.parser.parse_row(sample_row)
        
        self.assertEqual(tx.booking_date, datetime(2024, 1, 15))
        self.assertEqual(tx.amount, -100.50)
        self.assertEqual(tx.description, 'Test transaction')
        self.assertEqual(tx.counterparty_name, 'Test Merchant')
        self.assertEqual(tx.counterparty_account, 'NL86INGB0002445588')
        self.assertEqual(tx.reference, 'REF123')
        self.assertEqual(tx.transaction_type, TransactionType.DEBIT)


class TestTransactionValidator(unittest.TestCase):
    """Test the transaction validator."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.validator = TransactionValidator()
    
    def test_validate_future_dates(self):
        """Test future date validation."""
        transactions = TestScenarios.get_validation_test_transactions()
        
        result = self.validator.validate_future_dates(transactions)
        
        self.assertFalse(result.passed)  # Should fail due to future date
        self.assertIn("future dates", result.message.lower())
        self.assertGreater(len(result.affected_transactions), 0)
    
    def test_validate_zero_amounts(self):
        """Test zero amount validation."""
        transactions = TestScenarios.get_validation_test_transactions()
        
        result = self.validator.validate_zero_amounts(transactions)
        
        self.assertFalse(result.passed)  # Should fail due to zero amount
        self.assertIn("zero amounts", result.message.lower())
    
    def test_validate_missing_descriptions(self):
        """Test missing description validation."""
        transactions = TestScenarios.get_validation_test_transactions()
        
        result = self.validator.validate_missing_descriptions(transactions)
        
        self.assertFalse(result.passed)  # Should fail due to empty description
        self.assertIn("without descriptions", result.message.lower())
    
    def test_validate_extreme_amounts(self):
        """Test extreme amount validation."""
        transactions = TestScenarios.get_validation_test_transactions()
        
        result = self.validator.validate_extreme_amounts(transactions)
        
        self.assertFalse(result.passed)  # Should fail due to extreme amount
        self.assertIn("extreme amounts", result.message.lower())
    
    def test_validate_all_clean_transactions(self):
        """Test validation with clean transactions."""
        transactions = TestDataFactory.create_sample_transactions()[:3]  # First 3, no problematic ones
        
        results = self.validator.validate_all(transactions)
        
        # Most validations should pass with clean data
        passed_count = sum(1 for r in results if r.passed)
        self.assertGreater(passed_count, 0)
    
    def test_validate_ingestion_result(self):
        """Test validation of complete ingestion result."""
        transactions = TestDataFactory.create_sample_transactions()
        ingestion_result = TestDataFactory.create_sample_ingestion_result(transactions)
        
        enhanced_result, validation_results = self.validator.validate_ingestion_result(ingestion_result)
        
        self.assertIsNotNone(enhanced_result)
        self.assertIsNotNone(validation_results)
        self.assertEqual(len(validation_results), 6)  # Should have 6 validation checks


class TestTransactionIngestionManager(unittest.TestCase):
    """Test the transaction ingestion manager."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.manager = TransactionIngestionManager()
        self.asn_parser = ASNParser()
        self.temp_file = None
    
    def tearDown(self):
        """Clean up test fixtures."""
        if self.temp_file and os.path.exists(self.temp_file):
            os.unlink(self.temp_file)
    
    def test_register_parser(self):
        """Test registering a parser."""
        self.manager.register_parser(self.asn_parser)
        
        parser = self.manager.get_parser("asn")
        self.assertIsNotNone(parser)
        self.assertEqual(parser.bank_name, "ASN")
    
    def test_ingest_file_with_known_bank(self):
        """Test ingesting a file with known bank type."""
        self.manager.register_parser(self.asn_parser)
        self.temp_file = TestDataFactory.create_temp_csv_file()
        
        result = self.manager.ingest_file(self.temp_file, bank_name="asn")
        
        self.assertTrue(result.success)
        self.assertGreater(result.total_count, 0)
        self.assertEqual(len(result.errors), 0)
    
    def test_ingest_file_unknown_bank(self):
        """Test ingesting a file with unknown bank type."""
        self.temp_file = TestDataFactory.create_temp_csv_file()
        
        result = self.manager.ingest_file(self.temp_file, bank_name="unknown_bank")
        
        self.assertFalse(result.success)
        self.assertEqual(result.total_count, 0)
        self.assertGreater(len(result.errors), 0)


if __name__ == '__main__':
    unittest.main()