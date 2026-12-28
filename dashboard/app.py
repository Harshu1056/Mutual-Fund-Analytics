"""Interactive 4-Page Mutual Fund Analytics Dashboard (Bonus B2 — Streamlit).

Alternative interactive web app to Power BI Desktop using Plotly + Streamlit
with live slicers on every page, KPI cards, tooltips, and the Bluestock
Fintech blue + emerald theme.

Run:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Bluestock Fintech · MF Analytics Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

BLUE = "#0EA5E9"
EMERALD = "#10B981"
NAVY = "#0F172A"
INDIGO = "#6366F1"
AMBER = "#F59E0B"
ROSE = "#EF4444"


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

    return {
        "fm": fm,
        "nav": nav,
        "aum": aum,
        "sip": sip,
        "cat_flow": cat_flow,
        "folios": folios,
        "tx": tx,
        "bm": bm,
        "scorecard": scorecard,
        "var": var_df,
    }


def main() -> None:
    data = load_data()

    st.sidebar.markdown("## 📈 Bluestock Fintech")
    st.sidebar.caption("Mutual Fund Analytics Platform · Dec 2025")
    page = st.sidebar.radio(
        "Navigate Dashboard Page",
        [
            "1 · Industry Overview",
            "2 · Fund Performance & Risk",
            "3 · Investor Analytics",
            "4 · SIP & Market Trends",
        ],
    )

    if page.startswith("1"):
        st.title("Mutual Fund Industry Overview")
        aum = data["aum"].copy()
        aum["year"] = aum["date"].dt.year
        years = st.sidebar.multiselect("Filter Year", sorted(aum["year"].unique()), default=sorted(aum["year"].unique()))
        amcs = st.sidebar.multiselect("Filter Fund House", sorted(aum["fund_house"].unique()), default=sorted(aum["fund_house"].unique()))
        aum_f = aum[aum["year"].isin(years) & aum["fund_house"].isin(amcs)]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Industry Total AUM", "₹81.0L Cr", "Dec 2025")
        c2.metric("Monthly SIP Inflow", "₹31,002 Cr", "+17.17% YoY")
        c3.metric("Total Folios", "26.12 Cr", "+97% vs Jan '22")
        c4.metric("Active Schemes", "1,908", "40 Core Tracked")

        col1, col2 = st.columns(2)
        with col1:
            trend = aum_f.groupby("date", as_index=False)["aum_lakh_crore"].sum()
            fig = px.area(trend, x="date", y="aum_lakh_crore", title="Top-10 AMC Combined AUM Trend (₹ Lakh Crore)", color_discrete_sequence=[BLUE])
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            if not aum_f.empty:
                latest_dt = aum_f["date"].max()
                snap = aum_f[aum_f["date"] == latest_dt].sort_values("aum_lakh_crore", ascending=True)
                fig2 = px.bar(snap, x="aum_lakh_crore", y="fund_house", orientation="h", title=f"AUM by Fund House ({latest_dt.strftime('%b %Y')})", color_discrete_sequence=[EMERALD])
                st.plotly_chart(fig2, use_container_width=True)

    elif page.startswith("2"):
        st.title("Fund Performance & Risk Analytics")
        sc = data["scorecard"].copy()
        sel_amc = st.sidebar.multiselect("Fund House", sorted(sc["fund_house"].unique()), default=sorted(sc["fund_house"].unique()))
        sel_cat = st.sidebar.multiselect("Category", sorted(sc["category"].unique()), default=sorted(sc["category"].unique()))
        sel_plan = st.sidebar.multiselect("Plan", sorted(sc["plan"].unique()), default=sorted(sc["plan"].unique()))
        sc_f = sc[sc["fund_house"].isin(sel_amc) & sc["category"].isin(sel_cat) & sc["plan"].isin(sel_plan)]

        c1, c2 = st.columns(2)
        with c1:
            fig = px.scatter(
                sc_f,
                x="cagr_3yr_pct",
                y="ann_volatility_pct",
                size="aum_crore",
                color="category",
                hover_name="scheme_name",
                hover_data=["sharpe_ratio", "alpha_annual_pct", "expense_ratio_pct", "composite_score"],
                title="3Y CAGR (%) vs Annualized Volatility (%) — Bubble = AUM",
                color_discrete_map={"Equity": BLUE, "Debt": EMERALD},
            )
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            if not sc_f.empty:
                chosen = st.selectbox("Compare Scheme vs NIFTY 100 (3Y Indexed)", sc_f["scheme_name"].tolist())
                code = sc_f[sc_f["scheme_name"] == chosen]["amfi_code"].iloc[0]
                nav_s = data["nav"][data["nav"]["amfi_code"] == code].sort_values("date").tail(756).copy()
                nav_s["idx"] = nav_s["nav"] / nav_s["nav"].iloc[0] * 100
                bm_s = data["bm"][data["bm"]["index_name"] == "NIFTY100"].sort_values("date").tail(756).copy()
                bm_s["idx"] = bm_s["close_value"] / bm_s["close_value"].iloc[0] * 100
                fig_l = go.Figure()
                fig_l.add_trace(go.Scatter(x=nav_s["date"], y=nav_s["idx"], name=chosen.split(" - ")[0], line=dict(color=BLUE, width=2.4)))
                fig_l.add_trace(go.Scatter(x=bm_s["date"], y=bm_s["idx"], name="NIFTY 100", line=dict(color=NAVY, width=2, dash="dash")))
                fig_l.update_layout(title="3-Year Indexed Growth (Base = 100)", template="plotly_white")
                st.plotly_chart(fig_l, use_container_width=True)

        st.subheader("Composite Fund Scorecard (0–100)")
        st.dataframe(
            sc_f[["overall_rank", "scheme_name", "fund_house", "sub_category", "plan", "cagr_3yr_pct", "sharpe_ratio", "sortino_ratio", "alpha_annual_pct", "expense_ratio_pct", "max_drawdown_pct", "composite_score"]],
            use_container_width=True,
            hide_index=True,
        )

    elif page.startswith("3"):
        st.title("Investor Analytics & Demographics")
        tx = data["tx"].copy()
        sel_states = st.sidebar.multiselect("State", sorted(tx["state"].unique()), default=sorted(tx["state"].unique()))
        sel_ages = st.sidebar.multiselect("Age Group", sorted(tx["age_group"].unique()), default=sorted(tx["age_group"].unique()))
        sel_tiers = st.sidebar.multiselect("City Tier", sorted(tx["city_tier"].unique()), default=sorted(tx["city_tier"].unique()))
        tx_f = tx[tx["state"].isin(sel_states) & tx["age_group"].isin(sel_ages) & tx["city_tier"].isin(sel_tiers)]

        col1, col2 = st.columns(2)
        with col1:
            st_vol = tx_f.groupby("state", as_index=False)["amount_inr"].sum()
            st_vol["crore"] = st_vol["amount_inr"] / 1e7
            st_vol = st_vol.sort_values("crore", ascending=True)
            st.plotly_chart(px.bar(st_vol, x="crore", y="state", orientation="h", title="Transaction Amount by State (₹ Crore)", color_discrete_sequence=[BLUE]), use_container_width=True)
        with col2:
            cnt = tx_f["transaction_type"].value_counts().reset_index()
            cnt.columns = ["type", "count"]
            st.plotly_chart(px.pie(cnt, names="type", values="count", hole=0.45, title="Transaction Split (SIP / Lumpsum / Redemption)", color_discrete_sequence=[BLUE, EMERALD, ROSE]), use_container_width=True)

        col3, col4 = st.columns(2)
        with col3:
            sip_age = tx_f[tx_f["transaction_type"] == "SIP"].groupby("age_group", as_index=False)["amount_inr"].mean()
            st.plotly_chart(px.bar(sip_age, x="age_group", y="amount_inr", title="Avg SIP Amount (₹) by Age Group", color_discrete_sequence=[INDIGO]), use_container_width=True)
        with col4:
            tx_f = tx_f.copy()
            tx_f["ym"] = tx_f["transaction_date"].dt.to_period("M").astype(str)
            mvol = tx_f.groupby("ym", as_index=False)["amount_inr"].sum()
            mvol["crore"] = mvol["amount_inr"] / 1e7
            st.plotly_chart(px.line(mvol, x="ym", y="crore", markers=True, title="Monthly Transaction Volume (₹ Crore)", color_discrete_sequence=[EMERALD]), use_container_width=True)

    else:
        st.title("SIP & Market Trends (FY 2024–25)")
        sip = data["sip"].copy()
        cat_flow = data["cat_flow"].copy()
        bm = data["bm"].copy()

        sel_cats = st.sidebar.multiselect("Fund Category", sorted(cat_flow["category"].unique()), default=sorted(cat_flow["category"].unique()))
        cf = cat_flow[cat_flow["category"].isin(sel_cats)]

        n50 = bm[bm["index_name"] == "NIFTY50"].copy()
        n50["month"] = n50["date"].dt.strftime("%Y-%m")
        n50_m = n50.groupby("month", as_index=False)["close_value"].mean()
        merged = sip.merge(n50_m, on="month", how="left")

        fig_dual = go.Figure()
        fig_dual.add_trace(go.Bar(x=merged["month"], y=merged["sip_inflow_crore"], name="SIP Inflow (₹ Cr)", marker_color=BLUE))
        fig_dual.add_trace(go.Scatter(x=merged["month"], y=merged["close_value"], name="NIFTY 50", yaxis="y2", line=dict(color=NAVY, width=2.4)))
        fig_dual.update_layout(
            title="Monthly SIP Inflows vs NIFTY 50 (Jan 2022 – Dec 2025)",
            yaxis=dict(title="SIP Inflow (₹ Cr)"),
            yaxis2=dict(title="NIFTY 50 Level", overlaying="y", side="right"),
            template="plotly_white",
        )
        st.plotly_chart(fig_dual, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            piv = cf.pivot(index="category", columns="month", values="net_inflow_crore")
            st.plotly_chart(px.imshow(piv, color_continuous_scale="RdYlGn", aspect="auto", title="Category Net Inflow Heatmap (FY 24–25)"), use_container_width=True)
        with c2:
            top5 = cf.groupby("category", as_index=False)["net_inflow_crore"].sum().sort_values("net_inflow_crore", ascending=False).head(5).sort_values("net_inflow_crore", ascending=True)
            st.plotly_chart(px.bar(top5, x="net_inflow_crore", y="category", orientation="h", title="Top 5 Categories by FY25 Net Inflow (₹ Cr)", color_discrete_sequence=[EMERALD]), use_container_width=True)


if __name__ == "__main__":
    main()
