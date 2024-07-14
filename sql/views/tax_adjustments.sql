-- Tax adjustments tracking view
-- Shows all manual tax overrides with audit information

CREATE OR REPLACE VIEW vw_tax_adjustments AS
SELECT
    id,
    boekings_datum,
    naam_rekening,
    omschrijving,
    bedrag,

    -- Original vs override tax calculations
    vat_rate as original_vat_rate,
    tax_override_rate,
    ABS(bedrag) * COALESCE(vat_rate, 0.21) as original_tax,
    tax_override_amount,
    tax_override_amount - (ABS(bedrag) * COALESCE(vat_rate, 0.21)) as tax_difference,

    -- Override details
    tax_override_reason,
    reviewed_by,
    reviewed_at,

    -- Impact classification
    CASE
        WHEN ABS(tax_override_amount - (ABS(bedrag) * COALESCE(vat_rate, 0.21))) > 100 THEN 'MAJOR'
        WHEN ABS(tax_override_amount - (ABS(bedrag) * COALESCE(vat_rate, 0.21))) > 20 THEN 'MODERATE'
        ELSE 'MINOR'
    END as adjustment_impact,

    -- Business context
    category,
    confidence,
    review_priority

FROM asn_transactie
WHERE is_current = TRUE
    AND tax_override_amount IS NOT NULL
ORDER BY reviewed_at DESC;