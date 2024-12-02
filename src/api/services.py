"""
API Services - Business logic layer for the enhanced API
Handles tax overrides, period-based filtering, and advanced queries
"""
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
from datetime import datetime, date
from decimal import Decimal

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.duckdb_manager import DuckDBManager
from api.models import (
    TransactionFilters, PaginationParams, TransactionResponse,
    TaxOverrideRequest, TaxOverrideResponse, TaxSummaryResponse,
    BulkUpdateRequest, PeriodComparisonResponse, CategoryRequest, CategoryResponse,
    AccountRequest, AccountResponse, AccountSummary, AccountStatsResponse
)


class TaxOverrideService:
    """Service for managing tax overrides"""

    def __init__(self, db_manager: DuckDBManager):
        self.db = db_manager

    def create_override(self, transaction_id: int, override_data: TaxOverrideRequest) -> TaxOverrideResponse:
        """Create or update a tax override for a transaction"""
        conn = self.db.connect()

        # Update category on the transaction if provided
        if override_data.category is not None:
            conn.execute("""
                UPDATE asn_transactie
                SET category = ?
                WHERE id = ? AND is_current = TRUE
            """, [override_data.category, transaction_id])

        # Check if override already exists
        existing = conn.execute(
            "SELECT id FROM tax_overrides WHERE transaction_id = ?",
            [transaction_id]
        ).fetchone()

        if existing:
            # Update existing override
            # First, log the change if we're updating amounts
            old_override = conn.execute(
                "SELECT override_amount, override_rate FROM tax_overrides WHERE transaction_id = ?",
                [transaction_id]
            ).fetchone()

            if old_override and (old_override[0] != override_data.override_amount or
                               old_override[1] != override_data.override_rate):
                # Log the change
                log_id = conn.execute("SELECT nextval('seq_tax_override_log_id')").fetchone()[0]
                conn.execute("""
                    INSERT INTO tax_override_log
                    (id, transaction_id, old_amount, new_amount, old_rate, new_rate, changed_by, change_reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, [
                    log_id, transaction_id, old_override[0], override_data.override_amount,
                    old_override[1], override_data.override_rate,
                    override_data.created_by, override_data.override_reason
                ])

            # Update the override
            conn.execute("""
                UPDATE tax_overrides
                SET override_amount = ?, override_rate = ?, override_reason = ?,
                    created_by = ?, created_at = CURRENT_TIMESTAMP
                WHERE transaction_id = ?
            """, [
                override_data.override_amount, override_data.override_rate,
                override_data.override_reason, override_data.created_by, transaction_id
            ])

            override_id = existing[0]
        else:
            # Create new override - get next sequence value
            next_id = conn.execute("SELECT nextval('seq_tax_override_id')").fetchone()[0]

            conn.execute("""
                INSERT INTO tax_overrides
                (id, transaction_id, override_amount, override_rate, override_reason, created_by)
                VALUES (?, ?, ?, ?, ?, ?)
            """, [
                next_id, transaction_id, override_data.override_amount, override_data.override_rate,
                override_data.override_reason, override_data.created_by
            ])

            override_id = next_id

        # Return the created/updated override
        return self.get_override(override_id)

    def get_override(self, override_id: int) -> Optional[TaxOverrideResponse]:
        """Get a tax override by ID"""
        conn = self.db.connect()

        result = conn.execute("""
            SELECT id, transaction_id, override_amount, override_rate,
                   override_reason, created_by, created_at
            FROM tax_overrides WHERE id = ?
        """, [override_id]).fetchone()

        if result:
            return TaxOverrideResponse(
                id=result[0],
                transaction_id=result[1],
                override_amount=result[2],
                override_rate=result[3],
                override_reason=result[4],
                created_by=result[5],
                created_at=result[6]
            )
        return None

    def delete_override(self, transaction_id: int, deleted_by: str) -> bool:
        """Delete a tax override for a transaction"""
        conn = self.db.connect()

        # Log the deletion
        old_override = conn.execute(
            "SELECT override_amount, override_rate FROM tax_overrides WHERE transaction_id = ?",
            [transaction_id]
        ).fetchone()

        if old_override:
            log_id = conn.execute("SELECT nextval('seq_tax_override_log_id')").fetchone()[0]
            conn.execute("""
                INSERT INTO tax_override_log
                (id, transaction_id, old_amount, new_amount, old_rate, new_rate, changed_by, change_reason)
                VALUES (?, ?, ?, NULL, ?, NULL, ?, 'Override deleted')
            """, [
                log_id, transaction_id, old_override[0], old_override[1], deleted_by
            ])

        # Delete the override
        result = conn.execute(
            "DELETE FROM tax_overrides WHERE transaction_id = ?",
            [transaction_id]
        )

        return result.rowcount > 0


class TransactionService:
    """Service for enhanced transaction queries with period-based filtering"""

    def __init__(self, db_manager: DuckDBManager):
        self.db = db_manager

    def build_where_clause(self, filters: TransactionFilters) -> Tuple[str, List]:
        """Build WHERE clause and parameters from filters"""
        conditions = ["1=1"]  # Base condition
        params = []

        # Financial period filters (primary)
        if filters.tax_year:
            year_placeholders = ','.join(['?' for _ in filters.tax_year])
            conditions.append(f"tax_year IN ({year_placeholders})")
            params.extend(filters.tax_year)

        if filters.tax_quarter:
            quarter_placeholders = ','.join(['?' for _ in filters.tax_quarter])
            conditions.append(f"tax_period IN ({quarter_placeholders})")
            params.extend(filters.tax_quarter)

        if filters.tax_period:
            conditions.append("tax_period = ?")
            params.append(filters.tax_period)

        if filters.date_from:
            conditions.append("boekings_datum >= ?")
            params.append(filters.date_from)

        if filters.date_to:
            conditions.append("boekings_datum <= ?")
            params.append(filters.date_to)

        # Text search
        if filters.search_query and filters.search_fields:
            search_conditions = []
            for field in filters.search_fields:
                search_conditions.append(f"{field} ILIKE ?")
                params.append(f"%{filters.search_query}%")
            conditions.append(f"({' OR '.join(search_conditions)})")

        # Faceted filters
        if filters.categories:
            cat_placeholders = ','.join(['?' for _ in filters.categories])
            conditions.append(f"category IN ({cat_placeholders})")
            params.extend(filters.categories)

        if filters.counterparties:
            cp_placeholders = ','.join(['?' for _ in filters.counterparties])
            conditions.append(f"naam_rekening IN ({cp_placeholders})")
            params.extend(filters.counterparties)

        if filters.review_status:
            rs_placeholders = ','.join(['?' for _ in filters.review_status])
            conditions.append(f"review_status IN ({rs_placeholders})")
            params.extend(filters.review_status)

        if filters.tax_status:
            ts_placeholders = ','.join(['?' for _ in filters.tax_status])
            conditions.append(f"tax_source IN ({ts_placeholders})")
            params.extend(filters.tax_status)

        # Amount filters
        if filters.amount_min is not None:
            conditions.append("ABS(bedrag) >= ?")
            params.append(float(filters.amount_min))

        if filters.amount_max is not None:
            conditions.append("ABS(bedrag) <= ?")
            params.append(float(filters.amount_max))

        # Tax-specific filters
        if filters.tax_deductible is not None:
            conditions.append("vat_deductible = ?")
            params.append(filters.tax_deductible)

        if filters.has_override is not None:
            if filters.has_override:
                conditions.append("tax_source = 'manual_override'")
            else:
                conditions.append("tax_source = 'calculated'")

        if filters.confidence_min is not None:
            conditions.append("confidence >= ?")
            params.append(filters.confidence_min)

        if filters.confidence_max is not None:
            conditions.append("confidence <= ?")
            params.append(filters.confidence_max)

        return " AND ".join(conditions), params

    def get_transactions(self, filters: TransactionFilters, pagination: PaginationParams) -> Tuple[List[Dict], Dict]:
        """Get paginated transactions with advanced filtering"""
        conn = self.db.connect()

        # Build query
        where_clause, params = self.build_where_clause(filters)

        # Get total count
        count_query = f"SELECT COUNT(*) FROM vw_tax_reporting WHERE {where_clause}"
        total_count = conn.execute(count_query, params).fetchone()[0]

        # Build ORDER BY clause
        order_by = "boekings_datum DESC, id DESC"  # default
        if pagination.sort_by:
            sort_direction = "ASC" if pagination.sort_order == "asc" else "DESC"
            order_by = f"{pagination.sort_by} {sort_direction}, id DESC"

        # Get paginated data
        data_query = f"""
            SELECT * FROM vw_tax_reporting
            WHERE {where_clause}
            ORDER BY {order_by}
            LIMIT ? OFFSET ?
        """

        # Directly get raw data without pandas DataFrame
        result = conn.execute(data_query, params + [pagination.per_page, pagination.offset]).fetchall()

        if result:
            columns = [desc[0] for desc in conn.description]
            transactions = [dict(zip(columns, row)) for row in result]
        else:
            transactions = []

        # Clean and enrich transaction data
        # transactions = self._clean_transaction_data(transactions)  # Temporarily disabled

        # Build pagination metadata
        total_pages = (total_count + pagination.per_page - 1) // pagination.per_page
        pagination_meta = {
            'total_items': total_count,
            'total_pages': total_pages,
            'current_page': pagination.page,
            'per_page': pagination.per_page,
            'has_next': pagination.page < total_pages,
            'has_prev': pagination.page > 1
        }

        return transactions, pagination_meta

    def _clean_transaction_data(self, transactions: List[Dict]) -> List[Dict]:
        """Clean and enrich transaction data for API response"""
        import math
        from datetime import datetime, date

        cleaned_transactions = []

        for tx in transactions:
            # Handle NaN values by replacing with None or appropriate defaults
            for key, value in tx.items():
                if isinstance(value, float) and math.isnan(value):
                    tx[key] = None

            # Add missing fields that the API expects
            tx['risk_level'] = self._calculate_risk_level(tx)
            tx['days_in_queue'] = self._calculate_days_in_queue(tx)
            tx['urgency_score'] = self._calculate_urgency_score(tx)

            # Ensure decimal fields are properly handled
            if tx.get('manual_tax_amount') is None:
                tx['manual_tax_amount'] = 0.0
            if tx.get('manual_tax_rate') is None:
                tx['manual_tax_rate'] = 0.0

            # Ensure integer fields are properly converted
            integer_fields = ['tax_year', 'tax_quarter', 'tax_month', 'review_priority']
            for field in integer_fields:
                if tx.get(field) is not None:
                    tx[field] = int(float(tx[field]))

            cleaned_transactions.append(tx)

        return cleaned_transactions

    def _calculate_risk_level(self, tx: Dict) -> str:
        """Calculate risk level for a transaction"""
        amount = abs(float(tx.get('bedrag', 0)))
        confidence = float(tx.get('confidence', 1.0)) if tx.get('confidence') is not None else 1.0
        review_priority = tx.get('review_priority', 5)

        if amount > 5000:
            return 'HIGH'
        elif confidence < 0.7:
            return 'MEDIUM'
        elif tx.get('review_flags') and str(tx.get('review_flags')).strip():
            return 'MEDIUM'
        elif review_priority and review_priority <= 2:
            return 'HIGH'
        else:
            return 'LOW'

    def _calculate_days_in_queue(self, tx: Dict) -> int:
        """Calculate days in review queue"""
        from datetime import datetime, date

        booking_date = tx.get('boekings_datum')
        if isinstance(booking_date, str):
            booking_date = datetime.strptime(booking_date, '%Y-%m-%d').date()
        elif isinstance(booking_date, datetime):
            booking_date = booking_date.date()

        if booking_date:
            today = date.today()
            return (today - booking_date).days
        return 0

    def _calculate_urgency_score(self, tx: Dict) -> int:
        """Calculate urgency score (lower = more urgent)"""
        amount = abs(float(tx.get('bedrag', 0)))
        confidence = float(tx.get('confidence', 1.0)) if tx.get('confidence') is not None else 1.0
        review_priority = tx.get('review_priority', 5) or 5

        score = review_priority * 10

        # Amount factor
        if amount > 5000:
            score += 0
        elif amount > 1000:
            score += 5
        else:
            score += 10

        # Confidence factor
        if confidence < 0.5:
            score += 0
        elif confidence < 0.7:
            score += 5
        else:
            score += 10

        return int(score)

    def get_by_period(self, period: str, pagination: PaginationParams) -> Tuple[List[Dict], Dict]:
        """Get transactions for a specific tax period (e.g., '2024-Q3')"""
        filters = TransactionFilters(tax_period=period)
        return self.get_transactions(filters, pagination)

    def get_aggregations(self, filters: TransactionFilters) -> Dict[str, Any]:
        """Get aggregated data for the current filter set"""
        conn = self.db.connect()
        where_clause, params = self.build_where_clause(filters)

        agg_query = f"""
            SELECT
                COUNT(*) as total_transactions,
                SUM(final_tax_amount) as total_tax,
                SUM(ABS(bedrag)) as total_amount,
                SUM(CASE WHEN bedrag >= 0 THEN bedrag ELSE 0 END) as total_income,
                SUM(CASE WHEN bedrag < 0 THEN bedrag ELSE 0 END) as total_expenses,
                AVG(confidence) as avg_confidence,
                COUNT(CASE WHEN tax_source = 'manual_override' THEN 1 END) as override_count,
                COUNT(CASE WHEN review_status = 'pending' THEN 1 END) as pending_count
            FROM vw_tax_reporting
            WHERE {where_clause}
        """

        result = conn.execute(agg_query, params).fetchone()

        return {
            'transaction_count': result[0] or 0,
            'total_tax': float(result[1] or 0),
            'total_amount': float(result[2] or 0),
            'total_income': float(result[3] or 0),
            'total_expenses': float(result[4] or 0),
            'avg_confidence': float(result[5] or 0),
            'override_count': result[6] or 0,
            'pending_count': result[7] or 0,
            'effective_tax_rate': (float(result[1] or 0) / float(result[2] or 1)) * 100 if result[2] else 0
        }

    def approve_transaction(self, transaction_id: int, reviewed_by: str) -> Dict:
        """Approve a transaction by updating its review status"""
        conn = self.db.connect()

        # Update the transaction review status
        update_query = """
            UPDATE asn_transactie
            SET review_status = 'approved',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """

        conn.execute(update_query, [reviewed_by, transaction_id])

        return {
            'success': True,
            'transaction_id': transaction_id,
            'review_status': 'approved',
            'reviewed_by': reviewed_by
        }

    def flag_transaction(self, transaction_id: int, reviewed_by: str) -> Dict:
        """Flag a transaction for review"""
        conn = self.db.connect()

        # Update the transaction review status
        update_query = """
            UPDATE asn_transactie
            SET review_status = 'flagged',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """

        conn.execute(update_query, [reviewed_by, transaction_id])

        return {
            'success': True,
            'transaction_id': transaction_id,
            'review_status': 'flagged',
            'reviewed_by': reviewed_by
        }


class ReportingService:
    """Service for tax reporting and analytics"""

    def __init__(self, db_manager: DuckDBManager):
        self.db = db_manager

    def get_tax_summary_by_period(self, year: Optional[int] = None, quarter: Optional[int] = None) -> List[TaxSummaryResponse]:
        """Get tax summary data by period"""
        conn = self.db.connect()

        query = "SELECT * FROM vw_tax_summary WHERE 1=1"
        params = []

        if year:
            query += " AND tax_year = ?"
            params.append(year)

        if quarter:
            query += " AND tax_quarter = ?"
            params.append(quarter)

        query += " ORDER BY tax_year DESC, tax_quarter DESC"

        df = conn.execute(query, params).df()

        return [
            TaxSummaryResponse(**row)
            for row in df.to_dict('records')
        ] if not df.empty else []

    def get_period_comparison(self, period: str) -> PeriodComparisonResponse:
        """Get period-over-period comparison for a specific tax period"""
        # Parse period (e.g., '2024-Q3')
        year, quarter = period.split('-Q')
        year, quarter = int(year), int(quarter)

        # Get current period data
        current = self.get_tax_summary_by_period(year, quarter)
        current_data = current[0] if current else None

        # Get previous period
        prev_quarter = quarter - 1 if quarter > 1 else 4
        prev_year = year if quarter > 1 else year - 1
        previous = self.get_tax_summary_by_period(prev_year, prev_quarter)
        previous_data = previous[0] if previous else None

        # Get same period last year
        last_year = self.get_tax_summary_by_period(year - 1, quarter)
        last_year_data = last_year[0] if last_year else None

        # Calculate changes
        period_change = None
        year_change = None

        if current_data and previous_data and previous_data.total_tax > 0:
            period_change = ((current_data.total_tax - previous_data.total_tax) / previous_data.total_tax) * 100

        if current_data and last_year_data and last_year_data.total_tax > 0:
            year_change = ((current_data.total_tax - last_year_data.total_tax) / last_year_data.total_tax) * 100

        return PeriodComparisonResponse(
            current_period=current_data,
            previous_period=previous_data,
            same_period_last_year=last_year_data,
            period_over_period_change=period_change,
            year_over_year_change=year_change
        )


class BulkOperationService:
    """Service for bulk operations on transactions"""

    def __init__(self, db_manager: DuckDBManager, tax_service: TaxOverrideService):
        self.db = db_manager
        self.tax_service = tax_service

    def bulk_update(self, request: BulkUpdateRequest) -> Dict[str, Any]:
        """Perform bulk operations on multiple transactions"""
        conn = self.db.connect()
        results = {
            'success_count': 0,
            'error_count': 0,
            'errors': []
        }

        for transaction_id in request.transaction_ids:
            try:
                if request.action == 'update_tax' and request.tax_override:
                    # Bulk tax override
                    self.tax_service.create_override(transaction_id, request.tax_override)

                elif request.action in ['approve', 'reject', 'flag']:
                    # Bulk review status update
                    new_status = {
                        'approve': 'approved',
                        'reject': 'rejected',
                        'flag': 'flagged'
                    }[request.action]

                    conn.execute("""
                        UPDATE asn_transactie
                        SET review_status = ?,
                            reviewed_by = ?,
                            reviewed_at = CURRENT_TIMESTAMP,
                            review_notes = ?
                        WHERE id = ? AND is_current = TRUE
                    """, [new_status, request.updated_by, request.review_notes, transaction_id])

                results['success_count'] += 1

            except Exception as e:
                results['error_count'] += 1
                results['errors'].append({
                    'transaction_id': transaction_id,
                    'error': str(e)
                })

        return results


class CategoryService:
    """Service for managing transaction categories"""

    def __init__(self, db_manager: DuckDBManager):
        self.db = db_manager

    def get_categories(self, include_inactive: bool = False) -> List[CategoryResponse]:
        """Get all categories"""
        conn = self.db.connect()

        query = "SELECT id, name, description, color, icon, is_active, created_at, updated_at, created_by FROM categories"
        if not include_inactive:
            query += " WHERE is_active = TRUE"
        query += " ORDER BY name"

        results = conn.execute(query).fetchall()

        return [
            CategoryResponse(
                id=row[0],
                name=row[1],
                description=row[2],
                color=row[3],
                icon=row[4],
                is_active=row[5],
                created_at=row[6],
                updated_at=row[7],
                created_by=row[8]
            )
            for row in results
        ]

    def create_category(self, category_data: CategoryRequest) -> CategoryResponse:
        """Create a new category"""
        conn = self.db.connect()

        # Check if category already exists
        existing = conn.execute(
            "SELECT id FROM categories WHERE name = ?",
            [category_data.name]
        ).fetchone()

        if existing:
            raise ValueError(f"Category '{category_data.name}' already exists")

        # Create new category
        next_id = conn.execute("SELECT nextval('seq_category_id')").fetchone()[0]

        conn.execute("""
            INSERT INTO categories
            (id, name, description, color, icon, is_active, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            next_id, category_data.name, category_data.description,
            category_data.color, category_data.icon, category_data.is_active,
            category_data.created_by
        ])

        return self.get_category(next_id)

    def update_category(self, category_id: int, category_data: CategoryRequest) -> CategoryResponse:
        """Update an existing category"""
        conn = self.db.connect()

        # Check if category exists
        existing = conn.execute(
            "SELECT id FROM categories WHERE id = ?",
            [category_id]
        ).fetchone()

        if not existing:
            raise ValueError(f"Category with id {category_id} not found")

        # Check if new name conflicts with another category
        name_conflict = conn.execute(
            "SELECT id FROM categories WHERE name = ? AND id != ?",
            [category_data.name, category_id]
        ).fetchone()

        if name_conflict:
            raise ValueError(f"Category '{category_data.name}' already exists")

        conn.execute("""
            UPDATE categories
            SET name = ?, description = ?, color = ?, icon = ?,
                is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, [
            category_data.name, category_data.description, category_data.color,
            category_data.icon, category_data.is_active, category_id
        ])

        return self.get_category(category_id)

    def delete_category(self, category_id: int) -> bool:
        """Delete a category (soft delete by setting is_active to False)"""
        conn = self.db.connect()

        conn.execute("""
            UPDATE categories
            SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, [category_id])

        return True

    def get_category(self, category_id: int) -> Optional[CategoryResponse]:
        """Get a single category by ID"""
        conn = self.db.connect()

        result = conn.execute("""
            SELECT id, name, description, color, icon, is_active,
                   created_at, updated_at, created_by
            FROM categories WHERE id = ?
        """, [category_id]).fetchone()

        if result:
            return CategoryResponse(
                id=result[0],
                name=result[1],
                description=result[2],
                color=result[3],
                icon=result[4],
                is_active=result[5],
                created_at=result[6],
                updated_at=result[7],
                created_by=result[8]
            )
        return None


class AccountService:
    """Service for managing accounts"""

    def __init__(self, db_manager: DuckDBManager):
        self.db = db_manager

    def list_accounts(self, include_inactive: bool = False) -> List[AccountSummary]:
        """Get all accounts with summary statistics"""
        conn = self.db.connect()

        # First, sync accounts table with transactions (auto-discover accounts)
        self._sync_accounts_from_transactions(conn)

        where_clause = "" if include_inactive else "WHERE a.is_active = TRUE"

        query = f"""
            SELECT
                a.account_number,
                a.account_name,
                a.account_type,
                a.bank_name,
                a.is_active,
                COALESCE(t.transaction_count, 0) as total_transactions,
                t.last_transaction_date,
                t.current_balance
            FROM accounts a
            LEFT JOIN (
                SELECT
                    rekening_nr_self,
                    COUNT(*) as transaction_count,
                    MAX(boekings_datum) as last_transaction_date,
                    SUM(bedrag) as current_balance
                FROM asn_transactie
                WHERE is_current = TRUE
                GROUP BY rekening_nr_self
            ) t ON a.account_number = t.rekening_nr_self
            {where_clause}
            ORDER BY a.account_name, a.account_number
        """

        results = conn.execute(query).fetchall()

        accounts = []
        for row in results:
            accounts.append(AccountSummary(
                account_number=row[0],
                account_name=row[1],
                account_type=row[2],
                bank_name=row[3],
                is_active=row[4],
                total_transactions=row[5] or 0,
                last_transaction_date=row[6],
                current_balance=row[7]
            ))

        return accounts

    def get_account(self, account_number: str) -> Optional[AccountResponse]:
        """Get detailed account information"""
        conn = self.db.connect()

        # Sync first
        self._sync_accounts_from_transactions(conn)

        query = """
            SELECT
                a.account_number,
                a.account_name,
                a.account_type,
                a.bank_name,
                a.currency,
                a.description,
                a.is_active,
                a.created_at,
                a.updated_at,
                a.created_by,
                a.first_transaction_date,
                a.last_transaction_date,
                a.total_transactions,
                a.current_balance
            FROM accounts a
            WHERE a.account_number = ?
        """

        result = conn.execute(query, [account_number]).fetchone()

        if result:
            return AccountResponse(
                account_number=result[0],
                account_name=result[1],
                account_type=result[2],
                bank_name=result[3],
                currency=result[4],
                description=result[5],
                is_active=result[6],
                created_at=result[7],
                updated_at=result[8],
                created_by=result[9],
                first_transaction_date=result[10],
                last_transaction_date=result[11],
                total_transactions=result[12] or 0,
                current_balance=result[13]
            )

        return None

    def create_account(self, account_data: AccountRequest) -> AccountResponse:
        """Create a new account"""
        conn = self.db.connect()

        # Check if account already exists
        existing = conn.execute(
            "SELECT account_number FROM accounts WHERE account_number = ?",
            [account_data.account_number]
        ).fetchone()

        if existing:
            raise ValueError(f"Account {account_data.account_number} already exists")

        # Insert new account
        conn.execute("""
            INSERT INTO accounts
            (account_number, account_name, account_type, bank_name, currency,
             description, is_active, created_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, [
            account_data.account_number,
            account_data.account_name,
            account_data.account_type,
            account_data.bank_name,
            account_data.currency,
            account_data.description,
            account_data.is_active,
            account_data.created_by
        ])

        # Update stats
        self._update_account_stats(conn, account_data.account_number)

        return self.get_account(account_data.account_number)

    def update_account(self, account_number: str, account_data: AccountRequest) -> AccountResponse:
        """Update an existing account"""
        conn = self.db.connect()

        # Check if account exists
        existing = conn.execute(
            "SELECT account_number FROM accounts WHERE account_number = ?",
            [account_number]
        ).fetchone()

        if not existing:
            raise ValueError(f"Account {account_number} not found")

        # Update account
        conn.execute("""
            UPDATE accounts
            SET account_name = ?,
                account_type = ?,
                bank_name = ?,
                currency = ?,
                description = ?,
                is_active = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE account_number = ?
        """, [
            account_data.account_name,
            account_data.account_type,
            account_data.bank_name,
            account_data.currency,
            account_data.description,
            account_data.is_active,
            account_number
        ])

        return self.get_account(account_number)

    def get_account_stats(self, account_number: str) -> Optional[AccountStatsResponse]:
        """Get detailed statistics for an account"""
        conn = self.db.connect()

        # Get account info
        account = self.get_account(account_number)
        if not account:
            return None

        # Transactions by year
        year_stats = conn.execute("""
            SELECT EXTRACT(YEAR FROM boekings_datum) as year, COUNT(*) as count
            FROM asn_transactie
            WHERE rekening_nr_self = ? AND is_current = TRUE
            GROUP BY year
            ORDER BY year
        """, [account_number]).fetchall()
        transactions_by_year = {int(row[0]): row[1] for row in year_stats}

        # Transactions by category
        category_stats = conn.execute("""
            SELECT COALESCE(category, 'Uncategorized') as cat, COUNT(*) as count
            FROM asn_transactie
            WHERE rekening_nr_self = ? AND is_current = TRUE
            GROUP BY cat
            ORDER BY count DESC
        """, [account_number]).fetchall()
        transactions_by_category = {row[0]: row[1] for row in category_stats}

        # Financial summary
        financial = conn.execute("""
            SELECT
                SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as total_credits,
                SUM(CASE WHEN bedrag < 0 THEN bedrag ELSE 0 END) as total_debits,
                AVG(ABS(bedrag)) as avg_transaction,
                MIN(boekings_datum) as first_date,
                MAX(boekings_datum) as last_date
            FROM asn_transactie
            WHERE rekening_nr_self = ? AND is_current = TRUE
        """, [account_number]).fetchone()

        # Review status
        review = conn.execute("""
            SELECT
                SUM(CASE WHEN review_status = 'pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN review_status = 'flagged' THEN 1 ELSE 0 END) as flagged
            FROM asn_transactie
            WHERE rekening_nr_self = ? AND is_current = TRUE
        """, [account_number]).fetchone()

        return AccountStatsResponse(
            account_number=account_number,
            account_name=account.account_name,
            total_transactions=account.total_transactions,
            transactions_by_year=transactions_by_year,
            transactions_by_category=transactions_by_category,
            total_credits=financial[0] or Decimal(0),
            total_debits=financial[1] or Decimal(0),
            current_balance=account.current_balance,
            average_transaction=financial[2] or Decimal(0),
            first_transaction_date=financial[3],
            last_transaction_date=financial[4],
            pending_review=review[0] or 0,
            flagged_transactions=review[1] or 0
        )

    def _sync_accounts_from_transactions(self, conn):
        """Auto-discover and sync accounts from transactions table"""
        # Get all unique account numbers from transactions
        account_numbers = conn.execute("""
            SELECT DISTINCT rekening_nr_self
            FROM asn_transactie
            WHERE rekening_nr_self IS NOT NULL
        """).fetchall()

        for (account_number,) in account_numbers:
            # Check if account exists
            existing = conn.execute(
                "SELECT account_number FROM accounts WHERE account_number = ?",
                [account_number]
            ).fetchone()

            if not existing:
                # Create account with default name
                conn.execute("""
                    INSERT INTO accounts
                    (account_number, account_name, bank_name, created_by)
                    VALUES (?, ?, ?, ?)
                """, [
                    account_number,
                    f"Account {account_number[-4:]}",  # Last 4 digits as default name
                    'ASN',
                    'system'
                ])

            # Update stats for this account
            self._update_account_stats(conn, account_number)

    def _update_account_stats(self, conn, account_number: str):
        """Update computed statistics for an account"""
        stats = conn.execute("""
            SELECT
                MIN(boekings_datum) as first_date,
                MAX(boekings_datum) as last_date,
                COUNT(*) as total_count,
                SUM(bedrag) as balance
            FROM asn_transactie
            WHERE rekening_nr_self = ? AND is_current = TRUE
        """, [account_number]).fetchone()

        if stats:
            conn.execute("""
                UPDATE accounts
                SET first_transaction_date = ?,
                    last_transaction_date = ?,
                    total_transactions = ?,
                    current_balance = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE account_number = ?
            """, [stats[0], stats[1], stats[2], stats[3], account_number])