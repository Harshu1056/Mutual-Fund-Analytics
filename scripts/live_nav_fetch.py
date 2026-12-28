"""Fetch live historical NAV data from mfapi.in and save raw CSV files.

Fetches:
  - 125497: HDFC Top 100 Direct
  - 119551: SBI Bluechip Fund
  - 120503: ICICI Prudential Bluechip Fund
  - 118632: Nippon India Large Cap Fund
  - 119092: Axis Bluechip Fund
  - 120841: Kotak Bluechip Fund

Usage:
    python scripts/live_nav_fetch.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
API_BASE = "https://api.mfapi.in/mf"

SCHEMES: dict[int, str] = {
    125497: "hdfc_top_100_direct",
    119551: "sbi_bluechip",
    120503: "icici_bluechip",
    118632: "nippon_large_cap",
    119092: "axis_bluechip",
    120841: "kotak_bluechip",
}


def fetch_scheme_nav(amfi_code: int, timeout: int = 20) -> tuple[dict, pd.DataFrame]:
    """Call mfapi.in for a single AMFI scheme code and parse its JSON response."""
    url = f"{API_BASE}/{amfi_code}"
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    meta = payload.get("meta", {})
    rows = payload.get("data", [])
    if not rows:
        raise ValueError(f"Empty NAV data returned by {url}")

    df = pd.DataFrame(rows)
    df["amfi_code"] = str(amfi_code)
    df["scheme_name"] = meta.get("scheme_name", "")
    df["fund_house"] = meta.get("fund_house", "")
    df["scheme_category"] = meta.get("scheme_category", "")
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df[["amfi_code", "date", "nav", "scheme_name", "fund_house", "scheme_category"]]
    df = df.dropna(subset=["date", "nav"]).sort_values("date").reset_index(drop=True)
    return meta, df


def main() -> None:
    """Fetch NAV history for all configured schemes and save raw CSVs."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    successes = 0
    failures: list[str] = []

    print("=" * 80)
    print("FETCHING LIVE NAV DATA FROM mfapi.in")
    print("=" * 80)

    for code, slug in SCHEMES.items():
        output_path = RAW_DIR / f"live_nav_{code}_{slug}.csv"
        try:
            meta, df = fetch_scheme_nav(code)
            df.to_csv(output_path, index=False)
            latest_row = df.iloc[-1]
            print(
                f"[OK] {code} ({slug}): {len(df):,} rows | "
                f"{df['date'].min()} to {df['date'].max()} | "
                f"Latest NAV={latest_row['nav']:.4f} | "
                f"API Name='{meta.get('scheme_name', 'N/A')}' -> {output_path.relative_to(PROJECT_ROOT)}"
            )
            successes += 1
        except Exception as exc:
            print(f"[ERROR] {code} ({slug}): {exc}")
            failures.append(f"{code} ({slug}): {exc}")

    print(f"\nSummary: {successes}/{len(SCHEMES)} schemes fetched successfully.")
    if failures:
        print("Failures:")
        for item in failures:
            print(f"  - {item}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
