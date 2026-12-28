"""Day 1 Data Ingestion & Validation Script — Bluestock Fintech MF Capstone.

Copies the 10 raw CSV datasets from ``data set/`` into ``data/raw/`` with
canonical names, loads every dataset with pandas, prints shape/dtypes/head,
explores ``01_fund_master.csv``, validates AMFI code consistency across tables,
and writes a concise data quality summary to ``reports/day1_data_quality_summary.txt``.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = PROJECT_ROOT / "data set"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"

CANONICAL_FILES = [
    "01_fund_master.csv",
    "02_nav_history.csv",
    "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv",
    "05_category_inflows.csv",
    "06_industry_folio_count.csv",
    "07_scheme_performance.csv",
    "08_investor_transactions.csv",
    "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv",
]


def stage_raw_files(source_dir: Path, raw_dir: Path) -> dict[str, Path]:
    """Copy raw CSVs from ``source_dir`` to ``raw_dir`` using canonical names."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    staged: dict[str, Path] = {}

    for canonical in CANONICAL_FILES:
        target = raw_dir / canonical
        if target.exists():
            staged[canonical] = target
            continue

        matches = sorted(source_dir.glob(f"*{canonical}"))
        if not matches:
            raise FileNotFoundError(
                f"Could not find file ending with '{canonical}' in {source_dir}"
            )
        shutil.copy2(matches[0], target)
        staged[canonical] = target
        print(f"[STAGED] {matches[0].name} -> {target.relative_to(PROJECT_ROOT)}")

    return staged


def inspect_datasets(staged_files: dict[str, Path]) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Load all 10 CSVs, print shape/dtypes/head, and collect anomaly notes."""
    dataframes: dict[str, pd.DataFrame] = {}
    anomalies: list[str] = []

    print("\n" + "=" * 80)
    print("DAY 1 — DATASET INSPECTION (10 CSVs)")
    print("=" * 80)

    for name, path in staged_files.items():
        df = pd.read_csv(path)
        dataframes[name] = df

        print(f"\n--- {name} ---")
        print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
        print("Dtypes:")
        print(df.dtypes.to_string())
        print("Head(3):")
        print(df.head(3).to_string(index=False))

        dup_count = int(df.duplicated().sum())
        if dup_count > 0:
            anomalies.append(f"{name}: {dup_count} exact duplicate row(s) detected.")

        null_counts = df.isna().sum()
        for col, n_null in null_counts[null_counts > 0].items():
            anomalies.append(
                f"{name}.{col}: {int(n_null)} missing value(s) "
                f"({n_null / len(df) * 100:.1f}%)."
            )

        if name == "02_nav_history.csv":
            non_pos = int((df["nav"] <= 0).sum())
            if non_pos > 0:
                anomalies.append(f"{name}.nav: {non_pos} non-positive NAV value(s).")
        if name == "08_investor_transactions.csv":
            non_pos_amt = int((df["amount_inr"] <= 0).sum())
            if non_pos_amt > 0:
                anomalies.append(
                    f"{name}.amount_inr: {non_pos_amt} non-positive amount(s)."
                )
        if name == "09_portfolio_holdings.csv":
            weight_sums = df.groupby("amfi_code")["weight_pct"].sum()
            out_of_range = weight_sums[(weight_sums < 99.5) | (weight_sums > 100.5)]
            if not out_of_range.empty:
                anomalies.append(
                    f"{name}: {len(out_of_range)} scheme(s) have weight_pct sum outside [99.5, 100.5]."
                )

    return dataframes, anomalies


def explore_fund_master(fund_master: pd.DataFrame) -> list[str]:
    """Print key categorical breakdowns and AMFI code structure."""
    lines = [
        "\n" + "=" * 80,
        "FUND MASTER EXPLORATION (01_fund_master.csv)",
        "=" * 80,
        f"Total schemes: {len(fund_master)}",
        f"Unique AMFI codes: {fund_master['amfi_code'].nunique()} "
        f"(min={fund_master['amfi_code'].min()}, max={fund_master['amfi_code'].max()})",
        f"AMFI code digit lengths: {fund_master['amfi_code'].astype(str).str.len().value_counts().to_dict()}",
        f"\nFund Houses ({fund_master['fund_house'].nunique()}): "
        + ", ".join(sorted(fund_master["fund_house"].unique())),
        f"Categories ({fund_master['category'].nunique()}): "
        + ", ".join(sorted(fund_master["category"].unique())),
        f"Sub-Categories ({fund_master['sub_category'].nunique()}): "
        + ", ".join(sorted(fund_master["sub_category"].unique())),
        f"Plans ({fund_master['plan'].nunique()}): "
        + ", ".join(sorted(fund_master["plan"].unique())),
        f"Risk Categories ({fund_master['risk_category'].nunique()}): "
        + ", ".join(sorted(fund_master["risk_category"].unique())),
        f"SEBI Category Codes ({fund_master['sebi_category_code'].nunique()}): "
        + ", ".join(sorted(fund_master["sebi_category_code"].unique())),
        f"Benchmarks ({fund_master['benchmark'].nunique()}): "
        + ", ".join(sorted(fund_master["benchmark"].unique())),
    ]
    for line in lines:
        print(line)
    return lines


def validate_amfi_codes(dataframes: dict[str, pd.DataFrame]) -> list[str]:
    """Verify AMFI scheme code consistency across all scheme-level tables."""
    master_codes = set(dataframes["01_fund_master.csv"]["amfi_code"].astype(str))
    checks = [
        ("02_nav_history.csv", True),
        ("07_scheme_performance.csv", True),
        ("08_investor_transactions.csv", True),
        ("09_portfolio_holdings.csv", False),
    ]

    lines = [
        "\n" + "=" * 80,
        "AMFI CODE VALIDATION",
        "=" * 80,
        f"Master schemes in 01_fund_master.csv: {len(master_codes)}",
    ]

    for table_name, require_all in checks:
        table_codes = set(dataframes[table_name]["amfi_code"].astype(str))
        missing = sorted(master_codes - table_codes)
        extra = sorted(table_codes - master_codes)
        if require_all:
            status = "PASS" if not missing and not extra else "FAIL"
        else:
            status = "PASS (subset)" if not extra else "FAIL"
        msg = (
            f"[{status}] {table_name}: {len(table_codes)} unique codes | "
            f"missing_from_table={len(missing)} | unknown_codes={len(extra)}"
        )
        lines.append(msg)
        if missing and len(missing) <= 10:
            lines.append(f"         Missing codes: {', '.join(missing)}")
        if extra:
            lines.append(f"         Unknown codes: {', '.join(extra)}")

    for line in lines:
        print(line)
    return lines


def write_quality_summary(
    dataframes: dict[str, pd.DataFrame],
    anomalies: list[str],
    fund_master_lines: list[str],
    validation_lines: list[str],
) -> Path:
    """Write a structured Day 1 data quality report."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / "day1_data_quality_summary.txt"

    total_rows = sum(len(df) for df in dataframes.values())
    nav_df = dataframes["02_nav_history.csv"]
    tx_df = dataframes["08_investor_transactions.csv"]
    bm_df = dataframes["10_benchmark_indices.csv"]
    sip_df = dataframes["04_monthly_sip_inflows.csv"]
    dec_2025 = sip_df[sip_df["month"] == "2025-12"]
    dec_sip_val = int(dec_2025["sip_inflow_crore"].iloc[0]) if not dec_2025.empty else "N/A"

    sections = [
        "DAY 1 — DATA QUALITY SUMMARY REPORT",
        "Bluestock Fintech Mutual Fund Analytics Capstone",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 80,
        f"Total datasets loaded : {len(dataframes)}",
        f"Total rows ingested   : {total_rows:,}",
        f"NAV date range        : {nav_df['date'].min()} to {nav_df['date'].max()} ({nav_df['date'].nunique():,} business days)",
        f"Benchmark date range  : {bm_df['date'].min()} to {bm_df['date'].max()} ({bm_df['index_name'].nunique()} indices)",
        f"Transactions range    : {tx_df['transaction_date'].min()} to {tx_df['transaction_date'].max()} ({tx_df['investor_id'].nunique():,} investors, {tx_df['state'].nunique()} states)",
        f"SIP Dec 2025 anchor   : Rs. {dec_sip_val:,} crore" if isinstance(dec_sip_val, int) else f"SIP Dec 2025 anchor   : {dec_sip_val}",
        "",
        "ROW COUNTS BY DATASET:",
    ]
    for name, df in dataframes.items():
        sections.append(f"  - {name:<30} {df.shape[0]:>7,} rows x {df.shape[1]:>2} cols | nulls={int(df.isna().sum().sum()):>2} | dups={int(df.duplicated().sum()):>2}")

    sections.extend(["", "ANOMALIES & NOTES:"])
    if anomalies:
        for item in anomalies:
            sections.append(f"  - {item}")
        sections.append("  Note: Missing yoy_growth_pct values for the first 12 months of 04_monthly_sip_inflows.csv are expected (no prior-year baseline).")
    else:
        sections.append("  - None detected.")

    sections.extend(fund_master_lines)
    sections.extend(validation_lines)

    report_path.write_text("\n".join(sections) + "\n", encoding="utf-8")
    print(f"\n[SAVED] Data quality summary -> {report_path.relative_to(PROJECT_ROOT)}")
    return report_path


def main() -> None:
    """Run the Day 1 ingestion, inspection, and validation workflow."""
    staged = stage_raw_files(SOURCE_DIR, RAW_DIR)
    dataframes, anomalies = inspect_datasets(staged)
    fund_master_lines = explore_fund_master(dataframes["01_fund_master.csv"])
    validation_lines = validate_amfi_codes(dataframes)
    write_quality_summary(dataframes, anomalies, fund_master_lines, validation_lines)
    print("\nDay 1 ingestion & validation complete.")


if __name__ == "__main__":
    main()
