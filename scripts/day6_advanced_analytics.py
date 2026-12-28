"""Day 6 Advanced Analytics & Risk Metrics — Bluestock Fintech MF Capstone.

Computes:
  1. Historical VaR (95%) & Conditional VaR (CVaR) for all 40 schemes
  2. Rolling 90-day Sharpe Ratio for 5 key funds + chart PNG
  3. Investor cohort analysis (grouped by first transaction year)
  4. SIP continuity analysis (6+ SIPs; avg gap > 35 days flagged 'at-risk')
  5. Sector HHI concentration across all equity schemes (34 schemes)

Outputs:
  - data/processed/var_cvar_report.csv
  - data/processed/cohort_analysis.csv
  - data/processed/sip_continuity.csv
  - data/processed/sector_hhi.csv
  - reports/rolling_sharpe_chart.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
TRADING_DAYS = 252


def compute_var_cvar(returns_df: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for code, grp in returns_df.groupby("amfi_code", sort=True):
        r = grp["daily_return"].dropna()
        var_95 = float(np.percentile(r, 5))
        tail = r[r <= var_95]
        cvar_95 = float(tail.mean()) if not tail.empty else var_95
        rows.append(
            {
                "amfi_code": code,
                "obs_days": len(r),
                "var_95_daily_pct": round(var_95 * 100.0, 4),
                "cvar_95_daily_pct": round(cvar_95 * 100.0, 4),
                "worst_day_pct": round(float(r.min()) * 100.0, 4),
                "best_day_pct": round(float(r.max()) * 100.0, 4),
                "tail_obs_count": int(len(tail)),
            }
        )
    out = pd.DataFrame(rows).merge(
        fm[["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]],
        on="amfi_code",
        how="left",
    )
    # Sort ascending so most negative (highest risk) VaR appears first
    return out.sort_values("var_95_daily_pct", ascending=True).reset_index(drop=True)


def plot_rolling_sharpe(returns_df: pd.DataFrame, scorecard: pd.DataFrame, out_path: Path) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    top5 = scorecard.head(5).copy()
    colors = ["#0EA5E9", "#10B981", "#6366F1", "#F59E0B", "#EC4899"]

    fig, ax = plt.subplots(figsize=(13, 6))
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#FFFFFF")

    for i, row in top5.reset_index(drop=True).iterrows():
        code = row["amfi_code"]
        short = row["scheme_name"].split(" - ")[0]
        grp = returns_df[returns_df["amfi_code"] == code].sort_values("date").copy()
        roll_mean = grp["daily_return"].rolling(90).mean()
        roll_std = grp["daily_return"].rolling(90).std(ddof=1)
        grp["rolling_sharpe_90d"] = (roll_mean / roll_std) * np.sqrt(TRADING_DAYS)
        ax.plot(grp["date"], grp["rolling_sharpe_90d"], label=short, color=colors[i], linewidth=1.6, alpha=0.9)

    ax.axhline(0, color="#0F172A", linestyle="--", linewidth=1.0, alpha=0.6)
    ax.axhline(1, color="#10B981", linestyle=":", linewidth=1.0, alpha=0.6, label="Sharpe = 1.0 Threshold")
    ax.set_title("Rolling 90-Day Annualized Sharpe Ratio — Top 5 Mutual Funds (2022–2026)", fontsize=13, fontweight="bold", color="#0F172A", pad=12)
    ax.set_xlabel("Date", fontsize=11, color="#334155")
    ax.set_ylabel("Rolling 90-Day Sharpe Ratio", fontsize=11, color="#334155")
    ax.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")
    ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def compute_cohort_analysis(tx: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    tx = tx.copy()
    first_tx = tx.groupby("investor_id")["transaction_date"].min().dt.year.rename("cohort_year")
    tx = tx.merge(first_tx, on="investor_id", how="left")
    tx = tx.merge(fm[["amfi_code", "scheme_name"]], on="amfi_code", how="left")

    rows = []
    for cohort_yr, grp in tx.groupby("cohort_year", sort=True):
        sip_grp = grp[grp["transaction_type"] == "SIP"]
        top_fund = grp["scheme_name"].value_counts().idxmax()
        rows.append(
            {
                "cohort_year": int(cohort_yr),
                "unique_investors": int(grp["investor_id"].nunique()),
                "total_transactions": int(len(grp)),
                "avg_sip_amount_inr": round(float(sip_grp["amount_inr"].mean()), 2) if not sip_grp.empty else np.nan,
                "total_invested_crore": round(float(grp["amount_inr"].sum() / 1e7), 2),
                "avg_invested_per_investor_inr": round(float(grp.groupby("investor_id")["amount_inr"].sum().mean()), 2),
                "top_fund_preference": top_fund,
            }
        )
    return pd.DataFrame(rows)


def compute_sip_continuity(tx: pd.DataFrame) -> pd.DataFrame:
    sip_tx = tx[tx["transaction_type"] == "SIP"].sort_values(["investor_id", "transaction_date"]).copy()
    counts = sip_tx.groupby("investor_id").size()
    eligible = counts[counts >= 6].index
    sip_tx = sip_tx[sip_tx["investor_id"].isin(eligible)].copy()
    sip_tx["gap_days"] = sip_tx.groupby("investor_id")["transaction_date"].diff().dt.days

    summary = sip_tx.groupby("investor_id", as_index=False).agg(
        sip_tx_count=("transaction_date", "size"),
        avg_gap_days=("gap_days", "mean"),
        max_gap_days=("gap_days", "max"),
        total_sip_inr=("amount_inr", "sum"),
        avg_sip_inr=("amount_inr", "mean"),
    )
    summary["avg_gap_days"] = summary["avg_gap_days"].round(2)
    summary["avg_sip_inr"] = summary["avg_sip_inr"].round(2)
    summary["continuity_status"] = np.where(summary["avg_gap_days"] > 35, "at-risk", "consistent")
    return summary.sort_values("avg_gap_days", ascending=False).reset_index(drop=True)


def compute_sector_hhi(holdings: pd.DataFrame, fm: pd.DataFrame) -> pd.DataFrame:
    # Aggregate stock weights to sector weights per scheme first
    sec_wt = holdings.groupby(["amfi_code", "sector"], as_index=False)["weight_pct"].sum()
    sec_wt["weight_sq"] = sec_wt["weight_pct"] ** 2

    hhi_df = sec_wt.groupby("amfi_code", as_index=False).agg(
        num_sectors=("sector", "nunique"),
        hhi_score=("weight_sq", "sum"),
        top_sector_weight_pct=("weight_pct", "max"),
    )
    top_sec = sec_wt.sort_values(["amfi_code", "weight_pct"], ascending=[True, False]).groupby("amfi_code").first().reset_index()[["amfi_code", "sector"]]
    top_sec = top_sec.rename(columns={"sector": "top_sector"})

    hhi_df["hhi_score"] = hhi_df["hhi_score"].round(2)
    hhi_df["top_sector_weight_pct"] = hhi_df["top_sector_weight_pct"].round(2)
    hhi_df["concentration_level"] = pd.cut(
        hhi_df["hhi_score"],
        bins=[0, 1500, 2500, 10000],
        labels=["Diversified (<1500)", "Moderate (1500-2500)", "Concentrated (>2500)"],
    ).astype(str)

    out = hhi_df.merge(top_sec, on="amfi_code", how="left").merge(
        fm[["amfi_code", "scheme_name", "fund_house", "sub_category", "plan"]],
        on="amfi_code",
        how="left",
    )
    return out.sort_values("hhi_score", ascending=False).reset_index(drop=True)


def main() -> None:
    fm = pd.read_csv(PROCESSED_DIR / "01_fund_master.csv")
    fm["amfi_code"] = fm["amfi_code"].astype(str)

    returns_df = pd.read_csv(PROCESSED_DIR / "returns_computed.csv", parse_dates=["date"])
    returns_df["amfi_code"] = returns_df["amfi_code"].astype(str)

    scorecard = pd.read_csv(PROCESSED_DIR / "fund_scorecard.csv")
    scorecard["amfi_code"] = scorecard["amfi_code"].astype(str)

    tx = pd.read_csv(PROCESSED_DIR / "08_investor_transactions.csv", parse_dates=["transaction_date"])
    tx["amfi_code"] = tx["amfi_code"].astype(str)

    holdings = pd.read_csv(PROCESSED_DIR / "09_portfolio_holdings.csv")
    holdings["amfi_code"] = holdings["amfi_code"].astype(str)

    var_df = compute_var_cvar(returns_df, fm)
    var_df.to_csv(PROCESSED_DIR / "var_cvar_report.csv", index=False)

    plot_rolling_sharpe(returns_df, scorecard, REPORTS_DIR / "rolling_sharpe_chart.png")

    cohort_df = compute_cohort_analysis(tx, fm)
    cohort_df.to_csv(PROCESSED_DIR / "cohort_analysis.csv", index=False)

    cont_df = compute_sip_continuity(tx)
    cont_df.to_csv(PROCESSED_DIR / "sip_continuity.csv", index=False)

    hhi_df = compute_sector_hhi(holdings, fm)
    hhi_df.to_csv(PROCESSED_DIR / "sector_hhi.csv", index=False)

    print("=" * 80)
    print("DAY 6 ADVANCED ANALYTICS — SUMMARY")
    print("=" * 80)
    print(f"VaR/CVaR schemes computed : {len(var_df)}")
    print(f"Highest risk (worst VaR)  : {var_df.iloc[0]['scheme_name']} (VaR={var_df.iloc[0]['var_95_daily_pct']:.2f}%, CVaR={var_df.iloc[0]['cvar_95_daily_pct']:.2f}%)")
    print(f"Lowest risk (best VaR)    : {var_df.iloc[-1]['scheme_name']} (VaR={var_df.iloc[-1]['var_95_daily_pct']:.2f}%, CVaR={var_df.iloc[-1]['cvar_95_daily_pct']:.2f}%)")
    print("\nCOHORT ANALYSIS:")
    print(cohort_df.to_string(index=False))
    print("\nSIP CONTINUITY (6+ SIP transactions):")
    print(f"  Eligible investors : {len(cont_df):,}")
    print(f"  Consistent (<=35d) : {(cont_df['continuity_status'] == 'consistent').sum():,} ({(cont_df['continuity_status'] == 'consistent').mean()*100:.1f}%)")
    print(f"  At-risk (>35d)     : {(cont_df['continuity_status'] == 'at-risk').sum():,} ({(cont_df['continuity_status'] == 'at-risk').mean()*100:.1f}%)")
    print("\nSECTOR HHI CONCENTRATION (Top 5 most concentrated):")
    print(hhi_df[["scheme_name", "sub_category", "num_sectors", "top_sector", "top_sector_weight_pct", "hhi_score", "concentration_level"]].head(5).to_string(index=False))


if __name__ == "__main__":
    main()
