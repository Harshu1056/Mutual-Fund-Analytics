-- ============================================================================
-- Bluestock Fintech Mutual Fund Analytics Platform
-- Star Schema DDL (SQLite / PostgreSQL-compatible design)
-- File: sql/schema.sql
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_portfolio;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_sip_industry;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_industry_folios;
DROP TABLE IF EXISTS fact_benchmark;
DROP TABLE IF EXISTS dim_fund;
DROP TABLE IF EXISTS dim_date;

-- ----------------------------------------------------------------------------
-- DIMENSION TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE dim_fund (
    amfi_code           TEXT PRIMARY KEY,
    fund_house          TEXT NOT NULL,
    scheme_name         TEXT NOT NULL,
    category            TEXT NOT NULL,
    sub_category        TEXT NOT NULL,
    plan                TEXT NOT NULL CHECK (plan IN ('Regular', 'Direct')),
    launch_date         TEXT NOT NULL,
    benchmark           TEXT NOT NULL,
    expense_ratio_pct   REAL NOT NULL CHECK (expense_ratio_pct >= 0),
    exit_load_pct       REAL NOT NULL CHECK (exit_load_pct >= 0),
    min_sip_amount      INTEGER NOT NULL CHECK (min_sip_amount >= 0),
    min_lumpsum_amount  INTEGER NOT NULL CHECK (min_lumpsum_amount >= 0),
    fund_manager        TEXT NOT NULL,
    risk_category       TEXT NOT NULL,
    sebi_category_code  TEXT NOT NULL
);

CREATE TABLE dim_date (
    date_id      INTEGER PRIMARY KEY,   -- YYYYMMDD integer surrogate key
    date         TEXT NOT NULL UNIQUE,  -- ISO-8601 YYYY-MM-DD
    year         INTEGER NOT NULL,
    month        INTEGER NOT NULL,
    month_name   TEXT NOT NULL,
    year_month   TEXT NOT NULL,         -- YYYY-MM
    quarter      INTEGER NOT NULL,
    day_of_week  INTEGER NOT NULL,      -- 0=Mon .. 6=Sun
    is_weekday   INTEGER NOT NULL CHECK (is_weekday IN (0, 1))
);

-- ----------------------------------------------------------------------------
-- FACT TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE fact_nav (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code         TEXT NOT NULL,
    date              TEXT NOT NULL,
    nav               REAL NOT NULL CHECK (nav > 0),
    daily_return_pct  REAL,
    is_imputed        INTEGER NOT NULL DEFAULT 0 CHECK (is_imputed IN (0, 1)),
    UNIQUE (amfi_code, date),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date) REFERENCES dim_date (date)
);

CREATE TABLE fact_transactions (
    tx_id               INTEGER PRIMARY KEY AUTOINCREMENT,
    investor_id         TEXT NOT NULL,
    transaction_date    TEXT NOT NULL,
    amfi_code           TEXT NOT NULL,
    transaction_type    TEXT NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr          REAL NOT NULL CHECK (amount_inr > 0),
    state               TEXT NOT NULL,
    city                TEXT NOT NULL,
    city_tier           TEXT NOT NULL CHECK (city_tier IN ('T30', 'B30')),
    age_group           TEXT NOT NULL,
    gender              TEXT NOT NULL,
    annual_income_lakh  REAL NOT NULL CHECK (annual_income_lakh >= 0),
    payment_mode        TEXT NOT NULL,
    kyc_status          TEXT NOT NULL CHECK (kyc_status IN ('Verified', 'Pending')),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (transaction_date) REFERENCES dim_date (date)
);

CREATE TABLE fact_performance (
    amfi_code                  TEXT PRIMARY KEY,
    scheme_name                TEXT NOT NULL,
    fund_house                 TEXT NOT NULL,
    category                   TEXT NOT NULL,
    plan                       TEXT NOT NULL,
    return_1yr_pct             REAL,
    return_3yr_pct             REAL,
    return_5yr_pct             REAL,
    benchmark_3yr_pct          REAL,
    alpha                      REAL,
    beta                       REAL,
    sharpe_ratio               REAL,
    sortino_ratio              REAL,
    std_dev_ann_pct            REAL,
    max_drawdown_pct           REAL,
    aum_crore                  REAL,
    expense_ratio_pct          REAL,
    morningstar_rating         INTEGER,
    risk_grade                 TEXT,
    negative_sharpe_flag       INTEGER NOT NULL DEFAULT 0,
    expense_ratio_flag         INTEGER NOT NULL DEFAULT 0,
    return_anomaly_flag        INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code)
);

CREATE TABLE fact_portfolio (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code          TEXT NOT NULL,
    stock_symbol       TEXT NOT NULL,
    stock_name         TEXT NOT NULL,
    sector             TEXT NOT NULL,
    weight_pct         REAL NOT NULL CHECK (weight_pct > 0),
    market_value_cr    REAL NOT NULL CHECK (market_value_cr >= 0),
    current_price_inr  REAL NOT NULL CHECK (current_price_inr > 0),
    portfolio_date     TEXT NOT NULL,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (portfolio_date) REFERENCES dim_date (date)
);

CREATE TABLE fact_aum (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    date            TEXT NOT NULL,
    fund_house      TEXT NOT NULL,
    aum_lakh_crore  REAL NOT NULL CHECK (aum_lakh_crore >= 0),
    aum_crore       REAL NOT NULL CHECK (aum_crore >= 0),
    num_schemes     INTEGER NOT NULL CHECK (num_schemes > 0),
    UNIQUE (date, fund_house),
    FOREIGN KEY (date) REFERENCES dim_date (date)
);

CREATE TABLE fact_sip_industry (
    month                      TEXT PRIMARY KEY,
    sip_inflow_crore           REAL NOT NULL CHECK (sip_inflow_crore >= 0),
    active_sip_accounts_crore  REAL NOT NULL CHECK (active_sip_accounts_crore >= 0),
    new_sip_accounts_lakh      REAL NOT NULL CHECK (new_sip_accounts_lakh >= 0),
    sip_aum_lakh_crore         REAL NOT NULL CHECK (sip_aum_lakh_crore >= 0),
    yoy_growth_pct             REAL
);

CREATE TABLE fact_category_inflows (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    month             TEXT NOT NULL,
    category          TEXT NOT NULL,
    net_inflow_crore  REAL NOT NULL,
    UNIQUE (month, category)
);

CREATE TABLE fact_industry_folios (
    month                 TEXT PRIMARY KEY,
    total_folios_crore    REAL NOT NULL CHECK (total_folios_crore >= 0),
    equity_folios_crore   REAL NOT NULL CHECK (equity_folios_crore >= 0),
    debt_folios_crore     REAL NOT NULL CHECK (debt_folios_crore >= 0),
    hybrid_folios_crore   REAL NOT NULL CHECK (hybrid_folios_crore >= 0),
    others_folios_crore   REAL NOT NULL CHECK (others_folios_crore >= 0)
);

CREATE TABLE fact_benchmark (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    date              TEXT NOT NULL,
    index_name        TEXT NOT NULL,
    close_value       REAL NOT NULL CHECK (close_value > 0),
    daily_return_pct  REAL,
    UNIQUE (date, index_name),
    FOREIGN KEY (date) REFERENCES dim_date (date)
);

-- ----------------------------------------------------------------------------
-- INDEXES FOR FAST ANALYTICAL QUERIES
-- ----------------------------------------------------------------------------

CREATE INDEX idx_fact_nav_amfi_date       ON fact_nav (amfi_code, date);
CREATE INDEX idx_fact_nav_date            ON fact_nav (date);
CREATE INDEX idx_fact_tx_amfi_date        ON fact_transactions (amfi_code, transaction_date);
CREATE INDEX idx_fact_tx_investor         ON fact_transactions (investor_id);
CREATE INDEX idx_fact_tx_state_tier       ON fact_transactions (state, city_tier);
CREATE INDEX idx_fact_portfolio_amfi      ON fact_portfolio (amfi_code);
CREATE INDEX idx_fact_portfolio_sector    ON fact_portfolio (sector);
CREATE INDEX idx_fact_aum_house_date      ON fact_aum (fund_house, date);
CREATE INDEX idx_fact_benchmark_idx_date  ON fact_benchmark (index_name, date);
