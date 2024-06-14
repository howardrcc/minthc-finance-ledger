"""
Rule-based transaction categorization engine.
"""
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Union
import re
import logging
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingestion.base import StandardTransaction
from config import get_config


@dataclass
class CategoryResult:
    """Result of transaction categorization."""
    category: str
    confidence: float  # 0.0 to 1.0
    rule_name: str
    vat_deductible: bool = False
    vat_rate: float = 0.0
    flags: List[str] = None
    
    def __post_init__(self):
        if self.flags is None:
            self.flags = []


class RulesEngine:
    """Rule-based transaction categorization engine."""
    
    def __init__(self):
        self.config = get_config()
        self.logger = logging.getLogger(__name__)
        self.rules = None
        self.special_rules = None
        self._load_rules()
    
    def _load_rules(self):
        """Load categorization rules from configuration."""
        cat_config = self.config.get_categorization_rules()
        
        if not cat_config:
            self.logger.warning("No categorization rules found in configuration")
            self.rules = {}
            self.special_rules = {}
            return
        
        self.rules = cat_config.get('rules', {})
        self.special_rules = cat_config.get('special_rules', {})
        self.rule_order = cat_config.get('rule_order', list(self.rules.keys()))
        
        self.logger.info(f"Loaded {len(self.rules)} categorization rules")
    
    def categorize_transaction(self, transaction: StandardTransaction) -> CategoryResult:
        """Categorize a single transaction."""
        if not self.rules:
            return CategoryResult(
                category='uncategorized',
                confidence=0.0,
                rule_name='no_rules',
                flags=['no_rules_loaded']
            )
        
        # Check special amount-based rules first
        special_result = self._check_special_rules(transaction)
        if special_result:
            return special_result
        
        # Apply rules in order of priority
        for rule_name in self.rule_order:
            if rule_name not in self.rules:
                continue
                
            rule = self.rules[rule_name]
            if self._matches_rule(transaction, rule):
                return CategoryResult(
                    category=rule.get('category', 'uncategorized'),
                    confidence=1.0 / rule.get('priority', 1),
                    rule_name=rule_name,
                    vat_deductible=rule.get('vat_deductible', False),
                    vat_rate=rule.get('vat_rate', 0.0)
                )
        
        # Default fallback
        return CategoryResult(
            category='overig/prive/uitzoeken',
            confidence=0.1,
            rule_name='fallback',
            flags=['no_rule_matched']
        )
    
    def _check_special_rules(self, transaction: StandardTransaction) -> Optional[CategoryResult]:
        """Check special rules that override normal categorization."""
        if not self.special_rules:
            return None
        
        flags = []
        
        # Check amount-based rules
        amount_rules = self.special_rules.get('amount_rules', [])
        for rule in amount_rules:
            condition = rule.get('condition', {})
            if self._evaluate_condition(transaction, condition):
                if rule.get('action') == 'flag_for_review':
                    flags.append('large_amount_review')
                
                suggested_cat = rule.get('suggested_category')
                if suggested_cat:
                    return CategoryResult(
                        category=suggested_cat,
                        confidence=0.8,
                        rule_name='special_amount_rule',
                        flags=flags
                    )
        
        return None
    
    def _matches_rule(self, transaction: StandardTransaction, rule: Dict[str, Any]) -> bool:
        """Check if a transaction matches all conditions in a rule."""
        conditions = rule.get('conditions', [])
        
        if not conditions:
            return True  # Empty conditions match everything
        
        for condition in conditions:
            if not self._evaluate_condition(transaction, condition):
                return False
        
        return True
    
    def _evaluate_condition(self, transaction: StandardTransaction, condition: Dict[str, Any]) -> bool:
        """Evaluate a single condition against a transaction."""
        field = condition.get('field')
        operator = condition.get('operator')
        values = condition.get('values', [])
        
        if not field or not operator:
            return False
        
        # Get field value from transaction
        field_value = self._get_field_value(transaction, field)
        
        # Apply operator
        return self._apply_operator(field_value, operator, values)
    
    def _get_field_value(self, transaction: StandardTransaction, field: str) -> Any:
        """Get a field value from a transaction."""
        field_map = {
            'description': transaction.description,
            'counterparty_name': transaction.counterparty_name,
            'counterparty_account': transaction.counterparty_account,
            'amount': transaction.amount,
            'booking_date': transaction.booking_date,
            'reference': transaction.reference,
            'currency': transaction.currency
        }
        
        return field_map.get(field)
    
    def _apply_operator(self, field_value: Any, operator: str, values: List[Any]) -> bool:
        """Apply a comparison operator."""
        if field_value is None:
            return operator == 'is_null'
        
        # Convert to string for text operations
        field_str = str(field_value).lower() if field_value is not None else ''
        
        if operator == 'equals':
            return field_str in [str(v).lower() for v in values]
        
        elif operator == 'contains':
            return any(str(v).lower() in field_str for v in values)
        
        elif operator == 'contains_any':
            return any(str(v).lower() in field_str for v in values)
        
        elif operator == 'not_contains':
            return not any(str(v).lower() in field_str for v in values)
        
        elif operator == 'starts_with':
            return any(field_str.startswith(str(v).lower()) for v in values)
        
        elif operator == 'ends_with':
            return any(field_str.endswith(str(v).lower()) for v in values)
        
        elif operator == 'regex':
            return any(re.search(str(v), field_str, re.IGNORECASE) for v in values)
        
        elif operator == 'is_null':
            return field_value is None
        
        elif operator == 'is_not_null':
            return field_value is not None
        
        # Numeric operators
        elif operator in ['greater_than', 'less_than', 'equals_numeric']:
            if not values:
                return False
            
            try:
                field_num = float(field_value)
                compare_num = float(values[0])
                
                if operator == 'greater_than':
                    return field_num > compare_num
                elif operator == 'less_than':
                    return field_num < compare_num
                elif operator == 'equals_numeric':
                    return abs(field_num - compare_num) < 0.01  # Handle float precision
                
            except (ValueError, TypeError):
                return False
        
        elif operator == 'absolute_greater_than':
            try:
                return abs(float(field_value)) > float(values[0])
            except (ValueError, TypeError):
                return False
        
        elif operator == 'absolute_less_than':
            try:
                return abs(float(field_value)) < float(values[0])
            except (ValueError, TypeError):
                return False
        
        return False
    
    def categorize_batch(self, transactions: List[StandardTransaction]) -> List[CategoryResult]:
        """Categorize a batch of transactions."""
        results = []
        
        for transaction in transactions:
            result = self.categorize_transaction(transaction)
            results.append(result)
        
        # Log summary
        categories = {}
        for result in results:
            categories[result.category] = categories.get(result.category, 0) + 1
        
        self.logger.info(f"Categorized {len(transactions)} transactions into {len(categories)} categories")
        for category, count in sorted(categories.items()):
            self.logger.debug(f"  {category}: {count} transactions")
        
        return results
    
    def get_category_summary(self, results: List[CategoryResult]) -> Dict[str, Dict[str, Any]]:
        """Get summary statistics for categorization results."""
        summary = {}
        
        for result in results:
            if result.category not in summary:
                summary[result.category] = {
                    'count': 0,
                    'avg_confidence': 0.0,
                    'vat_deductible_count': 0,
                    'flags': []
                }
            
            cat_summary = summary[result.category]
            cat_summary['count'] += 1
            cat_summary['avg_confidence'] += result.confidence
            
            if result.vat_deductible:
                cat_summary['vat_deductible_count'] += 1
            
            cat_summary['flags'].extend(result.flags)
        
        # Calculate averages
        for category, data in summary.items():
            if data['count'] > 0:
                data['avg_confidence'] /= data['count']
            data['flags'] = list(set(data['flags']))  # Remove duplicates
        
        return summary