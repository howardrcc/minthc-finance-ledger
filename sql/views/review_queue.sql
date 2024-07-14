-- Review queue view - prioritized transactions needing review
-- Shows transactions that require manual attention with risk assessment

CREATE OR REPLACE VIEW vw_review_queue AS
SELECT
    id,
    boekings_datum,
    naam_rekening,
    omschrijving,
    bedrag,
    category,
    confidence,
    vat_deductible,
    vat_rate,
    review_status,
    review_priority,
    review_flags,
    reviewed_by,
    reviewed_at,
    review_notes,
    tax_override_amount,
    tax_override_rate,
    tax_override_reason,

    -- Calculated tax amount
    CASE
        WHEN tax_override_amount IS NOT NULL THEN tax_override_amount
        WHEN vat_deductible THEN ABS(bedrag) * COALESCE(vat_rate, 0.21)
        ELSE 0
    END as calculated_tax,

    -- Age of review request in days
    CAST(DATE_DIFF('day', first_seen_at, CURRENT_TIMESTAMP) AS INTEGER) as days_in_queue,

    -- Risk assessment
    CASE
        WHEN ABS(bedrag) > 5000 THEN 'HIGH'
        WHEN confidence < 0.7 THEN 'MEDIUM'
        WHEN review_flags IS NOT NULL AND review_flags != '' THEN 'MEDIUM'
        WHEN review_priority <= 2 THEN 'HIGH'
        ELSE 'LOW'
    END as risk_level,

    -- Urgency score for sorting (lower = more urgent)
    (review_priority * 10) +
    CASE
        WHEN ABS(bedrag) > 5000 THEN 0
        WHEN ABS(bedrag) > 1000 THEN 5
        ELSE 10
    END +
    CASE
        WHEN confidence < 0.5 THEN 0
        WHEN confidence < 0.7 THEN 5
        ELSE 10
    END as urgency_score

FROM asn_transactie
WHERE is_current = TRUE
    AND review_status IN ('pending', 'flagged', 'reviewing')
ORDER BY urgency_score ASC, days_in_queue DESC, ABS(bedrag) DESC;