-- ============================================================================
-- Bluestock Fintech Mutual Fund Analytics Platform
-- 10 Analytical SQL Queries (SQLite)
-- File: sql/queries.sql
-- ============================================================================

-- Q1: Top 5 funds by AUM (with fund house, category, plan, 3Y return, Sharpe)
SELECT
    p.amfi_code,
    p.scheme_name,
    p.fund_house,
    p.category,
    p.plan,
    p.aum_crore,
    p.return_3yr_pct,
    p.sharpe_ratio
FROM fact_performance AS p
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Q2: Average NAV per month across all schemes (latest 12 months shown)
SELECT
    d.year_month,
    COUNT(DISTINCT n.amfi_code) AS num_schemes,
    ROUND(AVG(n.nav), 2) AS avg_nav_inr,
    ROUND(MIN(n.nav), 2) AS min_nav_inr,
    ROUND(MAX(n.nav), 2) AS max_nav_inr
FROM fact_nav AS n
INNER JOIN dim_date AS d
    ON n.date = d.date
GROUP BY d.year_month
ORDER BY d.year_month DESC
LIMIT 12;

-- Q3: Monthly SIP inflow YoY growth (computed via LAG window function)
WITH sip_lag AS (
    SELECT
        month,
        sip_inflow_crore,
        active_sip_accounts_crore,
        sip_aum_lakh_crore,
        LAG(sip_inflow_crore, 12) OVER (ORDER BY month) AS prev_year_sip_crore,
        yoy_growth_pct AS source_yoy_pct
    FROM fact_sip_industry
)
SELECT
    month,
    ROUND(sip_inflow_crore, 0) AS sip_inflow_crore,
    ROUND(prev_year_sip_crore, 0) AS prev_year_sip_crore,
    ROUND(((sip_inflow_crore - prev_year_sip_crore) * 100.0) / prev_year_sip_crore, 2) AS computed_yoy_pct,
    source_yoy_pct
FROM sip_lag
WHERE prev_year_sip_crore IS NOT NULL
ORDER BY month DESC
LIMIT 12;

-- Q4: Investor transactions summary by state (count, total INR, avg ticket, share %)
WITH state_agg AS (
    SELECT
        state,
        COUNT(*) AS tx_count,
        COUNT(DISTINCT investor_id) AS unique_investors,
        ROUND(SUM(amount_inr), 2) AS total_amount_inr,
        ROUND(AVG(amount_inr), 2) AS avg_amount_inr
    FROM fact_transactions
    GROUP BY state
)
SELECT
    state,
    tx_count,
    unique_investors,
    ROUND(total_amount_inr / 10000000.0, 2) AS total_amount_crore,
    avg_amount_inr,
    ROUND(total_amount_inr * 100.0 / SUM(total_amount_inr) OVER (), 2) AS share_pct
FROM state_agg
ORDER BY total_amount_inr DESC;

-- Q5: Low-cost funds with expense ratio < 1.0% (ranked by 3Y return)
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.sub_category,
    f.plan,
    f.expense_ratio_pct,
    p.return_3yr_pct,
    p.sharpe_ratio
FROM dim_fund AS f
INNER JOIN fact_performance AS p
    ON f.amfi_code = p.amfi_code
WHERE f.expense_ratio_pct < 1.0
ORDER BY p.return_3yr_pct DESC;

-- Q6: Top 5 AMCs by latest snapshot AUM and market share % (CTE + window)
WITH latest_date AS (
    SELECT MAX(date) AS max_date FROM fact_aum
),
amc_latest AS (
    SELECT
        a.date,
        a.fund_house,
        a.aum_lakh_crore,
        a.aum_crore,
        a.num_schemes
    FROM fact_aum AS a
    INNER JOIN latest_date AS ld
        ON a.date = ld.max_date
)
SELECT
    date,
    fund_house,
    aum_lakh_crore,
    num_schemes,
    ROUND(aum_lakh_crore * 100.0 / SUM(aum_lakh_crore) OVER (), 2) AS top10_share_pct
FROM amc_latest
ORDER BY aum_lakh_crore DESC
LIMIT 5;

-- Q7: Transaction type split (SIP / Lumpsum / Redemption) by city tier (T30 vs B30)
SELECT
    city_tier,
    transaction_type,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_amount_crore,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, tx_count DESC;

-- Q8: Investor behavior by age group (unique investors, SIP count, avg SIP amount)
SELECT
    age_group,
    COUNT(DISTINCT investor_id) AS unique_investors,
    SUM(CASE WHEN transaction_type = 'SIP' THEN 1 ELSE 0 END) AS sip_tx_count,
    ROUND(AVG(CASE WHEN transaction_type = 'SIP' THEN amount_inr END), 2) AS avg_sip_inr,
    ROUND(SUM(amount_inr) / 10000000.0, 2) AS total_volume_crore,
    ROUND(AVG(annual_income_lakh), 2) AS avg_income_lakh
FROM fact_transactions
GROUP BY age_group
ORDER BY age_group;

-- Q9: Top sectors across equity portfolio holdings (concentration analysis)
SELECT
    sector,
    COUNT(DISTINCT amfi_code) AS schemes_holding,
    COUNT(DISTINCT stock_symbol) AS unique_stocks,
    ROUND(AVG(weight_pct), 2) AS avg_weight_pct,
    ROUND(SUM(market_value_cr), 2) AS total_market_value_cr
FROM fact_portfolio
GROUP BY sector
ORDER BY total_market_value_cr DESC;

-- Q10: Best risk-adjusted fund (highest Sharpe ratio) in each sub-category
WITH ranked AS (
    SELECT
        p.category AS sub_category,
        p.amfi_code,
        p.scheme_name,
        p.fund_house,
        p.plan,
        p.sharpe_ratio,
        p.return_3yr_pct,
        p.max_drawdown_pct,
        ROW_NUMBER() OVER (
            PARTITION BY p.category
            ORDER BY p.sharpe_ratio DESC, p.return_3yr_pct DESC
        ) AS rn
    FROM fact_performance AS p
)
SELECT
    sub_category,
    amfi_code,
    scheme_name,
    fund_house,
    plan,
    sharpe_ratio,
    return_3yr_pct,
    max_drawdown_pct
FROM ranked
WHERE rn = 1
ORDER BY sharpe_ratio DESC;
