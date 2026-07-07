"""
=====================================================================
  BUSINESS KPI DASHBOARD
  Built with Streamlit + Plotly
=====================================================================
  Run with:
      pip3 install -r requirements.txt
      python3 -m streamlit run kpi_dashboard.py

  Features:
   1. Revenue KPI        — total revenue + trend delta + target gauge
   2. Profit KPI         — total profit + margin % + target gauge
   3. Customer Growth    — new vs. returning customers, growth rate
   4. Monthly Trends     — revenue, profit & customer trend lines
   5. Interactive Filters — date range, region, segment, channel

  Data: Works out-of-the-box with 2 years of realistic synthetic
        monthly-level business data. You can also upload your own
        CSV — expected columns are documented in the sidebar.

  Tested on: macOS, Python 3.9, Streamlit 1.32+
  Note: Uses only system/web-safe fonts (no custom font files needed),
        so it renders correctly on any Mac without extra installs.
        No matplotlib dependency required.
=====================================================================
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ---------------------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="Business KPI Dashboard",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------
# GLOBAL STYLE — bold, colourful, professional
# Font stack uses only system/web-safe fonts shipped with macOS
# (Helvetica Neue / system-ui) so nothing extra needs installing.
# ---------------------------------------------------------------------
DARK = "#12122B"
BG = "#F3F4FA"
CARD_BG = "#FFFFFF"

C_BLUE = "#3B6FED"
C_PURPLE = "#8B5CF6"
C_PINK = "#EC4899"
C_GREEN = "#17B26A"
C_AMBER = "#F5A524"
C_RED = "#EF4444"
C_TEAL = "#06B6D4"
C_ORANGE = "#FB923C"

FONT_STACK = ("-apple-system, BlinkMacSystemFont, 'Helvetica Neue', 'Segoe UI', "
              "system-ui, Arial, sans-serif")

CUSTOM_CSS = f"""
<style>
    html, body, [class*="css"] {{
        font-family: {FONT_STACK};
    }}
    .stApp {{
        background-color: {BG};
    }}
    #MainMenu, footer {{visibility: hidden;}}

    .dash-header {{
        background: linear-gradient(115deg, #1E1B4B 0%, #4338CA 30%, #7C3AED 60%, #DB2777 100%);
        padding: 30px 38px;
        border-radius: 20px;
        color: white;
        margin-bottom: 22px;
        box-shadow: 0 10px 28px rgba(76, 29, 149, 0.25);
        font-family: {FONT_STACK};
    }}
    .dash-header h1 {{
        margin: 0;
        font-size: 31px;
        font-weight: 800;
        letter-spacing: 0.3px;
    }}
    .dash-header p {{
        margin: 6px 0 0 0;
        font-size: 14.5px;
        opacity: 0.88;
    }}

    .kpi-card {{
        border-radius: 16px;
        padding: 18px 20px;
        height: 100%;
        font-family: {FONT_STACK};
        color: white;
        box-shadow: 0 6px 16px rgba(20, 20, 50, 0.14);
    }}
    .kpi-card-1 {{ background: linear-gradient(135deg, #4F6DF5, #3B4FE0); }}
    .kpi-card-2 {{ background: linear-gradient(135deg, #22C08A, #0EA36F); }}
    .kpi-card-3 {{ background: linear-gradient(135deg, #F5A524, #F0800F); }}
    .kpi-card-4 {{ background: linear-gradient(135deg, #A855F7, #7C3AED); }}
    .kpi-card-5 {{ background: linear-gradient(135deg, #EC4899, #DB2777); }}

    .kpi-label {{
        font-size: 12.5px;
        font-weight: 700;
        opacity: 0.85;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        margin-bottom: 6px;
    }}
    .kpi-value {{
        font-size: 25px;
        font-weight: 800;
    }}
    .kpi-sub {{ opacity: 0.85; font-size: 12px; margin-top: 4px;}}
    .kpi-delta-pos {{ color: #D9FEE9; font-size: 13px; font-weight: 700;}}
    .kpi-delta-neg {{ color: #FFE0E0; font-size: 13px; font-weight: 700;}}

    .section-title {{
        font-size: 19px;
        font-weight: 800;
        color: {DARK};
        margin: 8px 0 14px 0;
        padding-left: 12px;
        border-left: 6px solid {C_PURPLE};
        font-family: {FONT_STACK};
    }}

    div[data-testid="stMetric"] {{
        background: {CARD_BG};
        border-radius: 12px;
        padding: 10px 14px;
        border: 1px solid #EAEAF6;
    }}

    .stTabs [data-baseweb="tab"] {{
        font-weight: 700;
        font-size: 14.5px;
    }}

    .stTabs [aria-selected="true"] {{
        color: {C_PURPLE} !important;
    }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

PLOTLY_TEMPLATE = "plotly_white"
COLOR_SEQ = [C_BLUE, C_PURPLE, C_PINK, C_GREEN, C_AMBER, C_TEAL, C_ORANGE, C_RED]
PLOTLY_FONT = dict(family="Helvetica Neue, Arial, sans-serif", size=13, color=DARK)


# ---------------------------------------------------------------------
# SYNTHETIC SAMPLE DATA GENERATION (monthly business-level KPIs)
# ---------------------------------------------------------------------
@st.cache_data
def generate_sample_data(seed: int = 21) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    regions = ["North America", "Europe", "Asia Pacific", "Middle East", "Latin America"]
    segments = ["Enterprise", "SMB", "Startup", "Individual"]
    channels = ["Direct Sales", "Online", "Partner", "Referral"]

    start_month = (datetime.today().replace(day=1) - pd.DateOffset(months=23))
    months = pd.date_range(start=start_month, periods=24, freq="MS")

    rows = []
    base_revenue = 1_800_000
    base_customers = 4200

    for i, month in enumerate(months):
        growth_trend = 1 + (i * 0.018)                       # gentle upward business growth
        seasonal = 1.25 if month.month in (11, 12) else (0.88 if month.month in (1, 2) else 1.0)
        noise = rng.normal(1.0, 0.05)

        month_revenue_target = base_revenue * growth_trend * seasonal * noise
        month_customer_target = base_customers * growth_trend * seasonal * rng.normal(1.0, 0.04)

        for region in regions:
            for segment in segments:
                for channel in channels:
                    weight = rng.uniform(0.01, 0.06)
                    revenue = round(month_revenue_target * weight * rng.uniform(0.7, 1.3), 2)
                    cost_ratio = rng.uniform(0.55, 0.78)
                    cost = round(revenue * cost_ratio, 2)
                    profit = round(revenue - cost, 2)

                    new_customers = max(0, int(month_customer_target * weight * rng.uniform(0.5, 1.3) / 10))
                    returning_customers = max(0, int(new_customers * rng.uniform(1.5, 3.2)))
                    churned_customers = max(0, int(new_customers * rng.uniform(0.1, 0.4)))

                    rows.append({
                        "Month": month,
                        "Region": region,
                        "Segment": segment,
                        "Channel": channel,
                        "Revenue": revenue,
                        "Cost": cost,
                        "Profit": profit,
                        "New Customers": new_customers,
                        "Returning Customers": returning_customers,
                        "Churned Customers": churned_customers,
                    })

    df = pd.DataFrame(rows)
    df["Total Customers"] = df["New Customers"] + df["Returning Customers"]
    df["Profit Margin %"] = (df["Profit"] / df["Revenue"] * 100).round(1)
    df["Year"] = df["Month"].dt.year
    return df


# ---------------------------------------------------------------------
# SIDEBAR — DATA SOURCE + FILTERS
# ---------------------------------------------------------------------
st.sidebar.markdown("## 🚀 KPI Control Panel")
st.sidebar.markdown("---")

st.sidebar.markdown("### Data Source")
uploaded_file = st.sidebar.file_uploader(
    "Upload your own CSV (optional)",
    type=["csv"],
    help=("Expected columns: Month, Region, Segment, Channel, Revenue, Cost, Profit, "
          "New Customers, Returning Customers, Churned Customers")
)

if uploaded_file is not None:
    try:
        raw_df = pd.read_csv(uploaded_file, parse_dates=["Month"])
        raw_df["Total Customers"] = raw_df["New Customers"] + raw_df["Returning Customers"]
        if "Profit Margin %" not in raw_df.columns:
            raw_df["Profit Margin %"] = (raw_df["Profit"] / raw_df["Revenue"] * 100).round(1)
        raw_df["Year"] = raw_df["Month"].dt.year
        df_full = raw_df
        st.sidebar.success("Custom data loaded successfully.")
    except Exception as e:
        st.sidebar.error(f"Couldn't parse file ({e}). Using sample data instead.")
        df_full = generate_sample_data()
else:
    df_full = generate_sample_data()
    st.sidebar.info("Using synthetic sample data. Upload a CSV to use your own.")

st.sidebar.markdown("---")
st.sidebar.markdown("### Filters")

min_month, max_month = df_full["Month"].min().date(), df_full["Month"].max().date()
date_range_sel = st.sidebar.date_input(
    "Month Range", value=(min_month, max_month), min_value=min_month, max_value=max_month
)
if isinstance(date_range_sel, tuple) and len(date_range_sel) == 2:
    start_d, end_d = date_range_sel
else:
    start_d, end_d = min_month, max_month

region_sel = st.sidebar.multiselect(
    "Region", options=sorted(df_full["Region"].unique()), default=sorted(df_full["Region"].unique())
)
segment_sel = st.sidebar.multiselect(
    "Segment", options=sorted(df_full["Segment"].unique()), default=sorted(df_full["Segment"].unique())
)
channel_sel = st.sidebar.multiselect(
    "Channel", options=sorted(df_full["Channel"].unique()), default=sorted(df_full["Channel"].unique())
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Targets (for gauges)")
revenue_target = st.sidebar.number_input("Monthly Revenue Target (₹)", value=2_000_000, step=100_000)
profit_margin_target = st.sidebar.number_input("Profit Margin Target (%)", value=30.0, step=1.0)

df = df_full[
    (df_full["Month"].dt.date >= start_d)
    & (df_full["Month"].dt.date <= end_d)
    & df_full["Region"].isin(region_sel)
    & df_full["Segment"].isin(segment_sel)
    & df_full["Channel"].isin(channel_sel)
].copy()

st.sidebar.markdown("---")
st.sidebar.caption(f"Showing **{len(df):,}** of **{len(df_full):,}** records")
st.sidebar.caption(f"Last refreshed: {datetime.now().strftime('%d %b %Y, %H:%M')}")

# ---------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------
st.markdown(
    """
    <div class="dash-header">
        <h1>🚀 Business KPI Dashboard</h1>
        <p>A colourful, at-a-glance view of revenue, profit, customer growth and monthly momentum.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if df.empty:
    st.warning("No records match the selected filters. Adjust filters in the sidebar.")
    st.stop()

# ---------------------------------------------------------------------
# KPI CALCULATIONS (with period-over-period comparison)
# ---------------------------------------------------------------------
total_revenue = df["Revenue"].sum()
total_profit = df["Profit"].sum()
total_new_customers = int(df["New Customers"].sum())
total_returning_customers = int(df["Returning Customers"].sum())
total_churned = int(df["Churned Customers"].sum())
total_customers = total_new_customers + total_returning_customers
avg_margin = (total_profit / total_revenue * 100) if total_revenue else 0

n_months_selected = df["Month"].nunique()
period_length_days = (end_d - start_d).days + 1
prev_end = start_d - timedelta(days=1)
prev_start = prev_end - timedelta(days=period_length_days - 1)
prev_df = df_full[
    (df_full["Month"].dt.date >= prev_start)
    & (df_full["Month"].dt.date <= prev_end)
    & df_full["Region"].isin(region_sel)
    & df_full["Segment"].isin(segment_sel)
    & df_full["Channel"].isin(channel_sel)
]
prev_revenue = prev_df["Revenue"].sum()
prev_profit = prev_df["Profit"].sum()
prev_customers = int((prev_df["New Customers"] + prev_df["Returning Customers"]).sum())

rev_delta = ((total_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue else None
profit_delta = ((total_profit - prev_profit) / prev_profit * 100) if prev_profit else None
cust_delta = ((total_customers - prev_customers) / prev_customers * 100) if prev_customers else None


def delta_html(delta, pos_color="#D9FEE9", neg_color="#FFE0E0"):
    if delta is None:
        return '<div class="kpi-sub">vs. prior period: n/a</div>'
    arrow = "▲" if delta >= 0 else "▼"
    color = pos_color if delta >= 0 else neg_color
    return f'<div style="color:{color}; font-size:13px; font-weight:700;">{arrow} {abs(delta):.1f}% vs. prior period</div>'


kpi_cols = st.columns(5)
kpi_configs = [
    ("kpi-card-1", "Total Revenue", f"₹{total_revenue:,.0f}", delta_html(rev_delta)),
    ("kpi-card-2", "Total Profit", f"₹{total_profit:,.0f}", delta_html(profit_delta)),
    ("kpi-card-3", "Profit Margin", f"{avg_margin:.1f}%", f'<div class="kpi-sub">Target: {profit_margin_target:.0f}%</div>'),
    ("kpi-card-4", "Total Customers", f"{total_customers:,}", delta_html(cust_delta)),
    ("kpi-card-5", "Churned Customers", f"{total_churned:,}", '<div class="kpi-sub">This period</div>'),
]
for col, (css_cls, label, value, extra) in zip(kpi_cols, kpi_configs):
    col.markdown(
        f"""<div class="kpi-card {css_cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {extra}
        </div>""",
        unsafe_allow_html=True,
    )

st.write("")

# ---------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    ["🎯 Revenue & Profit", "👥 Customer Growth", "📅 Monthly Trends", "📋 Data Explorer"]
)

# =====================================================================
# TAB 1 — REVENUE & PROFIT
# =====================================================================
with tab1:
    st.markdown('<div class="section-title">Performance vs. Targets</div>', unsafe_allow_html=True)

    n_months = max(n_months_selected, 1)
    avg_monthly_revenue = total_revenue / n_months
    avg_monthly_margin = avg_margin

    g1, g2 = st.columns(2)
    with g1:
        fig_g1 = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=avg_monthly_revenue,
            delta={"reference": revenue_target, "relative": False, "valueformat": ",.0f"},
            number={"prefix": "₹", "valueformat": ",.0f"},
            title={"text": "Avg. Monthly Revenue vs. Target"},
            gauge={
                "axis": {"range": [0, max(revenue_target * 1.5, avg_monthly_revenue * 1.2)]},
                "bar": {"color": C_BLUE},
                "steps": [
                    {"range": [0, revenue_target * 0.6], "color": "#FDE2E2"},
                    {"range": [revenue_target * 0.6, revenue_target], "color": "#FDF0D5"},
                    {"range": [revenue_target, revenue_target * 1.5], "color": "#DCF6E8"},
                ],
                "threshold": {"line": {"color": C_RED, "width": 3}, "value": revenue_target},
            },
        ))
        fig_g1.update_layout(height=320, font=PLOTLY_FONT, margin=dict(l=20, r=20, t=60, b=10))
        st.plotly_chart(fig_g1, use_container_width=True)

    with g2:
        fig_g2 = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=avg_monthly_margin,
            delta={"reference": profit_margin_target, "relative": False, "valueformat": ".1f"},
            number={"suffix": "%", "valueformat": ".1f"},
            title={"text": "Avg. Profit Margin vs. Target"},
            gauge={
                "axis": {"range": [0, max(profit_margin_target * 1.5, avg_monthly_margin * 1.2, 10)]},
                "bar": {"color": C_GREEN},
                "steps": [
                    {"range": [0, profit_margin_target * 0.6], "color": "#FDE2E2"},
                    {"range": [profit_margin_target * 0.6, profit_margin_target], "color": "#FDF0D5"},
                    {"range": [profit_margin_target, profit_margin_target * 1.5], "color": "#DCF6E8"},
                ],
                "threshold": {"line": {"color": C_RED, "width": 3}, "value": profit_margin_target},
            },
        ))
        fig_g2.update_layout(height=320, font=PLOTLY_FONT, margin=dict(l=20, r=20, t=60, b=10))
        st.plotly_chart(fig_g2, use_container_width=True)

    st.markdown('<div class="section-title">Revenue & Profit by Region</div>', unsafe_allow_html=True)
    region_summary = df.groupby("Region", as_index=False).agg(
        Revenue=("Revenue", "sum"), Profit=("Profit", "sum")
    ).sort_values("Revenue", ascending=False)
    region_summary["Margin %"] = (region_summary["Profit"] / region_summary["Revenue"] * 100).round(1)

    c1, c2 = st.columns([1.4, 1])
    with c1:
        fig1 = go.Figure()
        fig1.add_trace(go.Bar(x=region_summary["Region"], y=region_summary["Revenue"],
                               name="Revenue", marker_color=C_BLUE))
        fig1.add_trace(go.Bar(x=region_summary["Region"], y=region_summary["Profit"],
                               name="Profit", marker_color=C_PINK))
        fig1.update_layout(
            barmode="group", height=420, title="Revenue & Profit by Region",
            template=PLOTLY_TEMPLATE, font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0), yaxis_title="₹",
        )
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        fig2 = px.pie(
            region_summary, names="Region", values="Revenue", hole=0.5,
            color_discrete_sequence=COLOR_SEQ, template=PLOTLY_TEMPLATE,
        )
        fig2.update_layout(height=420, title="Revenue Share by Region", font=PLOTLY_FONT,
                            margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">Revenue & Profit by Segment / Channel</div>', unsafe_allow_html=True)
    c3, c4 = st.columns(2)
    with c3:
        seg_summary = df.groupby("Segment", as_index=False)[["Revenue", "Profit"]].sum()
        fig3 = px.bar(
            seg_summary, x="Segment", y=["Revenue", "Profit"], barmode="group",
            color_discrete_sequence=[C_PURPLE, C_TEAL], template=PLOTLY_TEMPLATE,
        )
        fig3.update_layout(height=380, title="By Customer Segment", font=PLOTLY_FONT,
                            margin=dict(l=10, r=10, t=50, b=10), yaxis_title="₹",
                            legend_title_text="")
        st.plotly_chart(fig3, use_container_width=True)

    with c4:
        chan_summary = df.groupby("Channel", as_index=False)[["Revenue", "Profit"]].sum()
        fig4 = px.bar(
            chan_summary, x="Channel", y=["Revenue", "Profit"], barmode="group",
            color_discrete_sequence=[C_AMBER, C_GREEN], template=PLOTLY_TEMPLATE,
        )
        fig4.update_layout(height=380, title="By Sales Channel", font=PLOTLY_FONT,
                            margin=dict(l=10, r=10, t=50, b=10), yaxis_title="₹",
                            legend_title_text="")
        st.plotly_chart(fig4, use_container_width=True)

# =====================================================================
# TAB 2 — CUSTOMER GROWTH
# =====================================================================
with tab2:
    st.markdown('<div class="section-title">Customer Growth Overview</div>', unsafe_allow_html=True)

    monthly_cust = df.groupby("Month", as_index=False).agg(
        New=("New Customers", "sum"), Returning=("Returning Customers", "sum"),
        Churned=("Churned Customers", "sum"),
    ).sort_values("Month")
    monthly_cust["Total"] = monthly_cust["New"] + monthly_cust["Returning"]
    monthly_cust["Net Growth"] = monthly_cust["New"] - monthly_cust["Churned"]

    c1, c2 = st.columns([1.5, 1])
    with c1:
        fig5 = go.Figure()
        fig5.add_trace(go.Bar(x=monthly_cust["Month"], y=monthly_cust["New"],
                               name="New Customers", marker_color=C_GREEN))
        fig5.add_trace(go.Bar(x=monthly_cust["Month"], y=monthly_cust["Returning"],
                               name="Returning Customers", marker_color=C_BLUE))
        fig5.add_trace(go.Bar(x=monthly_cust["Month"], y=-monthly_cust["Churned"],
                               name="Churned Customers", marker_color=C_RED))
        fig5.update_layout(
            barmode="relative", height=460, title="New vs. Returning vs. Churned Customers",
            template=PLOTLY_TEMPLATE, font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0), yaxis_title="Customers",
        )
        st.plotly_chart(fig5, use_container_width=True)

    with c2:
        cust_totals = pd.DataFrame({
            "Type": ["New", "Returning", "Churned"],
            "Count": [total_new_customers, total_returning_customers, total_churned],
        })
        fig6 = px.pie(
            cust_totals, names="Type", values="Count", hole=0.5,
            color="Type",
            color_discrete_map={"New": C_GREEN, "Returning": C_BLUE, "Churned": C_RED},
            template=PLOTLY_TEMPLATE,
        )
        fig6.update_layout(height=460, title="Customer Mix (Selected Period)", font=PLOTLY_FONT,
                            margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig6, use_container_width=True)

    st.markdown('<div class="section-title">Net Customer Growth Trend</div>', unsafe_allow_html=True)
    fig7 = go.Figure()
    fig7.add_trace(go.Scatter(
        x=monthly_cust["Month"], y=monthly_cust["Net Growth"], mode="lines+markers",
        line=dict(color=C_PURPLE, width=3), fill="tozeroy", fillcolor="rgba(139,92,246,0.12)",
        name="Net Growth",
    ))
    fig7.add_hline(y=0, line_dash="dash", line_color="#B0B7C9")
    fig7.update_layout(
        height=400, title="Net Customer Growth by Month (New − Churned)",
        template=PLOTLY_TEMPLATE, font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
        yaxis_title="Net Customers",
    )
    st.plotly_chart(fig7, use_container_width=True)

    st.markdown('<div class="section-title">Customer Growth by Region &amp; Segment</div>', unsafe_allow_html=True)
    c3, c4 = st.columns(2)
    with c3:
        region_cust = df.groupby("Region", as_index=False)["New Customers"].sum().sort_values(
            "New Customers", ascending=False
        )
        fig8 = px.bar(
            region_cust, x="New Customers", y="Region", orientation="h",
            color="Region", color_discrete_sequence=COLOR_SEQ, template=PLOTLY_TEMPLATE,
        )
        fig8.update_layout(height=380, title="New Customers by Region", showlegend=False,
                            font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
                            yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig8, use_container_width=True)

    with c4:
        segment_cust = df.groupby("Segment", as_index=False)["New Customers"].sum().sort_values(
            "New Customers", ascending=False
        )
        fig9 = px.bar(
            segment_cust, x="New Customers", y="Segment", orientation="h",
            color="Segment", color_discrete_sequence=COLOR_SEQ[::-1], template=PLOTLY_TEMPLATE,
        )
        fig9.update_layout(height=380, title="New Customers by Segment", showlegend=False,
                            font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
                            yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig9, use_container_width=True)

# =====================================================================
# TAB 3 — MONTHLY TRENDS
# =====================================================================
with tab3:
    st.markdown('<div class="section-title">Monthly Revenue, Profit &amp; Customer Trend</div>', unsafe_allow_html=True)

    monthly = df.groupby("Month", as_index=False).agg(
        Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
        New=("New Customers", "sum"), Returning=("Returning Customers", "sum"),
    ).sort_values("Month")
    monthly["Total Customers"] = monthly["New"] + monthly["Returning"]
    monthly["Margin %"] = (monthly["Profit"] / monthly["Revenue"] * 100).round(1)

    fig10 = go.Figure()
    fig10.add_trace(go.Scatter(
        x=monthly["Month"], y=monthly["Revenue"], name="Revenue", mode="lines+markers",
        line=dict(color=C_BLUE, width=3), yaxis="y1",
    ))
    fig10.add_trace(go.Scatter(
        x=monthly["Month"], y=monthly["Profit"], name="Profit", mode="lines+markers",
        line=dict(color=C_PINK, width=3), yaxis="y1",
    ))
    fig10.add_trace(go.Bar(
        x=monthly["Month"], y=monthly["Total Customers"], name="Total Customers",
        marker_color="rgba(23,178,106,0.35)", yaxis="y2",
    ))
    fig10.update_layout(
        height=480, title="Revenue & Profit (left) vs. Total Customers (right)",
        template=PLOTLY_TEMPLATE, font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
        yaxis=dict(title="₹"), yaxis2=dict(title="Customers", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0), hovermode="x unified",
    )
    st.plotly_chart(fig10, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        fig11 = px.line(
            monthly, x="Month", y="Margin %", markers=True,
            color_discrete_sequence=[C_AMBER], template=PLOTLY_TEMPLATE,
        )
        fig11.add_hline(y=profit_margin_target, line_dash="dash", line_color=C_RED,
                         annotation_text="Target")
        fig11.update_layout(height=380, title="Monthly Profit Margin % vs. Target",
                             font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig11, use_container_width=True)

    with c2:
        monthly_region = df.groupby(["Month", "Region"], as_index=False)["Revenue"].sum()
        fig12 = px.area(
            monthly_region, x="Month", y="Revenue", color="Region",
            color_discrete_sequence=COLOR_SEQ, template=PLOTLY_TEMPLATE,
        )
        fig12.update_layout(height=380, title="Revenue Trend by Region (Stacked)",
                             font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
                             legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
        st.plotly_chart(fig12, use_container_width=True)

    st.markdown('<div class="section-title">Month-over-Month % Change</div>', unsafe_allow_html=True)
    monthly["Revenue MoM %"] = monthly["Revenue"].pct_change().mul(100).round(1)
    monthly["Profit MoM %"] = monthly["Profit"].pct_change().mul(100).round(1)
    fig13 = go.Figure()
    fig13.add_trace(go.Bar(x=monthly["Month"], y=monthly["Revenue MoM %"], name="Revenue MoM %",
                            marker_color=C_BLUE))
    fig13.add_trace(go.Bar(x=monthly["Month"], y=monthly["Profit MoM %"], name="Profit MoM %",
                            marker_color=C_PINK))
    fig13.update_layout(
        barmode="group", height=380, title="Month-over-Month Growth %",
        template=PLOTLY_TEMPLATE, font=PLOTLY_FONT, margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0), yaxis_title="% Change",
    )
    st.plotly_chart(fig13, use_container_width=True)

# =====================================================================
# TAB 4 — DATA EXPLORER
# =====================================================================
with tab4:
    st.markdown('<div class="section-title">Filtered Business Data</div>', unsafe_allow_html=True)
    st.caption("This table reflects all filters currently applied in the sidebar.")

    display_cols = ["Month", "Region", "Segment", "Channel", "Revenue", "Cost", "Profit",
                     "Profit Margin %", "New Customers", "Returning Customers", "Churned Customers",
                     "Total Customers"]
    st.dataframe(
        df[display_cols].sort_values("Month", ascending=False),
        use_container_width=True, height=460,
    )

    csv_full = df[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Filtered Data (CSV)", data=csv_full,
        file_name="business_kpi_data_filtered.csv", mime="text/csv",
    )

# ---------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------
st.write("")
st.markdown(
    """
    <hr style="border: none; border-top: 1px solid #E3E7F0; margin-top: 10px;">
    <p style="text-align:center; color:#9AA1B4; font-size:12.5px;">
        Business KPI Dashboard · Built with Streamlit & Plotly
    </p>
    """,
    unsafe_allow_html=True,
)
