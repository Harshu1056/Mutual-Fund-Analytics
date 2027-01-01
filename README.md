# Bluestock Fintech — Mutual Fund Analytics Platform

An end-to-end **full-stack Mutual Fund Analytics Platform** built on Indian mutual fund data anchored to real **AMFI India**, **mfapi.in**, and **NSE/BSE** benchmarks (**Dec 2025 SIP milestone: ₹31,002 Cr** · **Industry AUM: ₹81L Cr** · **SBI MF: ₹12.50L Cr**).

---

## Project Snapshot

| Metric | Value |
| :--- | :--- |
| **AMCs Tracked** | 10 real Indian fund houses (SBI, ICICI Pru, HDFC, Nippon, Kotak, Axis, ABSL, UTI, Mirae, DSP) |
| **Schemes** | 40 schemes (Direct & Regular, Equity & Debt, 12 sub-categories) |
| **Daily NAV Records** | 46,000 rows (`2022-01-03` → `2026-05-29`, 1,150 business days) |
| **Investor Transactions** | 32,778 transactions (`5,000` investors, `12` states, `24` cities, T30/B30) |
| **Benchmarks** | 7 indices (`NIFTY50`, `NIFTY100`, `NIFTY_MIDCAP150`, `BSE_SMALLCAP`, `NIFTY500`, `CRISIL_LIQUID`, `CRISIL_GILT`) |
| **Database** | Star Schema SQLite (`data/db/bluestock_mf.db`, 11 tables: 2 dimensions + 9 facts) |

---

## Dataset Descriptions (10 Raw & Cleaned CSVs)

| File | Rows × Cols | Description |
| :--- | :---: | :--- |
| `01_fund_master.csv` | `40 × 15` | Master list of 40 real schemes (AMFI codes, AMC, category, plan, expense ratio, benchmark, risk grade) |
| `02_nav_history.csv` | `46,000 × 3` *(cleaned: ×5)* | Daily NAV history (`2022-01-03` → `2026-05-29`) anchored to `mfapi.in` with holiday forward-fill & `daily_return_pct` |
| `03_aum_by_fund_house.csv` | `90 × 5` | Quarterly AUM (`aum_lakh_crore` & `aum_crore`) for 10 AMCs across 2022–2025 |
| `04_monthly_sip_inflows.csv` | `48 × 6` | Monthly SIP inflow (₹ Cr), active accounts (Cr), new registrations (Lakh), SIP AUM & YoY growth (Dec '25 = `₹31,002 Cr`) |
| `05_category_inflows.csv` | `144 × 3` | Monthly net inflows by fund category across FY 2024–25 (12 categories × 12 months) |
| `06_industry_folio_count.csv` | `21 × 6` | Industry folio milestones (`13.26 Cr` → `26.12 Cr`) broken down by Equity, Debt, Hybrid & Others |
| `07_scheme_performance.csv` | `40 × 19` *(cleaned: ×22)* | Pre-computed 1/3/5Y returns, Alpha, Beta, Sharpe, Sortino, Max DD, ratings & anomaly flags |
| `08_investor_transactions.csv` | `32,778 × 13` | SIP / Lumpsum / Redemption transactions for 5,000 investors across 12 states, T30/B30, age groups & KYC status |
| `09_portfolio_holdings.csv` | `322 × 8` | Top equity stock holdings, weights & sectors for 34 equity schemes (Dec 2025 snapshot) |
| `10_benchmark_indices.csv` | `8,050 × 3` *(cleaned: ×4)* | Daily closing levels for `NIFTY50`, `NIFTY100`, `NIFTY_MIDCAP150`, `BSE_SMALLCAP`, `NIFTY500`, `CRISIL_LIQUID` & `CRISIL_GILT` |

---

## Self-Review Checklist (Objectives O1–O8 & Deliverables D1–D7)

| ID | Deliverable / Objective | Location | Status |
| :--- | :--- | :--- | :---: |
| **O1 / D1** | Automated Python ETL Pipeline | [`run_pipeline.py`](run_pipeline.py), [`scripts/etl_pipeline.py`](scripts/etl_pipeline.py), [`scripts/data_ingestion.py`](scripts/data_ingestion.py), [`scripts/live_nav_fetch.py`](scripts/live_nav_fetch.py) | ✅ |
| **O2 / D2** | Star Schema SQLite DB + 10 Queries | [`sql/schema.sql`](sql/schema.sql), [`sql/queries.sql`](sql/queries.sql), [`data_dictionary.md`](data_dictionary.md) | ✅ |
| **O3 / D3** | EDA Notebook (16 Charts + 10 Findings) | [`notebooks/03_eda_analysis.ipynb`](notebooks/03_eda_analysis.ipynb), [`reports/eda_charts/`](reports/eda_charts/) | ✅ |
| **O4 / D4** | Performance & Risk Metrics + CSVs | [`notebooks/04_performance_analytics.ipynb`](notebooks/04_performance_analytics.ipynb), [`scripts/compute_metrics.py`](scripts/compute_metrics.py), `fund_scorecard.csv`, `alpha_beta.csv` | ✅ |
| **O5 / D5** | Interactive 4-Page Dashboard + Power BI Kit | [`dashboard/app.py`](dashboard/app.py), [`dashboard/Dashboard.pdf`](dashboard/Dashboard.pdf), 4 PNGs, [`bluestock_theme.json`](dashboard/bluestock_theme.json), [`dax_measures.dax`](dashboard/dax_measures.dax) | ✅ |
| **O6** | Investor Demographics & Behavior | State/Age/T30-B30 EDA, `cohort_analysis.csv`, `sip_continuity.csv` | ✅ |
| **O7** | Benchmark Comparison & Tracking Error | `data/processed/alpha_beta.csv`, [`reports/benchmark_comparison.png`](reports/benchmark_comparison.png) | ✅ |
| **D6** | Advanced Analytics & Fund Recommender | [`notebooks/05_advanced_analytics.ipynb`](notebooks/05_advanced_analytics.ipynb), [`scripts/recommender.py`](scripts/recommender.py), `var_cvar_report.csv`, `sector_hhi.csv`, [`rolling_sharpe_chart.png`](reports/rolling_sharpe_chart.png) | ✅ |
| **O8 / D7** | Final PDF Report (18p) + 12-Slide Deck | [`reports/Final_Report.pdf`](reports/Final_Report.pdf), [`reports/Bluestock_MF_Presentation.pptx`](reports/Bluestock_MF_Presentation.pptx) | ✅ |
| **B2** | **Bonus:** Interactive 4-Page Streamlit App | [`dashboard/app.py`](dashboard/app.py) (Groww dark theme + Mint accents) | ✅ |

---

## Folder Structure

```text
Mutual-Fund-Analytics/
├── .streamlit/
│   └── config.toml           # Dark Groww Mint theme configuration
├── data/
│   ├── raw/                  # 10 original CSVs + 6 live mfapi.in CSVs
│   ├── processed/            # 10 cleaned CSVs & derived analytics outputs
│   └── db/                   # bluestock_mf.db (SQLite; generated locally, gitignored)
├── notebooks/
│   ├── 01_data_ingestion.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_eda_analysis.ipynb
│   ├── 04_performance_analytics.ipynb
│   └── 05_advanced_analytics.ipynb
├── scripts/
│   ├── etl_pipeline.py       # Master 5-stage ETL & analytics orchestrator
│   ├── data_ingestion.py     # Staging & AMFI code validation
│   ├── live_nav_fetch.py     # Live mfapi.in REST API fetcher
│   ├── day2_clean_and_load.py# Cleaning, Star Schema DDL & SQLite loader
│   ├── compute_metrics.py    # Returns, CAGR, Sharpe, Sortino, Alpha/Beta, Scorecard
│   ├── day6_advanced_analytics.py # VaR/CVaR, Rolling Sharpe, Cohorts, SIP Continuity, HHI
│   └── recommender.py        # Risk-appetite Top-3 fund recommender
├── sql/
│   ├── schema.sql            # 11-table Star Schema DDL (PK/FK/CHECK/Indexes)
│   └── queries.sql           # 10 analytical SQL queries (CTEs & window functions)
├── dashboard/
│   ├── app.py                # Live 4-page Groww-style dark-theme Streamlit app (B2)
│   ├── generate_dashboard_pages.py
│   ├── Dashboard.pdf         # 4-page landscape dashboard PDF
│   ├── page1..4_*.png        # Branded 16:9 dashboard screenshots
│   ├── bluestock_theme.json  # Power BI custom theme JSON
│   ├── dax_measures.dax      # Copy-paste DAX measures
│   └── POWER_BI_BUILD_GUIDE.md
├── reports/
│   ├── Final_Report.pdf      # Comprehensive 18-page capstone PDF report
│   ├── Bluestock_MF_Presentation.pptx # 12-slide executive deck
│   ├── Presentation.pptx     # Mirror copy of 12-slide deck
│   ├── benchmark_comparison.png
│   ├── rolling_sharpe_chart.png
│   ├── eda_charts/           # 16 exported EDA PNG charts
│   ├── day1_data_quality_summary.txt
│   └── day2_sql_query_results.txt
├── data_dictionary.md
├── requirements.txt
├── run_pipeline.py           # Root master execution script
├── run_project.py            # One-click pipeline + Streamlit launcher
├── START_PROJECT.bat         # Windows double-click start button
└── README.md
```

---

## Setup & Quickstart

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. One-Click Start (Pipeline + Live Dashboard)
Double-click **`START_PROJECT.bat`** on Windows, or run:
```bash
python run_project.py                  # Full pipeline + launch dashboard
python run_project.py --skip-ui        # Full pipeline only (headless)
python run_project.py --with-live-api  # Also refresh live NAVs from api.mfapi.in
```

### 3. Run the Master ETL Pipeline Only
Rebuilds `data/processed/`, `data/db/bluestock_mf.db`, all metric CSVs, SQL outputs, and dashboard PNGs/PDF:
```bash
python run_pipeline.py
# Or directly:
python scripts/etl_pipeline.py
```

### 4. Open the Interactive 4-Page Dashboard
```bash
streamlit run dashboard/app.py
```
- **Page 1 · Industry Overview** — Year & AMC filters, animated AUM race (`2022 → 2025`), folio growth & latest snapshot
- **Page 2 · Fund Performance & Risk** — AMC/Category/Plan filters, `1M/6M/1Y/3Y/ALL` NAV vs `NIFTY 100`, return-vs-risk scatter & scorecard
- **Page 3 · Investor Analytics** — State/Age/City Tier (`T30`/`B30`) filters, state volume, order donut, age tickets & monthly trend
- **Page 4 · SIP, Markets & Risk Lab** — Dual-axis SIP vs `NIFTY 50`, FY25 inflow heatmap, Top 5 categories, live Top-3 fund picks, VaR/CVaR, Rolling 90-day Sharpe & HHI

### 5. Query the Fund Recommender CLI
```bash
python scripts/recommender.py --risk Moderate --top 3
```

---

## Key Analytical Highlights

- **Top-Ranked Fund (Composite Scorecard 0–100):** `Mirae Asset Large Cap Fund - Regular - Growth` (**Score 84.75**, 3Y CAGR `31.50%`, Sharpe `1.45`, Max DD `-11.27%`).
- **AUM Dominance:** `SBI Mutual Fund` leads at **₹12.50L Cr** (`19.92%` of top-10 AMC pool) as of Dec 2025.
- **SIP Milestone:** Monthly SIP inflows grew from **₹11,517 Cr** (Jan 2022) to **₹31,002 Cr** (Dec 2025, `+17.17% YoY`).
- **Folio Expansion:** Total mutual fund folios nearly doubled from **13.26 Cr** to **26.12 Cr**.
- **Tail Risk (VaR 95%):** Highest risk is `SBI Small Cap Fund Direct` (**-2.69% VaR / -3.24% CVaR**); lowest is `ICICI Pru Liquid Fund` (**-0.02% VaR / -0.04% CVaR**).
- **Live API Audit:** Verified `mfapi.in` live endpoints for 6 AMFI codes — documented a real-world mismatch on 5 of 6 brief codes (only `118632` matched `Nippon India Large Cap Fund Direct`).

---

## Note on Database File & Authenticity
- `data/db/bluestock_mf.db` (`~12.2 MB`) is **excluded from Git** via `.gitignore` (`*.db`). Run `python run_pipeline.py` to rebuild it locally.
- All AMFI scheme codes, AUM milestones, SIP records, and benchmark references reflect publicly available Indian MF data; investor transactions are synthetically generated for educational analytics at Bluestock Fintech.
