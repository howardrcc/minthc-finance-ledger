-- Tax Reporting Views - Unified layer combining calculated and manual tax data
-- These views provide the foundation for all tax-related reporting and analytics

-- Unified tax reporting view (combines calculated + manual overrides)
CREATE OR REPLACE VIEW vw_tax_reporting AS
SELECT
    t.id,
    t.boekings_datum,
    t.naam_rekening,
    t.omschrijving,
    t.bedrag,
    t.category,
    t.confidence,
    t.review_status,
    t.review_priority,
    t.review_flags,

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

    -- Financial period identifiers for filtering
    EXTRACT(year FROM t.boekings_datum) as tax_year,
    EXTRACT(quarter FROM t.boekings_datum) as tax_quarter,
    EXTRACT(month FROM t.boekings_datum) as tax_month,
    CONCAT(EXTRACT(year FROM t.boekings_datum), '-Q', EXTRACT(quarter FROM t.boekings_datum)) as tax_period

FROM asn_transactie t
LEFT JOIN tax_overrides o ON t.id = o.transaction_id
WHERE t.is_current = TRUE;

-- Tax summary by financial periods (primary aggregation view)
CREATE OR REPLACE VIEW vw_tax_summary AS
SELECT
    tax_year,
    tax_quarter,
    tax_period,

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
GROUP BY tax_year, tax_quarter, tax_period
ORDER BY tax_year DESC, tax_quarter DESC;

-- Monthly breakdown for detailed analysis
CREATE OR REPLACE VIEW vw_tax_monthly AS
SELECT
    tax_year,
    tax_month,
    tax_quarter,

    -- Month identifier
    TO_CHAR(boekings_datum, 'YYYY-MM') as tax_month_period,

    COUNT(*) as transaction_count,
    SUM(final_tax_amount) as total_tax,
    SUM(ABS(bedrag)) as total_transaction_amount,
    AVG(confidence) as avg_confidence

FROM vw_tax_reporting
GROUP BY tax_year, tax_month, tax_quarter, TO_CHAR(boekings_datum, 'YYYY-MM')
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

-- Enhanced review queue view with tax override support
CREATE OR REPLACE VIEW vw_review_queue_enhanced AS
SELECT
    tr.*,

    -- Days in queue calculation
    CAST(DATE_DIFF('day', tr.boekings_datum, CURRENT_TIMESTAMP) AS INTEGER) as days_in_queue,

    -- Risk assessment
    CASE
        WHEN ABS(tr.bedrag) > 5000 THEN 'HIGH'
        WHEN tr.confidence < 0.7 THEN 'MEDIUM'
        WHEN tr.review_flags IS NOT NULL AND tr.review_flags != '' THEN 'MEDIUM'
        WHEN tr.review_priority <= 2 THEN 'HIGH'
        ELSE 'LOW'
    END as risk_level,

    -- Urgency score for sorting (lower = more urgent)
    (COALESCE(tr.review_priority, 5) * 10) +
    CASE
        WHEN ABS(tr.bedrag) > 5000 THEN 0
        WHEN ABS(tr.bedrag) > 1000 THEN 5
        ELSE 10
    END +
    CASE
        WHEN tr.confidence < 0.5 THEN 0
        WHEN tr.confidence < 0.7 THEN 5
        ELSE 10
    END as urgency_score

FROM vw_tax_reporting tr
WHERE tr.review_status IN ('pending', 'flagged', 'reviewing')
ORDER BY urgency_score ASC, days_in_queue DESC, ABS(tr.bedrag) DESC;

-- Comments for documentation
COMMENT ON VIEW vw_tax_reporting IS 'Unified view combining transaction data with tax calculations and manual overrides';
COMMENT ON VIEW vw_tax_summary IS 'Quarterly and yearly tax aggregations for reporting and analytics';
COMMENT ON VIEW vw_tax_monthly IS 'Monthly tax breakdown for detailed period analysis';
COMMENT ON VIEW vw_tax_yearly_comparison IS 'Year-over-year tax comparison with growth percentages';
COMMENT ON VIEW vw_review_queue_enhanced IS 'Enhanced review queue with tax override support and risk assessment';