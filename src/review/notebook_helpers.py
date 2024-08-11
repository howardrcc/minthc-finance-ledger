#!/usr/bin/env python3
"""
Enhanced Jupyter notebook helper functions for transaction review workflow.
"""
import sys
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
import warnings

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.duckdb_manager import DuckDBManager
from storage.connection_manager import DuckDBConnectionManager
from categorization.rules_engine import RulesEngine
from config import get_config

# Suppress warnings for cleaner notebook output
warnings.filterwarnings('ignore')

# Configure matplotlib for better plots
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")


class ReviewWorkflow:
    """Enhanced review workflow for Jupyter notebooks."""

    def __init__(self):
        # Use singleton connection manager
        self.connection_manager = DuckDBConnectionManager()
        self.db = DuckDBManager()
        self.rules_engine = RulesEngine()
        self.config = get_config()

        # Initialize schema and views
        try:
            self.db.initialize_schema()
            self.db.create_review_views()
        except Exception as e:
            print(f"Warning: Could not initialize review views: {e}")
            print(f"If database is locked, run: python fix_database_lock.py")

    def get_review_queue(self, status: str = 'pending', priority: int = None,
                        risk_level: str = None, limit: int = 50) -> pd.DataFrame:
        """Get transactions in review queue with smart filtering."""
        print(f"📋 Getting review queue (status={status}, limit={limit})")

        df = self.db.get_review_queue(
            status=status,
            priority=priority,
            risk_level=risk_level,
            limit=limit
        )

        if df.empty:
            print("✅ No transactions found matching criteria")
            return df

        print(f"Found {len(df)} transactions requiring review")

        # Display summary stats
        if not df.empty:
            print(f"\n📊 Summary:")
            print(f"   • Total amount: €{df['bedrag'].abs().sum():,.2f}")
            print(f"   • Average confidence: {df['confidence'].mean():.1%}")
            print(f"   • High priority: {len(df[df['review_priority'] <= 2])}")
            print(f"   • Risk breakdown: {df['risk_level'].value_counts().to_dict()}")

        return df

    def review_transaction(self, transaction_id: int,
                          action: str = 'approve',
                          notes: str = '',
                          tax_override: float = None,
                          tax_reason: str = '') -> bool:
        """
        Review a single transaction with comprehensive logging.

        Args:
            transaction_id: ID of transaction to review
            action: 'approve', 'reject', 'flag', or 'reviewing'
            notes: Review notes
            tax_override: Override tax amount if needed
            tax_reason: Reason for tax override
        """
        print(f"🔍 Reviewing transaction {transaction_id} - Action: {action}")

        try:
            # Apply tax override if specified
            if tax_override is not None:
                self.db.apply_tax_override(
                    transaction_id=transaction_id,
                    tax_amount=tax_override,
                    reason=tax_reason,
                    reviewed_by='notebook_user'
                )
                print(f"💰 Applied tax override: €{tax_override}")

            # Update review status
            self.db.update_review_status(
                transaction_id=transaction_id,
                status=action,
                reviewed_by='notebook_user',
                notes=notes
            )

            print(f"✅ Transaction {transaction_id} {action}ed successfully")
            return True

        except Exception as e:
            print(f"❌ Error reviewing transaction {transaction_id}: {e}")
            return False

    def bulk_approve_category(self, category: str,
                             date_range: tuple = None,
                             max_amount: float = None,
                             confidence_threshold: float = 0.7) -> int:
        """
        Bulk approve transactions in a category with safety checks.

        Args:
            category: Category to approve
            date_range: Tuple of (start_date, end_date) strings
            max_amount: Maximum transaction amount to auto-approve
            confidence_threshold: Minimum confidence for auto-approval
        """
        print(f"🔄 Bulk approving category: {category}")

        # Build query with safety filters
        query = f"""
            SELECT id FROM vw_review_queue
            WHERE category = '{category}'
                AND review_status IN ('pending', 'flagged')
                AND confidence >= {confidence_threshold}
        """

        if max_amount:
            query += f" AND ABS(bedrag) <= {max_amount}"

        if date_range:
            start_date, end_date = date_range
            query += f" AND boekings_datum BETWEEN '{start_date}' AND '{end_date}'"

        query += " ORDER BY confidence DESC"

        # Get matching transactions
        df = self.db.query_transactions(query=query)

        if df.empty:
            print("ℹ️  No transactions found matching criteria")
            return 0

        transaction_ids = df['id'].tolist()

        print(f"Found {len(transaction_ids)} transactions to approve")
        print(f"Total amount: €{df['bedrag'].abs().sum():,.2f}")

        # Confirm before proceeding
        response = input(f"Approve {len(transaction_ids)} transactions? (y/N): ")
        if response.lower() != 'y':
            print("❌ Bulk approval cancelled")
            return 0

        # Perform bulk approval
        try:
            self.db.bulk_approve_transactions(
                transaction_ids=transaction_ids,
                reviewed_by='notebook_user',
                notes=f'Bulk approval for category {category}'
            )
            print(f"✅ Approved {len(transaction_ids)} transactions")
            return len(transaction_ids)

        except Exception as e:
            print(f"❌ Bulk approval failed: {e}")
            return 0

    def suggest_tax_adjustments(self, transaction_id: int) -> Dict[str, Any]:
        """AI-powered tax adjustment suggestions."""
        print(f"🤖 Analyzing tax adjustment options for transaction {transaction_id}")

        # Get transaction details
        tx_df = self.db.query_transactions(
            query=f"SELECT * FROM asn_transactie WHERE id = {transaction_id}",
            layer='integration'
        )

        if tx_df.empty:
            return {'error': 'Transaction not found'}

        tx = tx_df.iloc[0]

        suggestions = {
            'transaction_id': transaction_id,
            'current_tax': abs(tx['bedrag']) * tx['vat_rate'],
            'suggestions': []
        }

        # Standard Dutch VAT rates
        vat_rates = {
            'standard': 0.21,
            'reduced': 0.09,
            'zero': 0.00
        }

        # Generate suggestions based on transaction characteristics
        if 'boek' in tx['omschrijving'].lower() or 'magazine' in tx['omschrijving'].lower():
            suggestions['suggestions'].append({
                'rate': vat_rates['reduced'],
                'amount': abs(tx['bedrag']) * vat_rates['reduced'],
                'reason': 'Books and magazines qualify for reduced VAT rate (9%)'
            })

        if any(gov in tx['naam_rekening'].lower() for gov in ['belasting', 'gemeente', 'overheid']):
            suggestions['suggestions'].append({
                'rate': vat_rates['zero'],
                'amount': 0.0,
                'reason': 'Government payments typically have no VAT'
            })

        if 'FR' in tx['omschrijving'] or 'FRANKRIJK' in tx['omschrijving']:
            suggestions['suggestions'].append({
                'rate': 0.20,  # French VAT rate
                'amount': abs(tx['bedrag']) * 0.20,
                'reason': 'French transaction - consider French VAT rate (20%)'
            })

        # Add default suggestion if none found
        if not suggestions['suggestions']:
            suggestions['suggestions'].append({
                'rate': vat_rates['standard'],
                'amount': abs(tx['bedrag']) * vat_rates['standard'],
                'reason': 'Standard Dutch VAT rate (21%)'
            })

        print(f"Generated {len(suggestions['suggestions'])} tax adjustment suggestions")
        return suggestions

    def audit_trail(self, transaction_id: int) -> pd.DataFrame:
        """Show complete history of changes for a transaction."""
        print(f"📊 Generating audit trail for transaction {transaction_id}")

        # This would require additional audit logging tables in a production system
        # For now, show current state and any tax adjustments
        query = f"""
            SELECT
                id,
                boekings_datum,
                naam_rekening,
                bedrag,
                category,
                review_status,
                reviewed_by,
                reviewed_at,
                review_notes,
                tax_override_amount,
                tax_override_reason
            FROM asn_transactie
            WHERE id = {transaction_id}
        """

        df = self.db.query_transactions(query=query)

        if df.empty:
            print("❌ Transaction not found")
            return pd.DataFrame()

        print("✅ Audit trail retrieved")
        return df

    def review_dashboard(self) -> None:
        """Display comprehensive review dashboard with visualizations."""
        print("📊 TRANSACTION REVIEW DASHBOARD")
        print("=" * 50)

        # Get review statistics
        stats = self.db.get_review_statistics()

        # Status breakdown
        print("\n📋 REVIEW STATUS BREAKDOWN:")
        for status in stats['status_breakdown']:
            print(f"   {status['review_status'].upper():12}: {status['transaction_count']:4} "
                  f"(€{status['total_amount']:8,.2f})")

        print(f"\n🚨 URGENT METRICS:")
        print(f"   Urgent reviews:     {stats['urgent_reviews']}")
        print(f"   Tax overrides:      {stats['tax_overrides_count']}")
        print(f"   Avg review time:    {stats['avg_review_time_days']:.1f} days")

        # Create visualizations
        self._plot_review_dashboard(stats)

    def _plot_review_dashboard(self, stats: Dict[str, Any]) -> None:
        """Create dashboard visualizations."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Transaction Review Dashboard', fontsize=16, fontweight='bold')

        # 1. Status breakdown pie chart
        status_data = pd.DataFrame(stats['status_breakdown'])
        if not status_data.empty:
            axes[0, 0].pie(status_data['transaction_count'],
                          labels=status_data['review_status'],
                          autopct='%1.1f%%',
                          startangle=90)
            axes[0, 0].set_title('Review Status Distribution')

        # 2. Amount by status bar chart
        if not status_data.empty:
            status_data['total_amount_abs'] = status_data['total_amount'].abs()
            axes[0, 1].bar(status_data['review_status'], status_data['total_amount_abs'])
            axes[0, 1].set_title('Amount by Review Status')
            axes[0, 1].tick_params(axis='x', rotation=45)

        # 3. Confidence distribution
        queue_df = self.get_review_queue(limit=1000)
        if not queue_df.empty:
            axes[1, 0].hist(queue_df['confidence'], bins=20, alpha=0.7, edgecolor='black')
            axes[1, 0].set_title('Confidence Score Distribution')
            axes[1, 0].set_xlabel('Confidence')
            axes[1, 0].set_ylabel('Count')

        # 4. Priority vs Risk Level heatmap
        if not queue_df.empty:
            priority_risk = queue_df.groupby(['review_priority', 'risk_level']).size().unstack(fill_value=0)
            sns.heatmap(priority_risk, annot=True, fmt='d', ax=axes[1, 1], cmap='YlOrRd')
            axes[1, 1].set_title('Priority vs Risk Level')

        plt.tight_layout()
        plt.show()

    def export_review_report(self, filename: str = None) -> str:
        """Export comprehensive review report to Excel."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"review_report_{timestamp}.xlsx"

        print(f"📄 Exporting review report to {filename}")

        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # Review queue
            queue_df = self.get_review_queue(limit=1000)
            queue_df.to_excel(writer, sheet_name='Review_Queue', index=False)

            # Tax adjustments
            tax_adj_df = self.db.query_transactions(
                query="SELECT * FROM vw_tax_adjustments",
                layer='integration'
            )
            tax_adj_df.to_excel(writer, sheet_name='Tax_Adjustments', index=False)

            # Summary statistics
            stats = self.db.get_review_statistics()
            stats_df = pd.DataFrame(stats['status_breakdown'])
            stats_df.to_excel(writer, sheet_name='Summary_Stats', index=False)

        print(f"✅ Report exported successfully: {filename}")
        return filename


# Convenience functions for notebook use
def init_review() -> ReviewWorkflow:
    """Initialize review workflow - call this first in your notebook."""
    print("🚀 Initializing Finance Ledger Review Workflow")
    return ReviewWorkflow()


def quick_review_queue(status: str = 'pending', limit: int = 20) -> pd.DataFrame:
    """Quick access to review queue."""
    workflow = ReviewWorkflow()
    return workflow.get_review_queue(status=status, limit=limit)


def quick_approve(transaction_id: int, notes: str = '') -> bool:
    """Quick approve a transaction."""
    workflow = ReviewWorkflow()
    return workflow.review_transaction(transaction_id, 'approve', notes)


def quick_reject(transaction_id: int, reason: str) -> bool:
    """Quick reject a transaction."""
    workflow = ReviewWorkflow()
    return workflow.review_transaction(transaction_id, 'reject', reason)


def review_summary() -> None:
    """Display review dashboard summary."""
    workflow = ReviewWorkflow()
    workflow.review_dashboard()


# Example usage docstring for notebooks
USAGE_EXAMPLE = '''
# Finance Ledger Review Workflow - Usage Examples

## Basic Setup
```python
from src.review.notebook_helpers import *

# Initialize the review workflow
review = init_review()
```

## Review Queue Management
```python
# Get pending transactions
pending = review.get_review_queue(status='pending', limit=50)
pending.head()

# Get high-priority flagged transactions
urgent = review.get_review_queue(status='flagged', priority=1)
urgent
```

## Individual Transaction Review
```python
# Review a specific transaction
review.review_transaction(
    transaction_id=123,
    action='approve',
    notes='Verified as legitimate business expense'
)

# Apply tax override
review.review_transaction(
    transaction_id=124,
    action='approve',
    tax_override=42.50,
    tax_reason='Mixed VAT rates - manual calculation required'
)
```

## Bulk Operations
```python
# Bulk approve office expenses from last month
approved_count = review.bulk_approve_category(
    category='kantoorkosten',
    date_range=('2023-10-01', '2023-10-31'),
    max_amount=500,
    confidence_threshold=0.8
)
```

## Analytics and Reporting
```python
# Show comprehensive dashboard
review.review_dashboard()

# Export full report
filename = review.export_review_report()
print(f"Report saved as: {filename}")

# Get tax adjustment suggestions
suggestions = review.suggest_tax_adjustments(transaction_id=125)
print(suggestions)
```

## Quick Functions
```python
# Quick access functions
queue = quick_review_queue(status='flagged', limit=10)
quick_approve(126, 'Standard office supply')
quick_reject(127, 'Personal expense')
review_summary()
```
'''


if __name__ == "__main__":
    print(USAGE_EXAMPLE)