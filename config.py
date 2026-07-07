import os

# --- PATHS ---
DATA_DIR = "data"
# Using xls as default since user specifically placed xls in the directory
DEFAULT_DATA_FILE = os.path.join(DATA_DIR, "latest_report.xls")

# --- SHEET NAMES ---
MASTER_EXTRACT_SHEET = "Sheet1"
EMPLOYEE_MASTER_SHEET = "Sheet2"

# --- COLUMN DEFINITIONS ---
# Sheet1 / Master Extract
COL_BTS_ID = "BTS ID"
COL_REPORT_DATE = "Report Date"
COL_SUBSTATION = "PG_SUBSTATION"
COL_MSE_STATUS = "MSE Status"
COL_CORRECTED_AMT = "Corrected BTS Amt."
COL_TOTAL_DAYS = "Total Days"
COL_NEW_BTS_STATUS = "New BTS Status"
COL_CURRENT_STATUS_TXT = "BTS current Status"
COL_BILL_CURRENTLY_WITH = "Bill currently with"
COL_VENDOR_NAME = "Name 1"

# Sheet2 / Employee Master
COL_EMP_ID = "Employee"
COL_EMP_NAME = "Name"
COL_EMP_DESIGNATION = "Designation"
COL_EMP_LEVEL = "Level"
COL_EMP_DEPT = "Department"
COL_EMP_LOCATION = "Location"

# Calculated Fields
COL_BILL_PENDING_WITH = "Bill Pending with"
COL_DAYS_BUCKET = "Days Bucket"

# --- BUSINESS RULES ---
# Statuses that mean the bill is NO LONGER PENDING
# '19' is Document Posted. Depending on business rules, we exclude these.
TERMINAL_STATUS_CODES = [19, "19"]
TERMINAL_STATUS_LABELS = [
    "Document posted", 
    "Bill forwarded to another Finance", 
    "Bill acknowledged by Finance"
]

SLA_BREACH_DAYS = 15

# Days Buckets
DAYS_BUCKETS = ["0-5", "6-10", "11-15", "16-20", ">20"]

# --- UI CONSTANTS ---
APP_TITLE = "Pending BTS Dashboard"
APP_ICON = "📊"
COLOR_PRIMARY = "#1f77b4"
COLOR_MSE_ALERT = "#ff7f0e"
COLOR_NEGATIVE_AMT = "#d62728"
COLOR_NA_OWNER = "#7f7f7f"
