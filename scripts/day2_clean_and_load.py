"""Day 2 Cleaning, Star Schema Creation & SQLite Load Script.

Tasks performed:
  1. Clean all 10 raw CSVs from ``data/raw/`` and write outputs to ``data/processed/``:
     - nav_history: datetime parsing, sort by amfi_code+date, business-day reindex
       & forward-fill for market holidays, dedupe, validate NAV > 0, daily_return_pct.
     - investor_transactions: standardise transaction_type, validate amount > 0,
       normalise dates, validate KYC status enum.
     - scheme_performance: enforce numeric returns, flag anomalies (negative Sharpe,
       expense ratio outside 0.1%-2.5%, extreme/missing returns).
     - Remaining 7 tables cleaned, validated, and typed cleanly.
  2. Build ``dim_date`` covering all fact-table dates.
  3. Apply ``sql/schema.sql`` to ``db/bluestock_mf.db`` and load every table via
     SQLAlchemy ``create_engine`` + ``df.to_sql()``.
  4. Verify row counts in SQLite match the cleaned CSVs exactly.
  5. Execute all 10 queries in ``sql/queries.sql`` and save output to
     ``reports/day2_sql_query_results.txt``.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
QUERIES_PATH = PROJECT_ROOT / "sql" / "queries.sql"
REPORTS_DIR = PROJECT_ROOT / "reports"


def _strip_object_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()
    return df


def clean_fund_master() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "01_fund_master.csv")
    df = _strip_object_columns(df)
    df["amfi_code"] = df["amfi_code"].astype(str)
    df["launch_date"] = pd.to_datetime(df["launch_date"]).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["amfi_code"]).reset_index(drop=True)
    assert df["plan"].isin(["Regular", "Direct"]).all(), "Unexpected plan value"
    return df


def clean_nav_history() -> tuple[pd.DataFrame, int]:
    df = pd.read_csv(RAW_DIR / "02_nav_history.csv")
    df["amfi_code"] = df["amfi_code"].astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")

    df = df.dropna(subset=["amfi_code", "date"])
    df = df.drop_duplicates(subset=["amfi_code", "date"], keep="last")
    df = df.sort_values(["amfi_code", "date"]).reset_index(drop=True)

    # Reindex each scheme to complete business-day calendar and forward-fill holiday gaps
    min_date, max_date = df["date"].min(), df["date"].max()
    bday_index = pd.bdate_range(start=min_date, end=max_date, freq="B")
    filled_parts: list[pd.DataFrame] = []
    imputed_total = 0

    for code, grp in df.groupby("amfi_code", sort=True):
        grp = grp.set_index("date").reindex(bday_index)
        grp.index.name = "date"
        missing_mask = grp["nav"].isna()
        imputed_total += int(missing_mask.sum())
        grp["amfi_code"] = code
        grp["nav"] = grp["nav"].ffill().bfill()
        grp["is_imputed"] = missing_mask.astype(int)
        grp = grp.reset_index()
        filled_parts.append(grp)

    clean = pd.concat(filled_parts, ignore_index=True)
    clean = clean[clean["nav"] > 0].copy()
    clean = clean.sort_values(["amfi_code", "date"]).reset_index(drop=True)
    clean["daily_return_pct"] = (
        clean.groupby("amfi_code")["nav"].pct_change() * 100.0
    ).round(4)
    clean["date"] = clean["date"].dt.strftime("%Y-%m-%d")
    clean = clean[["amfi_code", "date", "nav", "daily_return_pct", "is_imputed"]]
    assert (clean["nav"] > 0).all(), "Non-positive NAV found after cleaning"
    return clean, imputed_total


def clean_aum() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "03_aum_by_fund_house.csv")
    df = _strip_object_columns(df)
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["date", "fund_house"]).sort_values(["date", "fund_house"]).reset_index(drop=True)
    assert (df["aum_crore"] >= 0).all()
    return df


def clean_sip_inflows() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "04_monthly_sip_inflows.csv")
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.strftime("%Y-%m")
    df = df.drop_duplicates(subset=["month"]).sort_values("month").reset_index(drop=True)
    return df


def clean_category_inflows() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "05_category_inflows.csv")
    df = _strip_object_columns(df)
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.strftime("%Y-%m")
    df["net_inflow_crore"] = pd.to_numeric(df["net_inflow_crore"], errors="coerce")
    df = df.dropna(subset=["net_inflow_crore"])
    df = df.drop_duplicates(subset=["month", "category"]).sort_values(["month", "category"]).reset_index(drop=True)
    return df


def clean_industry_folios() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "06_industry_folio_count.csv")
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m").dt.strftime("%Y-%m")
    df = df.drop_duplicates(subset=["month"]).sort_values("month").reset_index(drop=True)
    return df


def clean_scheme_performance() -> tuple[pd.DataFrame, dict[str, int]]:
    df = pd.read_csv(RAW_DIR / "07_scheme_performance.csv")
    df = _strip_object_columns(df)
    df["amfi_code"] = df["amfi_code"].astype(str)

    numeric_cols = [
        "return_1yr_pct",
        "return_3yr_pct",
        "return_5yr_pct",
        "benchmark_3yr_pct",
        "alpha",
        "beta",
        "sharpe_ratio",
        "sortino_ratio",
        "std_dev_ann_pct",
        "max_drawdown_pct",
        "aum_crore",
        "expense_ratio_pct",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["negative_sharpe_flag"] = (df["sharpe_ratio"] < 0).astype(int)
    df["expense_ratio_flag"] = (
        (df["expense_ratio_pct"] < 0.1) | (df["expense_ratio_pct"] > 2.5)
    ).astype(int)
    df["return_anomaly_flag"] = (
        df[["return_1yr_pct", "return_3yr_pct", "return_5yr_pct"]].isna().any(axis=1)
        | (df["return_1yr_pct"].abs() > 100)
        | (df["return_3yr_pct"].abs() > 100)
        | (df["return_5yr_pct"].abs() > 100)
    ).astype(int)

    df = df.drop_duplicates(subset=["amfi_code"]).reset_index(drop=True)
    flags = {
        "negative_sharpe": int(df["negative_sharpe_flag"].sum()),
        "expense_ratio_out_of_range": int(df["expense_ratio_flag"].sum()),
        "return_anomaly": int(df["return_anomaly_flag"].sum()),
    }
    return df, flags


def clean_investor_transactions() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "08_investor_transactions.csv")
    df = _strip_object_columns(df)
    df["amfi_code"] = df["amfi_code"].astype(str)
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df = df.dropna(subset=["transaction_date"])
    df["transaction_date"] = df["transaction_date"].dt.strftime("%Y-%m-%d")

    tx_map = {
        "sip": "SIP",
        "lumpsum": "Lumpsum",
        "lump sum": "Lumpsum",
        "redemption": "Redemption",
        "redeem": "Redemption",
    }
    df["transaction_type"] = (
        df["transaction_type"].str.lower().map(tx_map).fillna(df["transaction_type"])
    )
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce")
    df = df[df["amount_inr"] > 0].copy()

    df["kyc_status"] = df["kyc_status"].str.title()
    assert df["transaction_type"].isin(["SIP", "Lumpsum", "Redemption"]).all(), "Invalid transaction_type"
    assert df["kyc_status"].isin(["Verified", "Pending"]).all(), "Invalid kyc_status"
    assert df["city_tier"].isin(["T30", "B30"]).all(), "Invalid city_tier"

    df = df.drop_duplicates().sort_values(["transaction_date", "investor_id"]).reset_index(drop=True)
    return df


def clean_portfolio_holdings() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "09_portfolio_holdings.csv")
    df = _strip_object_columns(df)
    df["amfi_code"] = df["amfi_code"].astype(str)
    df["portfolio_date"] = pd.to_datetime(df["portfolio_date"]).dt.strftime("%Y-%m-%d")
    df = df[df["weight_pct"] > 0].drop_duplicates().reset_index(drop=True)
    return df


def clean_benchmark_indices() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "10_benchmark_indices.csv")
    df = _strip_object_columns(df)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["close_value"] = pd.to_numeric(df["close_value"], errors="coerce")
    df = df.dropna(subset=["date", "close_value"])
    df = df[df["close_value"] > 0].drop_duplicates(subset=["date", "index_name"])
    df = df.sort_values(["index_name", "date"]).reset_index(drop=True)
    df["daily_return_pct"] = (
        df.groupby("index_name")["close_value"].pct_change() * 100.0
    ).round(4)
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def build_dim_date(date_series_list: list[pd.Series]) -> pd.DataFrame:
    all_dates = pd.concat(date_series_list, ignore_index=True)
    parsed = pd.to_datetime(all_dates, errors="coerce").dropna()
    date_spine = pd.date_range(start=parsed.min(), end=parsed.max(), freq="D")
    dim = pd.DataFrame({"date": date_spine})
    dim["date_id"] = dim["date"].dt.strftime("%Y%m%d").astype(int)
    dim["year"] = dim["date"].dt.year
    dim["month"] = dim["date"].dt.month
    dim["month_name"] = dim["date"].dt.strftime("%B")
    dim["year_month"] = dim["date"].dt.strftime("%Y-%m")
    dim["quarter"] = dim["date"].dt.quarter
    dim["day_of_week"] = dim["date"].dt.dayofweek
    dim["is_weekday"] = (dim["day_of_week"] < 5).astype(int)
    dim["date"] = dim["date"].dt.strftime("%Y-%m-%d")
    return dim[
        ["date_id", "date", "year", "month", "month_name", "year_month", "quarter", "day_of_week", "is_weekday"]
    ]


def load_to_sqlite(tables: dict[str, pd.DataFrame]) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    # Apply DDL via sqlite3 to cleanly execute multi-statement schema script
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(schema_sql)

    engine = create_engine(f"sqlite:///{DB_PATH}")
    load_order = [
        "dim_fund",
        "dim_date",
        "fact_nav",
        "fact_transactions",
        "fact_performance",
        "fact_portfolio",
        "fact_aum",
        "fact_sip_industry",
        "fact_category_inflows",
        "fact_industry_folios",
        "fact_benchmark",
    ]

    print("\n" + "=" * 80)
    print("SQLITE LOAD & ROW-COUNT VERIFICATION")
    print("=" * 80)

    with engine.begin() as conn:
        conn.execute(text("PRAGMA foreign_keys = ON;"))
        for table_name in load_order:
            df = tables[table_name]
            df.to_sql(table_name, conn, if_exists="append", index=False, chunksize=5000)

    # Verify exact row counts
    all_match = True
    with engine.connect() as conn:
        for table_name in load_order:
            expected = len(tables[table_name])
            actual = int(conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar())
            status = "PASS" if actual == expected else "FAIL"
            if actual != expected:
                all_match = False
            print(f"[{status}] {table_name:<24} expected={expected:>7,} | loaded={actual:>7,}")

    if not all_match:
        raise RuntimeError("Row count mismatch detected after SQLite load!")
    print(f"\n[OK] SQLite database ready: {DB_PATH.relative_to(PROJECT_ROOT)} ({DB_PATH.stat().st_size / (1024 * 1024):.2f} MB)")


def run_sql_queries() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORTS_DIR / "day2_sql_query_results.txt"
    sql_text = QUERIES_PATH.read_text(encoding="utf-8")

    # Split statements cleanly by semicolon
    statements = [s.strip() for s in sql_text.split(";") if s.strip() and "SELECT" in s.upper()]
    report_lines = [
        "DAY 2 — 10 ANALYTICAL SQL QUERY RESULTS",
        "Database: db/bluestock_mf.db",
        "=" * 80,
    ]

    engine = create_engine(f"sqlite:///{DB_PATH}")
    with engine.connect() as conn:
        for idx, stmt in enumerate(statements, start=1):
            header_line = next(
                (line.strip().lstrip("- ") for line in stmt.splitlines() if line.strip().startswith("-- Q")),
                f"Query {idx}",
            )
            df = pd.read_sql_query(text(stmt), conn)
            report_lines.append(f"\n{header_line}")
            report_lines.append("-" * 80)
            report_lines.append(df.to_string(index=False))

    output_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"[SAVED] SQL query results -> {output_path.relative_to(PROJECT_ROOT)} ({len(statements)} queries executed)")
    return output_path


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    fm = clean_fund_master()
    nav, nav_imputed = clean_nav_history()
    aum = clean_aum()
    sip = clean_sip_inflows()
    cat = clean_category_inflows()
    fol = clean_industry_folios()
    perf, perf_flags = clean_scheme_performance()
    tx = clean_investor_transactions()
    hold = clean_portfolio_holdings()
    bm = clean_benchmark_indices()

    csv_outputs = {
        "01_fund_master.csv": fm,
        "02_nav_history.csv": nav,
        "03_aum_by_fund_house.csv": aum,
        "04_monthly_sip_inflows.csv": sip,
        "05_category_inflows.csv": cat,
        "06_industry_folio_count.csv": fol,
        "07_scheme_performance.csv": perf,
        "08_investor_transactions.csv": tx,
        "09_portfolio_holdings.csv": hold,
        "10_benchmark_indices.csv": bm,
    }

    print("=" * 80)
    print("DAY 2 — CLEANING & WRITING 10 PROCESSED CSVs")
    print("=" * 80)
    for filename, df in csv_outputs.items():
        out_path = PROCESSED_DIR / filename
        df.to_csv(out_path, index=False)
        print(f"[CLEANED] {filename:<30} {df.shape[0]:>7,} rows x {df.shape[1]:>2} cols")

    print(f"\nNAV holiday forward-fills applied : {nav_imputed}")
    print(f"Scheme performance flags          : {perf_flags}")

    dim_date = build_dim_date([nav["date"], tx["transaction_date"], aum["date"], hold["portfolio_date"], bm["date"]])
    print(f"dim_date spine built              : {len(dim_date):,} calendar days ({dim_date['date'].min()} to {dim_date['date'].max()})")

    tables = {
        "dim_fund": fm,
        "dim_date": dim_date,
        "fact_nav": nav,
        "fact_transactions": tx,
        "fact_performance": perf,
        "fact_portfolio": hold,
        "fact_aum": aum,
        "fact_sip_industry": sip,
        "fact_category_inflows": cat,
        "fact_industry_folios": fol,
        "fact_benchmark": bm,
    }

    load_to_sqlite(tables)
    run_sql_queries()
    print("\nDay 2 pipeline complete.")


if __name__ == "__main__":
    main()
