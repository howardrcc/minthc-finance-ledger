# Finance Ledger - Modern Frontend Implementation Specification

## Overview
Transform the current Flask-based review system into a modern React frontend with advanced tax review capabilities, business rule management, and slowly changing dimension (SCD) support.

## Core Requirements

### 1. Tax Review Focus
- **Primary Goal**: Review and confirm/modify estimated VAT/tax amounts
- **Manual Override**: Allow manual tax amount and rate adjustments
- **Tax Calculation Display**: Show calculated vs. manual tax amounts
- **Historical Tracking**: Maintain audit trail of all tax changes

### 2. Business Rules Engine
- **Rule Creation**: Create rules from reviewed transactions
- **SQL View Storage**: Store rules as materialized SQL views
- **Pattern Recognition**: Suggest rules based on transaction patterns
- **Rule Priority**: Handle conflicting rules with priority system

### 3. Tax Override Management
- **Simple Override Storage**: Separate table for manual tax adjustments
- **Clean Separation**: Original transaction data remains untouched
- **Reporting Layer**: Unified view combining calculated and manual tax data
- **Lightweight Tracking**: Simple change log for compliance

## Phase-by-Phase Implementation

---

## Phase 1: Foundation & API (4-6 weeks)

### Backend API Enhancements
```python
# New API endpoints structure
/api/v1/
├── transactions/
│   ├── GET /review-queue          # Paginated with period-based filters
│   ├── GET /{id}/history          # Full change history
│   ├── POST /{id}/tax-override    # Update tax information
│   ├── POST /bulk-update          # Bulk operations
│   └── GET /by-period/{period}    # Transactions by tax quarter/year
├── rules/
│   ├── GET /                      # List all business rules
│   ├── POST /                     # Create new rule
│   ├── PUT /{id}                  # Update rule
│   └── POST /suggest              # Suggest rules from patterns
└── filters/
    ├── GET /fields                # Available filter fields
    └── POST /search               # Advanced search with facets
```

### Database Schema Updates
```sql
-- Simple tax overrides table (clean separation from transaction data)
CREATE TABLE tax_overrides (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER REFERENCES asn_transactie(id),

    -- Override values
    override_amount DECIMAL(10,2),
    override_rate DECIMAL(5,4),
    override_reason VARCHAR(500),

    -- Simple tracking
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- One active override per transaction
    UNIQUE(transaction_id)
);

-- Optional lightweight change log for compliance
CREATE TABLE tax_override_log (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER,
    old_amount DECIMAL(10,2),
    new_amount DECIMAL(10,2),
    old_rate DECIMAL(5,4),
    new_rate DECIMAL(5,4),
    changed_by VARCHAR(100),
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    change_reason VARCHAR(500)
);

-- Business rules storage
CREATE TABLE business_rules (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    rule_type VARCHAR(50), -- 'categorization', 'tax_rate', 'validation'
    conditions JSONB,      -- Flexible condition storage
    actions JSONB,         -- Actions to take when rule matches
    priority INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT TRUE,
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Core Features
- **Advanced Filtering**: Elasticsearch-style filters with facets
- **Tax Override API**: RESTful tax modification endpoints
- **Reporting Layer**: Unified views combining calculated and manual tax data
- **Search Performance**: Indexed search with pagination

### Reporting Layer Views
```sql
-- Unified tax reporting view (combines calculated + manual overrides)
CREATE OR REPLACE VIEW vw_tax_reporting AS
SELECT
    t.id,
    t.boekings_datum,
    t.naam_rekening,
    t.omschrijving,
    t.bedrag,
    t.category,

    -- Calculated tax (from business rules)
    CASE
        WHEN t.vat_deductible THEN ABS(t.bedrag) * COALESCE(t.vat_rate, 0.21)
        ELSE 0
    END as calculated_tax_amount,
    COALESCE(t.vat_rate, 0.21) as calculated_tax_rate,

    -- Manual overrides (if any)
    o.override_amount as manual_tax_amount,
    o.override_rate as manual_tax_rate,
    o.override_reason,
    o.created_by as override_by,
    o.created_at as override_date,

    -- Final tax amounts (manual takes precedence)
    COALESCE(o.override_amount,
        CASE WHEN t.vat_deductible THEN ABS(t.bedrag) * COALESCE(t.vat_rate, 0.21) ELSE 0 END
    ) as final_tax_amount,
    COALESCE(o.override_rate, COALESCE(t.vat_rate, 0.21)) as final_tax_rate,

    -- Status indicators
    CASE WHEN o.id IS NOT NULL THEN 'manual_override' ELSE 'calculated' END as tax_source,
    t.review_status,
    t.confidence

FROM asn_transactie t
LEFT JOIN tax_overrides o ON t.id = o.transaction_id
WHERE t.is_current = TRUE;

-- Tax summary by financial periods (primary aggregation view)
CREATE OR REPLACE VIEW vw_tax_summary AS
SELECT
    EXTRACT(year FROM boekings_datum) as tax_year,
    EXTRACT(quarter FROM boekings_datum) as tax_quarter,

    -- Quarterly identifier for easy filtering
    CONCAT(EXTRACT(year FROM boekings_datum), '-Q', EXTRACT(quarter FROM boekings_datum)) as tax_period,

    -- Transaction counts
    COUNT(*) as transaction_count,
    COUNT(CASE WHEN tax_source = 'manual_override' THEN 1 END) as override_count,
    COUNT(CASE WHEN review_status = 'pending' THEN 1 END) as pending_review_count,

    -- Tax amounts
    SUM(final_tax_amount) as total_tax,
    SUM(CASE WHEN tax_source = 'manual_override' THEN final_tax_amount ELSE 0 END) as manual_tax,
    SUM(CASE WHEN tax_source = 'calculated' THEN final_tax_amount ELSE 0 END) as calculated_tax,

    -- Transaction amounts
    SUM(ABS(bedrag)) as total_transaction_amount,
    SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as total_income,
    SUM(CASE WHEN bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as total_expenses,

    -- Effective tax rates
    CASE
        WHEN SUM(ABS(bedrag)) > 0
        THEN SUM(final_tax_amount) / SUM(ABS(bedrag)) * 100
        ELSE 0
    END as effective_tax_rate_percent,

    -- Quality metrics
    AVG(confidence) as avg_confidence,
    COUNT(CASE WHEN confidence < 0.7 THEN 1 END) as low_confidence_count

FROM vw_tax_reporting
GROUP BY EXTRACT(year FROM boekings_datum), EXTRACT(quarter FROM boekings_datum)
ORDER BY tax_year DESC, tax_quarter DESC;

-- Monthly breakdown for detailed analysis
CREATE OR REPLACE VIEW vw_tax_monthly AS
SELECT
    EXTRACT(year FROM boekings_datum) as tax_year,
    EXTRACT(month FROM boekings_datum) as tax_month,
    EXTRACT(quarter FROM boekings_datum) as tax_quarter,

    -- Month identifier
    TO_CHAR(boekings_datum, 'YYYY-MM') as tax_month_period,

    COUNT(*) as transaction_count,
    SUM(final_tax_amount) as total_tax,
    SUM(ABS(bedrag)) as total_transaction_amount,
    AVG(confidence) as avg_confidence

FROM vw_tax_reporting
GROUP BY EXTRACT(year FROM boekings_datum), EXTRACT(month FROM boekings_datum), EXTRACT(quarter FROM boekings_datum)
ORDER BY tax_year DESC, tax_month DESC;

-- Year-over-year comparison view
CREATE OR REPLACE VIEW vw_tax_yearly_comparison AS
SELECT
    tax_year,
    total_tax,
    total_transaction_amount,
    effective_tax_rate_percent,

    -- Year-over-year changes
    LAG(total_tax) OVER (ORDER BY tax_year) as previous_year_tax,
    LAG(total_transaction_amount) OVER (ORDER BY tax_year) as previous_year_amount,

    -- Percentage changes
    CASE
        WHEN LAG(total_tax) OVER (ORDER BY tax_year) > 0
        THEN ((total_tax - LAG(total_tax) OVER (ORDER BY tax_year)) / LAG(total_tax) OVER (ORDER BY tax_year)) * 100
        ELSE NULL
    END as tax_growth_percent

FROM (
    SELECT
        tax_year,
        SUM(total_tax) as total_tax,
        SUM(total_transaction_amount) as total_transaction_amount,
        AVG(effective_tax_rate_percent) as effective_tax_rate_percent
    FROM vw_tax_summary
    GROUP BY tax_year
) yearly_totals
ORDER BY tax_year DESC;
```

---

## Phase 2: React Frontend Foundation (3-4 weeks)

### Technology Stack
```json
{
  "frontend": {
    "framework": "React 18 + TypeScript",
    "state": "Zustand or Redux Toolkit",
    "routing": "React Router v6",
    "ui": "Ant Design or Material-UI",
    "data": "TanStack Query (React Query)",
    "forms": "React Hook Form + Zod validation",
    "tables": "TanStack Table v8",
    "charts": "Recharts or Chart.js"
  },
  "build": {
    "bundler": "Vite",
    "testing": "Vitest + React Testing Library",
    "linting": "ESLint + Prettier"
  }
}
```

### Core Components
```typescript
// Main application structure
src/
├── components/
│   ├── common/
│   │   ├── FilterPanel.tsx        # Advanced filtering UI
│   │   ├── DataTable.tsx          # Reusable data table
│   │   └── SearchBar.tsx          # Global search
│   ├── transactions/
│   │   ├── ReviewQueue.tsx        # Main review interface
│   │   ├── TransactionDetail.tsx  # Individual transaction view
│   │   ├── TaxEditor.tsx          # Tax amount editing
│   │   └── BulkActions.tsx        # Bulk operation controls
│   └── rules/
│       ├── RuleBuilder.tsx        # Visual rule creation
│       ├── RuleList.tsx           # Rule management
│       └── RuleSuggestions.tsx    # AI-suggested rules
├── hooks/
│   ├── useTransactions.ts         # Transaction data hooks
│   ├── useFilters.ts              # Filter state management
│   └── useRules.ts                # Business rules hooks
├── stores/
│   ├── transactionStore.ts        # Global transaction state
│   ├── filterStore.ts             # Filter preferences
│   └── userStore.ts               # User settings
└── types/
    ├── transaction.ts             # TypeScript interfaces
    ├── rule.ts                    # Rule type definitions
    └── api.ts                     # API response types
```

### Key Features
- **Responsive Design**: Mobile-first approach
- **Real-time Updates**: WebSocket support for live data
- **Keyboard Shortcuts**: Power-user navigation
- **Accessibility**: WCAG 2.1 AA compliance

---

## Phase 3: Advanced Tax Review Interface (2-3 weeks)

### Tax Review Components
```typescript
interface TaxReviewInterface {
  // Original calculation display
  originalTax: {
    amount: number;
    rate: number;
    method: 'automatic' | 'rule-based' | 'manual';
    confidence: number;
  };

  // Manual override capability
  override: {
    amount?: number;
    rate?: number;
    reason: string;
    reviewedBy: string;
  };

  // Historical changes
  history: TaxChange[];
}
```

### Visual Tax Editor
- **Side-by-side Comparison**: Original vs. Modified
- **Visual Calculator**: Interactive tax rate calculator
- **Confidence Indicators**: Visual confidence scores
- **Bulk Tax Updates**: Multi-transaction tax adjustments
- **Validation Rules**: Prevent invalid tax entries

### Tax Workflow
1. **Display Current**: Show system-calculated tax
2. **Manual Override**: Allow user modifications
3. **Reason Capture**: Require justification for changes
4. **Preview Impact**: Show before/after comparison
5. **Simple Save**: INSERT/UPDATE in tax_overrides table

---

## Phase 4: Business Rules Engine (3-4 weeks)

### Rule Builder Interface
```typescript
interface BusinessRule {
  name: string;
  description: string;
  conditions: {
    field: string;
    operator: 'equals' | 'contains' | 'startsWith' | 'regex' | 'amount_range';
    value: any;
    logic: 'AND' | 'OR';
  }[];
  actions: {
    type: 'set_category' | 'set_tax_rate' | 'flag_review' | 'auto_approve';
    value: any;
  }[];
  priority: number;
}
```

### Rule Management Features
- **Visual Rule Builder**: Drag-and-drop interface
- **Rule Templates**: Pre-built common rules
- **Rule Testing**: Test rules against historical data
- **Rule Conflicts**: Detect and resolve rule conflicts
- **Rule Performance**: Monitor rule effectiveness

### SQL View Generation
```sql
-- Auto-generated view from business rules
CREATE OR REPLACE VIEW vw_categorization_rules AS
SELECT
    transaction_id,
    CASE
        WHEN naam_rekening LIKE '%SUPERMARKET%' THEN 'groceries'
        WHEN omschrijving LIKE '%FUEL%' THEN 'transportation'
        WHEN bedrag > 5000 AND vat_rate IS NULL THEN 'requires_review'
        ELSE 'uncategorized'
    END as suggested_category,
    CASE
        WHEN naam_rekening LIKE '%B2B%' THEN 0.21
        WHEN omschrijving LIKE '%MEDICAL%' THEN 0.09
        ELSE 0.21
    END as suggested_vat_rate
FROM asn_transactie
WHERE is_current = TRUE;
```

---

## Phase 5: Advanced Features (2-3 weeks)

### Elasticsearch-style Filtering
```typescript
interface AdvancedFilters {
  // Text search with facets
  search: {
    query: string;
    fields: string[];
    fuzzy: boolean;
  };

  // Financial period filters (primary focus)
  periods: {
    taxYear: number[];              // [2023, 2024, 2025]
    taxQuarter: string[];           // ['2024-Q1', '2024-Q2', '2024-Q3', '2024-Q4']
    financialYear: number[];        // Custom financial year (e.g., Apr-Mar)
    customDateRange: [Date, Date];  // Fallback for custom periods
  };

  // Faceted navigation
  facets: {
    categories: string[];
    amountRange: [number, number];
    taxStatus: string[];            // 'calculated', 'manual_override', 'needs_review'
    counterparties: string[];
    reviewStatus: string[];         // 'pending', 'approved', 'flagged'
    taxDeductible: boolean[];       // [true, false]
  };

  // Quick period presets
  periodPresets: {
    currentQuarter: boolean;
    lastQuarter: boolean;
    currentYear: boolean;
    lastYear: boolean;
    ytd: boolean;                   // Year-to-date
  };

  // Saved filter sets
  savedFilters: FilterSet[];
}
```

### Performance Features
- **Virtual Scrolling**: Handle large datasets
- **Debounced Search**: Optimize API calls
- **Cached Results**: Smart caching strategy
- **Progressive Loading**: Load data as needed

### User Experience
- **Financial Period Presets**: Quick quarter/year selections
  - "Current Quarter", "Last Quarter", "YTD", "Last Year"
- **Export Options**: CSV, Excel, PDF exports with period grouping
- **Bulk Operations**: Multi-selection actions by period
- **Undo/Redo**: Change management
- **Period Navigation**: Previous/Next quarter buttons
- **Tax Calendar Integration**: Financial year awareness

---

## Phase 6: Analytics & Reporting (2-3 weeks)

### Dashboard Components
- **Quarterly Tax Overview**: Current quarter vs. previous quarters
- **Year-to-Date Summary**: YTD tax amounts and effective rates
- **Period Comparison**: Quarter-over-quarter and year-over-year analysis
- **Tax Compliance Status**: Pending reviews by quarter
- **Rule Effectiveness**: How well rules are performing by period
- **Review Metrics**: Time spent, accuracy rates by quarter
- **Data Quality Scores**: Completeness and accuracy by period

### Financial Period Widgets
```typescript
interface TaxDashboardWidgets {
  // Primary financial period view
  quarterlyOverview: {
    currentQuarter: QuarterlyData;
    lastQuarter: QuarterlyData;
    sameQuarterLastYear: QuarterlyData;
    percentageChanges: PercentageChange[];
  };

  // Year-to-date tracking
  ytdSummary: {
    totalTax: number;
    effectiveTaxRate: number;
    comparisonToLastYear: number;
    quarterlyBreakdown: QuarterlyData[];
  };

  // Quick period filters in UI
  periodSelector: {
    currentQuarter: string;     // "2024-Q3"
    lastQuarter: string;        // "2024-Q2"
    currentYear: number;        // 2024
    lastYear: number;          // 2023
    customRange: [Date, Date]; // Fallback
  };
}

interface QuarterlyData {
  period: string;              // "2024-Q3"
  totalTax: number;
  transactionCount: number;
  overrideCount: number;
  pendingReviews: number;
  effectiveTaxRate: number;
  avgConfidence: number;
}
```

### Reporting Features
- **Custom Reports**: User-defined report builder
- **Scheduled Reports**: Automated report generation
- **Interactive Charts**: Drill-down capabilities
- **Export Options**: Multiple format support

---

## Technical Architecture

### Frontend Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React App     │    │   API Gateway   │    │  DuckDB + API   │
│                 │    │                 │    │                 │
│ ┌─────────────┐ │    │ ┌─────────────┐ │    │ ┌─────────────┐ │
│ │ Components  │ │◄──►│ │ Rate Limit  │ │◄──►│ │ Transaction │ │
│ │ State Mgmt  │ │    │ │ Auth        │ │    │ │ Rules       │ │
│ │ Routing     │ │    │ │ Validation  │ │    │ │ Tax Engine  │ │
│ └─────────────┘ │    │ └─────────────┘ │    │ └─────────────┘ │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Data Flow
1. **Frontend** sends filter/search requests
2. **API Gateway** validates and routes requests
3. **Backend** queries DuckDB with optimized SQL
4. **Business Rules** applied via SQL views
5. **Tax Overrides** joined via reporting layer views
6. **Results** returned with calculated + manual tax data
7. **Frontend** renders with virtual scrolling

---

## Implementation Timeline

| Phase | Duration | Dependencies | Deliverables |
|-------|----------|-------------|--------------|
| Phase 1 | 4-6 weeks | None | Enhanced API, tax overrides schema, reporting views |
| Phase 2 | 3-4 weeks | Phase 1 | React foundation |
| Phase 3 | 2-3 weeks | Phase 2 | Tax review interface |
| Phase 4 | 3-4 weeks | Phase 3 | Rules engine |
| Phase 5 | 2-3 weeks | Phase 4 | Advanced filtering |
| Phase 6 | 2-3 weeks | Phase 5 | Analytics dashboard |

**Total Timeline**: 16-23 weeks (4-6 months)

---

## Success Metrics

### Performance
- **Page Load**: <2 seconds initial load
- **Search Response**: <500ms for filtered results
- **Data Updates**: Real-time reflection of changes

### User Experience
- **Review Speed**: 50% faster than current system
- **Error Rate**: <1% tax calculation errors
- **User Satisfaction**: >4.5/5 rating

### Business Impact
- **Tax Accuracy**: 95%+ correct tax calculations
- **Review Efficiency**: 3x faster review process
- **Rule Adoption**: 80% of transactions handled by rules

---

## Risk Mitigation

### Technical Risks
- **Performance**: Implement caching and optimization early
- **Data Migration**: Gradual migration with fallback options
- **Browser Compatibility**: Progressive enhancement approach

### Business Risks
- **User Adoption**: Extensive training and documentation
- **Data Accuracy**: Comprehensive testing and validation
- **Regulatory Compliance**: Legal review of tax calculations

---

## Next Steps

1. **Stakeholder Review**: Validate requirements and timeline
2. **Technical Proof of Concept**: Build core filtering prototype
3. **Design System**: Establish UI/UX patterns
4. **Development Environment**: Set up React + API infrastructure
5. **Phase 1 Implementation**: Begin with API enhancements

This specification provides a roadmap for transforming the current system into a modern, efficient tax review platform with advanced business rule capabilities.