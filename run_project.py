"""One-Click Master Launcher — Bluestock Fintech Mutual Fund Analytics Platform.

Runs the complete end-to-end pipeline and launches the interactive 4-page
Streamlit web dashboard in the user's default browser.

Usage:
    python run_project.py                  # Run full pipeline + launch dashboard
    python run_project.py --skip-ui        # Run full pipeline only (headless/CI)
    python run_project.py --with-live-api  # Also refresh live NAVs from mfapi.in
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
DASHBOARD_APP = PROJECT_ROOT / "dashboard" / "app.py"


def main() -> None:
    parser = argparse.ArgumentParser(description="One-click launcher for Bluestock MF Analytics Platform")
    parser.add_argument("--skip-ui", action="store_true", help="Run ETL & analytics without starting Streamlit")
    parser.add_argument("--with-live-api", action="store_true", help="Refresh live NAVs from api.mfapi.in")
    args = parser.parse_args()

    etl_cmd = [sys.executable, str(SCRIPTS_DIR / "etl_pipeline.py")]
    if args.with_live_api:
        etl_cmd.append("--with-live-api")

    print("=" * 80)
    print("BLUESTOCK FINTECH — ONE-CLICK PROJECT LAUNCHER")
    print("=" * 80)
    print(f"Running: {' '.join(etl_cmd)}\n")

    result = subprocess.run(etl_cmd, cwd=PROJECT_ROOT)
    if result.returncode != 0:
        print("\n[ERROR] Master ETL pipeline failed.", file=sys.stderr)
        raise SystemExit(result.returncode)

    if args.skip_ui:
        print("\n[OK] Pipeline complete (--skip-ui enabled). Skipping Streamlit launch.")
        return

    ui_cmd = [sys.executable, "-m", "streamlit", "run", str(DASHBOARD_APP)]
    print("\n" + "=" * 80)
    print("Launching Interactive 4-Page Streamlit Dashboard...")
    print("Press Ctrl+C in this window to stop the server.")
    print("=" * 80 + "\n")
    try:
        subprocess.run(ui_cmd, cwd=PROJECT_ROOT, check=False)
    except KeyboardInterrupt:
        print("\nDashboard stopped cleanly.")


if __name__ == "__main__":
    main()
