-- Main business view for transaction analysis
-- This view provides user-friendly access to transaction data with calculated fields

CREATE OR REPLACE VIEW vw_asn_transactie AS
SELECT
    -- Basic columns first
    id,
    boekings_datum,
    omschrijving,
    bedrag,
    naam_rekening,
    rekening_nr,

    -- Simple categorization
    COALESCE(categorie_asn, 'onbekend') as categorie,

    -- Transaction type
    CASE WHEN bedrag < 0 THEN 'uitgaven' ELSE 'inkomsten' END as transactie_type,

    -- VAT calculations
    CASE
        WHEN tax_override_amount IS NOT NULL THEN tax_override_amount
        WHEN vat_deductible THEN ABS(bedrag) * COALESCE(vat_rate, 0.21)
        ELSE 0
    END as bedrag_btw,

    -- Amounts excluding VAT
    CASE
        WHEN vat_deductible THEN bedrag / (1 + COALESCE(vat_rate, 0.21))
        ELSE bedrag
    END as bedrag_ex_btw,

    -- Date parts for reporting
    EXTRACT(quarter FROM boekings_datum) as kwartaal,
    EXTRACT(year FROM boekings_datum) as jaar,
    EXTRACT(month FROM boekings_datum) as maand,

    -- Review and quality indicators
    review_status,
    review_priority,
    confidence,
    vat_deductible,
    vat_rate,

    -- Tax override information
    tax_override_amount,
    tax_override_rate,
    tax_override_reason,

    -- Other useful fields
    betalingskenmerk,
    categorie_asn,
    category,
    source_file,
    first_seen_at,
    reviewed_by,
    reviewed_at

FROM asn_transactie
WHERE bedrag != 0
    AND is_current = TRUE
ORDER BY boekings_datum DESC;