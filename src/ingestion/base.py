"""
Base classes for bank transaction data ingestion.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator
import pandas as pd
from enum import Enum


class TransactionType(Enum):
    """Transaction type classification."""
    DEBIT = "debit"
    CREDIT = "credit"


@dataclass
class StandardTransaction:
    """Standardized transaction format that all parsers should output."""
    booking_date: datetime
    amount: float
    description: str
    counterparty_account: Optional[str] = None
    counterparty_name: Optional[str] = None
    transaction_type: Optional[TransactionType] = None
    reference: Optional[str] = None
    balance_after: Optional[float] = None
    currency: str = "EUR"
    raw_data: Optional[Dict[str, Any]] = None  # Keep original data for debugging


@dataclass
class IngestionResult:
    """Result of an ingestion operation."""
    transactions: List[StandardTransaction]
    file_path: Path
    ingested_at: datetime
    total_count: int
    success: bool
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        self.total_count = len(self.transactions)


class BankParser(ABC):
    """Abstract base class for bank-specific CSV parsers."""
    
    def __init__(self, encoding: str = 'utf-8'):
        self.encoding = encoding
        self.errors = []
    
    @property
    @abstractmethod
    def bank_name(self) -> str:
        """Return the name of the bank this parser handles."""
        pass
    
    @property
    @abstractmethod
    def expected_columns(self) -> List[str]:
        """Return the expected column names in the CSV file."""
        pass
    
    @abstractmethod
    def parse_row(self, row: Dict[str, Any]) -> StandardTransaction:
        """Parse a single row into a StandardTransaction."""
        pass
    
    def validate_file_format(self, df: pd.DataFrame) -> bool:
        """Validate that the CSV file has the expected format."""
        missing_cols = set(self.expected_columns) - set(df.columns)
        if missing_cols:
            self.errors.append(f"Missing required columns: {missing_cols}")
            return False
        return True
    
    def parse_file(self, file_path: Path) -> IngestionResult:
        """Parse a CSV file and return standardized transactions."""
        try:
            df = pd.read_csv(file_path, encoding=self.encoding)
            
            if not self.validate_file_format(df):
                return IngestionResult(
                    transactions=[],
                    file_path=file_path,
                    ingested_at=datetime.now(),
                    total_count=0,
                    success=False,
                    errors=self.errors.copy()
                )
            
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


class TransactionIngestionManager:
    """Manages the ingestion process across different bank parsers."""
    
    def __init__(self):
        self.parsers: Dict[str, BankParser] = {}
    
    def register_parser(self, parser: BankParser) -> None:
        """Register a bank parser."""
        self.parsers[parser.bank_name.lower()] = parser
    
    def get_parser(self, bank_name: str) -> Optional[BankParser]:
        """Get a parser for a specific bank."""
        return self.parsers.get(bank_name.lower())
    
    def detect_bank_from_file(self, file_path: Path) -> Optional[str]:
        """Try to detect which bank a CSV file belongs to."""
        try:
            # Read just the header to avoid loading large files
            df_sample = pd.read_csv(file_path, nrows=0)
            
            for bank_name, parser in self.parsers.items():
                if set(parser.expected_columns).issubset(set(df_sample.columns)):
                    return bank_name
                    
        except Exception:
            pass
        
        return None
    
    def ingest_file(self, file_path: Path, bank_name: Optional[str] = None) -> IngestionResult:
        """Ingest a transaction file."""
        if bank_name is None:
            bank_name = self.detect_bank_from_file(file_path)
            
        if bank_name is None:
            return IngestionResult(
                transactions=[],
                file_path=file_path,
                ingested_at=datetime.now(),
                total_count=0,
                success=False,
                errors=["Could not detect bank format"]
            )
        
        parser = self.get_parser(bank_name)
        if parser is None:
            return IngestionResult(
                transactions=[],
                file_path=file_path,
                ingested_at=datetime.now(),
                total_count=0,
                success=False,
                errors=[f"No parser available for bank: {bank_name}"]
            )
        
        return parser.parse_file(file_path)