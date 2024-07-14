-- Staging table for raw transaction ingestion
-- This table stores raw CSV data as strings for maximum flexibility

CREATE TABLE IF NOT EXISTS asn_transactie_stg (
    load_id UUID DEFAULT gen_random_uuid(),
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_file VARCHAR NOT NULL,
    source_file_hash VARCHAR,

    -- Raw transaction data (as strings for flexibility)
    boekings_datum VARCHAR NOT NULL,
    rekening_nr_self VARCHAR NOT NULL,
    rekening_nr VARCHAR,
    naam_rekening VARCHAR,
    adres VARCHAR,
    postcode VARCHAR,
    plaats VARCHAR,
    valuta_rekening VARCHAR NOT NULL,
    saldo_voor_mutatie VARCHAR,
    valuta_mutatie VARCHAR NOT NULL,
    bedrag VARCHAR NOT NULL,
    journaal_datum VARCHAR,
    valuta_datum VARCHAR,
    transactie_code VARCHAR,
    transactie_afk VARCHAR,
    transactie_volgnr VARCHAR,
    betalingskenmerk VARCHAR,
    omschrijving TEXT,
    afschriftnr VARCHAR,

    -- Data quality flags
    is_processed BOOLEAN DEFAULT FALSE,
    has_errors BOOLEAN DEFAULT FALSE,
    error_messages TEXT,

    -- Business key for deduplication (will be calculated in application)
    business_key VARCHAR
);