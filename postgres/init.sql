-- postgres/init.sql

-- Table for consumer accounts and flexible billing rules
CREATE TABLE IF NOT EXISTS accounts (
    premise_id VARCHAR(50) PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    current_balance DECIMAL(10, 2) DEFAULT 0.00,
    tariff_rules JSONB NOT NULL
);

-- GIN index on the JSONB column
CREATE INDEX IF NOT EXISTS idx_tariff_rules_gin ON accounts USING GIN (tariff_rules);

-- Table for generated monthly invoices
CREATE TABLE IF NOT EXISTS invoices (
    invoice_id SERIAL PRIMARY KEY,
    premise_id VARCHAR(50) REFERENCES accounts(premise_id),
    billing_period VARCHAR(7) NOT NULL, -- e.g., '2026-06'
    total_amount DECIMAL(10, 2) NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table for equipment metadata (used for C.4 benchmark)
CREATE TABLE IF NOT EXISTS equipment (
    asset_id VARCHAR(50) PRIMARY KEY,
    document JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_equipment_doc_gin ON equipment USING GIN (document);