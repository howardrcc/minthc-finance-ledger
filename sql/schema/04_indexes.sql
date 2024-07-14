-- Performance indexes for efficient queries
-- Staging table indexes
CREATE INDEX IF NOT EXISTS idx_stg_business_key ON asn_transactie_stg(business_key);
CREATE INDEX IF NOT EXISTS idx_stg_source_file ON asn_transactie_stg(source_file);
CREATE INDEX IF NOT EXISTS idx_stg_processed ON asn_transactie_stg(is_processed);

-- Integration table indexes
CREATE INDEX IF NOT EXISTS idx_int_business_key ON asn_transactie(business_key);
CREATE INDEX IF NOT EXISTS idx_int_booking_date ON asn_transactie(boekings_datum);
CREATE INDEX IF NOT EXISTS idx_int_category ON asn_transactie(category);
CREATE INDEX IF NOT EXISTS idx_int_amount ON asn_transactie(bedrag);
CREATE INDEX IF NOT EXISTS idx_int_current ON asn_transactie(is_current);

-- Review workflow indexes
CREATE INDEX IF NOT EXISTS idx_int_review_status ON asn_transactie(review_status);
CREATE INDEX IF NOT EXISTS idx_int_review_priority ON asn_transactie(review_priority);
CREATE INDEX IF NOT EXISTS idx_int_reviewed_at ON asn_transactie(reviewed_at);

-- Counterparty and search indexes
CREATE INDEX IF NOT EXISTS idx_int_counterparty ON asn_transactie(naam_rekening);
CREATE INDEX IF NOT EXISTS idx_int_description ON asn_transactie(omschrijving);
CREATE INDEX IF NOT EXISTS idx_int_source_file ON asn_transactie(source_file);