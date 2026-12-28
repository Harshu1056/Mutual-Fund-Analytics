"""Generate 4 Bluestock-branded Dashboard Page PNGs & Dashboard.pdf.

Produces high-resolution 16:9 executive dashboard screenshots matching the
Day 5 Power BI layout specification:
  - dashboard/page1_industry_overview.png
  - dashboard/page2_fund_performance.png
  - dashboard/page3_investor_analytics.png
  - dashboard/page4_sip_market_trends.png
  - dashboard/Dashboard.pdf (4-page landscape PDF)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import FancyBboxPatch
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUT_DIR = PROJECT_ROOT / "dashboard"

# Bluestock Fintech Brand Palette
NAVY = "#0F172A"
BLUE = "#0EA5E9"
BLUE_DARK = "#0284C7"
EMERALD = "#10B981"
INDIGO = "#6366F1"
AMBER = "#F59E0B"
ROSE = "#EF4444"
BG = "#F1F5F9"
CARD = "#FFFFFF"
BORDER = "#E2E8F0"
MUTED = "#64748B"


def _add_header(fig: plt.Figure, title: str, subtitle: str, page_num: int) -> None:
    fig.patch.set_facecolor(BG)
    header_ax = fig.add_axes([0.0, 0.905, 1.0, 0.095])
    header_ax.set_facecolor(NAVY)
    header_ax.set_xticks([]); header_ax.set_yticks([])
    for spine in header_ax.spines.values():
        spine.set_visible(False)

    # Brand badge
    badge = FancyBboxPatch((0.02, 0.22), 0.14, 0.56, boxstyle="round,pad=0.01,rounding_size=0.03",
                           facecolor=BLUE, edgecolor="none", transform=header_ax.transAxes)
    header_ax.add_patch(badge)
    header_ax.text(0.09, 0.50, "BLUESTOCK", color="white", fontsize=12, fontweight="bold",
                   ha="center", va="center", transform=header_ax.transAxes)
    header_ax.text(0.18, 0.59, title, color="white", fontsize=15.5, fontweight="bold",
                   va="center", transform=header_ax.transAxes)
    header_ax.text(0.18, 0.26, subtitle, color="#94A3B8", fontsize=9.5,
                   va="center", transform=header_ax.transAxes)
    header_ax.text(0.98, 0.50, f"PAGE {page_num} OF 4  |  DEC 2025 ANCHOR", color="#CBD5E1",
                   fontsize=9, fontweight="bold", ha="right", va="center", transform=header_ax.transAxes)


def _draw_kpi_card(ax: plt.Axes, label: str, value: str, sub: str, accent: str) -> None:
    ax.set_facecolor(CARD)
    ax.set_xticks([]); ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER); spine.set_linewidth(1.1)
    # Left accent bar
    ax.add_patch(plt.Rectangle((0, 0), 0.03, 1, transform=ax.transAxes, color=accent))
    ax.text(0.08, 0.72, label.upper(), color=MUTED, fontsize=8.8, fontweight="bold", transform=ax.transAxes)
    ax.text(0.08, 0.36, value, color=NAVY, fontsize=20, fontweight="bold", transform=ax.transAxes)
    ax.text(0.08, 0.12, sub, color=EMERALD, fontsize=8.2, fontweight="bold", transform=ax.transAxes)


def _style_card(ax: plt.Axes, title: str) -> None:
    ax.set_facecolor(CARD)
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER); spine.set_linewidth(0.9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_title(title, fontsize=11, fontweight="bold", color=NAVY, loc="left", pad=9)
    ax.grid(True, linestyle="--", alpha=0.35, color="#CBD5E1")


def build_page1(aum: pd.DataFrame, sip: pd.DataFrame, folios: pd.DataFrame) -> Path:
    fig = plt.figure(figsize=(16, 9))
    _add_header(fig, "Mutual Fund Industry Overview", "Slicers: Year (2022–2025)  ·  Fund House (Top 10 AMCs)  ·  AMFI India Public Data", 1)

    # KPI Row
    kpis = [
        ("Industry Total AUM", "₹81.0L Cr", "Dec 2025  |  Oct Peak ₹79.9L Cr", BLUE),
        ("Monthly SIP Inflow", "₹31,002 Cr", "+17.17% YoY  |  All-Time High", EMERALD),
        ("Total Investor Folios", "26.12 Cr", "+97% vs Jan 2022 (13.26 Cr)", INDIGO),
        ("Active MF Schemes", "1,908", "40 Tracked in Core Platform", AMBER),
    ]
    for i, (lbl, val, sub, col) in enumerate(kpis):
        ax_k = fig.add_axes([0.025 + i * 0.242, 0.725, 0.224, 0.14])
        _draw_kpi_card(ax_k, lbl, val, sub, col)

    # Bottom charts
    gs = gridspec.GridSpec(1, 2, left=0.045, right=0.975, top=0.66, bottom=0.11, wspace=0.19)

    ax1 = fig.add_subplot(gs[0, 0])
    aum_trend = aum.groupby("date", as_index=False)["aum_lakh_crore"].sum().sort_values("date")
    ax1.plot(aum_trend["date"], aum_trend["aum_lakh_crore"], color=BLUE, lw=2.8, marker="o", markersize=6)
    ax1.fill_between(aum_trend["date"], aum_trend["aum_lakh_crore"], color=BLUE, alpha=0.12)
    last_pt = aum_trend.iloc[-1]
    ax1.annotate(f"₹{last_pt['aum_lakh_crore']:.1f}L Cr\n(Top-10 AMCs)", xy=(last_pt["date"], last_pt["aum_lakh_crore"]),
                 xytext=(-90, -28), textcoords="offset points", fontweight="bold", color=NAVY,
                 arrowprops=dict(arrowstyle="->", color=NAVY))
    _style_card(ax1, "Top-10 AMC Combined AUM Trend (2022–2025)")
    ax1.set_ylabel("AUM (₹ Lakh Crore)"); ax1.tick_params(axis="x", rotation=20)

    ax2 = fig.add_subplot(gs[0, 1])
    latest_date = aum["date"].max()
    amc_latest = aum[aum["date"] == latest_date].sort_values("aum_lakh_crore", ascending=True)
    bar_colors = [EMERALD if "SBI" in x else BLUE for x in amc_latest["fund_house"]]
    ax2.barh(amc_latest["fund_house"], amc_latest["aum_lakh_crore"], color=bar_colors, edgecolor="white")
    for idx, val in enumerate(amc_latest["aum_lakh_crore"]):
        ax2.text(val + 0.15, idx, f"₹{val:.2f}L Cr", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    _style_card(ax2, f"AUM by Fund House — Latest Snapshot ({latest_date.strftime('%b %Y')})")
    ax2.set_xlabel("AUM (₹ Lakh Crore)"); ax2.set_xlim(0, 14.8)

    out = OUT_DIR / "page1_industry_overview.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def build_page2(scorecard: pd.DataFrame, nav: pd.DataFrame, bm: pd.DataFrame) -> Path:
    fig = plt.figure(figsize=(16, 9))
    _add_header(fig, "Fund Performance & Risk Analytics", "Slicers: Fund House  ·  Category  ·  Plan (Direct / Regular)  |  Drill-through: Scheme NAV Detail", 2)

    gs = gridspec.GridSpec(2, 2, left=0.05, right=0.975, top=0.86, bottom=0.08, wspace=0.18, hspace=0.33)

    # Top-Left: Return vs Risk scatter
    ax1 = fig.add_subplot(gs[0, 0])
    for cat, col in [("Equity", BLUE), ("Debt", EMERALD)]:
        sub = scorecard[scorecard["category"] == cat]
        ax1.scatter(sub["cagr_3yr_pct"], sub["ann_volatility_pct"], s=sub["aum_crore"] / 65,
                    color=col, alpha=0.8, edgecolors="white", linewidth=0.8, label=cat)
    top1 = scorecard.iloc[0]
    ax1.annotate(top1["scheme_name"].split(" - ")[0], (top1["cagr_3yr_pct"], top1["ann_volatility_pct"]),
                 xytext=(-50, 12), textcoords="offset points", fontsize=8, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.9))
    _style_card(ax1, "3Y CAGR (%) vs Annualized Volatility (%) — Bubble = AUM")
    ax1.set_xlabel("3Y CAGR (%)"); ax1.set_ylabel("Annualized StdDev (%)"); ax1.legend()

    # Top-Right: Top 3Y NAV vs Benchmark
    ax2 = fig.add_subplot(gs[0, 1])
    top3 = scorecard.head(3)
    dates_3y = sorted(nav["date"].unique())[-756:]
    start_3y = dates_3y[0]
    for col, (_, row) in zip([BLUE, EMERALD, INDIGO], top3.iterrows()):
        s = nav[(nav["amfi_code"] == row["amfi_code"]) & (nav["date"] >= start_3y)].sort_values("date")
        ax2.plot(s["date"], s["nav"] / s["nav"].iloc[0] * 100, color=col, lw=1.8, label=row["scheme_name"].split(" - ")[0])
    b = bm[(bm["index_name"] == "NIFTY100") & (bm["date"] >= start_3y)].sort_values("date")
    ax2.plot(b["date"], b["close_value"] / b["close_value"].iloc[0] * 100, color=NAVY, ls="--", lw=1.8, label="NIFTY 100")
    _style_card(ax2, "Top 3 Funds vs NIFTY 100 (3-Year Indexed Growth = 100)")
    ax2.set_ylabel("Indexed NAV"); ax2.legend(fontsize=8, loc="upper left"); ax2.tick_params(axis="x", rotation=15)

    # Bottom spanning: Fund Scorecard Table (Top 8)
    ax3 = fig.add_subplot(gs[1, :])
    ax3.set_facecolor(CARD)
    ax3.set_xticks([]); ax3.set_yticks([])
    for spine in ax3.spines.values():
        spine.set_visible(False)
    ax3.set_title("Composite Fund Scorecard (Top 8 of 40 Schemes — Sortable in Power BI)", fontsize=11, fontweight="bold", color=NAVY, loc="left", pad=6)

    top8 = scorecard.head(8).copy()
    tbl_data = []
    for _, r in top8.iterrows():
        tbl_data.append([
            f"#{int(r['overall_rank'])}",
            r["scheme_name"][:44],
            r["sub_category"],
            r["plan"],
            f"{r['cagr_3yr_pct']:.2f}%",
            f"{r['sharpe_ratio']:.2f}",
            f"{r['alpha_annual_pct']:.2f}%",
            f"{r['expense_ratio_pct']:.2f}%",
            f"{r['max_drawdown_pct']:.2f}%",
            f"{r['composite_score']:.2f}",
        ])
    col_labels = ["Rank", "Scheme Name", "Category", "Plan", "3Y CAGR", "Sharpe", "Alpha (Ann.)", "Exp. Ratio", "Max DD", "Score"]
    table = ax3.table(
        cellText=tbl_data,
        colLabels=col_labels,
        colWidths=[0.05, 0.31, 0.10, 0.07, 0.08, 0.07, 0.09, 0.08, 0.08, 0.07],
        loc="center",
        cellLoc="center",
        bbox=[0, 0, 1, 0.94],
    )
    table.auto_set_font_size(False); table.set_fontsize(8.8)
    for (row_i, col_i), cell in table.get_celld().items():
        cell.set_edgecolor(BORDER)
        if row_i == 0:
            cell.set_facecolor(NAVY); cell.set_text_props(color="white", fontweight="bold")
        elif row_i % 2 == 0:
            cell.set_facecolor("#F8FAFC")
        if col_i == 1 and row_i > 0:
            cell.get_text().set_ha("left")
        if col_i == 9 and row_i > 0:
            cell.set_text_props(color=BLUE_DARK, fontweight="bold")

    out = OUT_DIR / "page2_fund_performance.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def build_page3(tx: pd.DataFrame) -> Path:
    fig = plt.figure(figsize=(16, 9))
    _add_header(fig, "Investor Analytics & Demographics", "Slicers: State (12 States)  ·  Age Group (5 Bands)  ·  City Tier (T30 / B30)", 3)

    gs = gridspec.GridSpec(2, 2, left=0.098, right=0.975, top=0.86, bottom=0.09, wspace=0.22, hspace=0.35)

    # Top-Left: Transaction volume by state
    ax1 = fig.add_subplot(gs[0, 0])
    st_vol = tx.groupby("state", as_index=False)["amount_inr"].sum()
    st_vol["cr"] = st_vol["amount_inr"] / 1e7
    st_vol = st_vol.sort_values("cr", ascending=True)
    ax1.barh(st_vol["state"], st_vol["cr"], color=BLUE)
    for i, v in enumerate(st_vol["cr"]):
        ax1.text(v + 0.25, i, f"₹{v:.1f} Cr", va="center", fontsize=8)
    _style_card(ax1, "Total Transaction Amount by State (₹ Crore)")
    ax1.set_xlabel("Volume (₹ Crore)"); ax1.set_xlim(0, 38)

    # Top-Right: Donut SIP / Lumpsum / Redemption
    ax2 = fig.add_subplot(gs[0, 1])
    tx_cnt = tx["transaction_type"].value_counts()
    ax2.pie(tx_cnt.values, labels=[f"{k}\n({v:,})" for k, v in tx_cnt.items()], autopct="%1.1f%%",
            startangle=90, colors=[BLUE, EMERALD, ROSE], wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2})
    ax2.set_title("Transaction Split by Type (Count = 32,778)", fontsize=11, fontweight="bold", color=NAVY, pad=9)

    # Bottom-Left: Age group vs avg SIP amount
    ax3 = fig.add_subplot(gs[1, 0])
    age_order = ["18-25", "26-35", "36-45", "46-55", "56+"]
    sip_tx = tx[tx["transaction_type"] == "SIP"]
    age_sip = sip_tx.groupby("age_group")["amount_inr"].mean().reindex(age_order)
    ax3.bar(age_sip.index, age_sip.values, color=INDIGO, width=0.58)
    for i, v in enumerate(age_sip.values):
        ax3.text(i, v + 220, f"₹{v:,.0f}", ha="center", fontsize=8.5, fontweight="bold", color=NAVY)
    _style_card(ax3, "Average SIP Amount (₹) by Age Group")
    ax3.set_ylabel("Avg SIP (₹)"); ax3.set_ylim(0, 13800)

    # Bottom-Right: Monthly transaction volume line
    ax4 = fig.add_subplot(gs[1, 1])
    tx_m = tx.copy()
    tx_m["ym"] = tx_m["transaction_date"].dt.to_period("M").dt.to_timestamp()
    m_vol = tx_m.groupby("ym")["amount_inr"].sum() / 1e7
    ax4.plot(m_vol.index, m_vol.values, color=EMERALD, lw=2.4, marker="o", markersize=4.5)
    ax4.fill_between(m_vol.index, m_vol.values, color=EMERALD, alpha=0.12)
    _style_card(ax4, "Monthly Total Transaction Volume (₹ Crore)")
    ax4.set_ylabel("Volume (₹ Crore)"); ax4.tick_params(axis="x", rotation=20)

    out = OUT_DIR / "page3_investor_analytics.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def build_page4(sip: pd.DataFrame, bm: pd.DataFrame, cat_flow: pd.DataFrame) -> Path:
    fig = plt.figure(figsize=(16, 9))
    _add_header(fig, "SIP & Market Trends (FY 2024–25)", "Slicers: Year / Month  ·  Fund Category  |  Dual-Axis Macro + Flow Heatmap", 4)

    gs = gridspec.GridSpec(2, 2, left=0.102, right=0.932, top=0.86, bottom=0.09, wspace=0.26, hspace=0.35)

    # Top spanning: Dual-axis SIP inflow (bar) + Nifty 50 (line)
    ax1 = fig.add_subplot(gs[0, :])
    n50 = bm[bm["index_name"] == "NIFTY50"].copy()
    n50["month"] = n50["date"].dt.strftime("%Y-%m")
    n50_m = n50.groupby("month", as_index=False)["close_value"].mean()
    merged = sip.merge(n50_m, on="month", how="left")
    x = np.arange(len(merged))
    ax1.bar(x, merged["sip_inflow_crore"], color=BLUE, alpha=0.78, label="Monthly SIP Inflow (₹ Cr)")
    ax1.set_ylabel("SIP Inflow (₹ Crore)", color=BLUE_DARK, fontweight="bold")
    ax1.set_xticks(x[::4]); ax1.set_xticklabels(merged["month"].iloc[::4], rotation=15)
    _style_card(ax1, "Monthly SIP Inflows (Bar) vs NIFTY 50 Monthly Avg (Line) — Jan 2022 to Dec 2025")

    ax1_r = ax1.twinx()
    ax1_r.plot(x, merged["close_value"], color=NAVY, lw=2.3, label="NIFTY 50 Close")
    ax1_r.set_ylabel("NIFTY 50 Level", color=NAVY, fontweight="bold")
    ax1_r.spines["top"].set_visible(False)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_r.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=8.5)

    # Bottom-Left: Heatmap
    ax2 = fig.add_subplot(gs[1, 0])
    piv = cat_flow.pivot(index="category", columns="month", values="net_inflow_crore")
    sns.heatmap(piv, cmap="RdYlGn", center=0, cbar_kws={"label": "₹ Cr"}, ax=ax2)
    ax2.set_title("Category Net Inflow Heatmap (FY 2024–25)", fontsize=11, fontweight="bold", color=NAVY, loc="left", pad=9)
    ax2.set_xlabel(""); ax2.set_ylabel("")
    ax2.tick_params(axis="x", rotation=35, labelsize=7.5); ax2.tick_params(axis="y", labelsize=8)

    # Bottom-Right: Top 5 categories FY25
    ax3 = fig.add_subplot(gs[1, 1])
    top5_cat = cat_flow.groupby("category", as_index=False)["net_inflow_crore"].sum().sort_values("net_inflow_crore", ascending=False).head(5).sort_values("net_inflow_crore", ascending=True)
    ax3.barh(top5_cat["category"], top5_cat["net_inflow_crore"] / 1000.0, color=EMERALD)
    for i, v in enumerate(top5_cat["net_inflow_crore"] / 1000.0):
        ax3.text(v + 3, i, f"₹{v:,.1f}K Cr", va="center", fontsize=8.8, fontweight="bold", color=NAVY)
    _style_card(ax3, "Top 5 Categories by Cumulative Net Inflow (FY 2024–25)")
    ax3.set_xlabel("Net Inflow (₹ Thousand Crore)"); ax3.set_xlim(0, top5_cat["net_inflow_crore"].max() / 1000.0 * 1.22)

    out = OUT_DIR / "page4_sip_market_trends.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def export_pdf(png_paths: list[Path], pdf_path: Path) -> None:
    images = [Image.open(p).convert("RGB") for p in png_paths]
    images[0].save(pdf_path, save_all=True, append_images=images[1:], resolution=150.0)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    aum = pd.read_csv(PROCESSED_DIR / "03_aum_by_fund_house.csv", parse_dates=["date"])
    sip = pd.read_csv(PROCESSED_DIR / "04_monthly_sip_inflows.csv")
    cat_flow = pd.read_csv(PROCESSED_DIR / "05_category_inflows.csv")
    folios = pd.read_csv(PROCESSED_DIR / "06_industry_folio_count.csv")
    scorecard = pd.read_csv(PROCESSED_DIR / "fund_scorecard.csv")
    scorecard["amfi_code"] = scorecard["amfi_code"].astype(str)
    nav = pd.read_csv(PROCESSED_DIR / "02_nav_history.csv", parse_dates=["date"])
    nav["amfi_code"] = nav["amfi_code"].astype(str)
    tx = pd.read_csv(PROCESSED_DIR / "08_investor_transactions.csv", parse_dates=["transaction_date"])
    bm = pd.read_csv(PROCESSED_DIR / "10_benchmark_indices.csv", parse_dates=["date"])

    pages = [
        build_page1(aum, sip, folios),
        build_page2(scorecard, nav, bm),
        build_page3(tx),
        build_page4(sip, bm, cat_flow),
    ]
    pdf_path = OUT_DIR / "Dashboard.pdf"
    export_pdf(pages, pdf_path)

    print("Generated Day 5 dashboard exports:")
    for p in pages + [pdf_path]:
        print(f"  - {p.relative_to(PROJECT_ROOT)} ({p.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
