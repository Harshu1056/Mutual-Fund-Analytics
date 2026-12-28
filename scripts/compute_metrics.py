"""Fund Performance & Risk Analytics Script — Bluestock Fintech MF Capstone.

Computes institutional-grade metrics for all 40 mutual fund schemes from cleaned
NAV history and benchmark indices:
  1. Daily returns & distribution diagnostics (mean, std, skew, kurtosis)
  2. Rolling/trailing CAGR (1Y, 3Y, and full-history/5Y proxy with note)
  3. Annualized Sharpe Ratio (Rf = 6.5% RBI repo rate proxy)
  4. Annualized Sortino Ratio (downside std on negative return days only)
  5. OLS Alpha & Beta vs NIFTY 100 via ``scipy.stats.linregress``
  6. Maximum Drawdown with exact peak-to-trough date range
  7. Composite Fund Scorecard (0-100) using exact rubric weights
  8. 3-Year Tracking Error & publication-quality Benchmark Comparison Chart PNG

Outputs:
  - data/processed/returns_computed.csv
  - data/processed/cagr_report.csv
  - data/processed/sharpe_values.csv
  - data/processed/sortino_values.csv
  - data/processed/alpha_beta.csv
  - data/processed/max_drawdown.csv
  - data/processed/fund_scorecard.csv
  - reports/benchmark_comparison.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

TRADING_DAYS_PER_YEAR = 252
RISK_FREE_RATE_ANNUAL = 0.065
RISK_FREE_RATE_DAILY = RISK_FREE_RATE_ANNUAL / TRADING_DAYS_PER_YEAR


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    fm = pd.read_csv(PROCESSED_DIR / "01_fund_master.csv")
    fm["amfi_code"] = fm["amfi_code"].astype(str)

    nav = pd.read_csv(PROCESSED_DIR / "02_nav_history.csv")
    nav["amfi_code"] = nav["amfi_code"].astype(str)
    nav["date"] = pd.to_datetime(nav["date"])
    nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)

    perf = pd.read_csv(PROCESSED_DIR / "07_scheme_performance.csv")
    perf["amfi_code"] = perf["amfi_code"].astype(str)

    bm = pd.read_csv(PROCESSED_DIR / "10_benchmark_indices.csv")
    bm["date"] = pd.to_datetime(bm["date"])
    bm = bm.sort_values(["index_name", "date"]).reset_index(drop=True)
    return fm, nav, perf, bm


def compute_daily_returns(nav: pd.DataFrame) -> pd.DataFrame:
    df = nav[["amfi_code", "date", "nav"]].copy()
    df["daily_return"] = df.groupby("amfi_code")["nav"].pct_change()
    df["daily_return_pct"] = df["daily_return"] * 100.0
    return df


def compute_cagr(nav: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for code, grp in nav.groupby("amfi_code", sort=True):
        grp = grp.sort_values("date").reset_index(drop=True)
        nav_end = grp["nav"].iloc[-1]
        n_obs = len(grp)
        full_years = (n_obs - 1) / TRADING_DAYS_PER_YEAR

        def _trailing_cagr(trading_days: int) -> float | None:
            if n_obs <= trading_days:
                return None
            nav_start = grp["nav"].iloc[-(trading_days + 1)]
            years = trading_days / TRADING_DAYS_PER_YEAR
            return ((nav_end / nav_start) ** (1.0 / years) - 1.0) * 100.0

        cagr_1y = _trailing_cagr(TRADING_DAYS_PER_YEAR)
        cagr_3y = _trailing_cagr(TRADING_DAYS_PER_YEAR * 3)
        cagr_full = ((nav_end / grp["nav"].iloc[0]) ** (1.0 / full_years) - 1.0) * 100.0

        rows.append(
            {
                "amfi_code": code,
                "start_date": grp["date"].iloc[0].strftime("%Y-%m-%d"),
                "end_date": grp["date"].iloc[-1].strftime("%Y-%m-%d"),
                "trading_days": n_obs,
                "available_years": round(full_years, 2),
                "cagr_1yr_pct": round(cagr_1y, 2) if cagr_1y is not None else np.nan,
                "cagr_3yr_pct": round(cagr_3y, 2) if cagr_3y is not None else np.nan,
                "cagr_5yr_or_max_pct": round(cagr_full, 2),
                "is_5yr_full": int(full_years >= 5.0),
            }
        )
    out = pd.DataFrame(rows).merge(
        fm[["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]],
        on="amfi_code",
        how="left",
    )
    cols = [
        "amfi_code", "scheme_name", "fund_house", "sub_category", "plan",
        "start_date", "end_date", "trading_days", "available_years",
        "cagr_1yr_pct", "cagr_3yr_pct", "cagr_5yr_or_max_pct", "is_5yr_full",
    ]
    return out[cols].sort_values("cagr_3yr_pct", ascending=False).reset_index(drop=True)


def compute_sharpe_sortino(returns_df: pd.DataFrame, fm: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    sharpe_rows, sortino_rows = [], []

    for code, grp in returns_df.groupby("amfi_code", sort=True):
        r = grp["daily_return"].dropna()
        ann_return_pct = ((1.0 + r).prod() ** (TRADING_DAYS_PER_YEAR / len(r)) - 1.0) * 100.0
        ann_vol_pct = r.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0

        excess = r - RISK_FREE_RATE_DAILY
        sharpe = (excess.mean() / r.std(ddof=1)) * np.sqrt(TRADING_DAYS_PER_YEAR)

        neg = r[r < 0]
        downside_std = neg.std(ddof=1) if len(neg) > 1 else np.nan
        downside_std_ann_pct = downside_std * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0
        sortino = (
            (excess.mean() / downside_std) * np.sqrt(TRADING_DAYS_PER_YEAR)
            if downside_std and downside_std > 0
            else np.nan
        )

        sharpe_rows.append(
            {
                "amfi_code": code,
                "ann_return_pct": round(ann_return_pct, 2),
                "ann_volatility_pct": round(ann_vol_pct, 2),
                "rf_rate_pct": RISK_FREE_RATE_ANNUAL * 100.0,
                "sharpe_ratio": round(float(sharpe), 4),
            }
        )
        sortino_rows.append(
            {
                "amfi_code": code,
                "neg_return_days": int(len(neg)),
                "downside_std_ann_pct": round(float(downside_std_ann_pct), 2),
                "sortino_ratio": round(float(sortino), 4),
            }
        )

    meta_cols = ["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]
    sharpe_df = pd.DataFrame(sharpe_rows).merge(fm[meta_cols], on="amfi_code", how="left")
    sharpe_df = sharpe_df.sort_values("sharpe_ratio", ascending=False).reset_index(drop=True)
    sharpe_df["sharpe_rank"] = np.arange(1, len(sharpe_df) + 1)

    sortino_df = pd.DataFrame(sortino_rows).merge(fm[meta_cols], on="amfi_code", how="left")
    sortino_df = sortino_df.sort_values("sortino_ratio", ascending=False).reset_index(drop=True)
    sortino_df["sortino_rank"] = np.arange(1, len(sortino_df) + 1)

    return sharpe_df, sortino_df


def compute_alpha_beta(returns_df: pd.DataFrame, bm: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    n100 = bm[bm["index_name"] == "NIFTY100"].copy().sort_values("date")
    n100["bm_return_n100"] = n100["close_value"].pct_change()

    n50 = bm[bm["index_name"] == "NIFTY50"].copy().sort_values("date")
    n50["bm_return_n50"] = n50["close_value"].pct_change()

    bm_merged = n100[["date", "bm_return_n100"]].merge(
        n50[["date", "bm_return_n50"]], on="date", how="inner"
    ).dropna()

    rows = []
    for code, grp in returns_df.groupby("amfi_code", sort=True):
        merged = grp[["date", "daily_return"]].dropna().merge(bm_merged, on="date", how="inner")
        res = stats.linregress(merged["bm_return_n100"], merged["daily_return"])
        alpha_annual = res.intercept * TRADING_DAYS_PER_YEAR
        beta = res.slope
        r_squared = res.rvalue ** 2

        # 3-year tracking error vs NIFTY 50 & NIFTY 100
        tail_3y = merged.tail(TRADING_DAYS_PER_YEAR * 3)
        te_n100 = (tail_3y["daily_return"] - tail_3y["bm_return_n100"]).std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0
        te_n50 = (tail_3y["daily_return"] - tail_3y["bm_return_n50"]).std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0

        rows.append(
            {
                "amfi_code": code,
                "benchmark": "NIFTY100",
                "obs_days": len(merged),
                "alpha_annual_pct": round(alpha_annual * 100.0, 4),
                "beta": round(beta, 4),
                "r_squared": round(r_squared, 4),
                "p_value": float(res.pvalue),
                "tracking_error_3y_n100_pct": round(te_n100, 2),
                "tracking_error_3y_n50_pct": round(te_n50, 2),
            }
        )

    out = pd.DataFrame(rows).merge(
        fm[["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]],
        on="amfi_code",
        how="left",
    )
    return out.sort_values("alpha_annual_pct", ascending=False).reset_index(drop=True)


def compute_max_drawdown(nav: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for code, grp in nav.groupby("amfi_code", sort=True):
        grp = grp.sort_values("date").reset_index(drop=True)
        running_max = grp["nav"].cummax()
        drawdown = grp["nav"] / running_max - 1.0
        trough_idx = int(drawdown.idxmin())
        max_dd_pct = float(drawdown.iloc[trough_idx] * 100.0)
        trough_date = grp["date"].iloc[trough_idx]
        peak_val = running_max.iloc[trough_idx]
        peak_candidates = grp.loc[:trough_idx]
        peak_idx = int(peak_candidates[peak_candidates["nav"] == peak_val].index[-1])
        peak_date = grp["date"].iloc[peak_idx]
        duration_days = int((trough_date - peak_date).days)

        rows.append(
            {
                "amfi_code": code,
                "max_drawdown_pct": round(max_dd_pct, 2),
                "peak_date": peak_date.strftime("%Y-%m-%d"),
                "trough_date": trough_date.strftime("%Y-%m-%d"),
                "peak_to_trough_cal_days": duration_days,
                "peak_nav": round(float(grp["nav"].iloc[peak_idx]), 4),
                "trough_nav": round(float(grp["nav"].iloc[trough_idx]), 4),
            }
        )

    out = pd.DataFrame(rows).merge(
        fm[["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]],
        on="amfi_code",
        how="left",
    )
    return out.sort_values("max_drawdown_pct", ascending=False).reset_index(drop=True)


def build_scorecard(
    fm: pd.DataFrame,
    perf: pd.DataFrame,
    cagr_df: pd.DataFrame,
    sharpe_df: pd.DataFrame,
    sortino_df: pd.DataFrame,
    ab_df: pd.DataFrame,
    mdd_df: pd.DataFrame,
) -> pd.DataFrame:
    df = (
        fm[["amfi_code", "scheme_name", "fund_house", "category", "sub_category", "plan", "expense_ratio_pct", "risk_category"]]
        .merge(perf[["amfi_code", "aum_crore", "morningstar_rating"]], on="amfi_code", how="left")
        .merge(cagr_df[["amfi_code", "cagr_1yr_pct", "cagr_3yr_pct", "cagr_5yr_or_max_pct"]], on="amfi_code", how="left")
        .merge(sharpe_df[["amfi_code", "ann_return_pct", "ann_volatility_pct", "sharpe_ratio"]], on="amfi_code", how="left")
        .merge(sortino_df[["amfi_code", "sortino_ratio"]], on="amfi_code", how="left")
        .merge(ab_df[["amfi_code", "alpha_annual_pct", "beta", "r_squared", "tracking_error_3y_n100_pct", "tracking_error_3y_n50_pct"]], on="amfi_code", how="left")
        .merge(mdd_df[["amfi_code", "max_drawdown_pct", "peak_date", "trough_date"]], on="amfi_code", how="left")
    )

    # Percentile ranks scaled 0-100
    r_3yr = df["cagr_3yr_pct"].rank(pct=True) * 100.0
    r_sharpe = df["sharpe_ratio"].rank(pct=True) * 100.0
    r_alpha = df["alpha_annual_pct"].rank(pct=True) * 100.0
    r_expense_inv = df["expense_ratio_pct"].rank(pct=True, ascending=False) * 100.0
    # max_drawdown_pct is negative, so higher value (closer to 0) = smaller drawdown = better
    r_mdd_inv = df["max_drawdown_pct"].rank(pct=True, ascending=True) * 100.0

    df["composite_score"] = (
        0.30 * r_3yr
        + 0.25 * r_sharpe
        + 0.20 * r_alpha
        + 0.15 * r_expense_inv
        + 0.10 * r_mdd_inv
    ).round(2)

    df = df.sort_values("composite_score", ascending=False).reset_index(drop=True)
    df["overall_rank"] = np.arange(1, len(df) + 1)
    return df


def plot_benchmark_comparison(
    nav: pd.DataFrame,
    bm: pd.DataFrame,
    scorecard: pd.DataFrame,
    output_path: Path,
) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    top5 = scorecard.head(5).copy()
    top5_codes = top5["amfi_code"].tolist()

    # Align on last 3 years (756 trading days)
    all_dates = sorted(nav["date"].unique())
    dates_3y = all_dates[-(TRADING_DAYS_PER_YEAR * 3):]
    start_3y = dates_3y[0]

    fig, ax = plt.subplots(figsize=(13, 7))
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")

    colors = ["#0EA5E9", "#10B981", "#6366F1", "#F59E0B", "#EC4899"]
    for idx, row in top5.reset_index(drop=True).iterrows():
        code = row["amfi_code"]
        short_name = row["scheme_name"].replace(" - Regular Plan - Growth", "").replace(" - Direct Plan - Growth", " (D)").replace(" - Regular - Growth", "").replace(" - Direct - Growth", " (D)")
        s = nav[(nav["amfi_code"] == code) & (nav["date"] >= start_3y)].sort_values("date")
        base_100 = (s["nav"] / s["nav"].iloc[0]) * 100.0
        te = row["tracking_error_3y_n100_pct"]
        ax.plot(
            s["date"], base_100,
            label=f"#{row['overall_rank']} {short_name} (Score {row['composite_score']:.1f} | TE {te:.1f}%)",
            color=colors[idx], linewidth=2.0, alpha=0.92,
        )

    for idx_name, label, color, style in [
        ("NIFTY50", "NIFTY 50 Benchmark", "#0F172A", "--"),
        ("NIFTY100", "NIFTY 100 Benchmark", "#475569", ":"),
    ]:
        b = bm[(bm["index_name"] == idx_name) & (bm["date"] >= start_3y)].sort_values("date")
        base_100 = (b["close_value"] / b["close_value"].iloc[0]) * 100.0
        ax.plot(b["date"], base_100, label=label, color=color, linestyle=style, linewidth=2.2)

    ax.axhline(100, color="#CBD5E1", linewidth=1.0, linestyle="-")
    ax.set_title(
        "Top 5 Mutual Funds vs NIFTY 50 & NIFTY 100 — 3-Year Normalized Growth (Base = 100)",
        fontsize=13, fontweight="bold", color="#0F172A", pad=14,
    )
    ax.set_xlabel("Date", fontsize=11, color="#334155")
    ax.set_ylabel("Growth of ₹100 Invested", fontsize=11, color="#334155")
    ax.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=8.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def main() -> None:
    fm, nav, perf, bm = load_inputs()

    returns_df = compute_daily_returns(nav)
    returns_out = returns_df.copy()
    returns_out["date"] = returns_out["date"].dt.strftime("%Y-%m-%d")
    returns_out.to_csv(PROCESSED_DIR / "returns_computed.csv", index=False)

    cagr_df = compute_cagr(nav, fm)
    cagr_df.to_csv(PROCESSED_DIR / "cagr_report.csv", index=False)

    sharpe_df, sortino_df = compute_sharpe_sortino(returns_df, fm)
    sharpe_df.to_csv(PROCESSED_DIR / "sharpe_values.csv", index=False)
    sortino_df.to_csv(PROCESSED_DIR / "sortino_values.csv", index=False)

    ab_df = compute_alpha_beta(returns_df, bm, fm)
    ab_df.to_csv(PROCESSED_DIR / "alpha_beta.csv", index=False)

    mdd_df = compute_max_drawdown(nav, fm)
    mdd_df.to_csv(PROCESSED_DIR / "max_drawdown.csv", index=False)

    scorecard = build_scorecard(fm, perf, cagr_df, sharpe_df, sortino_df, ab_df, mdd_df)
    scorecard.to_csv(PROCESSED_DIR / "fund_scorecard.csv", index=False)

    chart_path = REPORTS_DIR / "benchmark_comparison.png"
    plot_benchmark_comparison(nav, bm, scorecard, chart_path)

    r_valid = returns_df["daily_return"].dropna()
    print("=" * 80)
    print("FUND PERFORMANCE & RISK ANALYTICS — SUMMARY")
    print("=" * 80)
    print(f"Daily returns rows       : {len(returns_df):,} (valid={len(r_valid):,})")
    print(f"Daily return mean / std  : {r_valid.mean()*100:.4f}% / {r_valid.std()*100:.4f}%")
    print(f"Daily return min / max   : {r_valid.min()*100:.2f}% / {r_valid.max()*100:.2f}%")
    print(f"Skewness / Kurtosis      : {r_valid.skew():.4f} / {r_valid.kurt():.4f}")
    print(f"Risk-free rate used (Rf) : {RISK_FREE_RATE_ANNUAL*100:.2f}% (RBI repo proxy)")
    print(f"Benchmark chart saved    : {chart_path.relative_to(PROJECT_ROOT)}")
    print("\nTOP 10 FUNDS BY COMPOSITE SCORECARD (0-100):")
    display_cols = [
        "overall_rank", "amfi_code", "scheme_name", "sub_category", "plan",
        "cagr_3yr_pct", "sharpe_ratio", "alpha_annual_pct", "expense_ratio_pct",
        "max_drawdown_pct", "composite_score",
    ]
    print(scorecard[display_cols].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
