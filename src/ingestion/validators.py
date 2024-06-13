"""
Data validation utilities for transaction ingestion.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from .base import StandardTransaction, IngestionResult


@dataclass
class ValidationRule:
    """Represents a validation rule."""
    name: str
    description: str
    severity: str  # 'error', 'warning', 'info'


@dataclass
class ValidationResult:
    """Result of validation checks."""
    passed: bool
    rule: ValidationRule
    message: str
    affected_transactions: List[int] = None  # Indices of affected transactions


class TransactionValidator:
    """Validates transaction data quality and consistency."""
    
    def __init__(self):
        self.rules = self._define_validation_rules()
    
    def _define_validation_rules(self) -> Dict[str, ValidationRule]:
        """Define standard validation rules."""
        return {
            'future_dates': ValidationRule(
                'future_dates', 
                'Transactions should not have future dates',
                'warning'
            ),
            'zero_amounts': ValidationRule(
                'zero_amounts',
                'Transactions should have non-zero amounts',
                'warning'
            ),
            'missing_descriptions': ValidationRule(
                'missing_descriptions',
                'Transactions should have descriptions',
                'info'
            ),
            'extreme_amounts': ValidationRule(
                'extreme_amounts',
                'Transactions with unusually large amounts',
                'warning'
            ),
            'duplicate_transactions': ValidationRule(
                'duplicate_transactions',
                'Potential duplicate transactions detected',
                'warning'
            ),
            'date_sequence': ValidationRule(
                'date_sequence',
                'Transaction dates should be in reasonable sequence',
                'info'
            )
        }
    
    def validate_future_dates(self, transactions: List[StandardTransaction]) -> ValidationResult:
        """Check for transactions with future dates."""
        today = datetime.now().date()
        future_transactions = []
        
        for i, tx in enumerate(transactions):
            if tx.booking_date.date() > today:
                future_transactions.append(i)
        
        return ValidationResult(
            passed=len(future_transactions) == 0,
            rule=self.rules['future_dates'],
            message=f"Found {len(future_transactions)} transactions with future dates",
            affected_transactions=future_transactions
        )
    
    def validate_zero_amounts(self, transactions: List[StandardTransaction]) -> ValidationResult:
        """Check for transactions with zero amounts."""
        zero_transactions = []
        
        for i, tx in enumerate(transactions):
            if tx.amount == 0.0:
                zero_transactions.append(i)
        
        return ValidationResult(
            passed=len(zero_transactions) == 0,
            rule=self.rules['zero_amounts'],
            message=f"Found {len(zero_transactions)} transactions with zero amounts",
            affected_transactions=zero_transactions
        )
    
    def validate_missing_descriptions(self, transactions: List[StandardTransaction]) -> ValidationResult:
        """Check for transactions without descriptions."""
        missing_desc = []
        
        for i, tx in enumerate(transactions):
            if not tx.description or tx.description.strip() == '':
                missing_desc.append(i)
        
        return ValidationResult(
            passed=len(missing_desc) == 0,
            rule=self.rules['missing_descriptions'],
            message=f"Found {len(missing_desc)} transactions without descriptions",
            affected_transactions=missing_desc
        )
    
    def validate_extreme_amounts(self, transactions: List[StandardTransaction], 
                                threshold_multiplier: float = 3.0) -> ValidationResult:
        """Check for transactions with extreme amounts."""
        if not transactions:
            return ValidationResult(True, self.rules['extreme_amounts'], "No transactions to validate")
        
        amounts = [abs(tx.amount) for tx in transactions]
        avg_amount = sum(amounts) / len(amounts)
        threshold = avg_amount * threshold_multiplier
        
        extreme_transactions = []
        for i, tx in enumerate(transactions):
            if abs(tx.amount) > threshold:
                extreme_transactions.append(i)
        
        return ValidationResult(
            passed=len(extreme_transactions) == 0,
            rule=self.rules['extreme_amounts'],
            message=f"Found {len(extreme_transactions)} transactions with extreme amounts (>{threshold:.2f})",
            affected_transactions=extreme_transactions
        )
    
    def validate_duplicates(self, transactions: List[StandardTransaction]) -> ValidationResult:
        """Check for potential duplicate transactions."""
        seen = {}
        duplicates = []
        
        for i, tx in enumerate(transactions):
            # Create a key based on date, amount, and description
            key = (tx.booking_date.date(), tx.amount, tx.description[:50] if tx.description else '')
            
            if key in seen:
                duplicates.extend([seen[key], i])
            else:
                seen[key] = i
        
        # Remove duplicates from the duplicates list
        unique_duplicates = list(set(duplicates))
        
        return ValidationResult(
            passed=len(unique_duplicates) == 0,
            rule=self.rules['duplicate_transactions'],
            message=f"Found {len(unique_duplicates)} potentially duplicate transactions",
            affected_transactions=unique_duplicates
        )
    
    def validate_date_sequence(self, transactions: List[StandardTransaction]) -> ValidationResult:
        """Check if dates are in a reasonable sequence."""
        if len(transactions) < 2:
            return ValidationResult(True, self.rules['date_sequence'], "Insufficient transactions for sequence check")
        
        dates = [tx.booking_date for tx in transactions]
        date_range = max(dates) - min(dates)
        
        # Warning if date range is more than 2 years
        if date_range > timedelta(days=730):
            return ValidationResult(
                passed=False,
                rule=self.rules['date_sequence'],
                message=f"Transaction date range spans {date_range.days} days (>{730} days)",
                affected_transactions=[]
            )
        
        return ValidationResult(
            passed=True,
            rule=self.rules['date_sequence'],
            message=f"Date range looks reasonable: {date_range.days} days"
        )
    
    def validate_all(self, transactions: List[StandardTransaction]) -> List[ValidationResult]:
        """Run all validation checks."""
        results = []
        
        results.append(self.validate_future_dates(transactions))
        results.append(self.validate_zero_amounts(transactions))
        results.append(self.validate_missing_descriptions(transactions))
        results.append(self.validate_extreme_amounts(transactions))
        results.append(self.validate_duplicates(transactions))
        results.append(self.validate_date_sequence(transactions))
        
        return results
    
    def validate_ingestion_result(self, result: IngestionResult) -> Tuple[IngestionResult, List[ValidationResult]]:
        """Validate an ingestion result and return enhanced result with validation info."""
        validation_results = self.validate_all(result.transactions)
        
        # Add validation warnings to the ingestion result
        validation_warnings = []
        for val_result in validation_results:
            if not val_result.passed and val_result.rule.severity in ['warning', 'error']:
                validation_warnings.append(f"{val_result.rule.name}: {val_result.message}")
        
        # Create enhanced ingestion result
        enhanced_result = IngestionResult(
            transactions=result.transactions,
            file_path=result.file_path,
            ingested_at=result.ingested_at,
            total_count=result.total_count,
            success=result.success,
            errors=result.errors + validation_warnings
        )
        
        return enhanced_result, validation_results