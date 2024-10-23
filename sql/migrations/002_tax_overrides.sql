-- Migration 002: Tax Override System
-- Creates tables for manual tax overrides and change tracking

-- Sequences for auto-increment IDs
CREATE SEQUENCE IF NOT EXISTS seq_tax_override_id START 1;
CREATE SEQUENCE IF NOT EXISTS seq_tax_override_log_id START 1;

-- Simple tax overrides table (clean separation from transaction data)
CREATE TABLE IF NOT EXISTS tax_overrides (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_tax_override_id'),
    transaction_id INTEGER,

    -- Override values
    override_amount DECIMAL(10,2),
    override_rate DECIMAL(5,4),
    override_reason VARCHAR(500),

    -- Simple tracking
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- One active override per transaction
    UNIQUE(transaction_id)
);

-- Optional lightweight change log for compliance
CREATE TABLE IF NOT EXISTS tax_override_log (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_tax_override_log_id'),
    transaction_id INTEGER,
    old_amount DECIMAL(10,2),
    new_amount DECIMAL(10,2),
    old_rate DECIMAL(5,4),
    new_rate DECIMAL(5,4),
    changed_by VARCHAR(100),
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    change_reason VARCHAR(500)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_tax_overrides_transaction_id ON tax_overrides(transaction_id);
CREATE INDEX IF NOT EXISTS idx_tax_override_log_transaction_id ON tax_override_log(transaction_id);
CREATE INDEX IF NOT EXISTS idx_tax_override_log_changed_at ON tax_override_log(changed_at);

-- Comments for documentation
COMMENT ON TABLE tax_overrides IS 'Manual tax amount and rate overrides for transactions';
COMMENT ON TABLE tax_override_log IS 'Change history for tax overrides (compliance tracking)';
COMMENT ON COLUMN tax_overrides.override_amount IS 'Manual tax amount override (takes precedence over calculated)';
COMMENT ON COLUMN tax_overrides.override_rate IS 'Manual tax rate override (decimal, e.g., 0.21 for 21%)';
COMMENT ON COLUMN tax_overrides.override_reason IS 'Business justification for the override';