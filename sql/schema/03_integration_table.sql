-- Integration table for cleaned and typed transaction data
-- This is the main table for processed transactions with review workflow

CREATE TABLE IF NOT EXISTS asn_transactie (
    id BIGINT PRIMARY KEY DEFAULT nextval('asn_transactie_id_seq'),

    -- Source tracking
    source_load_id UUID,
    source_file VARCHAR,
    first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Transaction data (properly typed)
    boekings_datum DATE NOT NULL,
    rekening_nr_self VARCHAR NOT NULL,
    rekening_nr VARCHAR,
    naam_rekening VARCHAR,
    adres VARCHAR,
    postcode VARCHAR,
    plaats VARCHAR,
    valuta_rekening VARCHAR NOT NULL,
    saldo_voor_mutatie DECIMAL(12,2),
    valuta_mutatie VARCHAR NOT NULL,
    bedrag DECIMAL(12,2) NOT NULL,
    journaal_datum DATE,
    valuta_datum DATE,
    transactie_code INTEGER,
    transactie_afk VARCHAR,
    transactie_volgnr INTEGER,
    betalingskenmerk VARCHAR,
    omschrijving TEXT,
    afschriftnr INTEGER,
    categorie_asn VARCHAR,

    -- Enrichment data
    category VARCHAR,
    confidence DECIMAL(4,3),
    vat_deductible BOOLEAN DEFAULT FALSE,
    vat_rate DECIMAL(4,3),

    -- Review tracking
    review_status VARCHAR DEFAULT 'pending',  -- pending, flagged, reviewing, approved, rejected
    review_priority INTEGER DEFAULT 5,       -- 1=urgent, 5=normal, 9=low
    reviewed_by VARCHAR,
    reviewed_at TIMESTAMP,
    review_notes TEXT,
    tax_override_amount DECIMAL(12,2),
    tax_override_rate DECIMAL(4,3),
    tax_override_reason VARCHAR,
    review_flags TEXT,                        -- JSON array of flags

    -- Data quality
    data_quality_score DECIMAL(3,2),
    validation_status VARCHAR DEFAULT 'pending',

    -- Business key and versioning
    business_key VARCHAR NOT NULL,
    record_hash VARCHAR,
    is_current BOOLEAN DEFAULT TRUE

    -- Constraints will be handled in application logic
);