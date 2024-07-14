-- Analytics views for reporting and insights

-- Monthly transaction summary
CREATE OR REPLACE VIEW vw_monthly_summary AS
SELECT
    EXTRACT(year FROM boekings_datum) as jaar,
    EXTRACT(month FROM boekings_datum) as maand,
    category,
    COUNT(*) as transaction_count,
    SUM(bedrag) as total_amount,
    SUM(CASE WHEN bedrag < 0 THEN ABS(bedrag) ELSE 0 END) as expenses,
    SUM(CASE WHEN bedrag > 0 THEN bedrag ELSE 0 END) as income,
    SUM(CASE WHEN vat_deductible THEN ABS(bedrag) * COALESCE(vat_rate, 0.21) ELSE 0 END) as total_vat,
    AVG(confidence) as avg_confidence
FROM asn_transactie
WHERE is_current = TRUE
    AND review_status = 'approved'
GROUP BY jaar, maand, category
ORDER BY jaar DESC, maand DESC;

-- Vendor analysis view
CREATE OR REPLACE VIEW vw_vendor_analysis AS
SELECT
    naam_rekening,
    COUNT(*) as transaction_count,
    SUM(ABS(bedrag)) as total_amount,
    AVG(confidence) as avg_confidence,
    MIN(boekings_datum) as first_transaction,
    MAX(boekings_datum) as last_transaction,

    -- Review metrics
    COUNT(CASE WHEN review_status = 'approved' THEN 1 END) as approved_count,
    COUNT(CASE WHEN review_status = 'flagged' THEN 1 END) as flagged_count,
    COUNT(CASE WHEN tax_override_amount IS NOT NULL THEN 1 END) as tax_override_count,

    -- Categorization consistency
    COUNT(DISTINCT category) as category_count,
    (SELECT category FROM (
        SELECT category, COUNT(*) as cnt
        FROM asn_transactie t2
        WHERE t2.naam_rekening = asn_transactie.naam_rekening
            AND t2.is_current = TRUE
        GROUP BY category
        ORDER BY cnt DESC
        LIMIT 1
    )) as most_common_category,

    -- Risk indicators
    CASE
        WHEN AVG(confidence) < 0.6 THEN 'HIGH'
        WHEN AVG(confidence) < 0.8 THEN 'MEDIUM'
        ELSE 'LOW'
    END as risk_level

FROM asn_transactie
WHERE is_current = TRUE
    AND naam_rekening IS NOT NULL
    AND naam_rekening != ''
GROUP BY naam_rekening
HAVING COUNT(*) >= 2  -- Only vendors with multiple transactions
ORDER BY total_amount DESC;

-- Category performance view
CREATE OR REPLACE VIEW vw_category_performance AS
SELECT
    category,
    COUNT(*) as transaction_count,
    SUM(ABS(bedrag)) as total_amount,
    AVG(confidence) as avg_confidence,

    -- Review performance
    COUNT(CASE WHEN review_status = 'approved' THEN 1 END) * 100.0 / COUNT(*) as approval_rate,
    COUNT(CASE WHEN review_flags IS NOT NULL THEN 1 END) as flagged_count,
    AVG(review_priority) as avg_priority,

    -- Tax metrics
    COUNT(CASE WHEN vat_deductible THEN 1 END) * 100.0 / COUNT(*) as vat_deductible_rate,
    SUM(CASE WHEN vat_deductible THEN ABS(bedrag) * COALESCE(vat_rate, 0.21) ELSE 0 END) as total_vat,

    -- Quality indicators
    MIN(confidence) as min_confidence,
    MAX(confidence) as max_confidence,
    STDDEV_SAMP(confidence) as confidence_variance

FROM asn_transactie
WHERE is_current = TRUE
    AND category IS NOT NULL
    AND category != ''
GROUP BY category
ORDER BY total_amount DESC;