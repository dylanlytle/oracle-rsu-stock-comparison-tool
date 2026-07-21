import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st

# Set Streamlit page layout
st.set_page_config(page_title="Comp Plan Visualizer", layout="wide")

st.title("📈 Compensation Plan Scenario Visualizer")
st.markdown("Explore 4-year total payout scenarios across different annual stock growth rates and grant sizes.")

# ---------------------------------------------------------
# SIDEBAR CONTROLS
# ---------------------------------------------------------
st.sidebar.header("⚙️ Compensation Parameters")

stock_amount = st.sidebar.number_input("Stock Amount (Units)", min_value=100, max_value=50000, value=500, step=100)
start_price = st.sidebar.number_input("Starting Share Price ($)", min_value=1.0, max_value=1000.0, value=127.05, step=1.0)

baseline_value = stock_amount * start_price
st.sidebar.metric("Equivalent Initial Value", f"${baseline_value:,.2f}")

# Pre-defined growth scenarios
pct_changes = [-0.50, -0.20, -0.10, -0.05, -0.025, 0.0, 0.025, 0.05, 0.10, 0.20, 0.50, 1.00]

# Slider for quick visual inspection
selected_growth = st.sidebar.select_slider(
    "Inspect Specific Growth Rate",
    options=pct_changes,
    value=0.10,
    format_func=lambda x: f"{x*100:+.1f}%"
)

# ---------------------------------------------------------
# CALCULATION ENGINE
# ---------------------------------------------------------
def calculate_payouts(units, start_px, growth_rates):
    years = [1, 2, 3, 4]
    results = []
    
    # Baseline annual share allotment assuming 4-year equal vest (25% per year)
    annual_units = units / 4.0
    
    for r in growth_rates:
        rsu_years = []
        stock_years = []
        mix_years = []
        
        for y in years:
            px = start_px * ((1 + r) ** y)
            
            # RSU payout for year y
            rsu_y = annual_units * px
            rsu_years.append(rsu_y)
            
            # Option/Stock gain payout for year y (gain above starting grant price)
            gain_per_share = max(0.0, px - start_px)
            # Options typically granted with ~4x leverage relative to equivalent RSU value
            stock_y = (annual_units * 4) * gain_per_share
            stock_years.append(stock_y)
            
            # 50/50 Mix
            mix_y = (0.5 * rsu_y) + (0.5 * stock_y)
            mix_years.append(mix_y)
            
        total_rsu = sum(rsu_years)
        total_stock = sum(stock_years)
        total_mix = sum(mix_years)
        
        results.append({
            "Growth Rate": r,
            "Growth Label": f"{r*100:+.1f}%",
            "Standard RSU": total_rsu,
            "50/50 Mix": total_mix,
            "All Stock / Options": total_stock
        })
        
    return pd.DataFrame(results)

df = calculate_payouts(stock_amount, start_price, pct_changes)

# ---------------------------------------------------------
# KPI CARDS AT SELECTED RATE
# ---------------------------------------------------------
selected_row = df[df["Growth Rate"] == selected_growth].iloc[0]

st.subheader(f"Summary at {selected_growth*100:+.1f}% Annual Growth")
col1, col2, col3 = st.columns(3)

col1.metric(
    label="Standard RSU Total",
    value=f"${selected_row['Standard RSU']:,.0f}",
    delta=f"{((selected_row['Standard RSU']/baseline_value)-1)*100:+.1f}% vs Grant Val"
)

col2.metric(
    label="50/50 Mix Total",
    value=f"${selected_row['50/50 Mix']:,.0f}",
    delta=f"{((selected_row['50/50 Mix']/baseline_value)-1)*100:+.1f}% vs Grant Val"
)

col3.metric(
    label="All Stock / Options Total",
    value=f"${selected_row['All Stock / Options']:,.0f}",
    delta=f"{((selected_row['All Stock / Options']/baseline_value)-1)*100:+.1f}% vs Grant Val"
)

st.markdown("---")

# ---------------------------------------------------------
# PLOTLY INTERACTIVE CHART
# ---------------------------------------------------------
st.subheader("4-Year Total Compensation vs. Annual Growth")

# Range selector toggle
view_mode = st.radio("Chart View Range:", ["Conservative Range (-20% to +20%)", "Full Scenario Range (-50% to +100%)"], horizontal=True)

if "Conservative" in view_mode:
    plot_df = df[(df["Growth Rate"] >= -0.20) & (df["Growth Rate"] <= 0.20)]
else:
    plot_df = df

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=plot_df["Growth Rate"] * 100,
    y=plot_df["Standard RSU"],
    mode='lines+markers',
    name='Standard RSU',
    line=dict(color='#1f77b4', width=3),
    hovertemplate='<b>Standard RSU</b><br>Growth: %{x}%<br>Payout: $%{y:,.0f}<extra></extra>'
))

fig.add_trace(go.Scatter(
    x=plot_df["Growth Rate"] * 100,
    y=plot_df["50/50 Mix"],
    mode='lines+markers',
    name='50/50 Mix',
    line=dict(color='#ff7f0e', width=3),
    hovertemplate='<b>50/50 Mix</b><br>Growth: %{x}%<br>Payout: $%{y:,.0f}<extra></extra>'
))

fig.add_trace(go.Scatter(
    x=plot_df["Growth Rate"] * 100,
    y=plot_df["All Stock / Options"],
    mode='lines+markers',
    name='All Stock / Options',
    line=dict(color='#2ca02c', width=3),
    hovertemplate='<b>All Stock / Options</b><br>Growth: %{x}%<br>Payout: $%{y:,.0f}<extra></extra>'
))

# Highlight active selected growth rate
fig.add_vline(x=selected_growth * 100, line_width=1.5, line_dash="dash", line_color="gray")

fig.update_layout(
    xaxis_title="Annual Stock Price Change (%)",
    yaxis_title="Total 4-Year Payout ($)",
    hovermode="x unified",
    margin=dict(l=20, r=20, t=30, b=20),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)

st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------
# DATA TABLE
# ---------------------------------------------------------
st.subheader("Detailed Breakdown Table")

formatted_df = df[["Growth Label", "Standard RSU", "50/50 Mix", "All Stock / Options"]].copy()
formatted_df.columns = ["Annual Growth", "Standard RSU ($)", "50/50 Mix ($)", "All Stock / Options ($)"]

for col in ["Standard RSU ($)", "50/50 Mix ($)", "All Stock / Options ($)"]:
    formatted_df[col] = formatted_df[col].map("${:,.2f}".format)

st.dataframe(formatted_df, use_container_width=True)