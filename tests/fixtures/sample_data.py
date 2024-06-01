"""
Test fixtures and sample data for testing.
"""
from datetime import datetime, date
from typing import List
import tempfile
import csv
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from ingestion.base import StandardTransaction, TransactionType, IngestionResult


class TestDataFactory:
    """Factory for creating test data."""
    
    @staticmethod
    def create_sample_transaction(
        booking_date: datetime = None,
        amount: float = -100.0,
        description: str = "Test transaction",
        counterparty_name: str = "Test Merchant",
        counterparty_account: str = "NL91ABNA0417164300"
    ) -> StandardTransaction:
        """Create a sample transaction."""
        return StandardTransaction(
            booking_date=booking_date or datetime(2024, 1, 15),
            amount=amount,
            description=description,
            counterparty_account=counterparty_account,
            counterparty_name=counterparty_name,
            transaction_type=TransactionType.DEBIT if amount < 0 else TransactionType.CREDIT,
            currency="EUR"
        )
    
    @staticmethod
    def create_sample_transactions() -> List[StandardTransaction]:
        """Create a list of sample transactions for testing."""
        return [
            # Bank fees
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 24),
                -3.20,
                "Kosten gebruik betaalrekening inclusief 1 betaalpas",
                None,
                None
            ),
            # Tax payment
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 16),
                -443.00,
                "Btw-aangifte B01 okt 23 t/m dec 23",
                "Belastingdienst",
                "NL86INGB0002445588"
            ),
            # Income
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 5),
                7363.00,
                "Paid invoices MIN420000060",
                "RANDSTAD GROEP NEDERLAND",
                "NL78ABNA0621628409"
            ),
            # Office costs
            TestDataFactory.create_sample_transaction(
                datetime(2024, 2, 23),
                -57.96,
                "404-3371831-1009116 AMZN MKTP NL",
                "Amazon EU SARL",
                "DE39202208000093113842"
            ),
            # Auto costs
            TestDataFactory.create_sample_transaction(
                datetime(2024, 2, 8),
                -4.84,
                "24F064084",
                "SHELL EV CHARGING SOLUTI",
                "NL14ABNA0243184255"
            ),
            # Insurance
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 13),
                1188.91,
                "Hyundai Auto Particulier. Polisnr: 3916546",
                "N.V. Schadeverz.-Mij. Bo",
                "NL29RABO0380208881"
            ),
            # Private transaction
            TestDataFactory.create_sample_transaction(
                datetime(2024, 2, 8),
                13000.00,
                "Transfer to personal account",
                "H.R.G. Ching Chung",
                "NL53ASNB8850718357"
            ),
            # Duplicate transaction (for testing)
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 24),
                -3.20,
                "Kosten gebruik betaalrekening inclusief 1 betaalpas",
                None,
                None
            ),
            # Future date (for validation testing)
            TestDataFactory.create_sample_transaction(
                datetime(2025, 12, 31),
                -50.00,
                "Future transaction",
                "Future Merchant",
                "NL91ABNA0417164300"
            ),
            # Large amount (for validation testing)
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 10),
                -25000.00,
                "Large payment",
                "Big Corporation",
                "NL91ABNA0417164300"
            )
        ]
    
    @staticmethod
    def create_sample_csv_content() -> str:
        """Create sample ASN CSV content."""
        content = []
        transactions = TestDataFactory.create_sample_transactions()[:5]  # First 5 for CSV
        
        for i, tx in enumerate(transactions):
            row = [
                tx.booking_date.strftime("%d-%m-%Y"),  # boekings_datum
                "NL97ASNB8831419706",  # rekening_nr_self
                tx.counterparty_account or "",  # rekening_nr
                tx.counterparty_name or "",  # naam_rekening
                "",  # adres
                "",  # postcode
                "",  # plaats
                "EUR",  # valuta_rekening
                "5000.00",  # saldo_voor_mutatie
                "EUR",  # valuta_mutatie
                str(tx.amount),  # bedrag
                tx.booking_date.strftime("%d-%m-%Y"),  # journaal_datum
                tx.booking_date.strftime("%d-%m-%Y"),  # valuta_datum
                "9806",  # transactie_code
                "IDE",  # transactie_afk
                str(1000 + i),  # transactie_volgnr
                "",  # betalingskenmerk
                tx.description,  # omschrijving
                "1",  # afschriftnr
                "Test Category"  # categorie_asn
            ]
            content.append(",".join(f'"{field}"' if "," in str(field) or '"' in str(field) else str(field) for field in row))
        
        return "\n".join(content)
    
    @staticmethod
    def create_temp_csv_file() -> Path:
        """Create a temporary CSV file with sample data."""
        content = TestDataFactory.create_sample_csv_content()
        
        # Create temp file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        temp_file.write(content)
        temp_file.close()
        
        return Path(temp_file.name)
    
    @staticmethod
    def create_sample_ingestion_result(transactions: List[StandardTransaction] = None) -> IngestionResult:
        """Create a sample ingestion result."""
        if transactions is None:
            transactions = TestDataFactory.create_sample_transactions()
        
        return IngestionResult(
            transactions=transactions,
            file_path=Path("test_file.csv"),
            ingested_at=datetime.now(),
            total_count=len(transactions),
            success=True,
            errors=[]
        )


# Specific test scenarios
class TestScenarios:
    """Predefined test scenarios."""
    
    @staticmethod
    def get_validation_test_transactions() -> List[StandardTransaction]:
        """Get transactions designed to trigger validation warnings."""
        return [
            # Future date
            TestDataFactory.create_sample_transaction(
                datetime(2025, 12, 31), -50.0, "Future transaction"
            ),
            # Zero amount
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 15), 0.0, "Zero amount transaction"
            ),
            # Missing description
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 15), -25.0, ""
            ),
            # Extreme amount
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 15), -50000.0, "Extreme amount transaction"
            )
        ]
    
    @staticmethod
    def get_categorization_test_transactions() -> List[StandardTransaction]:
        """Get transactions designed to test categorization rules."""
        return [
            # Should be categorized as 'bankkosten'
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 24), -3.20, "Kosten gebruik betaalrekening", None, None
            ),
            # Should be categorized as 'belasting' 
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 16), -443.00, "Btw-aangifte", "Belastingdienst", "NL86INGB0002445588"
            ),
            # Should be categorized as 'inkomsten'
            TestDataFactory.create_sample_transaction(
                datetime(2024, 1, 5), 7363.00, "Paid invoices", "RANDSTAD GROEP NEDERLAND", "NL78ABNA0621628409"
            ),
            # Should be categorized as 'kantoorkosten' (VAT deductible)
            TestDataFactory.create_sample_transaction(
                datetime(2024, 2, 23), -57.96, "AMZN MKTP NL", "Amazon EU SARL", "DE39202208000093113842"
            ),
            # Should be categorized as 'autokosten' (VAT deductible)
            TestDataFactory.create_sample_transaction(
                datetime(2024, 2, 8), -4.84, "Shell charging", "SHELL EV CHARGING", "NL14ABNA0243184255"
            )
        ]