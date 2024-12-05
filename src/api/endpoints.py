"""
Enhanced API Endpoints for Finance Ledger
FastAPI endpoints with advanced filtering, tax overrides, and period-based queries
"""
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Depends, Query, Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.duckdb_manager import DuckDBManager
from api.models import (
    TransactionFilters, PaginationParams, TransactionResponse,
    TaxOverrideRequest, TaxOverrideResponse, TaxSummaryResponse,
    BulkUpdateRequest, PeriodComparisonResponse, PaginatedResponse,
    CategoryRequest, CategoryResponse, APIError,
    AccountRequest, AccountResponse, AccountSummary, AccountStatsResponse
)
from api.services import (
    TaxOverrideService, TransactionService, ReportingService, BulkOperationService, CategoryService, AccountService
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Finance Ledger API",
    description="Enhanced API for tax review and financial transaction management",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global services (initialized on startup)
db_manager = None
tax_service = None
transaction_service = None
reporting_service = None
bulk_service = None
category_service = None
account_service = None


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global db_manager, tax_service, transaction_service, reporting_service, bulk_service, category_service, account_service

    try:
        db_manager = DuckDBManager()
        tax_service = TaxOverrideService(db_manager)
        transaction_service = TransactionService(db_manager)
        reporting_service = ReportingService(db_manager)
        bulk_service = BulkOperationService(db_manager, tax_service)
        category_service = CategoryService(db_manager)
        account_service = AccountService(db_manager)
        logger.info("API services initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize API services: {e}")
        raise


def get_services():
    """Dependency injection for services"""
    if not all([db_manager, tax_service, transaction_service, reporting_service, bulk_service, category_service, account_service]):
        raise HTTPException(status_code=503, detail="Services not initialized")
    return {
        'db': db_manager,
        'tax': tax_service,
        'transactions': transaction_service,
        'reporting': reporting_service,
        'bulk': bulk_service,
        'categories': category_service,
        'accounts': account_service
    }


# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Finance Ledger API is running"}


# Temporary debug endpoint
@app.get("/api/debug/raw-transactions")
async def debug_raw_transactions(services: Dict = Depends(get_services)):
    """Debug endpoint to see raw transaction data"""
    try:
        conn = services['db'].connect()

        # Get just one record to debug
        result = conn.execute("SELECT * FROM vw_tax_reporting LIMIT 1").fetchall()

        # Also check what columns exist
        column_check = conn.execute("DESCRIBE vw_tax_reporting").fetchall()
        column_info = {row[0]: row[1] for row in column_check}

        if result:
            columns = [desc[0] for desc in conn.description]
            record = dict(zip(columns, result[0]))

            # Show raw data types
            debug_info = {}
            for key, value in record.items():
                debug_info[key] = {
                    "value": str(value),
                    "type": str(type(value)),
                    "is_nan": str(value) if value != value else "NaN"  # NaN check
                }

            return {
                "debug_data": debug_info,
                "available_columns": column_info
            }
        else:
            return {"error": "No data found"}

    except Exception as e:
        return {"error": str(e)}


# Transaction endpoints
@app.get("/api/v1/transactions/review-queue", response_model=PaginatedResponse)
async def get_review_queue(
    filters: TransactionFilters = Depends(),
    pagination: PaginationParams = Depends(),
    services: Dict = Depends(get_services)
):
    """Get paginated review queue with advanced filtering"""
    try:
        # Override filters for review queue (only pending/flagged/reviewing)
        if not filters.review_status:
            filters.review_status = ['pending', 'flagged', 'reviewing']

        transactions, pagination_meta = services['transactions'].get_transactions(filters, pagination)
        aggregations = services['transactions'].get_aggregations(filters)

        return PaginatedResponse(
            data=[TransactionResponse(**tx) for tx in transactions],
            pagination=pagination_meta,
            filters_applied=filters.dict(exclude_none=True),
            aggregations=aggregations
        )

    except Exception as e:
        logger.error(f"Review queue error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/transactions/by-period/{period}", response_model=PaginatedResponse)
async def get_transactions_by_period(
    period: str = PathParam(..., regex=r"^\d{4}-Q[1-4]$", description="Tax period (YYYY-Q#)"),
    pagination: PaginationParams = Depends(),
    services: Dict = Depends(get_services)
):
    """Get transactions for a specific tax period"""
    try:
        transactions, pagination_meta = services['transactions'].get_by_period(period, pagination)

        # Get aggregations for this period
        filters = TransactionFilters(tax_period=period)
        aggregations = services['transactions'].get_aggregations(filters)

        return PaginatedResponse(
            data=[TransactionResponse(**tx) for tx in transactions],
            pagination=pagination_meta,
            filters_applied={"tax_period": period},
            aggregations=aggregations
        )

    except Exception as e:
        logger.error(f"Period query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/transactions", response_model=PaginatedResponse)
async def search_transactions(
    filters: TransactionFilters = Depends(),
    pagination: PaginationParams = Depends(),
    services: Dict = Depends(get_services)
):
    """Advanced transaction search with filtering"""
    try:
        transactions, pagination_meta = services['transactions'].get_transactions(filters, pagination)
        aggregations = services['transactions'].get_aggregations(filters)

        return PaginatedResponse(
            data=[TransactionResponse(**tx) for tx in transactions],
            pagination=pagination_meta,
            filters_applied=filters.dict(exclude_none=True),
            aggregations=aggregations
        )

    except Exception as e:
        logger.error(f"Transaction search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/transactions/{transaction_id}/history")
async def get_transaction_history(
    transaction_id: int = PathParam(..., description="Transaction ID"),
    services: Dict = Depends(get_services)
):
    """Get full change history for a transaction"""
    try:
        conn = services['db'].connect()

        # Get tax override history
        history = conn.execute("""
            SELECT old_amount, new_amount, old_rate, new_rate,
                   changed_by, changed_at, change_reason
            FROM tax_override_log
            WHERE transaction_id = ?
            ORDER BY changed_at DESC
        """, [transaction_id]).fetchall()

        return {
            "transaction_id": transaction_id,
            "tax_override_history": [
                {
                    "old_amount": row[0],
                    "new_amount": row[1],
                    "old_rate": row[2],
                    "new_rate": row[3],
                    "changed_by": row[4],
                    "changed_at": row[5],
                    "change_reason": row[6]
                } for row in history
            ]
        }

    except Exception as e:
        logger.error(f"Transaction history error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Tax override endpoints
@app.post("/api/v1/transactions/{transaction_id}/tax-override", response_model=TaxOverrideResponse)
async def create_tax_override(
    transaction_id: int,
    override_data: TaxOverrideRequest,
    services: Dict = Depends(get_services)
):
    """Create or update tax override for a transaction"""
    try:
        # Verify transaction exists
        conn = services['db'].connect()
        transaction = conn.execute(
            "SELECT id FROM asn_transactie WHERE id = ? AND is_current = TRUE",
            [transaction_id]
        ).fetchone()

        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")

        result = services['tax'].create_override(transaction_id, override_data)
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tax override creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/transactions/{transaction_id}/tax-override")
async def delete_tax_override(
    transaction_id: int = PathParam(..., description="Transaction ID"),
    deleted_by: str = Query(..., description="User performing the deletion"),
    services: Dict = Depends(get_services)
):
    """Delete tax override for a transaction"""
    try:
        success = services['tax'].delete_override(transaction_id, deleted_by)
        if not success:
            raise HTTPException(status_code=404, detail="Tax override not found")

        return {"message": "Tax override deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tax override deletion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/api/v1/transactions/{transaction_id}/approve")
async def approve_transaction(
    transaction_id: int,
    reviewed_by: str = Query(..., description="Name or ID of reviewer"),
    services: Dict = Depends(get_services)
):
    """Approve a transaction"""
    try:
        result = services['transactions'].approve_transaction(transaction_id, reviewed_by)
        return result

    except Exception as e:
        logger.error(f"Transaction approval error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/api/v1/transactions/{transaction_id}/flag")
async def flag_transaction(
    transaction_id: int,
    reviewed_by: str = Query(..., description="Name or ID of reviewer"),
    services: Dict = Depends(get_services)
):
    """Flag a transaction for review"""
    try:
        result = services['transactions'].flag_transaction(transaction_id, reviewed_by)
        return result

    except Exception as e:
        logger.error(f"Transaction flag error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Bulk operations
@app.post("/api/v1/transactions/bulk-update")
async def bulk_update_transactions(
    request: BulkUpdateRequest,
    services: Dict = Depends(get_services)
):
    """Perform bulk operations on multiple transactions"""
    try:
        results = services['bulk'].bulk_update(request)
        return results

    except Exception as e:
        logger.error(f"Bulk update error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Reporting endpoints
@app.get("/api/v1/reporting/tax-summary", response_model=List[TaxSummaryResponse])
async def get_tax_summary(
    year: Optional[int] = Query(None, description="Filter by tax year"),
    quarter: Optional[int] = Query(None, ge=1, le=4, description="Filter by quarter (1-4)"),
    services: Dict = Depends(get_services)
):
    """Get tax summary data by period"""
    try:
        return services['reporting'].get_tax_summary_by_period(year, quarter)

    except Exception as e:
        logger.error(f"Tax summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/reporting/period-comparison/{period}", response_model=PeriodComparisonResponse)
async def get_period_comparison(
    period: str = PathParam(..., regex=r"^\d{4}-Q[1-4]$", description="Tax period (YYYY-Q#)"),
    services: Dict = Depends(get_services)
):
    """Get period-over-period comparison"""
    try:
        return services['reporting'].get_period_comparison(period)

    except Exception as e:
        logger.error(f"Period comparison error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Filter metadata endpoints
@app.get("/api/v1/filters/fields")
async def get_filter_fields(services: Dict = Depends(get_services)):
    """Get available filter fields and their possible values"""
    try:
        conn = services['db'].connect()

        # Get available categories
        categories = conn.execute(
            "SELECT DISTINCT category FROM vw_tax_reporting WHERE category IS NOT NULL ORDER BY category"
        ).fetchall()

        # Get available counterparties
        counterparties = conn.execute(
            "SELECT DISTINCT naam_rekening FROM vw_tax_reporting WHERE naam_rekening IS NOT NULL ORDER BY naam_rekening LIMIT 100"
        ).fetchall()

        # Get available tax years and quarters
        periods = conn.execute(
            "SELECT DISTINCT tax_year, tax_quarter, tax_period FROM vw_tax_summary ORDER BY tax_year DESC, tax_quarter DESC"
        ).fetchall()

        return {
            "categories": [row[0] for row in categories],
            "counterparties": [row[0] for row in counterparties],
            "tax_years": list(set(row[0] for row in periods)),
            "tax_quarters": [row[2] for row in periods],  # tax_period format
            "review_statuses": ["pending", "flagged", "reviewing", "approved", "rejected"],
            "tax_statuses": ["calculated", "manual_override"],
            "risk_levels": ["HIGH", "MEDIUM", "LOW"]
        }

    except Exception as e:
        logger.error(f"Filter fields error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Database stats endpoint
@app.get("/api/v1/stats/database")
async def get_database_stats(services: Dict = Depends(get_services)):
    """Get comprehensive database statistics"""
    try:
        stats = services['db'].get_database_stats()
        return stats
    except Exception as e:
        logger.error(f"Database stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Category management endpoints
@app.get("/api/v1/categories")
async def get_categories(
    include_inactive: bool = Query(False, description="Include inactive categories"),
    services: Dict = Depends(get_services)
):
    """Get all categories"""
    try:
        categories = services['categories'].get_categories(include_inactive)
        return [cat.dict() for cat in categories]
    except Exception as e:
        logger.error(f"Get categories error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/categories")
async def create_category(
    category_data: CategoryRequest,
    services: Dict = Depends(get_services)
):
    """Create a new category"""
    try:
        result = services['categories'].create_category(category_data)
        return result.dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Create category error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/v1/categories/{category_id}")
async def update_category(
    category_id: int,
    category_data: CategoryRequest,
    services: Dict = Depends(get_services)
):
    """Update an existing category"""
    try:
        result = services['categories'].update_category(category_id, category_data)
        return result.dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Update category error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/categories/{category_id}")
async def delete_category(
    category_id: int,
    services: Dict = Depends(get_services)
):
    """Delete a category (soft delete)"""
    try:
        services['categories'].delete_category(category_id)
        return {"message": "Category deleted successfully"}
    except Exception as e:
        logger.error(f"Delete category error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ACCOUNT MANAGEMENT ENDPOINTS
# ============================================================================

@app.get("/api/v1/accounts", response_model=List[AccountSummary])
async def list_accounts(
    include_inactive: bool = Query(False, description="Include inactive accounts"),
    services: Dict = Depends(get_services)
):
    """Get list of all accounts with summary statistics"""
    try:
        accounts = services['accounts'].list_accounts(include_inactive=include_inactive)
        return accounts
    except Exception as e:
        logger.error(f"Account list error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/accounts/{account_number}", response_model=AccountResponse)
async def get_account(
    account_number: str = PathParam(..., description="Account number or IBAN"),
    services: Dict = Depends(get_services)
):
    """Get detailed information for a specific account"""
    try:
        account = services['accounts'].get_account(account_number)
        if not account:
            raise HTTPException(status_code=404, detail=f"Account {account_number} not found")
        return account
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Account get error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/accounts", response_model=AccountResponse, status_code=201)
async def create_account(
    account_data: AccountRequest,
    services: Dict = Depends(get_services)
):
    """Create a new account"""
    try:
        account = services['accounts'].create_account(account_data)
        return account
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Account creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/v1/accounts/{account_number}", response_model=AccountResponse)
async def update_account(
    account_number: str = PathParam(..., description="Account number or IBAN"),
    account_data: AccountRequest = ...,
    services: Dict = Depends(get_services)
):
    """Update an existing account"""
    try:
        account = services['accounts'].update_account(account_number, account_data)
        return account
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Account update error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/accounts/{account_number}/stats", response_model=AccountStatsResponse)
async def get_account_stats(
    account_number: str = PathParam(..., description="Account number or IBAN"),
    services: Dict = Depends(get_services)
):
    """Get detailed statistics for an account"""
    try:
        stats = services['accounts'].get_account_stats(account_number)
        if not stats:
            raise HTTPException(status_code=404, detail=f"Account {account_number} not found")
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Account stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ERROR HANDLING
# ============================================================================

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors"""
    logger.error(f"Unhandled exception: {exc}")
    return APIError(
        error="internal_server_error",
        message="An unexpected error occurred"
    ).dict()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")