# BTS Pending Bills Dashboard

This is a production-ready, highly dynamic Streamlit dashboard for monitoring Pending Bills (BTS) for PGCIL NR03. It automatically updates whenever a new SAP extract `.xls` or `.xlsx` is placed in the `data/` directory.

## Features
- **Dynamic Ingestion:** Reads directly from the provided SAP extract (`Sheet1` and `Sheet2`). It filters out terminal/closed bills automatically.
- **Data Quality Alerts:** Flags negative (reversal) amounts and broken employee lookups (`#N/A`).
- **Rich Analytics:** 10 Executive KPI cards and 6 Interactive Plotly Charts (Substation Value, Status Breakdown, Aging, MSE Compliance, Top Employees).
- **Interactive Tables:** Drill-through register and summarized tables with CSV export functionalities.
- **Global Sidebar Filtering:** Filter by Substation, MES Status, BTS ID, Pending Days, and Workflow Stages.

## Project Structure
```
project/
│
├── app.py                # Main Streamlit dashboard application
├── config.py             # Constants, column mappings, and business rules
├── utils.py              # Data loading, cleaning, and preprocessing logic
├── charts.py             # Plotly chart generation functions
├── requirements.txt      # Python dependencies
│
├── data/                 # Place your latest SAP extract here (.xls or .xlsx)
│   └── latest_report.xls # Included by default
│
└── README.md             # Documentation
```

## How to Run Locally

1. **Install dependencies:**
   Make sure you have Python installed. Then, install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

2. **Place your data:**
   Put the latest SAP workbook inside the `data/` folder. The app will automatically read the latest Excel file (based on modification time).

3. **Start the Dashboard:**
   Run the following command in the project root:
   ```bash
   streamlit run app.py
   ```
   The dashboard will automatically open in your default web browser (usually at http://localhost:8501).

## Deployment Instructions

To deploy this application to a production server or a platform like Streamlit Community Cloud, Heroku, or AWS:

1. **Streamlit Community Cloud (Recommended & Free):**
   - Push this codebase to a public or private GitHub repository.
   - Go to [share.streamlit.io](https://share.streamlit.io/).
   - Connect your GitHub account and select your repository.
   - Set the Main file path to `app.py`.
   - Click "Deploy". The platform will automatically install dependencies from `requirements.txt` and launch the app.

2. **Docker / Custom Server:**
   You can also build a Docker image for the app.
   Create a `Dockerfile`:
   ```dockerfile
   FROM python:3.9-slim
   WORKDIR /app
   COPY requirements.txt ./
   RUN pip install -r requirements.txt
   COPY . .
   EXPOSE 8501
   CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
   ```

## Maintainers
- Built using Streamlit and Plotly according to the NR03 Dashboard Specification.
