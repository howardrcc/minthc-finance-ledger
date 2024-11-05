export interface Transaction {
  id: number;
  boekings_datum: string;
  naam_rekening: string;
  omschrijving: string;
  bedrag: number;
  category?: string;
  calculated_tax_amount: number;
  calculated_tax_rate: number;
  manual_tax_amount?: number;
  manual_tax_rate?: number;
  override_reason?: string;
  override_by?: string;
  override_date?: string;
  final_tax_amount: number;
  final_tax_rate: number;
  tax_source: 'calculated' | 'manual_override';
  review_status: 'pending' | 'flagged' | 'reviewing' | 'approved' | 'rejected';
  confidence: number;
}

export interface TransactionFilters {
  search?: string;
  tax_year?: number[];
  tax_quarter?: string[];
  categories?: string[];
  amount_range?: [number, number];
  tax_status?: string[];
  counterparties?: string[];
  review_status?: string[];
  tax_deductible?: boolean[];
  risk_level?: string[];
  date_range?: [string, string];
  tax_period?: string;
}

export interface PaginationParams {
  page: number;
  limit: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface PaginationMeta {
  current_page: number;
  per_page: number;
  total_items: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface Aggregations {
  total_amount: number;
  total_tax: number;
  transaction_count: number;
  override_count: number;
  pending_count: number;
  avg_confidence: number;
}

export interface PaginatedResponse<T = Transaction> {
  data: T[];
  pagination: PaginationMeta;
  filters_applied: Record<string, any>;
  aggregations: Aggregations;
}

export interface TaxOverrideRequest {
  override_amount?: number;
  override_rate?: number;
  override_reason: string;
  created_by: string;
  category?: string | null;
}

export interface TaxOverrideResponse {
  id: number;
  transaction_id: number;
  override_amount?: number;
  override_rate?: number;
  override_reason: string;
  created_by: string;
  created_at: string;
}

export interface TaxSummary {
  tax_year: number;
  tax_quarter: number;
  tax_period: string;
  transaction_count: number;
  override_count: number;
  pending_review_count: number;
  total_tax: number;
  manual_tax: number;
  calculated_tax: number;
  total_transaction_amount: number;
  total_income: number;
  total_expenses: number;
  effective_tax_rate_percent: number;
  avg_confidence: number;
  low_confidence_count: number;
}

export interface PeriodComparison {
  current_period: TaxSummary;
  previous_period?: TaxSummary;
  same_period_last_year?: TaxSummary;
  changes: {
    vs_previous: PercentageChange;
    vs_last_year: PercentageChange;
  };
}

export interface PercentageChange {
  tax_amount: number;
  transaction_amount: number;
  transaction_count: number;
  effective_rate: number;
}

export interface BulkUpdateRequest {
  transaction_ids: number[];
  operation: 'approve' | 'reject' | 'flag' | 'set_category' | 'apply_tax_override';
  params?: Record<string, any>;
  updated_by: string;
}

export interface FilterFields {
  categories: string[];
  counterparties: string[];
  tax_years: number[];
  tax_quarters: string[];
  review_statuses: string[];
  tax_statuses: string[];
  risk_levels: string[];
}

export interface APIError {
  error: string;
  message: string;
  details?: Record<string, any>;
}