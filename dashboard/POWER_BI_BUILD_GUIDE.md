# Power BI Desktop Build Guide — `bluestock_mf_dashboard.pbix`

> **Note:** `.pbix` files are proprietary binary files created inside Power BI Desktop (Windows GUI). Everything below gives you a 15-minute copy-paste build using the cleaned CSVs, custom theme, and pre-written DAX measures.

---

## Step 1 — Load Data (8+ Tables)
Open **Power BI Desktop → Get Data → Text/CSV** (or **ODBC → SQLite** pointing to `data/db/bluestock_mf.db`) and load from `data/processed/`:
1. `01_fund_master.csv` *(dim_fund)*
2. `02_nav_history.csv` *(fact_nav)*
3. `03_aum_by_fund_house.csv` *(fact_aum)*
4. `04_monthly_sip_inflows.csv` *(fact_sip_industry)*
5. `05_category_inflows.csv` *(fact_category_inflows)*
6. `06_industry_folio_count.csv` *(fact_industry_folios)*
7. `08_investor_transactions.csv` *(fact_transactions)*
8. `09_portfolio_holdings.csv` *(fact_portfolio)*
9. `10_benchmark_indices.csv` *(fact_benchmark)*
10. `fund_scorecard.csv` *(enriched fact_performance)*

Create a Calendar dimension (`dim_date`) in Power Query or DAX:
```dax
dim_date = CALENDAR(DATE(2022, 1, 1), DATE(2026, 5, 31))
```

---

## Step 2 — Model Relationships
In **Model View**, connect **one-to-many (`1:*`)** single-direction filters:
- `01_fund_master[amfi_code]` → `02_nav_history[amfi_code]`
- `01_fund_master[amfi_code]` → `08_investor_transactions[amfi_code]`
- `01_fund_master[amfi_code]` → `09_portfolio_holdings[amfi_code]`
- `01_fund_master[amfi_code]` → `fund_scorecard[amfi_code]` *(1:1)*
- `dim_date[Date]` → `02_nav_history[date]`
- `dim_date[Date]` → `03_aum_by_fund_house[date]`
- `dim_date[Date]` → `08_investor_transactions[transaction_date]`
- `dim_date[Date]` → `10_benchmark_indices[date]`

---

## Step 3 — Apply Theme & DAX Measures
1. Go to **View → Themes → Browse for themes** and select `dashboard/bluestock_theme.json`.
2. Create an empty table `_Measures` and paste the formulas from `dashboard/dax_measures.dax`.

---

## Step 4 — Build the 4 Report Pages (16:9 Canvas)

| Page | Visuals | Slicers (≥ 2 per page) |
| :--- | :--- | :--- |
| **1 · Industry Overview** | 4 KPI Cards (`₹81L Cr`, `₹31,002 Cr`, `26.12 Cr`, `1,908`), Line chart (Top-10 AMC AUM trend 2022–2025), Bar chart (Latest AUM by AMC) | `Year`, `Fund House` |
| **2 · Fund Performance** | Scatter plot (X = `cagr_3yr_pct`, Y = `ann_volatility_pct`, Size = `aum_crore`), Sortable Fund Scorecard table, Line chart (`NAV Indexed Base 100` vs Benchmark) | `Fund House`, `Category`, `Plan` |
| **3 · Investor Analytics** | Bar chart (`Total Tx Volume (Cr)` by `state`), Donut (`transaction_type`), Bar chart (`Avg SIP Amount (INR)` by `age_group`), Line chart (monthly volume) | `State`, `Age Group`, `City Tier` |
| **4 · SIP & Market Trends** | Line & Clustered Column (SIP Inflow bar + `NIFTY 50 Close` line), Matrix heatmap (`category × month` net inflows), Top-5 categories bar chart (FY25) | `Month / Year`, `Category` |

---

## Step 5 — Interactivity, Drill-Through & Export
- Add a hidden **Fund NAV Detail** drill-through page with `01_fund_master[scheme_name]` in the **Drill-through** well so right-clicking any row in Page 2's Scorecard opens its full NAV history & holdings.
- Turn on **Tooltips** on all visuals.
- Add the Bluestock logo header image, then **File → Save As** `dashboard/bluestock_mf_dashboard.pbix` and **File → Export → Export to PDF**.
