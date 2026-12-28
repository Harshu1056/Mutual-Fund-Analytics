"""Bluestock Fintech — Animated, Lecture-Ready Mutual Fund Analytics Dashboard.

Interactive 5-page Streamlit + Plotly web application featuring:
  - Smooth CSS entrance animations, animated gradient hero banner & hover KPI cards
  - Built-in Plotly play/pause animated charts (AMC AUM Race 2022–2025)
  - Plain-English "Presenter / Lecture Mode" callout cards explaining every metric
  - Interactive slicers, risk-return quadrants, progress-bar scorecards & tooltips
  - Live Risk-Appetite Fund Recommender & VaR / Sector HHI Risk Lab

Run:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from recommender import recommend_funds

st.set_page_config(
    page_title="Bluestock Fintech · MF Analytics Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Brand Palette
NAVY = "#0F172A"
BLUE = "#0EA5E9"
BLUE_DARK = "#0284C7"
EMERALD = "#10B981"
INDIGO = "#6366F1"
AMBER = "#F59E0B"
ROSE = "#EF4444"
SLATE = "#475569"

# ---------------------------------------------------------------------------
# Animated CSS Styling
# ---------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

@keyframes gradientShift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

@keyframes fadeInUp {
    from {
        opacity: 0;
        transform: translateY(18px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes pulseDot {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.45; transform: scale(1.25); }
}

.hero-banner {
    background: linear-gradient(-45deg, #0F172A, #0C4A6E, #0284C7, #065F46);
    background-size: 300% 300%;
    animation: gradientShift 10s ease infinite;
    padding: 1.55rem 2rem;
    border-radius: 16px;
    color: #FFFFFF;
    margin-bottom: 1.25rem;
    box-shadow: 0 12px 30px rgba(15, 23, 42, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.08);
}

.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: rgba(16, 185, 129, 0.18);
    border: 1px solid rgba(16, 185, 129, 0.5);
    color: #A7F3D0;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 0.55rem;
}

.live-dot {
    width: 8px;
    height: 8px;
    background: #10B981;
    border-radius: 50%;
    display: inline-block;
    animation: pulseDot 1.8s infinite;
}

.hero-title {
    font-size: 1.85rem;
    font-weight: 800;
    margin: 0;
    letter-spacing: -0.02em;
}

.hero-sub {
    color: #CBD5E1;
    font-size: 0.94rem;
    margin-top: 0.35rem;
}

.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
    transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    animation: fadeInUp 0.55s ease both;
    position: relative;
    overflow: hidden;
}

.kpi-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 24px rgba(14, 165, 233, 0.16);
    border-color: #7DD3FC;
}

.kpi-top-bar {
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
}

.kpi-label {
    font-size: 0.74rem;
    font-weight: 700;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 0.35rem;
}

.kpi-value {
    font-size: 1.85rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.15;
}

.kpi-delta {
    font-size: 0.8rem;
    font-weight: 600;
    color: #059669;
    margin-top: 0.35rem;
}

.lecture-box {
    background: linear-gradient(135deg, #F0F9FF 0%, #ECFDF5 100%);
    border-left: 5px solid #0EA5E9;
    border-radius: 10px;
    padding: 0.9rem 1.15rem;
    margin: 0.6rem 0 1.1rem 0;
    animation: fadeInUp 0.65s ease both;
    font-size: 0.9rem;
    color: #0F172A;
    line-height: 1.5;
}

.lecture-box b {
    color: #0369A1;
}

.rec-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #10B981;
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
    animation: fadeInUp 0.55s ease both;
}

.rec-card:hover {
    transform: translateY(-3px);
    transition: transform 0.2s ease;
}

div[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
}

div[data-testid="stSidebar"] h2,
div[data-testid="stSidebar"] label,
div[data-testid="stSidebar"] .stMarkdown p,
div[data-testid="stSidebar"] .stCaption,
div[data-testid="stSidebar"] div[role="radiogroup"] label p {
    color: #F1F5F9 !important;
}

div[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    background-color: #1E293B !important;
    border-color: #334155 !important;
    color: #F8FAFC !important;
}

div[data-testid="stSidebar"] span[data-baseweb="tag"] {
    background-color: #0EA5E9 !important;
    color: #FFFFFF !important;
}

div[data-testid="stSidebar"] span[data-baseweb="tag"] span {
    color: #FFFFFF !important;
}

section.main .block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.2rem;
    animation: fadeInUp 0.45s ease both;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}

.stDataFrame {
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
}
</style>
"""


def hero(title: str, subtitle: str, badge: str = "BLUESTOCK FINTECH · LIVE ANALYTICS") -> None:
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge"><span class="live-dot"></span>{badge}</div>
            <div class="hero-title">{title}</div>
            <div class="hero-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, delta: str, accent: str, delay_ms: int = 0) -> str:
    return f"""
    <div class="kpi-card" style="animation-delay:{delay_ms}ms;">
        <div class="kpi-top-bar" style="background:{accent};"></div>
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-delta">{delta}</div>
    </div>
    """


def lecture_note(title: str, message: str, show: bool) -> None:
    if show:
        st.markdown(
            f'<div class="lecture-box"><b>🎤 {title}:</b> {message}</div>',
            unsafe_allow_html=True,
        )


def style_fig(fig: go.Figure, title: str, height: int = 410) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=NAVY, family="Inter")),
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=55, b=20),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8FAFC",
        hoverlabel=dict(bgcolor=NAVY, font_color="#FFFFFF", font_size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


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
    bm = pd.read_csv(PROCESSED_DIR / "10_benchmark_indices.csv", parse_dates=["date"])
    scorecard = pd.read_csv(PROCESSED_DIR / "fund_scorecard.csv")
    scorecard["amfi_code"] = scorecard["amfi_code"].astype(str)
    var_df = pd.read_csv(PROCESSED_DIR / "var_cvar_report.csv")
    var_df["amfi_code"] = var_df["amfi_code"].astype(str)
    hhi_df = pd.read_csv(PROCESSED_DIR / "sector_hhi.csv")
    hhi_df["amfi_code"] = hhi_df["amfi_code"].astype(str)
    cohort_df = pd.read_csv(PROCESSED_DIR / "cohort_analysis.csv")
    return {
        "fm": fm, "nav": nav, "aum": aum, "sip": sip, "cat_flow": cat_flow,
        "folios": folios, "tx": tx, "bm": bm, "scorecard": scorecard,
        "var": var_df, "hhi": hhi_df, "cohort": cohort_df,
    }


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    data = load_data()

    st.sidebar.markdown("## 📈 Bluestock Fintech")
    st.sidebar.caption("Mutual Fund Analytics · Interactive Edition")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Choose Dashboard View",
        [
            "🏠 1 · Industry Overview",
            "🏆 2 · Fund Performance & Risk",
            "👥 3 · Investor Analytics",
            "📊 4 · SIP & Market Trends",
            "🤖 5 · Recommender & Risk Lab",
        ],
    )
    lecture_mode = st.sidebar.toggle("🎤 Lecture / Presenter Mode", value=True, help="Shows plain-English talking points under every section.")
    st.sidebar.markdown("---")

    # -----------------------------------------------------------------------
    # PAGE 1: INDUSTRY OVERVIEW (with Animated AUM Bar Race!)
    # -----------------------------------------------------------------------
    if page.startswith("🏠"):
        hero(
            "Indian Mutual Fund Industry Overview",
            "Track AUM expansion across India's Top 10 AMCs, record monthly SIP inflows, and investor folio growth (2022–2025).",
        )
        aum = data["aum"].copy()
        aum["year"] = aum["date"].dt.year
        sel_amcs = st.sidebar.multiselect("Filter Fund Houses", sorted(aum["fund_house"].unique()), default=sorted(aum["fund_house"].unique()))
        aum_f = aum[aum["fund_house"].isin(sel_amcs)]

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(kpi_card("Industry Total AUM", "₹81.0L Cr", "Dec 2025 · All-time scale", BLUE, 0), unsafe_allow_html=True)
        c2.markdown(kpi_card("Monthly SIP Inflow", "₹31,002 Cr", "▲ +17.17% YoY Milestone", EMERALD, 90), unsafe_allow_html=True)
        c3.markdown(kpi_card("Total Investor Folios", "26.12 Cr", "▲ +97% vs Jan 2022 (13.26 Cr)", INDIGO, 180), unsafe_allow_html=True)
        c4.markdown(kpi_card("Active MF Schemes", "1,908", "40 Flagship Schemes Tracked", AMBER, 270), unsafe_allow_html=True)

        lecture_note(
            "How to explain this page",
            "Start with the big picture: India's mutual fund industry nearly doubled in folio count in just 4 years while SIPs crossed ₹31,002 Cr/month. Click the <b>▶ Play button</b> below to animate how SBI, ICICI Pru, and HDFC expanded their AUM from 2022 to 2025.",
            lecture_mode,
        )

        col1, col2 = st.columns([1.25, 1])
        with col1:
            aum_yr = aum_f.sort_values("date").groupby(["year", "fund_house"], as_index=False)["aum_lakh_crore"].last()
            aum_yr["color_grp"] = aum_yr["fund_house"].apply(lambda x: "SBI (Leader)" if "SBI" in x else "Other Top 10")
            fig_race = px.bar(
                aum_yr,
                x="aum_lakh_crore",
                y="fund_house",
                orientation="h",
                color="color_grp",
                animation_frame="year",
                range_x=[0, 14.5],
                text="aum_lakh_crore",
                color_discrete_map={"SBI (Leader)": EMERALD, "Other Top 10": BLUE},
                labels={"aum_lakh_crore": "AUM (₹ Lakh Crore)", "fund_house": ""},
            )
            fig_race.update_traces(texttemplate="₹%{text:.2f}L Cr", textposition="outside")
            fig_race.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(style_fig(fig_race, "▶ Animated AUM Race by AMC (2022 → 2025)", height=450), width="stretch")

        with col2:
            fol = data["folios"].copy()
            fig_fol = go.Figure()
            fig_fol.add_trace(go.Scatter(x=fol["month"], y=fol["total_folios_crore"], name="Total Folios", fill="tozeroy", fillcolor="rgba(14,165,233,0.12)", line=dict(color=BLUE, width=3)))
            fig_fol.add_trace(go.Scatter(x=fol["month"], y=fol["equity_folios_crore"], name="Equity", line=dict(color=EMERALD, width=2.2)))
            fig_fol.add_trace(go.Scatter(x=fol["month"], y=fol["debt_folios_crore"], name="Debt", line=dict(color=INDIGO, width=2.0)))
            st.plotly_chart(style_fig(fig_fol, "Industry Folio Expansion (13.26 Cr → 26.12 Cr)", height=450), width="stretch")

    # -----------------------------------------------------------------------
    # PAGE 2: FUND PERFORMANCE & RISK
    # -----------------------------------------------------------------------
    elif page.startswith("🏆"):
        hero(
            "Fund Performance & Risk-Adjusted Scorecard",
            "Compare all 40 schemes beyond raw returns using Sharpe, Sortino, Alpha, Volatility, Expense Ratio & Drawdown.",
        )
        sc = data["scorecard"].copy()
        sel_amc = st.sidebar.multiselect("Fund House", sorted(sc["fund_house"].unique()), default=sorted(sc["fund_house"].unique()))
        sel_cat = st.sidebar.multiselect("Category", sorted(sc["category"].unique()), default=sorted(sc["category"].unique()))
        sel_plan = st.sidebar.multiselect("Plan", sorted(sc["plan"].unique()), default=sorted(sc["plan"].unique()))
        sc_f = sc[sc["fund_house"].isin(sel_amc) & sc["category"].isin(sel_cat) & sc["plan"].isin(sel_plan)]

        lecture_note(
            "How to explain the Risk-Return Scatter",
            "Point to the <b>bottom-right quadrant</b> (High Return, Low Volatility) — those are the dream funds! Bubbles are sized by AUM so you can instantly compare fund scale alongside risk. Use the dropdown on the right to pit any fund directly against NIFTY 50 & NIFTY 100.",
            lecture_mode,
        )

        c1, c2 = st.columns(2)
        with c1:
            fig_sc = px.scatter(
                sc_f, x="cagr_3yr_pct", y="ann_volatility_pct", size="aum_crore", color="category",
                hover_name="scheme_name",
                hover_data={"cagr_3yr_pct": ":.2f", "ann_volatility_pct": ":.2f", "sharpe_ratio": ":.2f", "composite_score": ":.1f", "aum_crore": ":,.0f"},
                color_discrete_map={"Equity": BLUE, "Debt": EMERALD},
                labels={"cagr_3yr_pct": "3Y CAGR (%)", "ann_volatility_pct": "Annualized Volatility (%)"},
            )
            if not sc_f.empty:
                fig_sc.add_vline(x=sc_f["cagr_3yr_pct"].mean(), line_dash="dash", line_color="#94A3B8", annotation_text="Avg Return")
                fig_sc.add_hline(y=sc_f["ann_volatility_pct"].mean(), line_dash="dash", line_color="#94A3B8", annotation_text="Avg Risk")
            st.plotly_chart(style_fig(fig_sc, "Risk vs Return Quadrant (Bubble = AUM)", height=430), width="stretch")

        with c2:
            if not sc_f.empty:
                chosen = st.selectbox("Compare Fund vs Benchmarks (3-Year Growth of ₹100)", sc_f["scheme_name"].tolist())
                code = sc_f[sc_f["scheme_name"] == chosen]["amfi_code"].iloc[0]
                nav_s = data["nav"][data["nav"]["amfi_code"] == code].sort_values("date").tail(756).copy()
                nav_s["idx"] = nav_s["nav"] / nav_s["nav"].iloc[0] * 100
                fig_l = go.Figure()
                fig_l.add_trace(go.Scatter(x=nav_s["date"], y=nav_s["idx"], name=chosen.split(" - ")[0], line=dict(color=BLUE, width=2.8)))
                for b_name, b_lbl, col, dash in [("NIFTY100", "NIFTY 100", NAVY, "dash"), ("NIFTY50", "NIFTY 50", AMBER, "dot")]:
                    bs = data["bm"][data["bm"]["index_name"] == b_name].sort_values("date").tail(756).copy()
                    bs["idx"] = bs["close_value"] / bs["close_value"].iloc[0] * 100
                    fig_l.add_trace(go.Scatter(x=bs["date"], y=bs["idx"], name=b_lbl, line=dict(color=col, width=2, dash=dash)))
                st.plotly_chart(style_fig(fig_l, "3-Year Normalized Growth (₹100 Invested)", height=365), width="stretch")

        with st.expander("📘 Quick Plain-English Metrics Glossary (Great for Q&A / Lectures)"):
            st.markdown(
                "- **CAGR (3Y):** Smooth yearly growth rate over the past 3 years.\n"
                "- **Sharpe Ratio:** Extra return earned per unit of total risk (`Rf = 6.5%`). Higher is better (`> 1.0` is strong).\n"
                "- **Sortino Ratio:** Like Sharpe, but only penalizes *downside* drops — ignores upside surges.\n"
                "- **Alpha:** Bonus return *above* what the benchmark index (`NIFTY 100`) delivered.\n"
                "- **Max Drawdown:** Worst peak-to-bottom drop an investor had to stomach."
            )

        st.subheader("Composite Fund Scorecard (0–100)")
        st.dataframe(
            sc_f[["overall_rank", "scheme_name", "sub_category", "plan", "cagr_3yr_pct", "sharpe_ratio", "alpha_annual_pct", "expense_ratio_pct", "max_drawdown_pct", "composite_score"]],
            width="stretch",
            hide_index=True,
            column_config={
                "composite_score": st.column_config.ProgressColumn("Composite Score", format="%.1f", min_value=0, max_value=100),
                "cagr_3yr_pct": st.column_config.NumberColumn("3Y CAGR", format="%.2f%%"),
                "expense_ratio_pct": st.column_config.NumberColumn("Exp. Ratio", format="%.2f%%"),
                "max_drawdown_pct": st.column_config.NumberColumn("Max DD", format="%.2f%%"),
            },
        )

    # -----------------------------------------------------------------------
    # PAGE 3: INVESTOR ANALYTICS
    # -----------------------------------------------------------------------
    elif page.startswith("👥"):
        hero(
            "Investor Demographics & Behavioral Analytics",
            "Explore 32,778 transactions across 5,000 investors, 12 Indian states, T30 vs B30 city tiers, and age bands.",
        )
        tx = data["tx"].copy()
        sel_states = st.sidebar.multiselect("State", sorted(tx["state"].unique()), default=sorted(tx["state"].unique()))
        sel_ages = st.sidebar.multiselect("Age Group", sorted(tx["age_group"].unique()), default=sorted(tx["age_group"].unique()))
        sel_tiers = st.sidebar.multiselect("City Tier", sorted(tx["city_tier"].unique()), default=sorted(tx["city_tier"].unique()))
        tx_f = tx[tx["state"].isin(sel_states) & tx["age_group"].isin(sel_ages) & tx["city_tier"].isin(sel_tiers)]

        unique_inv = tx_f["investor_id"].nunique()
        tot_vol_cr = tx_f["amount_inr"].sum() / 1e7
        sip_pct = (tx_f["transaction_type"] == "SIP").mean() * 100 if len(tx_f) else 0
        kyc_pct = (tx_f.drop_duplicates("investor_id")["kyc_status"] == "Verified").mean() * 100 if unique_inv else 0

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(kpi_card("Active Investors", f"{unique_inv:,}", "Filtered cohort size", BLUE, 0), unsafe_allow_html=True)
        c2.markdown(kpi_card("Transaction Volume", f"₹{tot_vol_cr:.1f} Cr", f"{len(tx_f):,} total orders", EMERALD, 90), unsafe_allow_html=True)
        c3.markdown(kpi_card("SIP Order Share", f"{sip_pct:.1f}%", "Habitual monthly investing", INDIGO, 180), unsafe_allow_html=True)
        c4.markdown(kpi_card("KYC Verified", f"{kyc_pct:.1f}%", "Remaining = onboarding focus", AMBER, 270), unsafe_allow_html=True)

        lecture_note(
            "Key Story to Highlight",
            "<b>SIPs dominate order frequency</b> (habitual retail investing), while <b>Lumpsums carry larger rupee tickets</b>. Try toggling <code>T30</code> vs <code>B30</code> in the sidebar to show how Tier-2/3 cities participate alongside metro hubs!",
            lecture_mode,
        )

        col1, col2 = st.columns(2)
        with col1:
            st_vol = tx_f.groupby("state", as_index=False)["amount_inr"].sum()
            st_vol["crore"] = st_vol["amount_inr"] / 1e7
            st_vol = st_vol.sort_values("crore", ascending=True)
            fig_st = px.bar(st_vol, x="crore", y="state", orientation="h", color="crore", color_continuous_scale="Tealgrn", labels={"crore": "Volume (₹ Cr)", "state": ""})
            st.plotly_chart(style_fig(fig_st, "Total Transaction Volume by State (₹ Cr)"), width="stretch")
        with col2:
            cnt = tx_f["transaction_type"].value_counts().reset_index()
            cnt.columns = ["type", "count"]
            fig_donut = px.pie(cnt, names="type", values="count", hole=0.52, color_discrete_sequence=[BLUE, EMERALD, ROSE])
            fig_donut.update_traces(textposition="outside", textinfo="percent+label")
            st.plotly_chart(style_fig(fig_donut, "Transaction Split: SIP vs Lumpsum vs Redemption"), width="stretch")

        col3, col4 = st.columns(2)
        with col3:
            sip_age = tx_f[tx_f["transaction_type"] == "SIP"].groupby("age_group", as_index=False)["amount_inr"].mean()
            fig_age = px.bar(sip_age, x="age_group", y="amount_inr", text="amount_inr", color="age_group", color_discrete_sequence=[INDIGO, BLUE, EMERALD, AMBER, SLATE])
            fig_age.update_traces(texttemplate="₹%{text:,.0f}", textposition="outside")
            st.plotly_chart(style_fig(fig_age, "Average SIP Ticket Size (₹) by Age Group"), width="stretch")
        with col4:
            tx_m = tx_f.copy()
            tx_m["ym"] = tx_m["transaction_date"].dt.to_period("M").astype(str)
            mvol = tx_m.groupby("ym", as_index=False)["amount_inr"].sum()
            mvol["crore"] = mvol["amount_inr"] / 1e7
            fig_mv = px.area(mvol, x="ym", y="crore", markers=True, color_discrete_sequence=[EMERALD])
            st.plotly_chart(style_fig(fig_mv, "Monthly Transaction Volume Trend (₹ Cr)"), width="stretch")

    # -----------------------------------------------------------------------
    # PAGE 4: SIP & MARKET TRENDS
    # -----------------------------------------------------------------------
    elif page.startswith("📊"):
        hero(
            "SIP Macro Trends & Category Flow Heatmap",
            "Compare India's unstoppable SIP growth against NIFTY 50 market cycles and FY 2024–25 category-level inflows.",
        )
        sip = data["sip"].copy()
        cat_flow = data["cat_flow"].copy()
        bm = data["bm"].copy()

        sel_cats = st.sidebar.multiselect("Fund Categories", sorted(cat_flow["category"].unique()), default=sorted(cat_flow["category"].unique()))
        cf = cat_flow[cat_flow["category"].isin(sel_cats)]

        lecture_note(
            "Why this chart is unforgettable",
            "Even when <b>NIFTY 50</b> dipped or moved sideways in late 2024–2025, <b>monthly SIP inflows kept climbing straight to ₹31,002 Cr</b>! That proves retail investors in India are now practicing disciplined rupee-cost averaging instead of panic-selling.",
            lecture_mode,
        )

        n50 = bm[bm["index_name"] == "NIFTY50"].copy()
        n50["month"] = n50["date"].dt.strftime("%Y-%m")
        n50_m = n50.groupby("month", as_index=False)["close_value"].mean()
        merged = sip.merge(n50_m, on="month", how="left")

        fig_dual = go.Figure()
        fig_dual.add_trace(go.Bar(x=merged["month"], y=merged["sip_inflow_crore"], name="SIP Inflow (₹ Cr)", marker_color=BLUE, opacity=0.88))
        fig_dual.add_trace(go.Scatter(x=merged["month"], y=merged["close_value"], name="NIFTY 50 Avg", yaxis="y2", line=dict(color=NAVY, width=2.8)))
        fig_dual.update_layout(yaxis=dict(title="SIP Inflow (₹ Cr)"), yaxis2=dict(title="NIFTY 50 Level", overlaying="y", side="right"))
        st.plotly_chart(style_fig(fig_dual, "Monthly SIP Inflows (Bars) vs NIFTY 50 (Line) — Jan 2022 to Dec 2025", height=420), width="stretch")

        c1, c2 = st.columns([1.2, 1])
        with c1:
            piv = cf.pivot(index="category", columns="month", values="net_inflow_crore")
            fig_h = px.imshow(piv, color_continuous_scale="RdYlGn", aspect="auto", labels=dict(color="₹ Cr"))
            st.plotly_chart(style_fig(fig_h, "Category Net Inflow Heatmap (FY 2024–25)", height=400), width="stretch")
        with c2:
            top5 = cf.groupby("category", as_index=False)["net_inflow_crore"].sum().sort_values("net_inflow_crore", ascending=False).head(5).sort_values("net_inflow_crore", ascending=True)
            fig_t5 = px.bar(top5, x="net_inflow_crore", y="category", orientation="h", text="net_inflow_crore", color_discrete_sequence=[EMERALD])
            fig_t5.update_traces(texttemplate="₹%{text:,.0f} Cr", textposition="outside")
            st.plotly_chart(style_fig(fig_t5, "Top 5 Categories by Net Inflow (FY25)", height=400), width="stretch")

    # -----------------------------------------------------------------------
    # PAGE 5: INTERACTIVE RECOMMENDER & RISK LAB
    # -----------------------------------------------------------------------
    else:
        hero(
            "Interactive Fund Recommender & Risk Lab",
            "Live rule-based recommendations by risk appetite, Historical VaR (95%) tail risk & Sector HHI concentration check.",
            badge="INTERACTIVE DEMO · LIVE RECOMMENDER",
        )
        lecture_note(
            "Try this live during your demo!",
            "Ask your audience: <i>'Are you a Low, Moderate, or High risk investor?'</i> — pick their answer below to instantly surface the <b>Top 3 funds by Sharpe Ratio</b> along with their 3Y CAGR, Max Drawdown, and composite score.",
            lecture_mode,
        )

        risk_choice = st.radio("Select Investor Risk Appetite:", ["Low", "Moderate", "High"], horizontal=True, index=1)
        recs = recommend_funds(risk_choice, top_n=3)

        cols = st.columns(3)
        for idx, (col, (_, r)) in enumerate(zip(cols, recs.iterrows())):
            col.markdown(
                f"""
                <div class="rec-card" style="animation-delay:{idx*120}ms;">
                    <div class="kpi-label">RECOMMENDED #{idx+1} · {r['sub_category'].upper()} ({r['plan'].upper()})</div>
                    <div style="font-size:1.05rem;font-weight:800;color:#0F172A;margin:6px 0;">{r['scheme_name'].split(' - ')[0]}</div>
                    <div style="font-size:0.84rem;color:#64748B;margin-bottom:10px;">{r['fund_house']} · Risk: {r['risk_category']}</div>
                    <div style="display:flex;justify-content:space-between;font-size:0.88rem;">
                        <span><b>3Y CAGR:</b> {r['cagr_3yr_pct']:.1f}%</span>
                        <span><b>Sharpe:</b> {r['sharpe_ratio']:.2f}</span>
                        <span><b>Score:</b> {r['composite_score']:.1f}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            vr = data["var"].head(12).copy()
            vr["short"] = vr["scheme_name"].str.split(" - ").str[0]
            fig_v = go.Figure()
            fig_v.add_trace(go.Bar(name="VaR 95% (Daily Loss %)", y=vr["short"], x=vr["var_95_daily_pct"].abs(), orientation="h", marker_color=BLUE))
            fig_v.add_trace(go.Bar(name="CVaR 95% (Tail Avg %)", y=vr["short"], x=vr["cvar_95_daily_pct"].abs(), orientation="h", marker_color=ROSE))
            fig_v.update_layout(barmode="group", yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(style_fig(fig_v, "Top 12 Highest Tail-Risk Funds (VaR vs CVaR 95%)", height=430), width="stretch")
        with c2:
            hhi = data["hhi"].head(12).copy()
            hhi["short"] = hhi["scheme_name"].str.split(" - ").str[0]
            fig_hhi = px.bar(
                hhi, x="hhi_score", y="short", orientation="h", color="concentration_level",
                color_discrete_map={"Concentrated (>2500)": ROSE, "Moderate (1500-2500)": AMBER, "Diversified (<1500)": EMERALD},
                hover_data=["top_sector", "top_sector_weight_pct"],
            )
            fig_hhi.add_vline(x=2500, line_dash="dash", line_color=ROSE, annotation_text="High Risk (2500)")
            fig_hhi.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(style_fig(fig_hhi, "Sector Concentration Risk (HHI Score — Top 12)", height=430), width="stretch")


if __name__ == "__main__":
    main()
