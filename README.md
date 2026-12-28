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
| **Database** | Star Schema SQLite (`db/bluestock_mf.db`, 11 tables: 2 dimensions + 9 facts) |

---

## Deliverables Summary (D1–D7 + Bonus B2)

| ID | Deliverable | Location | Status |
| :--- | :--- | :--- | :---: |
| **D1** | Automated Python ETL Pipeline | [`scripts/etl_pipeline.py`](scripts/etl_pipeline.py), [`scripts/data_ingestion.py`](scripts/data_ingestion.py), [`scripts/live_nav_fetch.py`](scripts/live_nav_fetch.py) | ✅ |
| **D2** | Star Schema SQL & 10 Analytical Queries | [`sql/schema.sql`](sql/schema.sql), [`sql/queries.sql`](sql/queries.sql), [`data_dictionary.md`](data_dictionary.md) | ✅ |
| **D3** | EDA Notebook (16 Charts + 10 Insights) | [`notebooks/EDA_Analysis.ipynb`](notebooks/EDA_Analysis.ipynb), [`reports/eda_charts/`](reports/eda_charts/) | ✅ |
| **D4** | Performance & Risk Metrics + CSVs | [`notebooks/Performance_Analytics.ipynb`](notebooks/Performance_Analytics.ipynb), [`scripts/compute_metrics.py`](scripts/compute_metrics.py), `data/processed/fund_scorecard.csv`, `alpha_beta.csv` | ✅ |
| **D5** | 4-Page Dashboard Exports + Power BI Kit | [`dashboard/Dashboard.pdf`](dashboard/Dashboard.pdf), 4 PNG pages, [`dashboard/bluestock_theme.json`](dashboard/bluestock_theme.json), [`dashboard/dax_measures.dax`](dashboard/dax_measures.dax), [`dashboard/POWER_BI_BUILD_GUIDE.md`](dashboard/POWER_BI_BUILD_GUIDE.md) | ✅ |
| **D6** | Advanced Analytics & Fund Recommender | [`notebooks/Advanced_Analytics.ipynb`](notebooks/Advanced_Analytics.ipynb), [`scripts/recommender.py`](scripts/recommender.py), `var_cvar_report.csv`, `reports/rolling_sharpe_chart.png` | ✅ |
| **D7** | Final Report PDF + 12-Slide Deck | [`reports/Final_Report.pdf`](reports/Final_Report.pdf), [`reports/Presentation.pptx`](reports/Presentation.pptx) | ✅ |
| **B2** | **Bonus:** Interactive 4-Page Streamlit App | [`dashboard/app.py`](dashboard/app.py) | ✅ |

---

## Folder Structure

```text
Mutual-Fund-Analytics/
├── data/
│   ├── raw/                  # 10 canonical raw CSVs + 6 live mfapi.in CSVs
│   └── processed/            # 10 cleaned CSVs + scorecard, alpha/beta, VaR, cohorts, HHI
├── db/                       # bluestock_mf.db (generated locally; ignored by Git)
├── notebooks/
│   ├── EDA_Analysis.ipynb
│   ├── Performance_Analytics.ipynb
│   └── Advanced_Analytics.ipynb
├── scripts/
│   ├── etl_pipeline.py       # Master end-to-end pipeline runner
│   ├── data_ingestion.py     # Day 1 staging & AMFI code validation
│   ├── live_nav_fetch.py     # mfapi.in REST API fetcher
│   ├── day2_clean_and_load.py# Day 2 cleaning, star schema DDL, SQLite load & SQL run
│   ├── compute_metrics.py    # Day 4 CAGR, Sharpe, Sortino, Alpha/Beta, Max DD, Scorecard
│   ├── day6_advanced_analytics.py # Day 6 VaR/CVaR, Rolling Sharpe, Cohorts, SIP Continuity, HHI
│   └── recommender.py        # Risk-appetite fund recommender CLI
├── sql/
│   ├── schema.sql            # 11-table Star Schema DDL (PK/FK/CHECK/Indexes)
│   └── queries.sql           # 10 analytical queries (CTEs & window functions)
├── dashboard/
│   ├── app.py                # Interactive 4-page Streamlit web dashboard (Bonus B2)
│   ├── generate_dashboard_pages.py
│   ├── Dashboard.pdf         # 4-page landscape dashboard PDF
│   ├── page1..4_*.png        # Branded 16:9 dashboard screenshots
│   ├── bluestock_theme.json  # Power BI custom theme JSON
│   ├── dax_measures.dax      # Copy-paste DAX measures
│   └── POWER_BI_BUILD_GUIDE.md
├── reports/
│   ├── Final_Report.pdf      # Comprehensive capstone report
│   ├── Presentation.pptx     # 12-slide executive presentation
│   ├── benchmark_comparison.png
│   ├── rolling_sharpe_chart.png
│   ├── eda_charts/           # 16 exported EDA PNG charts
│   ├── day1_data_quality_summary.txt
│   └── day2_sql_query_results.txt
├── data_dictionary.md
├── requirements.txt
└── README.md
```

---

## Quickstart

### One-Click Start (Windows)
Double-click **`START_PROJECT.bat`** (or run `python run_project.py` on any OS). It automatically runs the entire ETL pipeline, rebuilds `db/bluestock_mf.db`, recomputes all metrics & charts, and launches the interactive 4-page Streamlit dashboard in your browser.

```bash
python run_project.py                  # Full pipeline + launch dashboard
python run_project.py --skip-ui        # Full pipeline only (no browser)
python run_project.py --with-live-api  # Also refresh live NAVs from api.mfapi.in
```

### 1. Install Dependencies
```bash
pip install -r requirements.txt
pip install streamlit python-pptx reportlab
```

### 2. Run the Complete ETL & Analytics Pipeline
Regenerates `data/processed/`, `db/bluestock_mf.db`, all metric CSVs, SQL outputs, and dashboard PNGs/PDF in one command:
```bash
python scripts/etl_pipeline.py
# Optional: also refresh live NAVs from api.mfapi.in
python scripts/etl_pipeline.py --with-live-api
```

### 3. Run the Interactive 4-Page Web Dashboard (Bonus B2)
```bash
streamlit run dashboard/app.py
```

### 4. Query the Fund Recommender
```bash
python scripts/recommender.py --risk Moderate --top 3
```

---

## Key Analytical Highlights

- **Top-Ranked Fund (Composite Scorecard 0–100):** `Mirae Asset Large Cap Fund - Regular - Growth` (**Score 84.75**, 3Y CAGR `31.50%`, Sharpe `1.45`, Max DD `-11.27%`).
- **AUM Dominance:** `SBI Mutual Fund` leads at **₹12.50L Cr** (`19.9%` of top-10 AMC pool) as of Dec 2025.
- **SIP Milestone:** Monthly SIP inflows grew from **₹11,517 Cr** (Jan 2022) to **₹31,002 Cr** (Dec 2025, `+17.17% YoY`).
- **Folio Expansion:** Total mutual fund folios nearly doubled from **13.26 Cr** to **26.12 Cr**.
- **Tail Risk (VaR 95%):** Highest risk is `SBI Small Cap Fund Direct` (**-2.69% VaR / -3.24% CVaR**); lowest is `ICICI Pru Liquid Fund` (**-0.02% VaR / -0.04% CVaR**).
- **Live API Audit:** Verified `mfapi.in` live endpoints for 6 AMFI codes — documented a real-world mismatch on 5 of 6 brief codes (only `118632` matched `Nippon India Large Cap Fund Direct`).

---

## Note on Database File & Authenticity
- `db/bluestock_mf.db` (~12.2 MB) is **excluded from Git** via `.gitignore` (`*.db`) per repository best practices. Run `python scripts/etl_pipeline.py` to rebuild it locally.
- All AMFI scheme codes, AUM milestones, SIP records, and benchmark references reflect publicly available Indian MF data; investor transactions are synthetically generated for educational analytics at Bluestock Fintech.
