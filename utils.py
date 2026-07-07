import pandas as pd
import os
import glob
import streamlit as st
import config

@st.cache_data(ttl=3600)
def load_data():
    """
    Loads data from the latest Excel file in the data directory.
    Returns:
        tuple: (pending_bills_df, all_bills_df, error_message)
    """
    # Find the latest excel file in data directory
    search_path = os.path.join(config.DATA_DIR, "*.[xX][lL]*") # matches xls, xlsx, XLS, etc.
    files = glob.glob(search_path)
    
    if not files:
        # Fallback to current directory
        files = glob.glob("*.[xX][lL]*")
        if not files:
            return None, None, "No Excel file found in data directory or current directory."
    
    # Sort by modification time to get the latest
    latest_file = max(files, key=os.path.getmtime)
    
    try:
        # Determine engine based on extension
        engine = 'openpyxl' if latest_file.lower().endswith('.xlsx') else 'xlrd'
        
        # Load Sheet1 (Master Extract)
        sheet1 = pd.read_excel(latest_file, sheet_name=config.MASTER_EXTRACT_SHEET, engine=engine)
        
        # Load Sheet2 (Employee Master)
        sheet2 = pd.read_excel(latest_file, sheet_name=config.EMPLOYEE_MASTER_SHEET, engine=engine)
        
    except Exception as e:
        return None, None, f"Error reading Excel file: {e}"
        
    # --- CLEANING & PREPROCESSING ---
    
    # Clean column names (strip whitespace)
    sheet1.columns = sheet1.columns.str.strip()
    sheet2.columns = sheet2.columns.str.strip()
    
    # Handle MSE Status: Replace blank/NaN with 'Unknown'
    if config.COL_MSE_STATUS in sheet1.columns:
        sheet1[config.COL_MSE_STATUS] = sheet1[config.COL_MSE_STATUS].fillna("Unknown")
        # Just in case there are whitespace-only strings
        sheet1[config.COL_MSE_STATUS] = sheet1[config.COL_MSE_STATUS].replace(r'^\s*$', 'Unknown', regex=True)
    
    # Ensure Employee columns are properly typed for joining
    if config.COL_BILL_CURRENTLY_WITH in sheet1.columns and config.COL_EMP_ID in sheet2.columns:
        sheet1[config.COL_BILL_CURRENTLY_WITH] = pd.to_numeric(sheet1[config.COL_BILL_CURRENTLY_WITH], errors='coerce')
        sheet2[config.COL_EMP_ID] = pd.to_numeric(sheet2[config.COL_EMP_ID], errors='coerce')
        
        # Merge to get Employee Name
        sheet1 = pd.merge(
            sheet1, 
            sheet2[[config.COL_EMP_ID, config.COL_EMP_NAME, config.COL_EMP_DESIGNATION]], 
            how="left", 
            left_on=config.COL_BILL_CURRENTLY_WITH, 
            right_on=config.COL_EMP_ID
        )
        
        # Resolve pending owner name, default to #N/A if not found
        sheet1[config.COL_BILL_PENDING_WITH] = sheet1[config.COL_EMP_NAME].fillna("#N/A")
        # Clean up trailing periods in names if any
        sheet1[config.COL_BILL_PENDING_WITH] = sheet1[config.COL_BILL_PENDING_WITH].str.replace(r'\s*\.$', '', regex=True)
    else:
        sheet1[config.COL_BILL_PENDING_WITH] = "#N/A"
        sheet1[config.COL_EMP_DESIGNATION] = "Unknown"

    # Add Days Bucket
    if config.COL_TOTAL_DAYS in sheet1.columns:
        sheet1[config.COL_TOTAL_DAYS] = pd.to_numeric(sheet1[config.COL_TOTAL_DAYS], errors='coerce').fillna(0)
        bins = [-1, 5, 10, 15, 20, float('inf')]
        labels = config.DAYS_BUCKETS
        sheet1[config.COL_DAYS_BUCKET] = pd.cut(sheet1[config.COL_TOTAL_DAYS], bins=bins, labels=labels)
    
    # Ensure Corrected Amt is numeric
    if config.COL_CORRECTED_AMT in sheet1.columns:
        sheet1[config.COL_CORRECTED_AMT] = pd.to_numeric(sheet1[config.COL_CORRECTED_AMT], errors='coerce').fillna(0.0)

    # Clean Substation blanks
    if config.COL_SUBSTATION in sheet1.columns:
        sheet1[config.COL_SUBSTATION] = sheet1[config.COL_SUBSTATION].fillna("Unknown")

    # --- FILTERING PENDING BILLS ---
    # A bill is pending if its New BTS Status is not 19 AND label is not in terminal labels
    pending_mask = pd.Series(True, index=sheet1.index)
    
    if config.COL_NEW_BTS_STATUS in sheet1.columns:
        pending_mask = pending_mask & ~sheet1[config.COL_NEW_BTS_STATUS].isin(config.TERMINAL_STATUS_CODES)
        
    if config.COL_CURRENT_STATUS_TXT in sheet1.columns:
        # Strip whitespace for safer comparison
        status_txt = sheet1[config.COL_CURRENT_STATUS_TXT].astype(str).str.strip()
        terminal_lower = [s.lower() for s in config.TERMINAL_STATUS_LABELS]
        pending_mask = pending_mask & ~status_txt.str.lower().isin(terminal_lower)
        
    pending_bills_df = sheet1[pending_mask].copy()
    
    return pending_bills_df, sheet1, None

def apply_global_filters(df, filters):
    """
    Applies sidebar filters to the dataframe.
    filters is a dict containing the selected filter values.
    """
    if df is None or df.empty:
        return df
        
    filtered_df = df.copy()
    
    # Filter Substation
    if filters.get("substations"):
        filtered_df = filtered_df[filtered_df[config.COL_SUBSTATION].isin(filters["substations"])]
        
    # Filter BTS ID
    if filters.get("bts_id") and str(filters["bts_id"]).strip():
        search_term = str(filters["bts_id"]).strip().lower()
        # Convert to string to avoid numeric mismatch
        bts_ids = filtered_df[config.COL_BTS_ID].astype(str).str.lower()
        filtered_df = filtered_df[bts_ids.str.contains(search_term, na=False)]
        
    # Filter MES Status
    if filters.get("mse_status") and filters["mse_status"] != "All":
        filtered_df = filtered_df[filtered_df[config.COL_MSE_STATUS] == filters["mse_status"]]
        
    # Filter Days
    if filters.get("days"):
        day_filter = filters["days"]
        if day_filter == ">5":
            filtered_df = filtered_df[filtered_df[config.COL_TOTAL_DAYS] > 5]
        elif day_filter == ">10":
            filtered_df = filtered_df[filtered_df[config.COL_TOTAL_DAYS] > 10]
        elif day_filter == ">15":
            filtered_df = filtered_df[filtered_df[config.COL_TOTAL_DAYS] > 15]
        elif day_filter == ">20":
            filtered_df = filtered_df[filtered_df[config.COL_TOTAL_DAYS] > 20]
        elif day_filter == "Custom Range" and "days_range" in filters:
            min_days, max_days = filters["days_range"]
            filtered_df = filtered_df[
                (filtered_df[config.COL_TOTAL_DAYS] >= min_days) & 
                (filtered_df[config.COL_TOTAL_DAYS] <= max_days)
            ]
            
    # Filter Workflow Stage (Status)
    if filters.get("statuses"):
        filtered_df = filtered_df[filtered_df[config.COL_CURRENT_STATUS_TXT].isin(filters["statuses"])]
        
    return filtered_df
