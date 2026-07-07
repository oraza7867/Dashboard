import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import config

def plot_substation_value(df):
    if df.empty:
        return px.bar(title="Pending Value by Substation")
        
    sub_df = df.groupby(config.COL_SUBSTATION)[config.COL_CORRECTED_AMT].sum().reset_index()
    sub_df = sub_df.sort_values(by=config.COL_CORRECTED_AMT, ascending=False).head(15) # Top 15
    
    fig = px.bar(
        sub_df, 
        x=config.COL_SUBSTATION, 
        y=config.COL_CORRECTED_AMT,
        title="Top 15 Substations by Pending Value",
        labels={config.COL_CORRECTED_AMT: "Pending Value (₹)", config.COL_SUBSTATION: "Substation"},
        color=config.COL_CORRECTED_AMT,
        color_continuous_scale="Blues"
    )
    fig.update_layout(xaxis_tickangle=-45, template="plotly_white")
    return fig

def plot_mse_split(df):
    if df.empty:
        return px.pie(title="MSE vs Non-MSE Pending Value")
        
    mse_df = df.groupby(config.COL_MSE_STATUS)[config.COL_CORRECTED_AMT].sum().reset_index()
    
    fig = px.pie(
        mse_df, 
        names=config.COL_MSE_STATUS, 
        values=config.COL_CORRECTED_AMT,
        title="Pending Value: MSE vs Non-MSE",
        hole=0.4,
        color=config.COL_MSE_STATUS,
        color_discrete_map={"Y": config.COLOR_MSE_ALERT, "N": "#2ca02c", "Unknown": "#7f7f7f"}
    )
    fig.update_layout(template="plotly_white")
    return fig

def plot_status_breakdown_by_substation(df):
    if df.empty:
        return px.bar(title="Status Breakdown by Substation")
        
    # Get top 10 substations by value to avoid clutter
    top_subs = df.groupby(config.COL_SUBSTATION)[config.COL_CORRECTED_AMT].sum().nlargest(10).index
    filtered = df[df[config.COL_SUBSTATION].isin(top_subs)]
    
    stat_df = filtered.groupby([config.COL_SUBSTATION, config.COL_CURRENT_STATUS_TXT])[config.COL_CORRECTED_AMT].sum().reset_index()
    
    fig = px.bar(
        stat_df,
        x=config.COL_SUBSTATION,
        y=config.COL_CORRECTED_AMT,
        color=config.COL_CURRENT_STATUS_TXT,
        title="Status Breakdown by Top Substations",
        labels={config.COL_CORRECTED_AMT: "Pending Value (₹)", config.COL_SUBSTATION: "Substation"},
        barmode="stack"
    )
    fig.update_layout(xaxis_tickangle=-45, template="plotly_white", legend=dict(orientation="h", yanchor="bottom", y=-0.5, xanchor="center", x=0.5))
    return fig

def plot_oldest_bills(df):
    if df.empty:
        return px.bar(title="Top 10 Oldest Pending Bills")
        
    oldest_df = df.sort_values(by=config.COL_TOTAL_DAYS, ascending=False).head(10)
    # Ensure BTS ID is string so it plots as categorical
    oldest_df[config.COL_BTS_ID] = oldest_df[config.COL_BTS_ID].astype(str)
    
    fig = px.bar(
        oldest_df,
        x=config.COL_TOTAL_DAYS,
        y=config.COL_BTS_ID,
        orientation='h',
        title="Top 10 Oldest Pending Bills",
        labels={config.COL_TOTAL_DAYS: "Total Days Pending", config.COL_BTS_ID: "BTS ID"},
        color=config.COL_TOTAL_DAYS,
        color_continuous_scale="Reds",
        hover_data=[config.COL_SUBSTATION, config.COL_VENDOR_NAME]
    )
    fig.update_layout(yaxis={'categoryorder':'total ascending'}, template="plotly_white")
    return fig

def plot_top_employees(df):
    if df.empty:
        return px.bar(title="Top 10 Employees by Pending Value")
        
    emp_df = df.groupby(config.COL_BILL_PENDING_WITH)[config.COL_CORRECTED_AMT].sum().reset_index()
    emp_df = emp_df.sort_values(by=config.COL_CORRECTED_AMT, ascending=False).head(10)
    
    fig = px.bar(
        emp_df,
        x=config.COL_CORRECTED_AMT,
        y=config.COL_BILL_PENDING_WITH,
        orientation='h',
        title="Top 10 Employees by Pending Value",
        labels={config.COL_CORRECTED_AMT: "Pending Value (₹)", config.COL_BILL_PENDING_WITH: "Employee"},
        color=config.COL_CORRECTED_AMT,
        color_continuous_scale="Purples"
    )
    fig.update_layout(yaxis={'categoryorder':'total ascending'}, template="plotly_white")
    return fig

def plot_aging_histogram(df):
    if df.empty:
        return px.histogram(title="Distribution of Pending Days")
        
    fig = px.histogram(
        df, 
        x=config.COL_TOTAL_DAYS,
        title="Distribution of Pending Days",
        labels={config.COL_TOTAL_DAYS: "Days Pending"},
        nbins=20,
        color_discrete_sequence=[config.COLOR_PRIMARY]
    )
    fig.update_layout(template="plotly_white")
    return fig
