"""Simple Mutual Fund Recommender — Bluestock Fintech MF Capstone.

Given an investor's risk appetite (``Low``, ``Moderate``, or ``High``), filters
schemes matching the corresponding SEBI risk grades and returns the top 3 funds
ranked by annualized Sharpe ratio (from ``data/processed/fund_scorecard.csv``).

Usage:
    python scripts/recommender.py
    python scripts/recommender.py --risk Moderate --top 3
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCORECARD_PATH = PROJECT_ROOT / "data" / "processed" / "fund_scorecard.csv"

RISK_MAPPING: dict[str, list[str]] = {
    "Low": ["Low", "Low to Moderate"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}


def recommend_funds(risk_appetite: str, top_n: int = 3) -> pd.DataFrame:
    """Return top ``top_n`` mutual funds by Sharpe ratio for the given risk appetite."""
    normalized = risk_appetite.strip().title()
    if normalized not in RISK_MAPPING:
        valid = ", ".join(RISK_MAPPING.keys())
        raise ValueError(f"Invalid risk_appetite '{risk_appetite}'. Choose one of: {valid}")

    df = pd.read_csv(SCORECARD_PATH)
    allowed_grades = RISK_MAPPING[normalized]
    filtered = df[df["risk_category"].isin(allowed_grades)].copy()
    filtered = filtered.sort_values("sharpe_ratio", ascending=False).head(top_n).reset_index(drop=True)

    cols = [
        "amfi_code",
        "scheme_name",
        "fund_house",
        "sub_category",
        "plan",
        "risk_category",
        "cagr_3yr_pct",
        "sharpe_ratio",
        "expense_ratio_pct",
        "max_drawdown_pct",
        "composite_score",
    ]
    return filtered[cols]


def main() -> None:
    parser = argparse.ArgumentParser(description="Bluestock MF Recommender by Risk Appetite")
    parser.add_argument("--risk", type=str, default=None, help="Low, Moderate, or High")
    parser.add_argument("--top", type=int, default=3, help="Number of funds to recommend")
    args = parser.parse_args()

    profiles = [args.risk] if args.risk else ["Low", "Moderate", "High"]
    for profile in profiles:
        recs = recommend_funds(profile, top_n=args.top)
        print("=" * 96)
        print(f"RECOMMENDED TOP {args.top} FUNDS — RISK APPETITE: {profile.upper()} (grades: {', '.join(RISK_MAPPING[profile.title()])})")
        print("=" * 96)
        print(recs.to_string(index=False))
        print()


if __name__ == "__main__":
    main()
