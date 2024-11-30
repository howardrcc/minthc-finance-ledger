"""
API Data Models for the Finance Ledger
Pydantic models for request/response validation
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, validator
from decimal import Decimal


class TaxOverrideRequest(BaseModel):
    """Request model for creating/updating tax overrides"""
    override_amount: Optional[Decimal] = Field(None, description="Manual tax amount override")
    override_rate: Optional[Decimal] = Field(None, ge=0, le=1, description="Manual tax rate (0-1)")
    override_reason: Optional[str] = Field(None, max_length=500, description="Reason for override (optional)")
    created_by: str = Field(..., max_length=100, description="User making the override")
    category: Optional[str] = Field(None, max_length=100, description="Transaction category")


class TaxOverrideResponse(BaseModel):
    """Response model for tax override data"""
    id: int
    transaction_id: int
    override_amount: Optional[Decimal]
    override_rate: Optional[Decimal]
    override_reason: str
    created_by: str
    created_at: datetime


class TransactionFilters(BaseModel):
    """Advanced filters for transaction queries"""
    # Financial period filters (primary)
    tax_year: Optional[List[int]] = None
    tax_quarter: Optional[List[str]] = None  # ['2024-Q1', '2024-Q2']
    tax_period: Optional[str] = None  # '2024-Q3'
    date_from: Optional[date] = None
    date_to: Optional[date] = None

    # Text search
    search_query: Optional[str] = None
    search_fields: List[str] = ['omschrijving', 'naam_rekening']

    # Faceted filters
    categories: Optional[List[str]] = None
    counterparties: Optional[List[str]] = None
    review_status: Optional[List[str]] = None
    tax_status: Optional[List[Literal['calculated', 'manual_override', 'needs_review']]] = None
    risk_level: Optional[List[Literal['HIGH', 'MEDIUM', 'LOW']]] = None

    # Amount filters
    amount_min: Optional[Decimal] = None
    amount_max: Optional[Decimal] = None

    # Tax-specific filters
    tax_deductible: Optional[bool] = None
    has_override: Optional[bool] = None
    confidence_min: Optional[float] = Field(None, ge=0, le=1)
    confidence_max: Optional[float] = Field(None, ge=0, le=1)

    @validator('tax_quarter')
    def validate_tax_quarter(cls, v):
        if v:
            for quarter in v:
                if not quarter.match(r'^\d{4}-Q[1-4]$'):
                    raise ValueError(f"Invalid quarter format: {quarter}. Use YYYY-Q# format.")
        return v


class PaginationParams(BaseModel):
    """Pagination parameters"""
    page: int = Field(1, ge=1, description="Page number (1-based)")
    per_page: int = Field(20, ge=1, le=10000, description="Items per page")
    sort_by: Optional[str] = Field(None, description="Field to sort by")
    sort_order: Optional[str] = Field(None, description="Sort order: asc or desc")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.per_page


class TransactionResponse(BaseModel):
    """Enhanced transaction response with tax data"""
    id: int
    boekings_datum: date
    naam_rekening: Optional[str]
    omschrijving: Optional[str]
    bedrag: Decimal
    category: Optional[str]
    confidence: Optional[float]
    review_status: Optional[str]
    review_priority: Optional[int]

    # Tax calculation fields
    calculated_tax_amount: Optional[Decimal] = 0
    calculated_tax_rate: Optional[Decimal] = 0
    manual_tax_amount: Optional[Decimal] = None
    manual_tax_rate: Optional[Decimal] = None
    final_tax_amount: Optional[Decimal] = 0
    final_tax_rate: Optional[Decimal] = 0
    tax_source: Literal['calculated', 'manual_override']

    # Override details (if any)
    override_reason: Optional[str]
    override_by: Optional[str]
    override_date: Optional[datetime]

    # Financial periods
    tax_year: int
    tax_quarter: int
    tax_period: str

    # Review metadata
    risk_level: Optional[str] = 'LOW'
    days_in_queue: Optional[int] = 0
    urgency_score: Optional[int] = 50

    @validator('tax_year', 'tax_quarter', 'days_in_queue', 'urgency_score', pre=True)
    def convert_to_int(cls, v):
        if v is None:
            return None
        try:
            return int(float(v))
        except (ValueError, TypeError):
            return 0

    @validator('manual_tax_amount', 'manual_tax_rate', 'calculated_tax_amount', 'calculated_tax_rate', 'final_tax_amount', 'final_tax_rate', pre=True)
    def convert_to_decimal(cls, v):
        if v is None:
            return None
        try:
            import math
            if isinstance(v, float) and math.isnan(v):
                return None
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0')


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper"""
    data: List[TransactionResponse]
    pagination: Dict[str, Any] = Field(
        description="Pagination metadata including total, pages, current page, etc."
    )
    filters_applied: Dict[str, Any] = Field(
        description="Summary of filters that were applied"
    )
    aggregations: Optional[Dict[str, Any]] = Field(
        None, description="Aggregated data like totals, averages, etc."
    )


class BulkUpdateRequest(BaseModel):
    """Request model for bulk operations"""
    transaction_ids: List[int] = Field(..., min_items=1, max_items=100)
    action: Literal['approve', 'reject', 'flag', 'update_tax']

    # For tax updates
    tax_override: Optional[TaxOverrideRequest] = None

    # For review status updates
    review_status: Optional[str] = None
    review_notes: Optional[str] = None
    updated_by: str = Field(..., max_length=100)


class TaxSummaryResponse(BaseModel):
    """Response model for tax summary data"""
    tax_year: int
    tax_quarter: int
    tax_period: str

    # Counts
    transaction_count: int
    override_count: int
    pending_review_count: int

    # Tax amounts
    total_tax: Decimal
    manual_tax: Decimal
    calculated_tax: Decimal

    # Transaction amounts
    total_transaction_amount: Decimal
    total_income: Decimal
    total_expenses: Decimal

    # Rates and quality
    effective_tax_rate_percent: float
    avg_confidence: Optional[float]
    low_confidence_count: int


class PeriodComparisonResponse(BaseModel):
    """Response for period-over-period comparisons"""
    current_period: TaxSummaryResponse
    previous_period: Optional[TaxSummaryResponse]
    same_period_last_year: Optional[TaxSummaryResponse]

    # Calculated changes
    period_over_period_change: Optional[float] = Field(
        None, description="Percentage change from previous period"
    )
    year_over_year_change: Optional[float] = Field(
        None, description="Percentage change from same period last year"
    )


class BusinessRuleCondition(BaseModel):
    """Model for business rule conditions"""
    field: str
    operator: Literal['equals', 'contains', 'startsWith', 'regex', 'amount_range', 'greater_than', 'less_than']
    value: Any
    logic: Literal['AND', 'OR'] = 'AND'


class BusinessRuleAction(BaseModel):
    """Model for business rule actions"""
    type: Literal['set_category', 'set_tax_rate', 'flag_review', 'auto_approve', 'set_confidence']
    value: Any


class BusinessRuleRequest(BaseModel):
    """Request model for creating/updating business rules"""
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    rule_type: Literal['categorization', 'tax_rate', 'validation', 'review_trigger']
    conditions: List[BusinessRuleCondition]
    actions: List[BusinessRuleAction]
    priority: int = Field(100, ge=1, le=1000)
    is_active: bool = True
    created_by: str = Field(..., max_length=100)


class BusinessRuleResponse(BaseModel):
    """Response model for business rule data"""
    id: int
    name: str
    description: Optional[str]
    rule_type: str
    conditions: List[BusinessRuleCondition]
    actions: List[BusinessRuleAction]
    priority: int
    is_active: bool
    created_by: str
    created_at: datetime

    # Performance metrics (if available)
    match_count: Optional[int] = None
    last_applied: Optional[datetime] = None


class CategoryRequest(BaseModel):
    """Request model for creating/updating categories"""
    name: str = Field(..., max_length=100, description="Category name")
    description: Optional[str] = Field(None, max_length=500, description="Category description")
    color: Optional[str] = Field(None, max_length=7, description="Hex color code")
    icon: Optional[str] = Field(None, max_length=50, description="Icon name or emoji")
    is_active: bool = Field(True, description="Whether category is active")
    created_by: str = Field(..., max_length=100, description="User creating the category")


class CategoryResponse(BaseModel):
    """Response model for category data"""
    id: int
    name: str
    description: Optional[str]
    color: Optional[str]
    icon: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: str


class AccountRequest(BaseModel):
    """Request model for creating/updating accounts"""
    account_number: str = Field(..., max_length=50, description="IBAN or account number")
    account_name: str = Field(..., max_length=200, description="User-friendly display name")
    account_type: Optional[str] = Field(None, max_length=50, description="Account type (checking, savings, etc.)")
    bank_name: Optional[str] = Field('ASN', max_length=100, description="Bank name")
    currency: Optional[str] = Field('EUR', max_length=3, description="Currency code")
    description: Optional[str] = Field(None, description="Optional notes")
    is_active: bool = Field(True, description="Whether account is active")
    created_by: str = Field(..., max_length=100, description="User creating/updating the account")


class AccountResponse(BaseModel):
    """Response model for account data"""
    account_number: str
    account_name: str
    account_type: Optional[str]
    bank_name: str
    currency: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: str

    # Statistics (computed)
    first_transaction_date: Optional[date]
    last_transaction_date: Optional[date]
    total_transactions: int
    current_balance: Optional[Decimal]


class AccountSummary(BaseModel):
    """Summary model for account list views"""
    account_number: str
    account_name: str
    account_type: Optional[str]
    bank_name: str
    is_active: bool
    total_transactions: int
    last_transaction_date: Optional[date]
    current_balance: Optional[Decimal]


class AccountStatsResponse(BaseModel):
    """Detailed statistics for an account"""
    account_number: str
    account_name: str

    # Transaction counts
    total_transactions: int
    transactions_by_year: Dict[int, int]
    transactions_by_category: Dict[str, int]

    # Financial summary
    total_credits: Decimal
    total_debits: Decimal
    current_balance: Optional[Decimal]
    average_transaction: Decimal

    # Date ranges
    first_transaction_date: Optional[date]
    last_transaction_date: Optional[date]

    # Review status
    pending_review: int
    flagged_transactions: int


class APIError(BaseModel):
    """Standard API error response"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)