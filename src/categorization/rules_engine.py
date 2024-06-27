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
    review_required: bool = False
    review_priority: int = 5  # 1=urgent, 5=normal, 9=low
    review_reason: str = None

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
        self.review_triggers = None
        self.confidence_weights = None
        self.known_vendors = set()  # Track known vendors for new vendor detection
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
        self.review_triggers = cat_config.get('review_triggers', {})
        self.confidence_weights = cat_config.get('confidence_weights', {})
        self.rule_order = cat_config.get('rule_order', list(self.rules.keys()))

        self.logger.info(f"Loaded {len(self.rules)} categorization rules, "
                        f"{len(self.review_triggers)} review triggers")
    
    def categorize_transaction(self, transaction: StandardTransaction) -> CategoryResult:
        """Categorize a single transaction with enhanced review detection."""
        if not self.rules:
            return CategoryResult(
                category='uncategorized',
                confidence=0.0,
                rule_name='no_rules',
                flags=['no_rules_loaded'],
                review_required=True,
                review_priority=1,
                review_reason='No categorization rules loaded'
            )

        # Track vendor for new vendor detection
        if transaction.counterparty_name:
            vendor_name = transaction.counterparty_name.strip().lower()
            is_new_vendor = vendor_name not in self.known_vendors
            if not is_new_vendor:
                self.known_vendors.add(vendor_name)
        else:
            is_new_vendor = False

        # Check special amount-based rules first
        special_result = self._check_special_rules(transaction)
        if special_result:
            # Add review trigger evaluation to special results
            self._evaluate_review_triggers(transaction, special_result, is_new_vendor)
            return special_result

        # Apply rules in order of priority
        best_result = None
        best_confidence = 0.0

        for rule_name in self.rule_order:
            if rule_name not in self.rules:
                continue

            rule = self.rules[rule_name]
            if self._matches_rule(transaction, rule):
                confidence = self._calculate_confidence(transaction, rule, rule_name)

                if confidence > best_confidence:
                    best_result = CategoryResult(
                        category=rule.get('category', 'uncategorized'),
                        confidence=confidence,
                        rule_name=rule_name,
                        vat_deductible=rule.get('vat_deductible', False),
                        vat_rate=rule.get('vat_rate', 0.0)
                    )
                    best_confidence = confidence

        # Use best result or fallback
        if best_result:
            result = best_result
        else:
            result = CategoryResult(
                category='overig/prive/uitzoeken',
                confidence=self.confidence_weights.get('fallback_category', 0.1),
                rule_name='fallback',
                flags=['no_rule_matched'],
                review_required=True,
                review_priority=3,
                review_reason='No categorization rule matched'
            )

        # Evaluate review triggers for all results
        self._evaluate_review_triggers(transaction, result, is_new_vendor)

        return result
    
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

    def _calculate_confidence(self, transaction: StandardTransaction, rule: Dict[str, Any], rule_name: str) -> float:
        """Calculate confidence score for a rule match."""
        base_confidence = 1.0 / rule.get('priority', 1)
        weights = self.confidence_weights

        confidence_factors = []

        # Exact counterparty match
        if transaction.counterparty_name and rule.get('conditions'):
            for condition in rule['conditions']:
                if condition.get('field') == 'counterparty_name' and condition.get('operator') == 'equals':
                    if any(transaction.counterparty_name.lower() == str(v).lower() for v in condition.get('values', [])):
                        confidence_factors.append(weights.get('exact_counterparty_match', 1.0))
                elif condition.get('field') == 'counterparty_name' and condition.get('operator') in ['contains', 'contains_any']:
                    confidence_factors.append(weights.get('partial_counterparty_match', 0.8))

        # Description keyword match
        if transaction.description and rule.get('conditions'):
            for condition in rule['conditions']:
                if condition.get('field') == 'description':
                    confidence_factors.append(weights.get('description_keyword_match', 0.7))

        # Amount pattern match
        if rule.get('conditions'):
            for condition in rule['conditions']:
                if condition.get('field') == 'amount':
                    confidence_factors.append(weights.get('amount_pattern_match', 0.6))

        # Use highest confidence factor or base confidence
        if confidence_factors:
            return max(confidence_factors) * base_confidence
        else:
            return base_confidence

    def _evaluate_review_triggers(self, transaction: StandardTransaction,
                                result: CategoryResult, is_new_vendor: bool = False):
        """Evaluate review triggers and update result accordingly."""
        if not self.review_triggers:
            return

        highest_priority = 9  # Lower number = higher priority
        review_flags = []
        review_reasons = []

        for trigger_name, trigger in self.review_triggers.items():
            # Special handling for new vendor trigger
            if trigger_name == 'first_time_vendor' and is_new_vendor:
                priority = trigger.get('priority', 5)
                if priority < highest_priority:
                    highest_priority = priority
                review_flags.extend(trigger.get('flags', []))
                review_reasons.append(trigger.get('reason', 'Review required'))
                continue

            # Special handling for low confidence trigger
            if trigger_name == 'low_confidence_categorization':
                if result.confidence < trigger['conditions'][0]['values'][0]:
                    priority = trigger.get('priority', 5)
                    if priority < highest_priority:
                        highest_priority = priority
                    review_flags.extend(trigger.get('flags', []))
                    review_reasons.append(trigger.get('reason', 'Review required'))
                continue

            # Standard condition evaluation
            conditions = trigger.get('conditions', [])
            if conditions and all(self._evaluate_condition_with_result(transaction, result, condition)
                                for condition in conditions):
                priority = trigger.get('priority', 5)
                if priority < highest_priority:
                    highest_priority = priority
                review_flags.extend(trigger.get('flags', []))
                review_reasons.append(trigger.get('reason', 'Review required'))

        # Update result if any triggers matched
        if review_flags:
            result.review_required = True
            result.review_priority = highest_priority
            result.flags.extend(review_flags)
            result.review_reason = '; '.join(review_reasons)

    def _evaluate_condition_with_result(self, transaction: StandardTransaction,
                                      result: CategoryResult, condition: Dict[str, Any]) -> bool:
        """Evaluate condition with access to both transaction and categorization result."""
        field = condition.get('field')
        operator = condition.get('operator')
        values = condition.get('values', [])

        if field == 'confidence':
            field_value = result.confidence
        elif field == 'category':
            field_value = result.category
        elif field == 'vat_rate':
            field_value = result.vat_rate
        else:
            # Use standard transaction field evaluation
            return self._evaluate_condition(transaction, condition)

        # Apply operator
        return self._apply_operator(field_value, operator, values)

    def populate_known_vendors(self, vendor_list: List[str]):
        """Populate known vendors set from existing transaction data."""
        self.known_vendors.update(vendor.strip().lower() for vendor in vendor_list if vendor)
        self.logger.info(f"Loaded {len(self.known_vendors)} known vendors for new vendor detection")