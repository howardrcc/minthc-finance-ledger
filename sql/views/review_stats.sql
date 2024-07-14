-- Review statistics view for dashboard metrics
-- Provides summary statistics for the review workflow

CREATE OR REPLACE VIEW vw_review_stats AS
SELECT
    review_status,
    COUNT(*) as transaction_count,
    SUM(ABS(bedrag)) as total_amount,
    AVG(confidence) as avg_confidence,
    AVG(review_priority) as avg_priority,
    COUNT(CASE WHEN review_flags IS NOT NULL AND review_flags != '' THEN 1 END) as flagged_count,

    -- Financial impact
    SUM(CASE WHEN vat_deductible THEN ABS(bedrag) ELSE 0 END) as deductible_amount,
    SUM(CASE WHEN tax_override_amount IS NOT NULL THEN tax_override_amount
             WHEN vat_deductible THEN ABS(bedrag) * COALESCE(vat_rate, 0.21)
             ELSE 0 END) as total_tax,

    -- Quality metrics
    MIN(confidence) as min_confidence,
    MAX(confidence) as max_confidence,
    COUNT(CASE WHEN confidence < 0.7 THEN 1 END) as low_confidence_count

FROM asn_transactie
WHERE is_current = TRUE
GROUP BY review_status
ORDER BY
    CASE review_status
        WHEN 'flagged' THEN 1
        WHEN 'reviewing' THEN 2
        WHEN 'pending' THEN 3
        WHEN 'approved' THEN 4
        WHEN 'rejected' THEN 5
        ELSE 6
    END;