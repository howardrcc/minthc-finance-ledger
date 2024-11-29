-- Accounts metadata table
-- Stores user-friendly information about bank accounts

CREATE TABLE IF NOT EXISTS accounts (
    account_number VARCHAR PRIMARY KEY,      -- IBAN or account number (e.g., NL97ASNB8831419706)
    account_name VARCHAR NOT NULL,           -- User-friendly display name (e.g., "Business Checking", "Personal Savings")
    account_type VARCHAR,                    -- Type: "checking", "savings", "credit", "investment"
    bank_name VARCHAR DEFAULT 'ASN',         -- Bank name
    currency VARCHAR DEFAULT 'EUR',          -- Account currency
    description TEXT,                        -- Optional notes/description
    is_active BOOLEAN DEFAULT TRUE,          -- Whether account is actively used

    -- Audit fields
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR,

    -- Computed statistics (updated by triggers or batch jobs)
    last_transaction_date DATE,
    first_transaction_date DATE,
    total_transactions INTEGER DEFAULT 0,
    current_balance DECIMAL(12,2)
);

-- Index for active accounts lookup
CREATE INDEX IF NOT EXISTS idx_accounts_active ON accounts(is_active);

-- Index for quick stats queries
CREATE INDEX IF NOT EXISTS idx_accounts_dates ON accounts(first_transaction_date, last_transaction_date);
