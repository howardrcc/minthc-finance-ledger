-- Migration 001: Add review workflow columns to existing asn_transactie table
-- This migration adds the new review tracking columns to support the review workflow

-- Add review tracking columns (IF NOT EXISTS will prevent errors if columns exist)
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_status VARCHAR DEFAULT 'pending';
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_priority INTEGER DEFAULT 5;
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS reviewed_by VARCHAR;
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMP;
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_notes TEXT;
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS tax_override_amount DECIMAL(12,2);
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS tax_override_rate DECIMAL(4,3);
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS tax_override_reason VARCHAR;
ALTER TABLE asn_transactie ADD COLUMN IF NOT EXISTS review_flags TEXT;

-- Add review-related indexes
CREATE INDEX IF NOT EXISTS idx_int_review_status ON asn_transactie(review_status);
CREATE INDEX IF NOT EXISTS idx_int_review_priority ON asn_transactie(review_priority);
CREATE INDEX IF NOT EXISTS idx_int_reviewed_at ON asn_transactie(reviewed_at);