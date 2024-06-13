"""
ASN Bank specific transaction parser.
"""
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd
from .base import BankParser, StandardTransaction, TransactionType


class ASNParser(BankParser):
    """Parser for ASN Bank transaction CSV files."""
    
    def __init__(self, encoding: str = 'utf-8'):
        super().__init__(encoding)
        self.column_names = [
            'boekings_datum',      # 0: Booking date
            'rekening_nr_self',    # 1: Own account number  
            'rekening_nr',         # 2: Counterparty account
            'naam_rekening',       # 3: Counterparty name
            'adres',              # 4: Address
            'postcode',           # 5: Postal code
            'plaats',             # 6: City
            'valuta_rekening',    # 7: Account currency
            'saldo_voor_mutatie', # 8: Balance before transaction
            'valuta_mutatie',     # 9: Transaction currency
            'bedrag',             # 10: Amount
            'journaal_datum',     # 11: Journal date
            'valuta_datum',       # 12: Value date
            'transactie_code',    # 13: Transaction code
            'transactie_afk',     # 14: Transaction abbreviation
            'transactie_volgnr',  # 15: Transaction sequence number
            'betalingskenmerk',   # 16: Payment reference
            'omschrijving',       # 17: Description
            'afschriftnr',        # 18: Statement number
            'categorie_asn'       # 19: ASN category
        ]
    
    @property
    def bank_name(self) -> str:
        return "ASN"
    
    @property
    def expected_columns(self) -> List[str]:
        """For ASN files without headers, we don't check column names."""
        return self.column_names
    
    def parse_file(self, file_path) -> 'IngestionResult':
        """Override to handle CSV files without headers."""
        from .base import IngestionResult
        
        try:
            # Read CSV without headers and assign our column names
            df = pd.read_csv(file_path, header=None, names=self.column_names, encoding=self.encoding)
            
            transactions = []
            parse_errors = []
            
            for idx, row in df.iterrows():
                try:
                    transaction = self.parse_row(row.to_dict())
                    transactions.append(transaction)
                except Exception as e:
                    parse_errors.append(f"Row {idx}: {str(e)}")
            
            return IngestionResult(
                transactions=transactions,
                file_path=file_path,
                ingested_at=datetime.now(),
                total_count=len(transactions),
                success=len(parse_errors) == 0,
                errors=parse_errors
            )
            
        except Exception as e:
            return IngestionResult(
                transactions=[],
                file_path=file_path,
                ingested_at=datetime.now(),
                total_count=0,
                success=False,
                errors=[f"File parsing failed: {str(e)}"]
            )
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse ASN date format."""
        try:
            # ASN format is DD-MM-YYYY  
            return datetime.strptime(date_str, '%d-%m-%Y')
        except ValueError:
            # Try alternative formats if needed
            try:
                return datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                raise ValueError(f"Unable to parse date: {date_str}")
    
    def _parse_amount(self, amount_str: str) -> float:
        """Parse ASN amount format."""
        if pd.isna(amount_str) or amount_str == '':
            return 0.0
        
        # Handle string amounts with potential decimal separators
        if isinstance(amount_str, str):
            # Replace comma with dot for decimal separator if needed
            amount_str = amount_str.replace(',', '.')
        
        return float(amount_str)
    
    def _determine_transaction_type(self, amount: float) -> TransactionType:
        """Determine if transaction is debit or credit based on amount."""
        return TransactionType.DEBIT if amount < 0 else TransactionType.CREDIT
    
    def parse_row(self, row: Dict[str, Any]) -> StandardTransaction:
        """Parse a single ASN transaction row."""
        try:
            booking_date = self._parse_date(str(row['boekings_datum']))
            amount = self._parse_amount(row['bedrag'])
            
            # Clean up description and counterparty name
            description = str(row.get('omschrijving', '')).strip().strip("'\"")
            counterparty_name = str(row.get('naam_rekening', '')).strip().strip("'\"")
            counterparty_account = str(row.get('rekening_nr', '')).strip() if row.get('rekening_nr') else None
            
            # Handle NULL/empty counterparty account
            if counterparty_account == 'NULL' or counterparty_account == '' or pd.isna(counterparty_account):
                counterparty_account = None
            
            # Parse balance after transaction (saldo_voor_mutatie is balance before, not after)
            balance_before = None
            if 'saldo_voor_mutatie' in row and row['saldo_voor_mutatie'] is not None:
                try:
                    balance_before = self._parse_amount(row['saldo_voor_mutatie'])
                except (ValueError, TypeError):
                    pass
            
            # Calculate balance after transaction
            balance_after = balance_before + amount if balance_before is not None else None
            
            # Build payment reference
            reference = str(row.get('betalingskenmerk', '')).strip().strip("'\"") if row.get('betalingskenmerk') else None
            if reference == '' or reference == 'NULL' or pd.isna(reference):
                reference = None
            
            return StandardTransaction(
                booking_date=booking_date,
                amount=amount,
                description=description,
                counterparty_account=counterparty_account,
                counterparty_name=counterparty_name if counterparty_name and counterparty_name != 'NULL' else None,
                transaction_type=self._determine_transaction_type(amount),
                reference=reference,
                balance_after=balance_after,
                currency=str(row.get('valuta_rekening', 'EUR')),
                raw_data=row  # Keep original data for debugging
            )
            
        except Exception as e:
            raise ValueError(f"Failed to parse ASN transaction row: {str(e)}")


# Alternative parser for files with proper column names
class ASNNamedColumnsParser(BankParser):
    """Parser for ASN files that have proper column names."""
    
    @property
    def bank_name(self) -> str:
        return "ASN_NAMED"
    
    @property
    def expected_columns(self) -> List[str]:
        return [
            'boekings_datum',
            'rekening_nr_self', 
            'rekening_nr',
            'naam_rekening',
            'bedrag',
            'omschrijving'
        ]
    
    def parse_row(self, row: Dict[str, Any]) -> StandardTransaction:
        """Parse a single row with named columns."""
        try:
            booking_date = datetime.strptime(str(row['boekings_datum']), '%Y-%m-%d')
            amount = float(row['bedrag'])
            
            return StandardTransaction(
                booking_date=booking_date,
                amount=amount,
                description=str(row.get('omschrijving', '')),
                counterparty_account=row.get('rekening_nr'),
                counterparty_name=row.get('naam_rekening'),
                transaction_type=TransactionType.DEBIT if amount < 0 else TransactionType.CREDIT,
                raw_data=row
            )
            
        except Exception as e:
            raise ValueError(f"Failed to parse ASN named column row: {str(e)}")