import streamlit as st
import pandas as pd
import config
import utils

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS FOR PREMIUM DESIGN ---
st.markdown("""
<style>
    /* Metric Card Styling */
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #e6e6e6;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        transition: transform 0.2s ease-in-out;
    }
    
    div[data-testid="metric-container"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0, 0, 0, 0.1);
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #2c3e50;
        font-family: 'Inter', sans-serif;
    }
    
    /* Top Header Bar */
    .top-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 20px;
        border-bottom: 2px solid #f0f2f6;
        margin-bottom: 20px;
    }
    .top-header-title {
        font-size: 1.8rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .top-header-info {
        font-size: 0.9rem;
        color: #7f8c8d;
        text-align: right;
    }
</style>
""", unsafe_allow_html=True)

# --- DATA LOADING ---
with st.spinner("Loading and processing data..."):
    df, full_df, err = utils.load_data()

if err:
    st.error(f"Failed to load data: {err}")
    st.stop()

if df is None or df.empty:
    st.warning("No pending bills found or data is empty.")
    st.stop()

# Get report run date
report_date = df[config.COL_REPORT_DATE].iloc[0] if config.COL_REPORT_DATE in df.columns else "Unknown Date"

# --- HEADER ---
st.markdown(f"""
<div class="top-header">
    <div class="top-header-title">{config.APP_ICON} {config.APP_TITLE}</div>
    <div class="top-header-info">
        <strong>Report Date:</strong> {report_date}<br>
        <strong>Status:</strong> Live
    </div>
</div>
""", unsafe_allow_html=True)

# --- SIDEBAR FILTERS ---
st.sidebar.header("🔍 Global Filters")

# Substation Filter
all_substations = sorted(df[config.COL_SUBSTATION].dropna().unique().tolist())
selected_substations = st.sidebar.multiselect(
    "Site (Substation)",
    options=all_substations,
    default=[]
)

# BTS ID Filter
bts_id_search = st.sidebar.text_input("Search BTS ID")

# MES Status Filter
mse_options = ["All"] + sorted(df[config.COL_MSE_STATUS].dropna().unique().tolist())
selected_mse = st.sidebar.selectbox("MES Status", options=mse_options, index=0)

# Days Filter
days_options = ["All", ">5", ">10", ">15", ">20", "Custom Range"]
selected_days = st.sidebar.selectbox("Pending Days", options=days_options, index=0)

days_range = None
if selected_days == "Custom Range":
    max_days_val = int(df[config.COL_TOTAL_DAYS].max()) if not df.empty else 100
    days_range = st.sidebar.slider(
        "Select Days Range",
        min_value=0,
        max_value=max_days_val,
        value=(0, max_days_val)
    )

# Workflow Stage Filter
all_statuses = sorted(df[config.COL_CURRENT_STATUS_TXT].dropna().unique().tolist())
selected_statuses = st.sidebar.multiselect(
    "Workflow Stage",
    options=all_statuses,
    default=[]
)

# Apply Filters
filters = {
    "substations": selected_substations,
    "bts_id": bts_id_search,
    "mse_status": selected_mse,
    "days": selected_days,
    "days_range": days_range,
    "statuses": selected_statuses
}

filtered_df = utils.apply_global_filters(df, filters)

# --- KPI CARDS (SECTION A) ---
st.markdown("### Executive Summary")

# Calculations
total_pending_value = filtered_df[config.COL_CORRECTED_AMT].sum() if not filtered_df.empty else 0
total_pending_bills = filtered_df[config.COL_BTS_ID].nunique() if not filtered_df.empty else 0
substations_affected = filtered_df[config.COL_SUBSTATION].nunique() if not filtered_df.empty else 0

mse_df = filtered_df[filtered_df[config.COL_MSE_STATUS] == 'Y']
mse_flagged_value = mse_df[config.COL_CORRECTED_AMT].sum() if not mse_df.empty else 0
mse_flagged_bills = mse_df[config.COL_BTS_ID].nunique() if not mse_df.empty else 0

avg_days_pending = filtered_df[config.COL_TOTAL_DAYS].mean() if not filtered_df.empty else 0
oldest_pending_bill = filtered_df[config.COL_TOTAL_DAYS].max() if not filtered_df.empty else 0
sla_breaches = filtered_df[filtered_df[config.COL_TOTAL_DAYS] > config.SLA_BREACH_DAYS][config.COL_BTS_ID].nunique() if not filtered_df.empty else 0

unassigned_bills = filtered_df[filtered_df[config.COL_BILL_PENDING_WITH] == "#N/A"][config.COL_BTS_ID].nunique() if not filtered_df.empty else 0
negative_amount_bills = filtered_df[filtered_df[config.COL_CORRECTED_AMT] < 0][config.COL_BTS_ID].nunique() if not filtered_df.empty else 0
data_issues = unassigned_bills + negative_amount_bills

# Display KPIs in rows
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("Total Pending Value", f"₹ {total_pending_value:,.2f}", help=f"Full Value: ₹ {total_pending_value:,.2f}")
    st.metric("Oldest Pending Bill", f"{int(oldest_pending_bill)} days", help=f"Full Value: {int(oldest_pending_bill)} days")

with col2:
    st.metric("Total Pending Bills", f"{total_pending_bills:,}", help=f"Full Value: {total_pending_bills:,}")
    st.metric("Average Days Pending", f"{avg_days_pending:.1f} days", help=f"Full Value: {avg_days_pending:.1f} days")

with col3:
    st.metric("Substations Affected", f"{substations_affected:,}", help=f"Full Value: {substations_affected:,}")
    st.metric(f"SLA Breaches (>{config.SLA_BREACH_DAYS}d)", f"{sla_breaches:,}", help=f"Full Value: {sla_breaches:,}")

with col4:
    st.metric("MSE Pending Value", f"₹ {mse_flagged_value:,.2f}", help=f"Full Value: ₹ {mse_flagged_value:,.2f}")
    st.metric("MSE Pending Bills", f"{mse_flagged_bills:,}", help=f"Full Value: {mse_flagged_bills:,}")

with col5:
    st.metric("Data Issues Flagged", f"{data_issues:,}", help=f"Full Value: {data_issues:,}")
    st.metric("Negative Value Bills", f"{negative_amount_bills:,}", help=f"Full Value: {negative_amount_bills:,}")

st.divider()

import charts

# --- CHARTS (SECTION B, C, D) ---
st.markdown("### 📈 Analytics")

c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(charts.plot_substation_value(filtered_df), use_container_width=True)
with c2:
    st.plotly_chart(charts.plot_mse_split(filtered_df), use_container_width=True)

st.plotly_chart(charts.plot_status_breakdown_by_substation(filtered_df), use_container_width=True)

c3, c4 = st.columns(2)
with c3:
    st.plotly_chart(charts.plot_oldest_bills(filtered_df), use_container_width=True)
with c4:
    st.plotly_chart(charts.plot_top_employees(filtered_df), use_container_width=True)

st.plotly_chart(charts.plot_aging_histogram(filtered_df), use_container_width=True)

# --- TABLES (SECTION E) ---
st.markdown("### 📋 Detailed Tables")

tab1, tab2, tab3 = st.tabs(["Substation Summary", "Status Breakdown", "Detailed Bill Register"])

with tab1:
    st.markdown("#### Substation Summary")
    if not filtered_df.empty:
        sub_summary = filtered_df.groupby(config.COL_SUBSTATION).agg(
            Bill_Count=(config.COL_BTS_ID, 'nunique'),
            Total_Value=(config.COL_CORRECTED_AMT, 'sum'),
            Avg_Days=(config.COL_TOTAL_DAYS, 'mean'),
            Oldest_Bill=(config.COL_TOTAL_DAYS, 'max')
        ).reset_index()
        
        # Calculate % of Grand Total
        grand_total = sub_summary['Total_Value'].sum()
        sub_summary['% of Grand Total'] = (sub_summary['Total_Value'] / grand_total * 100).round(2) if grand_total > 0 else 0
        
        # Format
        sub_summary['Avg_Days'] = sub_summary['Avg_Days'].round(1)
        sub_summary = sub_summary.sort_values(by='Total_Value', ascending=False)
        st.dataframe(sub_summary, use_container_width=True, hide_index=True)
        
        # CSV Export
        csv = sub_summary.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download Substation Summary (CSV)",
            data=csv,
            file_name='substation_summary.csv',
            mime='text/csv',
        )
    else:
        st.info("No data available.")

with tab2:
    st.markdown("#### Status Breakdown")
    if not filtered_df.empty:
        stat_summary = filtered_df.groupby(config.COL_CURRENT_STATUS_TXT).agg(
            Count=(config.COL_BTS_ID, 'nunique'),
            Value=(config.COL_CORRECTED_AMT, 'sum'),
            Avg_Days=(config.COL_TOTAL_DAYS, 'mean')
        ).reset_index()
        stat_summary['Avg_Days'] = stat_summary['Avg_Days'].round(1)
        stat_summary = stat_summary.sort_values(by='Count', ascending=False)
        st.dataframe(stat_summary, use_container_width=True, hide_index=True)
        
        # CSV Export
        csv = stat_summary.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download Status Breakdown (CSV)",
            data=csv,
            file_name='status_breakdown.csv',
            mime='text/csv',
        )
    else:
        st.info("No data available.")

with tab3:
    st.markdown("#### Detailed Bill Register")
    if not filtered_df.empty:
        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True
        )
        
        # CSV Export
        csv = filtered_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download Detailed Register (CSV)",
            data=csv,
            file_name='detailed_bill_register.csv',
            mime='text/csv',
        )
    else:
        st.info("No data available.")

