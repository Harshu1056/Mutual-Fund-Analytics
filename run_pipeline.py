"""Master Pipeline Execution Script — Bluestock Fintech MF Analytics Platform.

Runs the full end-to-end capstone pipeline without manual steps:
  1. Data ingestion & AMFI code validation (`scripts/data_ingestion.py`)
  2. Data cleaning, star schema DDL & SQLite load (`scripts/day2_clean_and_load.py`)
  3. Performance metrics & composite scorecard (`scripts/compute_metrics.py`)
  4. Advanced risk analytics — VaR/CVaR, cohorts, HHI (`scripts/day6_advanced_analytics.py`)
  5. Branded 4-page dashboard PNGs & PDF export (`dashboard/generate_dashboard_pages.py`)

Usage:
    python run_pipeline.py
    python run_pipeline.py --with-live-api
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import etl_pipeline


def main() -> None:
    """Delegate execution to the master ETL pipeline orchestrator."""
    etl_pipeline.main()


if __name__ == "__main__":
    main()
