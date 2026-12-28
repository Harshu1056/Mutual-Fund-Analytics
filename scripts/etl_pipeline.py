"""Master End-to-End ETL & Analytics Pipeline — Bluestock Fintech MF Capstone.

Runs the full platform cleanly with zero manual steps:
  1. Day 1: Stage & validate all 10 raw CSV datasets (`data_ingestion.py`)
  2. Day 2: Clean datasets, build `dim_date`, apply `sql/schema.sql`, load
            `db/bluestock_mf.db`, verify row counts, run 10 SQL queries
  3. Day 4: Compute returns, CAGR, Sharpe, Sortino, OLS Alpha/Beta, Max DD,
            Composite Scorecard, Tracking Error & benchmark chart
  4. Day 6: Compute Historical VaR/CVaR (95%), Rolling 90-day Sharpe chart,
            Investor Cohorts, SIP Continuity & Sector HHI concentration
  5. Day 5: Regenerate 4 Bluestock dashboard page PNGs & `dashboard/Dashboard.pdf`

Usage:
    python scripts/etl_pipeline.py
    python scripts/etl_pipeline.py --with-live-api
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
sys.path.insert(0, str(PROJECT_ROOT / "dashboard"))

import compute_metrics
import data_ingestion
import day2_clean_and_load
import day6_advanced_analytics
import generate_dashboard_pages
import live_nav_fetch


def run_step(label: str, fn) -> None:
    print("\n" + "#" * 80)
    print(f"# PIPELINE STEP: {label}")
    print("#" * 80)
    t0 = time.perf_counter()
    fn()
    print(f"[DONE] {label} ({time.perf_counter() - t0:.2f}s)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bluestock Fintech MF Master ETL Pipeline")
    parser.add_argument(
        "--with-live-api",
        action="store_true",
        help="Also fetch live NAV data from api.mfapi.in (requires internet access)",
    )
    args = parser.parse_args()

    t_start = time.perf_counter()
    try:
        run_step("1/5 · Data Ingestion & AMFI Validation", data_ingestion.main)
        if args.with_live_api:
            run_step("1b/5 · Live NAV Fetch (mfapi.in)", live_nav_fetch.main)
        run_step("2/5 · Cleaning, Star Schema & SQLite Load", day2_clean_and_load.main)
        run_step("3/5 · Performance Metrics & Fund Scorecard", compute_metrics.main)
        run_step("4/5 · Advanced Analytics (VaR, Cohorts, HHI)", day6_advanced_analytics.main)
        run_step("5/5 · Dashboard Page PNGs & PDF Export", generate_dashboard_pages.main)
    except Exception as exc:
        print(f"\n[PIPELINE FAILED] {exc}", file=sys.stderr)
        raise SystemExit(1)

    elapsed = time.perf_counter() - t_start
    print("\n" + "=" * 80)
    print(f"ALL PIPELINE STAGES SUCCEEDED in {elapsed:.2f}s")
    print("=" * 80)


if __name__ == "__main__":
    main()
