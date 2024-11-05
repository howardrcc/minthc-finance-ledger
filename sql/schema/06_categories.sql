-- Categories table for managing transaction categories
-- This allows users to customize available categories

CREATE SEQUENCE IF NOT EXISTS seq_category_id START 1;

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(500),
    color VARCHAR(7),  -- Hex color code
    icon VARCHAR(50),  -- Icon name or emoji
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100)
);

-- Insert default categories
INSERT INTO categories (id, name, description, color, is_active) VALUES
    (nextval('seq_category_id'), 'Income', 'Revenue and income transactions', '#52c41a', TRUE),
    (nextval('seq_category_id'), 'Expense', 'General expenses', '#ff4d4f', TRUE),
    (nextval('seq_category_id'), 'Office Supplies', 'Office materials and supplies', '#1890ff', TRUE),
    (nextval('seq_category_id'), 'Travel', 'Travel and transportation costs', '#722ed1', TRUE),
    (nextval('seq_category_id'), 'Meals & Entertainment', 'Business meals and entertainment', '#fa8c16', TRUE),
    (nextval('seq_category_id'), 'Software & Subscriptions', 'Software licenses and subscriptions', '#13c2c2', TRUE),
    (nextval('seq_category_id'), 'Professional Services', 'Consultants and professional services', '#eb2f96', TRUE),
    (nextval('seq_category_id'), 'Rent & Utilities', 'Rent, electricity, water, internet', '#faad14', TRUE),
    (nextval('seq_category_id'), 'Equipment', 'Equipment and machinery', '#2f54eb', TRUE),
    (nextval('seq_category_id'), 'Insurance', 'Insurance premiums', '#fa541c', TRUE),
    (nextval('seq_category_id'), 'Marketing & Advertising', 'Marketing and advertising expenses', '#a0d911', TRUE),
    (nextval('seq_category_id'), 'Bank Fees', 'Bank charges and fees', '#f5222d', TRUE),
    (nextval('seq_category_id'), 'Taxes', 'Tax payments', '#8c8c8c', TRUE),
    (nextval('seq_category_id'), 'Other', 'Uncategorized transactions', '#d9d9d9', TRUE)
ON CONFLICT (name) DO NOTHING;

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_categories_active ON categories(is_active);
CREATE INDEX IF NOT EXISTS idx_categories_name ON categories(name);
