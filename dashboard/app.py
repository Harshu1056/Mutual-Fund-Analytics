"""Bluestock MF — Option B Groww-Style Live Mutual Fund Analytics Dashboard.

Clean, modern Indian fintech dashboard built with Streamlit + Plotly:
  - Soft off-white canvas (#F7F9F8), pure white cards (#FFFFFF), hairline borders
  - Iconic Mint Green (#00D09C) for growth/active states & Coral Red (#EB5B3C) for risk
  - Top horizontal pill navigation tabs:
      1. Explore Funds  (clickable Top Funds + live NAV chart with 1M/6M/1Y/3Y/ALL pills + Scorecard)
      2. Industry & SIP (KPI ticker strip, AMC AUM bars + animated 2022→2025 race, SIP vs NIFTY 50, Folios)
      3. Investors      (State volume, SIP/Lumpsum/Redemption donut, Age tickets, T30/B30 & KYC)
      4. Holdings & HHI (Sector allocation, top holdings table, Sector HHI concentration check)
      5. Risk & Picks   (Live Risk-Appetite Recommender, VaR/CVaR 95%, Rolling 90-day Sharpe)

Run:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from recommender import recommend_funds

st.set_page_config(
    page_title="Bluestock MF · Mutual Fund Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Groww-Style High-Contrast Dark Palette (matches Option B preview)
MINT = "#00D09C"
MINT_DARK = "#00D09C"
MINT_SOFT = "rgba(0, 208, 156, 0.14)"
CORAL = "#EB5B3C"
AMBER = "#F59E0B"
CHARCOAL = "#F3F4F6"
SLATE = "#9CA3AF"
BORDER = "#2A323C"
BG = "#0F1419"
CARD_BG = "#161B22"

TIMEFRAMES: dict[str, int | None] = {
    "1M": 21,
    "6M": 126,
    "1Y": 252,
    "3Y": 756,
    "ALL": None,
}

# ---------------------------------------------------------------------------
# Clean Groww-Style CSS
# ---------------------------------------------------------------------------
GROWW_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp, [data-testid="stAppViewContainer"] {
    background-color: #0F1419 !important;
    color: #F3F4F6 !important;
}

[data-testid="stHeader"] {
    background-color: #0F1419 !important;
}

section.main .block-container {
    max-width: 1320px;
    padding-top: 1.2rem;
    padding-bottom: 2.5rem;
}

h1, h2, h3, h4, h5, h6, p, label, .stMarkdown, .stCaption {
    color: #F3F4F6 !important;
}

.stCaption, [data-testid="stCaptionContainer"] {
    color: #9CA3AF !important;
}

.g-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding-bottom: 0.9rem;
    border-bottom: 1px solid #2A323C;
    margin-bottom: 1rem;
}

.g-logo {
    width: 38px;
    height: 38px;
    border-radius: 999px;
    background: #00D09C;
    color: #081612;
    font-weight: 800;
    font-size: 1.05rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.g-brand-title {
    font-size: 1.15rem;
    font-weight: 800;
    color: #F9FAFB;
    line-height: 1.15;
}

.g-brand-sub {
    font-size: 0.78rem;
    color: #9CA3AF;
}

.g-kpi {
    background: #161B22;
    border: 1px solid #2A323C;
    border-radius: 14px;
    padding: 0.95rem 1.1rem;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.g-kpi:hover {
    border-color: #00D09C;
    box-shadow: 0 4px 16px rgba(0, 208, 156, 0.14);
}

.g-kpi-lbl {
    font-size: 0.76rem;
    color: #9CA3AF;
    font-weight: 500;
}

.g-kpi-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    margin-top: 0.3rem;
}

.g-kpi-val {
    font-size: 1.32rem;
    font-weight: 700;
    color: #F9FAFB;
}

.g-kpi-pos {
    font-size: 0.76rem;
    font-weight: 600;
    color: #00D09C;
}

.g-kpi-neg {
    font-size: 0.76rem;
    font-weight: 600;
    color: #EB5B3C;
}

.g-pick {
    background: #161B22;
    border: 1px solid #2A323C;
    border-top: 3px solid #00D09C;
    border-radius: 14px;
    padding: 1rem 1.1rem;
    transition: border-color 0.2s ease;
}

.g-pick:hover {
    border-color: #00D09C;
}

/* Groww-style pill tabs (dark crisp contrast) */
div[data-baseweb="tab-list"] {
    gap: 8px;
    background: transparent;
    border-bottom: none !important;
    margin-bottom: 0.85rem;
}

button[data-baseweb="tab"] {
    background: #161B22 !important;
    border: 1px solid #2A323C !important;
    border-radius: 999px !important;
    padding: 0.44rem 1.05rem !important;
    color: #D1D5DB !important;
    font-weight: 500 !important;
    font-size: 0.84rem !important;
    transition: all 0.2s ease;
}

button[data-baseweb="tab"]:hover {
    border-color: #00D09C !important;
    color: #00D09C !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background: rgba(0, 208, 156, 0.16) !important;
    border: 1px solid #00D09C !important;
    color: #00D09C !important;
    font-weight: 700 !important;
}

div[data-baseweb="tab-highlight"],
div[data-baseweb="tab-border"] {
    display: none !important;
}

/* Crisp dark form inputs & selectboxes */
div[data-baseweb="select"] > div {
    background-color: #161B22 !important;
    border-color: #2A323C !important;
    color: #F3F4F6 !important;
}

span[data-baseweb="tag"] {
    background-color: rgba(0, 208, 156, 0.2) !important;
    border: 1px solid #00D09C !important;
    color: #00D09C !important;
}

div[role="radiogroup"] label {
    background: #161B22;
    border: 1px solid #2A323C;
    border-radius: 10px;
    padding: 0.45rem 0.75rem;
    margin-bottom: 0.35rem;
    transition: border-color 0.2s ease, background 0.2s ease;
}

div[role="radiogroup"] label:hover {
    border-color: #00D09C;
}

div[role="radiogroup"] label:has(input:checked) {
    background: rgba(0, 208, 156, 0.14);
    border-color: #00D09C;
}

.stDataFrame {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid #2A323C;
}
</style>
"""


def kpi_html(label: str, value: str, badge: str, positive: bool = True) -> str:
    cls = "g-kpi-pos" if positive else "g-kpi-neg"
    return f"""
    <div class="g-kpi">
        <div class="g-kpi-lbl">{label}</div>
        <div class="g-kpi-row">
            <span class="g-kpi-val">{value}</span>
            <span class="{cls}">{badge}</span>
        </div>
    </div>
    """


def clean_fig(fig: go.Figure, title: str = "", height: int = 380) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            x=0.02,
            xanchor="left",
            y=0.96,
            yanchor="top",
            font=dict(size=14, color="#F3F4F6", family="Inter"),
        ) if title else None,
        template="plotly_dark",
        height=height,
        margin=dict(l=16, r=16, t=54 if title else 20, b=66),
        paper_bgcolor=CARD_BG,
        plot_bgcolor=CARD_BG,
        font=dict(color="#E5E7EB", family="Inter"),
        hoverlabel=dict(bgcolor="#0B0F14", bordercolor=MINT, font_color="#F9FAFB", font_size=12),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.16,
            xanchor="center",
            x=0.5,
            font=dict(color="#D1D5DB", size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER, tickfont=dict(color="#9CA3AF"))
    fig.update_yaxes(gridcolor="#222933", zerolinecolor=BORDER, tickfont=dict(color="#9CA3AF"))
    return fig


def short_scheme(name: str) -> str:
    return (
        name.replace(" - Regular Plan - Growth", "")
        .replace(" - Direct Plan - Growth", " (Direct)")
        .replace(" - Regular - Growth", "")
        .replace(" - Direct - Growth", " (Direct)")
    )


@st.cache_data
def load_data() -> dict[str, pd.DataFrame]:
    fm = pd.read_csv(PROCESSED_DIR / "01_fund_master.csv")
    fm["amfi_code"] = fm["amfi_code"].astype(str)
    nav = pd.read_csv(PROCESSED_DIR / "02_nav_history.csv", parse_dates=["date"])
    nav["amfi_code"] = nav["amfi_code"].astype(str)
    aum = pd.read_csv(PROCESSED_DIR / "03_aum_by_fund_house.csv", parse_dates=["date"])
    sip = pd.read_csv(PROCESSED_DIR / "04_monthly_sip_inflows.csv")
    cat_flow = pd.read_csv(PROCESSED_DIR / "05_category_inflows.csv")
    folios = pd.read_csv(PROCESSED_DIR / "06_industry_folio_count.csv")
    tx = pd.read_csv(PROCESSED_DIR / "08_investor_transactions.csv", parse_dates=["transaction_date"])
    tx["amfi_code"] = tx["amfi_code"].astype(str)
    holdings = pd.read_csv(PROCESSED_DIR / "09_portfolio_holdings.csv")
    holdings["amfi_code"] = holdings["amfi_code"].astype(str)
    bm = pd.read_csv(PROCESSED_DIR / "10_benchmark_indices.csv", parse_dates=["date"])
    scorecard = pd.read_csv(PROCESSED_DIR / "fund_scorecard.csv")
    scorecard["amfi_code"] = scorecard["amfi_code"].astype(str)
    var_df = pd.read_csv(PROCESSED_DIR / "var_cvar_report.csv")
    var_df["amfi_code"] = var_df["amfi_code"].astype(str)
    hhi_df = pd.read_csv(PROCESSED_DIR / "sector_hhi.csv")
    hhi_df["amfi_code"] = hhi_df["amfi_code"].astype(str)
    returns_df = pd.read_csv(PROCESSED_DIR / "returns_computed.csv", parse_dates=["date"])
    returns_df["amfi_code"] = returns_df["amfi_code"].astype(str)
    return {
        "fm": fm, "nav": nav, "aum": aum, "sip": sip, "cat_flow": cat_flow,
        "folios": folios, "tx": tx, "holdings": holdings, "bm": bm,
        "scorecard": scorecard, "var": var_df, "hhi": hhi_df, "returns": returns_df,
    }


def main() -> None:
    st.markdown(GROWW_CSS, unsafe_allow_html=True)
    data = load_data()

    # Clean Groww-style Brand Header
    st.markdown(
        """
        <div class="g-brand">
            <div class="g-logo">B</div>
            <div>
                <div class="g-brand-title">Bluestock MF</div>
                <div class="g-brand-sub">Mutual Fund Analytics Platform · AMFI India · Dec 2025 Anchor</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Compact Industry Ticker Strip
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(kpi_html("Industry AUM", "₹81.0L Cr", "Dec '25"), unsafe_allow_html=True)
    k2.markdown(kpi_html("Monthly SIP Inflow", "₹31,002 Cr", "+17.2% YoY"), unsafe_allow_html=True)
    k3.markdown(kpi_html("Total Folios", "26.12 Cr", "+97% (4Y)"), unsafe_allow_html=True)
    k4.markdown(kpi_html("Top AMC (SBI MF)", "₹12.50L Cr", "19.9% share"), unsafe_allow_html=True)

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)

    # Groww-style Pill Navigation Tabs
    tab_explore, tab_market, tab_inv, tab_hold, tab_risk = st.tabs([
        "Explore Funds",
        "Industry & SIP",
        "Investors",
        "Holdings & HHI",
        "Risk & Picks",
    ])

    # -----------------------------------------------------------------------
    # TAB 1: EXPLORE FUNDS (Signature Groww Layout)
    # -----------------------------------------------------------------------
    with tab_explore:
        sc = data["scorecard"].copy()
        nav = data["nav"]
        bm = data["bm"]

        f1, f2, f3 = st.columns([1.2, 1, 1])
        with f1:
            sel_amc = st.multiselect("Fund House", sorted(sc["fund_house"].unique()), default=[], placeholder="All AMCs", key="exp_amc")
        with f2:
            sel_cat = st.multiselect("Category", sorted(sc["category"].unique()), default=[], placeholder="All Categories", key="exp_cat")
        with f3:
            sel_plan = st.radio("Plan", ["All", "Direct", "Regular"], horizontal=True, key="exp_plan")

        sc_f = sc.copy()
        if sel_amc:
            sc_f = sc_f[sc_f["fund_house"].isin(sel_amc)]
        if sel_cat:
            sc_f = sc_f[sc_f["category"].isin(sel_cat)]
        if sel_plan != "All":
            sc_f = sc_f[sc_f["plan"] == sel_plan]

        if sc_f.empty:
            st.warning("No schemes match those filters. Clear a filter to view funds.")
        else:
            left, right = st.columns([1.85, 1])

            with right:
                st.markdown("##### Top Ranked Funds")
                fund_options = sc_f["scheme_name"].tolist()
                chosen_name = st.radio(
                    "Select a fund to inspect",
                    fund_options[:10],
                    format_func=lambda s: f"{short_scheme(s)}  ·  {sc_f.loc[sc_f['scheme_name']==s, 'cagr_3yr_pct'].iloc[0]:+.1f}% (3Y)",
                    label_visibility="collapsed",
                    key="exp_fund_pick",
                )

            row = sc_f[sc_f["scheme_name"] == chosen_name].iloc[0]
            code = row["amfi_code"]

            with left:
                st.caption(f"{row['category']} · {row['sub_category']} · {row['plan']} · Score {row['composite_score']:.1f}/100")
                st.markdown(f"### {short_scheme(chosen_name)}")

                tf_choice = st.radio(
                    "Timeframe",
                    list(TIMEFRAMES.keys()),
                    index=3,
                    horizontal=True,
                    label_visibility="collapsed",
                    key="exp_tf",
                )
                n_days = TIMEFRAMES[tf_choice]
                s_nav = nav[nav["amfi_code"] == code].sort_values("date")
                s_bm = bm[bm["index_name"] == "NIFTY100"].sort_values("date")
                if n_days is not None:
                    s_nav = s_nav.tail(n_days)
                    s_bm = s_bm.tail(n_days)

                period_ret = (s_nav["nav"].iloc[-1] / s_nav["nav"].iloc[0] - 1) * 100
                ret_color = MINT_DARK if period_ret >= 0 else CORAL
                st.markdown(
                    f"<span style='font-size:1.75rem;font-weight:800;color:{ret_color};'>{period_ret:+.2f}%</span> "
                    f"<span style='font-size:0.85rem;color:#9CA3AF;'>{tf_choice} absolute return · Sharpe <b style='color:#F3F4F6;'>{row['sharpe_ratio']:.2f}</b> · Expense <b style='color:#F3F4F6;'>{row['expense_ratio_pct']:.2f}%</b> · Max DD <b style='color:{CORAL};'>{row['max_drawdown_pct']:.2f}%</b></span>",
                    unsafe_allow_html=True,
                )

                s_nav = s_nav.copy()
                s_bm = s_bm.copy()
                s_nav["indexed"] = s_nav["nav"] / s_nav["nav"].iloc[0] * 100
                s_bm["indexed"] = s_bm["close_value"] / s_bm["close_value"].iloc[0] * 100

                fig_line = go.Figure()
                fig_line.add_trace(
                    go.Scatter(
                        x=s_nav["date"], y=s_nav["indexed"], name=short_scheme(chosen_name),
                        fill="tozeroy", fillcolor="rgba(0, 208, 156, 0.14)",
                        line=dict(color=MINT, width=2.8),
                        hovertemplate="%{x|%d %b %Y}: %{y:.1f}<extra></extra>",
                    )
                )
                fig_line.add_trace(
                    go.Scatter(
                        x=s_bm["date"], y=s_bm["indexed"], name="NIFTY 100",
                        line=dict(color="#9CA3AF", width=1.8, dash="dash"),
                        hovertemplate="%{x|%d %b %Y}: %{y:.1f}<extra></extra>",
                    )
                )
                st.plotly_chart(clean_fig(fig_line, height=310), width="stretch")

            st.markdown("##### All Filtered Schemes — Composite Scorecard (0–100)")
            st.dataframe(
                sc_f[["overall_rank", "scheme_name", "sub_category", "plan", "cagr_3yr_pct", "sharpe_ratio", "alpha_annual_pct", "expense_ratio_pct", "max_drawdown_pct", "composite_score"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "composite_score": st.column_config.ProgressColumn("Score", format="%.1f", min_value=0, max_value=100),
                    "cagr_3yr_pct": st.column_config.NumberColumn("3Y CAGR", format="%.2f%%"),
                    "expense_ratio_pct": st.column_config.NumberColumn("Expense", format="%.2f%%"),
                    "max_drawdown_pct": st.column_config.NumberColumn("Max DD", format="%.2f%%"),
                },
            )

    # -----------------------------------------------------------------------
    # TAB 2: INDUSTRY & SIP
    # -----------------------------------------------------------------------
    with tab_market:
        aum = data["aum"].copy()
        aum["year"] = aum["date"].dt.year
        sip = data["sip"].copy()
        bm = data["bm"].copy()
        cat_flow = data["cat_flow"].copy()
        fol = data["folios"].copy()

        c1, c2 = st.columns([1.25, 1])
        with c1:
            aum_yr = aum.sort_values("date").groupby(["year", "fund_house"], as_index=False)["aum_lakh_crore"].last()
            fig_race = px.bar(
                aum_yr, x="aum_lakh_crore", y="fund_house", orientation="h",
                animation_frame="year", range_x=[0, 14.5], text="aum_lakh_crore",
                color_discrete_sequence=[MINT],
                labels={"aum_lakh_crore": "AUM (₹ Lakh Crore)", "fund_house": ""},
            )
            fig_race.update_traces(texttemplate="₹%{text:.2f}L", textposition="outside")
            fig_race.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(clean_fig(fig_race, "▶ AMC AUM Growth Race (2022 → 2025)", height=400), width="stretch")

        with c2:
            fig_fol = go.Figure()
            fig_fol.add_trace(go.Scatter(x=fol["month"], y=fol["total_folios_crore"], name="Total Folios", fill="tozeroy", fillcolor="rgba(0,208,156,0.14)", line=dict(color=MINT, width=2.8)))
            fig_fol.add_trace(go.Scatter(x=fol["month"], y=fol["equity_folios_crore"], name="Equity", line=dict(color="#93C5FD", width=1.8)))
            fig_fol.add_trace(go.Scatter(x=fol["month"], y=fol["debt_folios_crore"], name="Debt", line=dict(color="#94A3B8", width=1.6, dash="dot")))
            st.plotly_chart(clean_fig(fig_fol, "Industry Folio Growth (13.26 → 26.12 Cr)", height=400), width="stretch")

        n50 = bm[bm["index_name"] == "NIFTY50"].copy()
        n50["month"] = n50["date"].dt.strftime("%Y-%m")
        merged = sip.merge(n50.groupby("month", as_index=False)["close_value"].mean(), on="month", how="left")
        fig_dual = go.Figure()
        fig_dual.add_trace(go.Bar(x=merged["month"], y=merged["sip_inflow_crore"], name="SIP Inflow (₹ Cr)", marker_color=MINT))
        fig_dual.add_trace(go.Scatter(x=merged["month"], y=merged["close_value"], name="NIFTY 50 Avg", yaxis="y2", line=dict(color="#F9FAFB", width=2.2)))
        fig_dual.update_layout(yaxis=dict(title="SIP Inflow (₹ Cr)"), yaxis2=dict(title="NIFTY 50", overlaying="y", side="right"))
        st.plotly_chart(clean_fig(fig_dual, "Monthly SIP Inflows vs NIFTY 50 (Jan 2022 – Dec 2025)", height=360), width="stretch")

        piv = cat_flow.pivot(index="category", columns="month", values="net_inflow_crore")
        fig_h = px.imshow(piv, color_continuous_scale="Tealgrn", aspect="auto", labels=dict(color="₹ Cr"))
        st.plotly_chart(clean_fig(fig_h, "Category Net Inflow Heatmap (FY 2024–25)", height=380), width="stretch")

    # -----------------------------------------------------------------------
    # TAB 3: INVESTORS
    # -----------------------------------------------------------------------
    with tab_inv:
        tx = data["tx"].copy()
        f1, f2, f3 = st.columns(3)
        with f1:
            st_sel = st.multiselect("State", sorted(tx["state"].unique()), default=[], placeholder="All 12 States", key="inv_st")
        with f2:
            age_sel = st.multiselect("Age Group", sorted(tx["age_group"].unique()), default=[], placeholder="All Age Groups", key="inv_age")
        with f3:
            tier_sel = st.radio("City Tier", ["All", "T30", "B30"], horizontal=True, key="inv_tier")

        tx_f = tx.copy()
        if st_sel:
            tx_f = tx_f[tx_f["state"].isin(st_sel)]
        if age_sel:
            tx_f = tx_f[tx_f["age_group"].isin(age_sel)]
        if tier_sel != "All":
            tx_f = tx_f[tx_f["city_tier"] == tier_sel]

        c1, c2 = st.columns(2)
        with c1:
            sv = tx_f.groupby("state", as_index=False)["amount_inr"].sum()
            sv["crore"] = sv["amount_inr"] / 1e7
            sv = sv.sort_values("crore", ascending=True)
            st.plotly_chart(clean_fig(px.bar(sv, x="crore", y="state", orientation="h", color_discrete_sequence=[MINT], labels={"crore": "Volume (₹ Cr)", "state": ""}), "Transaction Volume by State (₹ Cr)"), width="stretch")
        with c2:
            cnt = tx_f["transaction_type"].value_counts().reset_index()
            cnt.columns = ["type", "count"]
            st.plotly_chart(clean_fig(px.pie(cnt, names="type", values="count", hole=0.52, color_discrete_map={"SIP": MINT, "Lumpsum": "#60A5FA", "Redemption": CORAL}), "Order Split (SIP / Lumpsum / Redemption)"), width="stretch")

        c3, c4 = st.columns(2)
        with c3:
            sip_age = tx_f[tx_f["transaction_type"] == "SIP"].groupby("age_group", as_index=False)["amount_inr"].mean()
            fig_age = px.bar(sip_age, x="age_group", y="amount_inr", text="amount_inr", color_discrete_sequence=[MINT], labels={"amount_inr": "Avg SIP (₹)", "age_group": ""})
            fig_age.update_traces(texttemplate="₹%{text:,.0f}", textposition="outside")
            st.plotly_chart(clean_fig(fig_age, "Average SIP Amount (₹) by Age Group"), width="stretch")
        with c4:
            tx_m = tx_f.copy()
            tx_m["ym"] = tx_m["transaction_date"].dt.to_period("M").astype(str)
            mv = tx_m.groupby("ym", as_index=False)["amount_inr"].sum()
            mv["crore"] = mv["amount_inr"] / 1e7
            st.plotly_chart(clean_fig(px.area(mv, x="ym", y="crore", markers=True, color_discrete_sequence=[MINT], labels={"crore": "Volume (₹ Cr)", "ym": ""}), "Monthly Transaction Volume (₹ Cr)"), width="stretch")

    # -----------------------------------------------------------------------
    # TAB 4: HOLDINGS & SECTOR HHI
    # -----------------------------------------------------------------------
    with tab_hold:
        holdings = data["holdings"]
        hhi = data["hhi"].copy()

        c1, c2 = st.columns(2)
        with c1:
            sec = holdings.groupby("sector", as_index=False)["market_value_cr"].sum().sort_values("market_value_cr", ascending=True)
            st.plotly_chart(clean_fig(px.bar(sec, x="market_value_cr", y="sector", orientation="h", color_discrete_sequence=[MINT], labels={"market_value_cr": "Value (₹ Cr)", "sector": ""}), "Equity Sector Exposure (₹ Cr · 34 Schemes)", height=420), width="stretch")
        with c2:
            h_top = hhi.head(12).copy()
            h_top["short"] = h_top["scheme_name"].apply(short_scheme)
            fig_hhi = px.bar(
                h_top, x="hhi_score", y="short", orientation="h", color="concentration_level",
                color_discrete_map={"Concentrated (>2500)": CORAL, "Moderate (1500-2500)": AMBER, "Diversified (<1500)": MINT},
                labels={"hhi_score": "HHI Score", "short": ""},
            )
            fig_hhi.add_vline(x=2500, line_dash="dash", line_color=CORAL, annotation_text="High (2500)")
            fig_hhi.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(clean_fig(fig_hhi, "Sector Concentration Risk (HHI · Top 12)", height=420), width="stretch")

        st.markdown("##### Top Equity Stock Holdings (Dec 2025)")
        top_stocks = holdings.groupby(["stock_symbol", "stock_name", "sector"], as_index=False).agg(
            schemes_holding=("amfi_code", "nunique"),
            avg_weight_pct=("weight_pct", "mean"),
            total_value_cr=("market_value_cr", "sum"),
        ).sort_values("total_value_cr", ascending=False).head(12)
        top_stocks["avg_weight_pct"] = top_stocks["avg_weight_pct"].round(2)
        top_stocks["total_value_cr"] = top_stocks["total_value_cr"].round(2)
        st.dataframe(top_stocks, width="stretch", hide_index=True)

    # -----------------------------------------------------------------------
    # TAB 5: RISK & LIVE RECOMMENDER
    # -----------------------------------------------------------------------
    with tab_risk:
        st.markdown("##### Top 3 Fund Picks by Risk Appetite")
        risk_pick = st.radio("Choose Risk Profile", ["Low", "Moderate", "High"], index=1, horizontal=True, label_visibility="collapsed")
        recs = recommend_funds(risk_pick, top_n=3)

        cols = st.columns(3)
        for i, (col, (_, r)) in enumerate(zip(cols, recs.iterrows())):
            col.markdown(
                f"""
                <div class="g-pick">
                    <div class="g-kpi-lbl">PICK #{i+1} · {r['sub_category'].upper()} · {r['plan'].upper()}</div>
                    <div style="font-size:1rem;font-weight:700;color:#F9FAFB;margin:6px 0 10px 0;">{short_scheme(r['scheme_name'])}</div>
                    <div style="display:flex;justify-content:space-between;font-size:0.84rem;color:#D1D5DB;">
                        <span>3Y <b style="color:{MINT_DARK};">{r['cagr_3yr_pct']:+.1f}%</b></span>
                        <span>Sharpe <b>{r['sharpe_ratio']:.2f}</b></span>
                        <span>DD <b style="color:{CORAL};">{r['max_drawdown_pct']:.1f}%</b></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            vr = data["var"].head(12).copy()
            vr["short"] = vr["scheme_name"].apply(short_scheme)
            fig_v = go.Figure()
            fig_v.add_trace(go.Bar(name="VaR 95% (%)", y=vr["short"], x=vr["var_95_daily_pct"].abs(), orientation="h", marker_color=MINT))
            fig_v.add_trace(go.Bar(name="CVaR 95% (%)", y=vr["short"], x=vr["cvar_95_daily_pct"].abs(), orientation="h", marker_color=CORAL))
            fig_v.update_layout(barmode="group", yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(clean_fig(fig_v, "Highest Tail-Risk Funds (Daily VaR vs CVaR 95%)", height=450), width="stretch")

        with c2:
            ret_df = data["returns"]
            top3_codes = data["scorecard"].head(3)["amfi_code"].tolist()
            fig_rs = go.Figure()
            for col_c, c_code in zip([MINT, CHARCOAL, AMBER], top3_codes):
                g = ret_df[ret_df["amfi_code"] == c_code].sort_values("date").copy()
                rs = (g["daily_return"].rolling(90).mean() / g["daily_return"].rolling(90).std(ddof=1)) * np.sqrt(252)
                nm = short_scheme(data["scorecard"].loc[data["scorecard"]["amfi_code"] == c_code, "scheme_name"].iloc[0])
                fig_rs.add_trace(go.Scatter(x=g["date"], y=rs, name=nm, line=dict(color=col_c, width=1.8)))
            fig_rs.add_hline(y=1.0, line_dash="dot", line_color="#94A3B8")
            fig_rs = clean_fig(fig_rs, "Rolling 90-Day Sharpe Ratio (Top 3 Funds)", height=450)
            fig_rs.update_layout(margin=dict(l=16, r=16, t=56, b=88), legend=dict(y=-0.18))
            st.plotly_chart(fig_rs, width="stretch")


if __name__ == "__main__":
    main()
