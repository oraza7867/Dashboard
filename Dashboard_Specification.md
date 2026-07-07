# IMPLEMENTATION DOCUMENT FOR ANTIGRAVITY
## PGCIL NR03 — Pending BTS (Bill Tracking System) Dashboard
### Target Stack: Streamlit (application/UI) + Plotly (charts)
### IMPORTANT: This document is fully self-contained. Antigravity does NOT have and CANNOT access the source Excel workbook. Every fact, value, column, code, and business rule needed to build this application is included below. Do not assume any data beyond what is written here.

---

# PROJECT OVERVIEW

You are building a web-based analytics dashboard for **Power Grid Corporation of India Limited (PGCIL), Northern Region (NR03)**, that monitors **pending vendor bills** moving through PGCIL's internal Bill Tracking System (BTS). The source data originates from SAP and is currently delivered as a periodic (weekly) Excel export named in the pattern `Pending_BTS__DD_MM_YYYY.xls`. The current reference snapshot is dated **25.05.2026**.

The application must be built in **Python using Streamlit** as the web framework and **Plotly** as the charting library. It must run as a single, cohesive dashboard (not a multi-file Streamlit "pages" app unless explicitly justified — see FILE STRUCTURE REQUIREMENTS) that ingests a weekly data file, cleans it according to fixed business rules, and presents it through KPI cards, tables, and interactive charts, replacing the manual Excel-pivot process the business currently relies on.

This document supersedes the earlier framework-agnostic Dashboard Specification Document by making every requirement concrete and Streamlit/Plotly-specific. Where the two overlap, this document is authoritative for implementation purposes.

---

# BUSINESS OBJECTIVE

1. Give PGCIL NR03 management, finance staff, and engineers a single live view of total pending bill exposure, replacing manual Excel pivot maintenance.
2. Make it immediately visible **where** (which substation), **with whom** (which employee/workflow stage), and **for how long** (aging) bills are stuck.
3. Surface **MSME Act compliance risk** — bills from Micro/Small Enterprise (MSE) vendors are subject to a statutory 45-day payment rule; delays beyond this threshold create penal interest liability for PGCIL.
4. Allow drill-down from an aggregate number to an individual bill record in three interactions or fewer.
5. Enable **trend tracking** across weekly snapshots once at least two snapshots have been ingested (growing vs. shrinking exposure, by substation and overall).
6. Eliminate recurring data-quality issues currently present in the manual process (unresolved employee names, ambiguous blank flags, un-flagged negative/reversal amounts) by encoding explicit, auditable cleansing rules at ingestion time.

**Primary users:** Regional Finance/Commercial team, Site/Regional Engineers, Substation In-Charges, senior management (read-only, summary-level use).

**Explicitly out of scope for this build:** Writing back into SAP; approving/rejecting/moving bills through workflow (this is a monitoring tool only); predictive/ML forecasting (a possible future phase once multiple years of weekly snapshots exist).

---

# WORKBOOK STRUCTURE

The source Excel workbook (`Pending_BTS__DD_MM_YYYY.xls`, legacy `.xls` binary format, originally SAP-generated, historically opened/re-saved in Microsoft Excel) contains **6 worksheets**. Antigravity must model equivalents of all of these in the application's data layer, even though only two (Sheet1 and Summary/Details) drive the live dashboard.

| Sheet Name | Rows (data) | Columns | Role |
|---|---|---|---|
| **Sheet1** | 437 records (436 data rows + 1 header) | 48 | Full raw SAP export — every BTS bill, pending AND already closed/paid. This is the recommended primary ingestion source. |
| **Summary** | ~200 rows including subtotal/blank rows | 8 | A manually-built Excel PivotTable-style rollup, grouped by substation, showing only PENDING bills (~174 of them). This is the sheet the current manual process treats as its dashboard source, and is the sheet whose exact logic this application must reproduce and automate. |
| **Sheet2** | 740 records + header | 9 | Employee master list (Name, Employee code, Designation, Level, Department, Region, Location, Blood Group). Used to resolve employee codes to names throughout the workbook. **Use this as the single authoritative employee master.** |
| **emplist** | 743 records + header | 9 | A near-duplicate employee master with 3 extra records and a labeling defect (its 4th column is mislabeled "Name" and simply repeats the employee's name a second time instead of containing Designation). **Do not use this sheet in the application.** It exists only as legacy/redundant data in the source file. |
| **Sheet3** | 0 | 0 | Completely empty. No data. Ignore entirely. |
| **Details** | 175 records (174 data rows + header) | 50 | The row-level, full-column backing data behind the Summary pivot — i.e., the same ~174 pending bills as Summary, but with all of Sheet1's raw columns instead of Summary's 8 summarized ones, plus 2 redundant trailing "Employee Name" columns and one header-labeling defect (see DATA DICTIONARY). |

**Key structural fact:** `Sheet1` (437 rows) minus `Details`/`Summary` (~174 rows) = ~263 records that are bills which have already reached a **closed/terminal status** (e.g., "Document posted", "Bill forwarded to another Finance", "Bill acknowledged by Finance"). This is the basis of the "pending bills" filter rule explained in SUMMARY SHEET LOGIC below.

---

# SUMMARY SHEET LOGIC

The `Summary` sheet is an Excel PivotTable-style report with this exact layout, which the application must reproduce programmatically:

- **Row 1:** A dynamic title string: `"Status of Pending Bills as on 25.05.2026"` — the date is a parameter that changes with each weekly snapshot, not a hardcoded value.
- **Row 2:** Blank spacer row.
- **Row 3:** Column headers: `PG_SUBSTATION | BTS ID | Name 1 | BTS status as on rundate2 | Bill Pending with | Total Days | MSE Status | Sum of Corrected BTS Amt.`
- **Rows 4 onward:** One row per pending bill, grouped by substation. The `PG_SUBSTATION` value is shown **only on the first row of each group** (a Pivot/outline display convention — every other row in that group has a blank substation cell but visually still belongs to that group).
- **End of each group:** A subtotal row labeled `"<Substation Name> Total"` with all other cells blank except the final "Sum of Corrected BTS Amt." column, which contains `SUM()` of that substation's bill amounts.
- **Final row:** `"Grand Total"` with the sum across all substations and all bills.

**The filtering rule that produces Summary/Details from Sheet1** (inferred from the data, since no separate rule/documentation sheet exists in the workbook): a bill is included in Summary/Details **if and only if its current BTS status is NOT a closed/terminal status**. The terminal statuses observed in Sheet1 but absent from the pending subset are: `"Document posted"`, `"Bill forwarded to another Finance"`, and `"Bill acknowledged by Finance"`. Every other status observed (see ALL BUSINESS RULES → Status Code Mapping) is treated as still-pending and appears in Summary/Details.

**This exact filter definition must be confirmed with the business/data owner before being hardcoded** — it is the single most important business rule in the entire application, and getting it wrong would silently misstate the headline "Total Pending Value" KPI. Build the filter as a named, isolated, easily-adjustable function/config rather than an inline condition, specifically so it can be corrected quickly if the actual business definition differs slightly.

---

# DATA MODEL

Model the application's internal data as **one clean, flat, row-level fact table** — one row per pending bill — built by:

1. Ingesting the full raw Sheet1-equivalent structure (48 columns, defined fully in DATA DICTIONARY below).
2. Applying the pending-bills filter described in SUMMARY SHEET LOGIC.
3. Applying all cleansing rules described in ALL BUSINESS RULES (blank MSE handling, "#N/A" owner flagging, negative-amount flagging, employee name lookup).
4. Joining in employee Designation/Level/Department from the Employee Master (Sheet2-equivalent) via employee code.
5. Adding derived/calculated fields (see ALL CALCULATIONS): Days Bucket, SLA Breach Flag, % of Grand Total, and (once ≥2 snapshots exist) Week-over-Week Delta.
6. Tagging every row with its **snapshot/report date**, so multiple weekly ingests can be stored side by side without overwriting one another.

This fact table is the single object every KPI card, chart, table, and filter in the UI reads from (after the active filter selections are applied). Do not build separate, independently-computed data structures per component — that produces inconsistent numbers across the dashboard.

A second, much smaller **substation subtotal table** (mirroring the Summary sheet's group-total rows) should be derived on the fly from the fact table via a group-by/aggregate operation — it must never be hardcoded or separately maintained, since it must always match whatever filters are currently active.

A third, small **employee master table** (Sheet2-equivalent) should be kept as a simple lookup/reference table, loaded once and cached (see ALL CACHING REQUIREMENTS).

---

# DATA RELATIONSHIPS

```
Employee Master (Sheet2-equivalent)
   Employee Code  ───────────────────┐
                                      │  LOOKUP / JOIN
Raw Sheet1-equivalent extract (all bills, pending + closed)
   │
   │  FILTER: exclude terminal/closed statuses (see SUMMARY SHEET LOGIC)
   ▼
Pending Bills Fact Table (Details/Summary-equivalent — ~174 rows in the reference snapshot)
   │
   │  GROUP BY PG_SUBSTATION
   ▼
Substation Subtotal View  (26 groups + Grand Total in the reference snapshot)
```

- **Grain of the Pending Bills Fact Table:** one row = one BTS ID (one pending bill).
- **Grain of the Employee Master:** one row = one employee.
- **Join key:** the raw field `Bill currently with` (an employee code) joins to the Employee Master's `Employee` code field. The result of this join, resolved to a human name, becomes the field `Bill Pending With`. If no match is found, the result must NOT be silently dropped — it must be explicitly flagged (see ALL BUSINESS RULES).
- **Grouping key for the Substation view:** `PG_SUBSTATION`.
- There is **no relationship** between this dataset and any other external system in this phase — the application is self-contained, reading only from the periodically-supplied Excel file(s).

---

# DATA DICTIONARY

## A. Raw Extract Fields (Sheet1-equivalent — 48 columns; this is the structure of the incoming weekly file)

Every column below must be represented in the raw ingestion schema, even if not all are surfaced in the UI.

| # | Column Name | Data Type | Allowed Values / Range | Null Handling |
|---|---|---|---|---|
| 1 | BTS ID | Text, 16-digit numeric string | Unique per record | Never null — primary key |
| 2 | Report Date | Date | Single date per file (e.g. 25.05.2026) | Never null |
| 3 | REGION | Text (categorical) | Observed: "NR03" only | Never null |
| 4 | Vendor | Text/numeric code | Unbounded | Never null |
| 5 | Name 1 | Text | Free text (vendor name) | Never null |
| 6 | MSE Status | Text flag | "Y", "N", or blank | **Blank must display as "Unknown/Unspecified", never defaulted to "N"** |
| 7 | Industry | Text code | "0001"–"0017" or blank | Blank = "Not Classified" (common — do not treat as an error) |
| 8 | Industry Key | Text | "Small Ent. General", "Micro Ent. General", "Medium Ent. General", "To Be Verified", "Women Micro Ent. Gen", "Joint Venture", "Small Ent. OBC", "PSU (Central)", "Micro Ent. SC/ST", "PSU (State)", "Govt (Central)", or blank | Same as Industry |
| 9 | Purchasing Document | Text/numeric | Unbounded PO number | Never null |
| 10 | Purchasing Doc. Type | Text (categorical) | "ZNB","ZSER","ZOFF","ZOM","ZSUN","ZSPE","ZFO","ZRCO","ZOTH","ZCO","ZWK", or blank (rare) | Blank = data gap, flag as data-quality issue |
| 11 | Document Date | Date | Any valid date | Never null |
| 12 | PG_SUBSTATION | Text (categorical) | 26 distinct values in the pending subset (full list below) | Never null |
| 13 | Acknowledgment Date | Date | Any valid date | Blank = "Not yet acknowledged" |
| 14 | NO_DAYS | Integer | 0 upward | Never null; redundant with Total Days (reference/QA field only) |
| 15 | Amt.-INR < 45 days | Currency (₹, 2 decimals) | ≥0 | 0 is valid (bill in a different age bucket) |
| 16 | Amt.-INR 45 to 90 days | Currency (₹, 2 decimals) | ≥0 | Same as above |
| 17 | Amt.-INR > 90 days | Currency (₹, 2 decimals) | ≥0 | Same as above |
| 18 | New BTS Status | Text (numeric status code) | "14","15","16","17","18","19","20","23","24","27","60","70","72","73" | Never null |
| 19 | Pending Reason | Text | Free text or blank | Blank = "Not specified" |
| 20 | Bill marked by Vendor to | Text/code | Employee code | May be blank if not yet routed |
| 21 | Bill currently with | Text/code | Employee code (join key) | Rarely blank; may fail to resolve (see MSE/owner rules) |
| 22 | PO Currency | Text (categorical) | "INR" (majority), "USD", "EUR" | Never null |
| 23 | Amt. PO Currency | Currency (native, 2 decimals) | ≥0 | 0 is valid |
| 24 | Ex. Rate | Decimal | Typically 1.0 for INR | 0 is valid/expected in some records |
| 25 | PO Amt. in INR | Currency (₹, 2 decimals) | ≥0 | 0 is valid for zero-value/admin POs |
| 26 | BTS current Status | Text (categorical) | 13 distinct labels — see status code table below | Never null |
| 27 | PO_TEXT | Text | Free text description | Rarely blank |
| 28 | BTS Amt. by Vendor | Currency (₹, 2 decimals) | ≥0 typically | Never null |
| 29 | Corrected BTS Amt. | Currency (₹, 2 decimals) | Observed range in reference snapshot: **–₹12,99,318.84 to ₹8,78,56,560.00** | Never null; **negative values are valid (credit/debit reversals), must be flagged not excluded** |
| 30 | Total Days [CALCULATED] | Integer | 0–21+ observed | Never null — see ALL CALCULATIONS |
| 31 | Engineer Days | Integer | 0 upward | Never null; 0 is valid |
| 32 | PGCIL Transit Engineer days | Integer | 0 upward | Never null; 0 is valid |
| 33 | PGCIL Transit Finance days | Integer | 0 upward | Never null; 0 is valid |
| 34 | Finance Days | Integer | 0 upward | Never null; 0 is valid |
| 35 | PAID_AMT | Currency (₹, 2 decimals) | 0 for genuinely pending bills | 0 is expected/valid |
| 36 | DOCUMENT | Text | Free text, mostly blank | Blank = "Not yet generated" |
| 37 | BTS status as on rundate | Text (numeric code) | Same domain as New BTS Status | Never null |
| 38 | Bill Type | Text (categorical) | "TR_OPEX","TR_CAPEX","CONS_OPEX","CONS_CAPEX","TEL_OPEX" | Never null |
| 39 | Ven. Amt. | Currency | Same range considerations as Corrected BTS Amt. | Never null |
| 40 | Ven. Amt. INR | Currency (₹, 2 decimals) | Same as above | Never null |
| 41 | Company Code | Text (categorical) | "1101" (majority), "1122","1114","1127","1113" | Never null |
| 42 | GSTIN | Text | 15-char alphanumeric or blank | Blank = not GST-registered / not captured |
| 43 | STATUS | Text (categorical) | "ACT", "CNL", or blank | Blank = unknown vendor master status |
| 44 | Date of Registration | Date | Any valid date | Never null typically |
| 45 | Date of De-Registration | Date | Valid date, or literal text "null" | **The literal string "null" must be parsed into a true null value, never displayed as the text "null"** |
| 46 | GeM PO | Text | "GEMC-xxxxxxxxxxxxx" format or blank | Blank = not procured via GeM (majority case) |
| 47 | Bill Pending with [CALCULATED / LOOKUP] | Text | Employee name, or "#N/A" if lookup fails | **"#N/A" = Unassigned/Data Issue, must never be hidden** |
| 48 | (Second/duplicate) BTS status as on rundate | Text | Same as #37 | Duplicate header in source — treat as redundant, ingest once |

### Full PG_SUBSTATION value list (26 distinct values observed in the pending subset)
Agra, RHQ-Lucknow, Orai, Ballia, Kanpur, Bareilly, Gorakhpur, Sitarganj, Sohawal, Fatehpur, Raebareli, Vindhyachal, Lucknow, Allahabad, Varanasi, Jauljibi, UP55, Shikohabad, Bareilly 765 KV, Lucknow 765 KV, Aligarh, Garautha, Kanpur 765 KV, Ghiror, Mainpuri, Chhatarpur.

### Full BTS Status Code → Label Mapping (embed this as a static lookup table in the application)

| Code | Status Label | Included in "Pending" filter? |
|---|---|---|
| 14 | Bill accepted by Site Engineer | Yes |
| 15 | Bill parked by Site Engineer | Yes |
| 16 | Bill forwarded to Finance | No — closed/terminal |
| 17 | Bill acknowledged by Finance | No — closed/terminal |
| 18 | Bill forwarded to another Finance | No — closed/terminal |
| 19 | Document posted | No — closed/terminal |
| 20 | Bill forwarded to another Engineer | Yes |
| 23 | Bill returned by Finance | Yes |
| 24 | Bill Marked as Retention by Site Engineer | Yes |
| 27 | Bill Registered by Site Engineer | Yes |
| 60 | BTS not parked as per DOP (By Competent Authority) | Yes |
| 70 | Documents uploaded by Vendor through SRM | Yes |
| 72 | Documents uploaded by Employee | Yes |
| 73 | Soft copies verified by PPPFC | Yes |

(Note: codes 16, 17, 18, 19 appear in the wider Sheet1 dataset but never in the pending subset — this confirms the filter rule above. There may be additional codes not observed in this particular snapshot; the ingestion logic should treat any unrecognized code conservatively — i.e., log it as a data-quality warning rather than silently assuming pending or closed.)

## B. Summary/Details Fields (the 8-column pending-bills view; also usable as the minimum viable schema if a slimmer ingestion is preferred)

| Column Name | Data Type | Notes |
|---|---|---|
| PG_SUBSTATION | Text (categorical) | Grouping dimension; blank on non-first rows of each group in the raw Excel layout — must be forward-filled during ingestion so every row carries its substation value |
| BTS ID | Text | Bill identifier |
| Name 1 | Text | Vendor name |
| BTS status as on rundate2 | Text (categorical) | Same domain as "BTS current Status" above (label differs only by a trailing "2" in the raw header — normalize to one consistent field name in the app, e.g. `bts_status`) |
| Bill Pending with | Text | Employee name or "#N/A" |
| Total Days | Integer | See ALL CALCULATIONS |
| MSE Status | Text flag | "Y"/"N"/blank |
| Sum of Corrected BTS Amt. | Currency (₹, 2 decimals) | On detail rows, equals the bill's Corrected BTS Amt.; on subtotal/Grand Total rows, is the SUM aggregate — the application should never ingest the literal subtotal/Grand Total rows as data records, since these are re-derived live from the fact table (see DATA MODEL) |

## C. Employee Master Fields (Sheet2-equivalent — the only employee reference table to use)

| Column Name | Data Type | Notes |
|---|---|---|
| S.No. | Integer | Row sequence, not needed in the app beyond ingestion |
| Name | Text | Employee full name |
| Employee | Numeric code | **Join key** — matches `Bill currently with` in the raw extract |
| Designation | Text | e.g., "Dy Mgr (HR)", "Tech Gr-I", "DGM" |
| Level | Text (categorical) | e.g., "E4", "W7", "E7" — pay grade |
| Department | Text | e.g., "Human Resources", "TLM-Gorakhpur" |
| Regi | Text | "NR03" (single value — not useful as a filter) |
| Location | Text (categorical) | Employee's posting location/substation |
| Blood Gp | Text | **Exclude from the application entirely** — HR welfare data irrelevant to BTS monitoring |

## D. Reference Dataset — Full Pending Bills Data (Reference Snapshot: 25.05.2026)

Because Antigravity cannot open the source workbook, the **complete row-level pending-bills dataset** from the reference snapshot is embedded below, exactly as it appears in the Summary sheet (pipe-delimited, one bill per line, grouped by substation with each group's subtotal line included for verification purposes — subtotal lines should be dropped during ingestion and re-derived live, but are provided here so Antigravity can validate that its aggregation logic reproduces the same totals).

Field order: `PG_SUBSTATION | BTS ID | Name 1 | BTS status as on rundate2 | Bill Pending with | Total Days | MSE Status | Sum of Corrected BTS Amt.`

(Substation name appears only on each group's first data row, exactly as in the source file — this is intentional and mirrors the raw layout described in SUMMARY SHEET LOGIC.)

```
PG_SUBSTATION|BTS ID|Name 1|BTS status as on rundate2|Bill Pending with|Total Days|MSE Status|Sum of Corrected BTS Amt.
Agra|2100059245000034|Navin Engg  and  Co|Bill forwarded to another Engineer|Lav Kumar Pandey|10|N|5530
|2100059245000035|Navin Engg  and  Co|Bill forwarded to another Engineer|Lav Kumar Pandey|10|N|5841
|2100059245000036|Navin Engg  and  Co|Bill forwarded to another Engineer|Lav Kumar Pandey|10|N|6150
|2100059245000033|Navin Engg  and  Co|Bill forwarded to another Engineer|Lav Kumar Pandey|10|N|5664
|2100065024000362|M S POWERTECH|Bill forwarded to another Engineer|Aman Bansal|3|Y|65844
|2100065024000361|M S POWERTECH|Soft copies verified by PPPFC|Samrat Singh|3|Y|6499
|2100008735000545|OM PRAKASH CONT|Bill forwarded to another Engineer|Lav Kumar Pandey|5|N|40483.44
|2100082341000349|B L VERMA|Bill parked by Site Engineer|Girish Kumar Singh|5|Y|8360.3
|2100102341000009|SHREE GOSAI ENTERPRISES|Soft copies verified by PPPFC|Janki Prasad|7|Y|664557.05
|2100085960000045|AJAY ASSOCIATES|Bill forwarded to another Engineer|Lav Kumar Pandey|3|Y|189744.93
|2100029879001576|J K ENTERPRISES|Soft copies verified by PPPFC|Sushil Kumar|2|N|74616
|2100102331000012|SHIVAM TOMAR ENTERPRISES|Documents uploaded by Vendor through SRM|Ayush Jain|0|Y|88322.32
|2100085960000046|AJAY ASSOCIATES|Bill forwarded to another Engineer|Lav Kumar Pandey|3|Y|8580
|2100091318000027|R K GROUP|Bill forwarded to another Engineer|Lav Kumar Pandey|5|N|8555
|2100072675000395|NARENDRA SINGH|Bill forwarded to another Engineer|Lav Kumar Pandey|5|N|501264
|2100065024000359|M S POWERTECH|Bill forwarded to another Engineer|Hitesh Batra|4|Y|22802
Agra Total|||||||1702813.04
RHQ-Lucknow|2100058646000351|QUESTENGINEERS AND CONSULTANTS PVT|BTS not parked as per DOP (By Competent Authority)|Vishal Chaurasiya|14|Y|324488
|2100085175000175|SRS ENTERPRISES|BTS not parked as per DOP (By Competent Authority)|Vishal Chaurasiya|12|Y|99898.23
|2100059945000349|BBC Tech Associates|Soft copies verified by PPPFC|Vikram Kumar Arya|11|N|66080
|2100061466000058|CHIEF POSTMASTER LUCKNOW GPO|Soft copies verified by PPPFC|Balwant Singh|11|N|29634
|2100052777000094|LS CABLE INDIA PVT LTD|Soft copies verified by PPPFC|Rahul Tiwari|11|N|357469.2
|2100022269023642|GE Vernova T&D India Limited|Soft copies verified by PPPFC|Rahul Tiwari|12|N|5800695.6
|2100072600000279|CONVERGENCE ENERGY SERVICES LIMITED|Soft copies verified by PPPFC|Abhishek Kumar Verma|13|N|1411200
|2100072600000275|CONVERGENCE ENERGY SERVICES LIMITED|Bill parked by Site Engineer|Deepak Kumar|13|N|36750
|2100101999000003|RIDHAM ENTERPRISES|Bill forwarded to another Engineer|Ali Mehdi|18|N|1142713
|2100018689009614|PARADISE ENTERPRISE|BTS not parked as per DOP (By Competent Authority)|Abhishek Kumar Verma|5|Y|549575
|2100058646000352|QUESTENGINEERS AND CONSULTANTS PVT|Soft copies verified by PPPFC|Vishal Chaurasiya|6|Y|226258
|2100065281000037|CACTUS PROFILES PVT LTD.|Bill forwarded to another Engineer|Ali Mehdi|12|N|938808
|2100017030000955|Advait Energy Transitions Limited|Soft copies verified by PPPFC|Rahul Tiwari|6|Y|4899737.1
|2100041098000252|AGRAY INFOSOLUTIONS PVT LTD|Bill forwarded to another Engineer|Shubhendra Singh|5|Y|108284
|2100100944000020|ANANTA INFRATECH SOLUTIONS PVT LIMI|Soft copies verified by PPPFC|Rahul Tiwari|5|N|695625.38
|2100100944000021|ANANTA INFRATECH SOLUTIONS PVT LIMI|Soft copies verified by PPPFC|Rahul Tiwari|3|N|57077
RHQ-Lucknow Total|||||||16744292.51
Orai|2100066597003011|ASCENT ELECTRFICATION ENGINEERS|BTS not parked as per DOP (By Competent Authority)|Devendra Kumar|10|N|348342
|2100042183001725|SHINE  and  STANDARD|Bill forwarded to another Engineer|Pradeep Kumar|13|Y|273192.11
|2100022990001003|SWITCHGEARS & STRUCTURALS (INDIA) P|Bill accepted by Site Engineer|Shubham Baliyan|14|Y|61830
|2100065318000142|VIJAY SINGH  and  COMPANY|Bill forwarded to another Engineer|Pradeep Kumar|3|N|19824
|2100045142000192|Zenium Cables Limited|Documents uploaded by Employee|Devendra Kumar|2|Y|23998.24
Orai Total|||||||727186.35
Ballia|2100017449000130|BLUE STAR LIMITED|BTS not parked as per DOP (By Competent Authority)|Ashish Bhushan Srivastava|14|N|367385.91
|2100094040000037|SUBHASH INFRAENGINEERS PRIVATE LIMI|Bill forwarded to another Engineer|Ashish Bhushan Srivastava|9|N|173696
|2100094040000035|SUBHASH INFRAENGINEERS PRIVATE LIMI|Bill forwarded to another Engineer|Ashish Bhushan Srivastava|9|N|1472
|2100020654000085|Otis Elevator Company (I) Ltd|Bill forwarded to another Engineer|Ashish Bhushan Srivastava|14|N|19092.4
|2100094040000036|SUBHASH INFRAENGINEERS PRIVATE LIMI|Bill forwarded to another Engineer|Ashish Bhushan Srivastava|9|N|8685
|2100086340000188|ASK BALAJI SUPPLIERS|Bill forwarded to another Engineer|Mrityunjaya Choubey|8|Y|82258.67
|2100094040000038|SUBHASH INFRAENGINEERS PRIVATE LIMI|Bill forwarded to another Engineer|Ashish Bhushan Srivastava|9|N|1913.6
|2100085290000081|ARPIT ENTERPRISES|Documents uploaded by Employee|Sharma Anurag|2|Y|11328
|2100009839000111|RAJESH &  BROTHERS|Soft copies verified by PPPFC|Nitish Singh|2|N|96788.08
|2100043682000184|Volks Energie Pvt  Ltd|Soft copies verified by PPPFC|Sharma Anurag|3|Y|188800
|2100014681000037|UNIVERSAL INDUSTRIAL PRODUCTS|Bill forwarded to another Engineer|Mohammad Arshad|5|N|11800
|2100015564000393|WIKA INSTUMENTS INDIA PVT LTD|BTS not parked as per DOP (By Competent Authority)|Ashish Bhushan Srivastava|3|N|719800
|2100014681000036|UNIVERSAL INDUSTRIAL PRODUCTS|Bill forwarded to another Engineer|Mohammad Arshad|5|N|198240
|2100011201001229|Seema Construction|Bill forwarded to another Engineer|Sanjeev Kumar|2|Y|37425.82
Ballia Total|||||||1918685.48
Kanpur|2100006461004104|MAMRAJ SINGH SOROUT|Bill forwarded to another Engineer|Vikas Verma|21|N|68352
|2100073117006272|CROP COMPENSATION|BTS not parked as per DOP (By Competent Authority)|Vikas Verma|14|N|117781.5
|2100087791000107|Poonam Travels|Bill accepted by Site Engineer|Vikas Verma|3|N|84907.29
|2100009436000338|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|8600
|2100009436000340|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|11292
|2100009436000334|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|507989
|2100009436000337|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|7500
|2100009436000333|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|56992
|2100062924002809|Hitachi Energy India Limited|Soft copies verified by PPPFC|Akash Trivedi|4|N|276696
|2100091392000093|Deepa Bohra Security Agency|Bill forwarded to another Engineer|Sudhir Kumar Gupta|7|N|105382.07
|2100014143002961|TRANSFORMERS & RECTIFIERS (INDIA|Bill forwarded to another Engineer|Nitin Singh Chauhan|6|N|78856560
|2100009436000332|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|47662
|2100009436000341|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|12463
|2100009436000342|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|66883
|2100009436000335|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|164354
|2100009436000343|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|3|N|55414
|2100009930001462|Ramelex Pvt Ltd|Soft copies verified by PPPFC|Vikas Verma|3|N|6850511
|2100009436000336|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|101205
|2100009436000339|REGENCY HOSPITALS LTD.|Bill accepted by Site Engineer|Ajay Kumar|6|N|7500
|2100006461004302|MAMRAJ SINGH SOROUT|Soft copies verified by PPPFC|Vikas Verma|4|N|150532
Kanpur Total|||||||87558575.86
Bareilly|2100083365000262|EVEREST ENTERPRISES|Bill accepted by Site Engineer|Mithilesh Kumar|2|N|355411
|2100071634000301|EPC INFRACON PRIVATE LIMITED|Soft copies verified by PPPFC|Sulender .|2|N|4245360.73
Bareilly Total|||||||4600771.73
Gorakhpur|2100072404000357|TIKKAN LAL KHATRI  and  SONS|Soft copies verified by PPPFC|Vikas Gupta|9|Y|83313
|2100103343000010|MANISH SHARMA SECURITY AGENCY|Soft copies verified by PPPFC|Vikas Gupta|3|N|136625
|2100087657000238|ECOTEQ GREEN ENERGIES FOUNDATION|Soft copies verified by PPPFC|Vimal Kumar Yadav|3|N|640085.98
|2100081412000235|BIKRAM JAISWAL|Documents uploaded by Vendor through SRM|Deepankar Nishad|0|Y|94286.86
|2100103343000009|MANISH SHARMA SECURITY AGENCY|Soft copies verified by PPPFC|Vikas Gupta|3|N|728620
Gorakhpur Total|||||||1682930.84
Sitarganj|2100029879001597|J K ENTERPRISES|Documents uploaded by Vendor through SRM|Atul Kumar|0|N|94045
|2100104781000001|CECON POLLUTECH SYSTEMS PVT LTD|Bill forwarded to another Engineer|#N/A|3|Y|337100
Sitarganj Total|||||||431145
Sohawal|2100101374000004|J R S ENTERPRISES|Bill returned by Finance|Pankaj Sharma|7|N|3956669.8
|2100087657000237|ECOTEQ GREEN ENERGIES FOUNDATION|Bill accepted by Site Engineer|Santosh Kumar|4|N|183018
|2100087657000236|ECOTEQ GREEN ENERGIES FOUNDATION|Bill forwarded to another Engineer|Santosh Kumar|5|N|551526.6
Sohawal Total|||||||4691214.4
Fatehpur|2100087657000233|ECOTEQ GREEN ENERGIES FOUNDATION|Bill forwarded to another Engineer|Chandrashekhar Sharma|12|N|165908
|2100083365000255|EVEREST ENTERPRISES|Soft copies verified by PPPFC|Chanchal Mandal|2|N|180222.58
|2100087657000235|ECOTEQ GREEN ENERGIES FOUNDATION|Soft copies verified by PPPFC|Chandrashekhar Sharma|7|N|951699.85
Fatehpur Total|||||||1297830.43
Raebareli|2100018469004704|CHETNA ENGINEERING SERVICES & CI|BTS not parked as per DOP (By Competent Authority)|Virendra Kumar Verma|11|Y|98319.21
|2100006171000941|Loyal Ventures Pvt. Ltd.|Soft copies verified by PPPFC|D P Singh|13|Y|5108113.45
|2100002016000502|EXECUTIVE ENGINEER 400KV S/S PAN|Bill parked by Site Engineer|Vijay Kumar Singh|5|N|356418
|2100098714000002|NITISH SHEKHAR|Bill Registered by Site Engineer|Virendra Kumar Verma|2|N|54740
|2100103342000014|KARUNA BHAGYASHRI VIJAY HARDAS SECU|BTS not parked as per DOP (By Competent Authority)|Virendra Kumar Verma|7|N|438968.14
|2100018689009607|PARADISE ENTERPRISE|BTS not parked as per DOP (By Competent Authority)|Virendra Kumar Verma|5|Y|133959
Raebareli Total|||||||6190517.8
Vindhyachal|2100015564000392|WIKA INSTUMENTS INDIA PVT LTD|BTS not parked as per DOP (By Competent Authority)|Om Prakash Gour|3|N|719800
|2100072374000054|AAVAD INSTRUMENT|BTS not parked as per DOP (By Competent Authority)|Ashish Kumar|4|N|31500
Vindhyachal Total|||||||751300
Lucknow|2100073117006345|CROP COMPENSATION|Bill forwarded to another Engineer|P K Singh|9|N|182313
|2100090976000083|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|5492
|2100090976000092|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|4929
|2100090976000085|MADHURIMA TRAVELS PRIVATE LIMITED|Bill Registered by Site Engineer|P K Singh|1|N|4128
|2100090976000091|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|5022
|2100090976000086|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|4012
|2100040891000030|globe express logistics|Soft copies verified by PPPFC|Anushka Kumari|3|N|18000
|2100090976000093|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|3304
|2100006461004301|MAMRAJ SINGH SOROUT|Soft copies verified by PPPFC|P K Singh|4|N|210946
|2100018689009587|PARADISE ENTERPRISE|Bill accepted by Site Engineer|Sanjeev Chaudhary|5|Y|91178
|2100090976000084|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|4755
|2100090976000089|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|5740
|2100090976000088|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|3658
|2100069922000018|Omsan Smart Technologies LLP|Bill Marked as Retention by Site Engineer|P K Singh|6|Y|3276
|2100090976000090|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|3700
|2100090976000087|MADHURIMA TRAVELS PRIVATE LIMITED|Documents uploaded by Employee|P K Singh|1|N|3658
|2100047124000468|SPINWELL|BTS not parked as per DOP (By Competent Authority)|Aman Kumar|6|N|14850
|2100092335000021|CIS GLOBAL INFRATECH PRIVATE LIMITE|BTS not parked as per DOP (By Competent Authority)|Sanjeev Chaudhary|4|Y|64750.73
|2100079218000014|DEEP JYOTI|Bill forwarded to another Engineer|Vishal Gupta|4|Y|91869
Lucknow Total|||||||725580.73
Allahabad|2100005025016063|KEC INTERNATIONAL LTD.|Bill forwarded to another Engineer|Peeyush Pandey|18|N|6573414.99
|2100005025016068|KEC INTERNATIONAL LTD.|Bill returned by Finance|Gaurav Kumar Gupta|18|N|49269.62
|2100028552002846|GE Vernova T&D India Limited|Bill forwarded to another Engineer|Gaurav Kumar Gupta|19|N|935941
|2100028552002843|GE Vernova T&D India Limited|Bill forwarded to another Engineer|Gaurav Kumar Gupta|19|N|334292.24
|2100038020000095|Hydraulic & Engineering Instruments|Documents uploaded by Employee|Saurabh Kumar|2|Y|5927.7
|2100005061000165|KATARIA CARRIERS|BTS not parked as per DOP (By Competent Authority)|Saurabh Kumar|3|N|14000
|2100005061000164|KATARIA CARRIERS|BTS not parked as per DOP (By Competent Authority)|Saurabh Kumar|3|N|17000
|2100080407000215|SARJAN REALITIES PRIVATE LIMITED|Bill forwarded to another Engineer|Chandra Shekhar Bhatt|6|N|1194591
|2100034998000405|Baba Construction|Bill accepted by Site Engineer|Pankaj Kumar|3|Y|1063083.24
Allahabad Total|||||||10187519.79
Varanasi|2100011201001227|Seema Construction|Bill accepted by Site Engineer|Alok Jaiswal|5|Y|182942.07
Varanasi Total|||||||182942.07
Jauljibi|2100015564000397|WIKA INSTUMENTS INDIA PVT LTD|Bill forwarded to another Engineer|Avanish Kumar|2|N|606413.8
|2100083365000269|EVEREST ENTERPRISES|Bill forwarded to another Engineer|Sagar Kumar Kushwaha|2|N|158212
|2100083365000259|EVEREST ENTERPRISES|Bill forwarded to another Engineer|Avanish Kumar|2|N|181568
|2100030287000337|SPEEDEX COURIER & CARGO|Bill forwarded to another Engineer|Avanish Kumar|2|N|10915
Jauljibi Total|||||||957108.8
UP55|2100028086000113|NAZARETH HOSPITAL|Bill returned by Finance|Akhand Pratap Singh|5||9000
|2100060926000395|Medics International|Soft copies verified by PPPFC|Utkarsh .|2||85814.24
|2100060926000394|Medics International|Soft copies verified by PPPFC|Utkarsh .|2||21066.2
UP55 Total|||||||115880.44
Shikohabad|2100104698000004|MS Neeshu Enterprises|Bill returned by Finance|Kunwar Kshemendra Kumar|11|N|78147
Shikohabad Total|||||||78147
Bareilly 765 KV|2100103344000005|SHYAM INDUS POWER SOLUTIONS PRIVATE|Bill accepted by Site Engineer|Vipin Kumar Gangwar|10|Y|1210279.98
|2100046675000063|MAA Vindhya Vasini|Soft copies verified by PPPFC|Hina Choudhary|5|N|8260
Bareilly 765 KV Total|||||||1218539.98
Lucknow 765 KV|2100014143002934|TRANSFORMERS & RECTIFIERS (INDIA|Bill parked by Site Engineer|Manish Khandelwal|18|N|4454761.09
|2100014143002936|TRANSFORMERS & RECTIFIERS (INDIA|Bill forwarded to another Engineer|Abhishek Kumar|18|N|2124000
|2100014143002935|TRANSFORMERS & RECTIFIERS (INDIA|Bill forwarded to another Engineer|Manish Khandelwal|18|N|-94770.66
|2100033696000042|B S BUILDERS|Bill forwarded to another Engineer|Vinay Kumar Rai|3|Y|423200.69
|2100011926000278|SUKRUT ELECTRIC CO. PVT. LTD.|Bill forwarded to another Engineer|Abhishek Kumar|5|N|105338
|2100049749000063|PINKCITY TECHNOLOGIES  PRIVATE LTD|Bill forwarded to another Engineer|Abhishek Kumar|7|Y|1151198.56
Lucknow 765 KV Total|||||||8163727.68
Aligarh|2100040035000021|SASHI COMMERCIAL CO.|Bill forwarded to another Engineer|#N/A|18|N|47200
|2200000041001108|New Northeast Electric Group Hig|Bill forwarded to another Engineer|Nitin Chauhan|11|N|10795128
|2100083365000248|EVEREST ENTERPRISES|Soft copies verified by PPPFC|Bhupal Singh Gaira|3|N|221284
Aligarh Total|||||||11063612
Garautha|2100014667002396|Toshiba T & D Systems (Ind) Pvt.|Bill forwarded to another Engineer|H S Chauhan|20|N|-1299318.84
|2100014667002397|Toshiba T & D Systems (Ind) Pvt.|Bill forwarded to another Engineer|H S Chauhan|20|N|2292493.33
|2100014667002424|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|2323526.1
|2100014667002423|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|350302.95
|2100014667002422|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|700605.9
|2100014667002419|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|245142.3
|2100014667002415|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|1516823.02
|2100014667002425|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|3416949.9
|2100014667002416|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|1595410
|2100014667002420|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|245142.3
|2100014667002418|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|1044326.43
|2100014667002417|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|26599.59
|2100014667002421|Toshiba T & D Systems (Ind) Pvt.|Soft copies verified by PPPFC|H S Chauhan|11|N|92649.45
Garautha Total|||||||12550652.43
Kanpur 765 KV|2100072404000358|TIKKAN LAL KHATRI  and  SONS|Bill forwarded to another Engineer|Pradeep Kr Verma|5|Y|203979
|2100062924002810|Hitachi Energy India Limited|Soft copies verified by PPPFC|Ajay Kumar|4|N|666792
Kanpur 765 KV Total|||||||870771
Ghiror|2100103342000013|KARUNA BHAGYASHRI VIJAY HARDAS SECU|Soft copies verified by PPPFC|Vishal Prabhakar|8|N|210764.16
|2100104698000002|MS Neeshu Enterprises|Bill forwarded to another Engineer|Aashish Kumar Mishra|13|N|45774.87
Ghiror Total|||||||256539.03
Mainpuri|2100103342000012|KARUNA BHAGYASHRI VIJAY HARDAS SECU|Bill accepted by Site Engineer|Anamika .|8|N|649732.32
|2100047124000462|SPINWELL|Bill accepted by Site Engineer|Gyan Singh Patel|12|N|39530
|2100085910001143|Shivhare Travels And Hospitality Pr|Bill forwarded to another Engineer|#N/A|6|N|78290.95
|2100072599000129|ARCHANA ASSOCIATES|Bill forwarded to another Engineer|Anamika .|6|Y|338654
|2100083282000108|SCALE INFRASTRUCTURE PVT LTD|Bill forwarded to another Engineer|Fasih Khan|4|N|1772948
|2100032462000092|Executive Engineer, EDD(R), Mainpur|Bill forwarded to another Engineer|Raushan Kumar|11|N|119257
|2100065318000141|VIJAY SINGH  and  COMPANY|Bill forwarded to another Engineer|Raushan Kumar|6|N|92665.02
|2100072599000126|ARCHANA ASSOCIATES|Bill forwarded to another Engineer|Binod Ram Azad|6|Y|306079
|2100072599000128|ARCHANA ASSOCIATES|Bill forwarded to another Engineer|Binod Ram Azad|6|Y|320244
|2100028552002862|GE Vernova T&D India Limited|Soft copies verified by PPPFC|Gyan Singh Patel|4|N|310458
|2100097851000342|GAUD ENTERPRISES|Bill forwarded to another Engineer|#N/A|6|Y|80447
|2100091472000064|SJ ENTERPRISES|Soft copies verified by PPPFC|Binod Ram Azad|3|N|76617
Mainpuri Total|||||||4184922.29
Chhatarpur|2100084272000026|NATHUVA PAL|Bill forwarded to another Engineer|Yogendra Kr Bajpai|3|N|8000
|2100041011000112|Dakshinanchal Vidyut Vitran Nigam|Bill accepted by Site Engineer|Yogendra Kr Bajpai|3|N|8404
|2100058992000044|RUBI MISHRA|Bill forwarded to another Engineer|Yogendra Kr Bajpai|3|N|63241
Chhatarpur Total|||||||79645
Grand Total|||||||178932851.68
```

**Verification checksum for Antigravity to self-test its ingestion/aggregation logic:** the Grand Total across all 174 individual bill rows above must equal **₹17,89,32,851.68**, and there must be exactly **26 substation groups**. If a build's aggregation logic does not reproduce this exact figure and count from the embedded dataset, the ingestion/parsing logic has a defect and must be corrected before proceeding.

---

# ALL KPIs

Build these as Streamlit KPI cards (see ALL STREAMLIT REQUIREMENTS for widget guidance) at the top of the page, in this order:

1. **Total Pending Value** = `SUM(Corrected BTS Amt.)` across all currently-filtered rows. Reference value at default filters: ₹17,89,32,851.68.
2. **Total Pending Bills** = `COUNT(DISTINCT BTS ID)` across currently-filtered rows. Reference value: 174.
3. **Substations Affected** = `COUNT(DISTINCT PG_SUBSTATION)` across currently-filtered rows. Reference value: 26.
4. **MSE-Flagged Value** = `SUM(Corrected BTS Amt.) WHERE MSE Status = "Y"`.
5. **MSE-Flagged Bill Count** = `COUNT WHERE MSE Status = "Y"`.
6. **Average Days Pending** = `AVG(Total Days)` across currently-filtered rows, 1 decimal place.
7. **Oldest Pending Bill** = `MAX(Total Days)`, displayed as "X days" with the corresponding BTS ID/vendor shown on hover/click; reference max in the embedded dataset is 21 days (MAMRAJ SINGH SOROUT, Kanpur).
8. **SLA Breaches** = `COUNT WHERE Total Days > SLA_Threshold_Days` (default threshold = 15 days, must be a configurable value, not hardcoded — see FILE STRUCTURE REQUIREMENTS for where this config lives).
9. **Data Issues Flagged** = `COUNT WHERE Bill Pending With = "#N/A (Unassigned)" OR Corrected BTS Amt. < 0 OR MSE Status is blank`. Reference count from embedded dataset: 4 unassigned-owner records, 2 negative-amount records, 3 blank-MSE records (UP55 substation) = 9 flaggable records (some may overlap conceptually but should be counted as distinct issue instances, not distinct bills, since a table row can carry more than one issue type).

Every KPI card must recompute live from whatever filter state is currently active — never precompute and hardcode a static number anywhere in the code beyond the reference/checksum values above (which exist purely for testing).

Each KPI card must be clickable: clicking applies the implied filter to the rest of the dashboard (e.g., clicking "MSE-Flagged Value" sets the MSE Status filter to "Y").

---

# ALL CALCULATIONS

1. **Total Days** = `Engineer Days + PGCIL Transit Engineer days + PGCIL Transit Finance days + Finance Days`. This has been verified against the source data to hold exactly. On ingestion, recompute this sum from the four components and compare it against the source-provided `Total Days`/`NO_DAYS` value; if they disagree for any row, log a data-quality warning for that row rather than silently trusting either value.

2. **BTS Status Code → Label** — a static lookup/mapping, not a formula (full table provided in DATA DICTIONARY). Must be embedded as a fixed reference table in code/config, since the source workbook does not include this mapping as its own sheet.

3. **Bill Pending With (employee name resolution)** — conceptually: `LOOKUP(Bill currently with [employee code], Employee Master.Employee) → Employee Master.Name`; if no match is found, the result must be stored as an explicit boolean/flag field (e.g., `owner_resolved = False`) alongside a display value of `"Unassigned / Data Issue"` — never store or display the literal source string `"#N/A"` verbatim as if it were a name.

4. **Substation Subtotal** = `SUM(Corrected BTS Amt.)` grouped by `PG_SUBSTATION`, recomputed live from the currently-filtered fact table — never hardcoded, never read from a static "Total" row in the source data (those source rows should be dropped at ingestion, as noted in DATA DICTIONARY §B).

5. **Grand Total** = `SUM(Corrected BTS Amt.)` across the entire currently-filtered fact table. This is a **net** figure — it includes the two known negative/reversal amounts without separating them out, matching how the source Summary sheet's own Grand Total already behaves. Do not silently exclude negative values from this sum; instead, surface them distinctly via the Data Quality Panel (see ALL TABLES).

6. **% of Grand Total (by substation)** = `Substation Subtotal ÷ Grand Total × 100`, recomputed live under current filters.

7. **Days Bucket** (derived categorical field for the aging histogram and as a filter) — bucket `Total Days` into: `0–5`, `6–10`, `11–15`, `16–20`, `20+`. Bucket boundaries must be defined in a single configurable location, not scattered inline, since the business may want to adjust them after seeing the live dashboard.

8. **SLA Breach Flag** (boolean derived field) = `Total Days > SLA_Threshold_Days` (default threshold = 15, configurable).

9. **Week-over-Week Delta** (only computed once ≥2 snapshots have been ingested) = `Current Snapshot Total Pending Value − Previous Snapshot Total Pending Value`, expressed as both an absolute ₹ amount and a percentage change. Compute this per-substation as well as overall, so the Trend panel can show which substations are improving vs. worsening.

10. **Data Quality Flags** (derived boolean fields, computed once at ingestion, then simply read/filtered downstream — never recomputed via string-matching in the UI layer): `owner_unassigned` (True if the employee lookup failed), `has_negative_amount` (True if `Corrected BTS Amt. < 0`), `mse_status_unspecified` (True if MSE Status is blank).

---

# ALL BUSINESS RULES

1. **Pending-bill inclusion rule:** a bill is "pending" (and therefore appears in the dashboard) if its BTS status code is NOT one of the closed/terminal codes 16, 17, 18, or 19 (see status code table). **Confirm this exact rule with the business/data owner before the first production release** — it is inferred from the data, not documented anywhere in the source file.

2. **MSE Status blank-handling rule:** a blank `MSE Status` must never be treated as equivalent to "N." It must be displayed and filterable as its own distinct state ("Unspecified"/"Unknown"). This matters because MSE status drives a statutory compliance KPI (MSME 45-day rule) — silently defaulting an unknown vendor to "non-MSE" could understate real compliance exposure.

3. **Unresolved employee lookup rule:** if `Bill currently with` does not match any record in the Employee Master, the bill must still be included in all totals and counts — it must NOT be dropped, hidden, or excluded from any KPI/chart/table. It must instead be flagged as `owner_unassigned = True` and displayed with the label "Unassigned / Data Issue," and it must increment the "Data Issues Flagged" KPI and appear in the Data Quality Panel.

4. **Negative amount rule:** a negative `Corrected BTS Amt.` (observed twice in the reference snapshot: –₹94,770.66 at Lucknow 765 KV and –₹12,99,318.84 at Garautha) represents a legitimate credit/debit reversal, not an error to be deleted or clipped to zero. It must remain in all sum totals (matching the source Summary sheet's own behavior) but must also be separately flagged and listed in the Data Quality Panel so finance users are aware these are netting against the gross pending figure.

5. **Single employee master rule:** the application must use only the Sheet2-equivalent employee master. The `emplist`-equivalent duplicate source (with its mislabeled 4th column) must never be ingested or referenced by the application.

6. **Duplicate/legacy sheet exclusion rule:** the empty `Sheet3`-equivalent and the `Details`-equivalent sheet (which duplicates Summary's row-level content with extra defect columns) are not part of the application's data ingestion — only the raw Sheet1-equivalent extract (optionally cross-validated against the embedded reference dataset in this document) should be ingested.

7. **Literal "null" text rule:** any field (e.g., Date of De-Registration) that may contain the literal text string `"null"` instead of a true empty value must be parsed and converted into an actual null/empty value at ingestion — never displayed as the text "null" in the UI.

8. **Trailing punctuation/whitespace rule:** employee names occasionally contain trailing periods or inconsistent spacing (e.g., "Sulender .", "Anamika ."). Normalize/trim these at ingestion so that filtering, grouping, and search behave consistently.

9. **Data currency/net rule:** the dashboard's headline "Total Pending Value" is always a **net** figure (includes negative reversal amounts). This must be clearly labeled in the UI (e.g., a small "(net)" annotation or tooltip on the KPI card) so users don't mistake it for a strictly gross/positive-only sum.

10. **Snapshot immutability rule:** once a weekly snapshot has been ingested and stored, it must not be edited in place. Any correction to a previously ingested snapshot must be modeled as a new note/adjustment record, not an in-place data mutation, in order to preserve the integrity of week-over-week trend calculations.

---

# ALL FILTERS

Implement as Streamlit sidebar widgets (`st.sidebar`), all operating on the same shared, currently-active filter state:

1. **Substation (PG_SUBSTATION)** — multi-select; all 26 values selected by default.
2. **BTS Status** — multi-select of the 13 pending-eligible status labels; all selected by default.
3. **MSE Status** — segmented control/radio: All / Y / N / Unspecified; "All" by default.
4. **Bill Pending With (Employee)** — searchable multi-select (740 possible employees; must use a searchable/typeahead widget, not a plain dropdown, given the volume).
5. **Total Days Range** — dual-handle slider spanning the observed min/max (0 to at least 21 in the reference data, but should dynamically span whatever the current data's actual min/max is).
6. **Amount Range** — dual-handle slider on `Corrected BTS Amt.`; because values span from roughly ₹1,472 to over ₹8.7 crore (and include negative reversal values), use a **log-scale-aware** slider or provide preset bucket options (e.g., "Under ₹1L", "₹1L–₹10L", "₹10L–₹1Cr", "Over ₹1Cr") rather than a plain linear slider, which would be unusable across such a wide range.
7. **Snapshot/Report Date** — dropdown of available ingested snapshots; only rendered once more than one snapshot exists; defaults to the latest.
8. **Data Quality Toggle** — a simple checkbox: "Show only flagged records" (filters to any row where `owner_unassigned`, `has_negative_amount`, or `mse_status_unspecified` is True).

**Filter behavior rules:**
- All filter categories combine with AND logic; within a multi-select category, selected values combine with OR logic.
- Display a persistent "Active Filters" summary directly beneath the page title, listing every non-default filter as a removable chip/tag, plus a single "Clear All Filters" action.
- Filter state should be reflected in the Streamlit app's query parameters (`st.query_params` or equivalent) so a filtered view is bookmarkable/shareable via URL.
- Filter option labels should show live counts reflecting the current combination of all *other* active filters (standard faceted-search behavior) wherever Streamlit's widget capabilities reasonably allow it.

---

# ALL TABLES

1. **Substation Summary Table** — Substation | Bill Count | Total Value (₹) | % of Grand Total | Avg Days Pending | Oldest Bill (days). Default sort: Total Value descending. Row click filters the whole dashboard to that substation. A visually distinct Grand Total row pinned at the bottom.

2. **Status Breakdown Table** — BTS Status | Count | Value (₹) | Avg Days in Status. Default sort: Count descending. Offered as a toggle alternative to the Status Breakdown chart.

3. **Employee/Owner Leaderboard Table** — Employee Name | Designation | Substation | Bill Count | Total Value | Oldest Bill (days). Top 10 shown by default with a "View all" expander. Row click filters to that employee.

4. **Detailed Bill Register (core data grid)** — the primary operational table, built with Streamlit's dataframe/data-editor display capability:
   - Default visible columns: PG_SUBSTATION, BTS ID, Vendor Name, BTS Status, Bill Pending With, Total Days, MSE Status, Corrected BTS Amt.
   - Additional columns available via a column-visibility control but hidden by default: Industry, GSTIN, PO Text, Engineer Days, stage-wise transit/finance day splits, Bill Type, Document Date.
   - Must support: sorting by any column, a free-text search box (matches against Vendor Name / BTS ID / Employee Name), pagination or scrollable virtualization for the ~174+ row dataset, and a row-click action that opens a **Bill Detail panel** (implemented as a Streamlit expander, modal-like container, or a dedicated detail section) showing every raw field for that BTS ID.
   - Negative-amount rows and unassigned-owner rows must be visually distinguished (see ALL CONDITIONAL FORMATTING).

5. **Data Quality Panel Table** — BTS ID | Issue Type ("Unassigned Owner" / "Negative Amount" / "Unspecified MSE Status") | Substation | Value. Linked from the "Data Issues Flagged" KPI card.

---

# ALL CHARTS

All charts must be built with **Plotly** (see ALL PLOTLY REQUIREMENTS for library/config specifics) and rendered via Streamlit's Plotly chart display capability.

1. **Pending Value by Substation** — horizontal bar chart, sorted descending, showing the top substations by value (with a combined "Others" bucket if there are more than a reasonable display count); clicking a bar filters the dashboard to that substation.
2. **MSE vs Non-MSE Value Split** — donut chart, segments for Y / N / Unspecified; clicking a segment filters to that MSE status.
3. **Status Breakdown by Substation** — stacked horizontal bar chart, substations on the y-axis, status categories as stacked segments, values as counts; clicking a segment filters to that substation + status combination.
4. **Top 10 Oldest Pending Bills** — horizontal bar chart, bars labeled by vendor name (with BTS ID in the hover tooltip), values = Total Days; clicking a bar opens that bill's detail panel.
5. **Top 10 Employees by Pending Value** — horizontal bar chart; clicking a bar filters to that employee.
6. **Days Pending Distribution** — histogram using the Days Bucket categories (0–5, 6–10, 11–15, 16–20, 20+); clicking a bucket filters the Bill Register to that range.
7. **Pending Value Trend** — line chart, one point per ingested snapshot date, only rendered once at least 2 snapshots exist; hover tooltip shows the exact value and the delta vs. the prior snapshot.

**General chart rules:**
- Every chart must respond to the shared, currently-active filter state — selecting any sidebar filter updates every chart on the page.
- All currency axis labels and tooltips must use Indian numbering (Lakh/Crore grouping, e.g., ₹1,78,93,285.68), never Western thousands/millions grouping.
- Every chart must offer a "View as table" toggle as an accessible alternative to the visual.
- Every chart must show a clear, friendly "No data for the current filters" state (with a "Clear Filters" action) rather than rendering an empty/broken chart when a filter combination yields zero rows.

---

# ALL USER INTERACTIONS

1. **Cross-filtering:** clicking any chart segment, table row, or KPI card updates the shared filter state, which in turn updates every other chart/table/KPI on the page.
2. **Drill-through:** clicking a BTS ID anywhere opens a Bill Detail panel showing every raw field for that record, without navigating to a separate page.
3. **Column sort:** every table's column headers are clickable to toggle ascending/descending sort.
4. **Search:** a free-text search box on the Bill Register filters instantly across Vendor Name / BTS ID / Employee Name (client-side filtering is appropriate given the current dataset scale of a few hundred rows).
5. **Hover tooltips:** every chart data point and KPI card shows an informative tooltip with the exact value and, where relevant, the underlying record count or formula basis.
6. **Column visibility toggle:** users can show/hide optional Bill Register columns; this preference should persist for the duration of the browser session (Streamlit session state), not necessarily across sessions/users.
7. **Reset/Clear All:** a single control clears all active filters and returns every component to its default state.
8. **Keyboard operability:** all interactive controls (filters, sort headers, buttons) must be reachable and operable via keyboard, consistent with standard web accessibility expectations.

---

# ALL CONDITIONAL FORMATTING

1. **Total Days column (Bill Register and any table showing it):** color-code as Green (0–5 days), Amber (6–15 days), Red (>15 days) — align the exact breakpoints to whatever SLA threshold is configured (default 15).
2. **MSE Status = "Y" rows:** highlighted distinctly (e.g., light amber background or a small badge/icon) since these carry statutory interest-penalty risk if delayed.
3. **Negative `Corrected BTS Amt.` values:** highlighted in red with a warning icon; never displayed as if they were ordinary positive pending amounts.
4. **`Bill Pending With` = "Unassigned / Data Issue":** highlighted in gray/red with a warning icon.
5. **Substation Total rows** (in the Substation Summary Table): bold text with a top border; apply a heat-map-style color scale across the Total Value column so the largest-exposure substations are immediately visually obvious (e.g., Kanpur's ₹8.76 Cr should visually stand out against smaller substations).
6. **Data-bar / mini heat-map** on the "Value" column within the Bill Register, to visually rank individual bill sizes at a glance.
7. **Color independence rule:** every conditional-formatting signal above must be paired with a non-color cue (icon, label, or bold/border styling) — color must never be the only signal, for accessibility reasons (see also the earlier Dashboard Specification's accessibility section).

---

# ALL EXPORT FEATURES

Implement using Streamlit's file-download capability:

1. **Full Bill Register export** — Excel (.xlsx) and CSV, respecting whatever filters are currently active.
2. **Substation Summary export** — Excel (.xlsx), respecting current filters; should mirror the structure of the original manual Summary sheet for user familiarity.
3. **Chart image export** — PNG, for any individual chart (Plotly natively supports this).
4. **Full dashboard snapshot export** — PDF capturing the current view (KPIs + charts + tables as currently filtered); must stamp the report/snapshot date and a plain-text summary of active filters at the top of the export.
5. **Data Quality Issues export** — CSV of flagged records only, intended to be handed to IT/the data owner for correction.

**Export rules:**
- Every exported file must clearly indicate the snapshot/report date and the active filter criteria at the time of export (as a header row, sheet, or cover page) so an exported file is never mistaken for "live" or unfiltered data.
- Currency formatting in exports must match the UI convention (Indian grouping, 2 decimals).
- Export actions must not block the rest of the UI; show a spinner/progress indicator on the export control and a completion confirmation once the file is ready.

---

# ALL PERFORMANCE REQUIREMENTS

| Requirement | Target |
|---|---|
| Initial page load (KPI cards visible) | Under 1.5 seconds on a standard office network connection |
| Full page load (all charts + first view of the Bill Register) | Under 3 seconds |
| Filter-change response time | Under 500ms perceived update, appropriate given the current dataset scale (a few hundred rows) |
| Bill Register scrolling/pagination | No visible lag; use pagination or a virtualized/paginated display rather than rendering all rows unbounded, to future-proof against dataset growth |
| Export generation | Under 5 seconds for current scale; show a progress indicator if it runs longer |
| Historical data growth | The data storage and aggregation approach must remain performant as weekly snapshots accumulate over multiple years — this is the primary long-term scaling risk given how small the current single-snapshot dataset is |
| Concurrent users | Must comfortably support the expected internal user base (regional finance and engineering staff — likely a few dozen concurrent users at most) without degradation |

**Implementation guidance specific to Streamlit:** rely on Streamlit's caching decorators (see ALL CACHING REQUIREMENTS) aggressively for data loading and aggregation, since Streamlit re-runs the entire script on every user interaction by default — without caching, every filter click would trigger a full re-read and re-parse of the source file, which would fail the above performance targets outright.

---

# ALL ERROR HANDLING

| Scenario | Required Behavior |
|---|---|
| Source file fails to ingest (missing expected sheet/columns, corrupted file, unreadable format) | The application must continue displaying the **last successfully ingested snapshot**, with a visible banner stating that the latest refresh failed and showing the date of the data currently being displayed. Never crash to a blank/broken page. |
| A required employee lookup fails | Handled per the "unresolved employee lookup rule" in ALL BUSINESS RULES — never crash, never silently drop the record. |
| A filter combination yields zero results | Show a clear "No bills match the current filters" message with a one-click action to clear filters — never an unexplained blank chart/table. |
| Unexpected/corrupted values (e.g., a non-numeric value in an amount field, an unparseable date) | Log the offending row/field as a data-quality warning, exclude only that specific malformed value from numeric calculations (not the entire row from the dataset) where feasible, and surface a count of "N records had data-quality warnings" somewhere visible to an administrator/power user. |
| Export generation failure | Show an inline error message with a retry option; do not fail silently. |
| Unrecognized BTS status code (not in the known 14-code mapping table) | Do not assume pending or closed by default — flag the record distinctly (e.g., "Unrecognized Status") and surface it in the Data Quality Panel rather than silently including or excluding it from the pending-bills filter. |
| Malformed/negative amount values | Never suppress or zero these out — handled per the "negative amount rule" in ALL BUSINESS RULES. |

**General principle:** fail loudly and informatively to an administrator/data owner (via logs or an admin-visible diagnostics panel), but fail gracefully and transparently to the end user — the end user should never see a raw stack trace, a blank white screen, or silently incorrect numbers.

---

# ALL RESPONSIVE DESIGN REQUIREMENTS

Streamlit's layout system (columns, containers, sidebar) has real constraints compared to a fully custom responsive web app; design within those constraints as follows:

- **Desktop/wide layout (primary target):** use Streamlit's wide page layout mode, with the filter controls in the sidebar (always visible) and the main content organized into a logical vertical sequence of sections (KPIs → Substation Overview → Status/Compliance → Aging/Ownership → Bill Register → Trend), using `st.columns` to place related charts/tables side by side where there is enough horizontal room (e.g., pairing the Substation bar chart with the Substation Summary table).
- **Narrower viewports/tablet:** Streamlit will naturally collapse multi-column layouts to a stacked single-column arrangement on narrower screens — design each section so it remains coherent and readable when this happens (i.e., do not rely on a fixed number of side-by-side columns always being available; test that each paired chart+table section still makes sense stacked vertically).
- **Mobile:** Streamlit's default sidebar behavior already collapses into a top expandable menu on small screens — rely on this built-in behavior rather than building a custom mobile navigation pattern. For the Bill Register specifically, ensure the default visible column set (per ALL TABLES) is narrow enough to remain legible without excessive horizontal scrolling on a small screen; consider that Streamlit's dataframe widget supports internal horizontal scrolling, which is an acceptable pattern here (unlike a fully custom app, we are not expected to reinvent a card-based mobile table layout within Streamlit's component model).
- **Touch targets:** ensure buttons, checkboxes, and other controls remain comfortably tappable — this is largely handled by Streamlit's default component sizing, but avoid cramming multiple small custom controls into a single row that would be hard to tap accurately on a touchscreen.
- **No essential functionality should be hidden or unreachable at any viewport size** — if a component must be simplified or reduced (e.g., showing top-5 instead of top-10 bars) on a smaller viewport, that simplification should be a deliberate, tested design choice, not an accidental layout break.

---

# ALL STREAMLIT REQUIREMENTS

1. **Page configuration:** set a wide layout, an appropriate page title (e.g., "PGCIL NR03 — Pending BTS Dashboard"), and a favicon/icon consistent with the organization if available.
2. **KPI cards:** implement using Streamlit's built-in metric-display widget, arranged across multiple columns for a horizontal card-row effect; use the widget's built-in delta/trend indicator capability to show the week-over-week change once historical data exists.
3. **Sidebar:** use Streamlit's sidebar container for all filter widgets (multi-select, radio/segmented control, sliders, searchable select, date picker, checkbox) as detailed in ALL FILTERS.
4. **Layout:** use Streamlit's column and container primitives to build the section-by-section vertical layout described in WORKBOOK STRUCTURE/DATA MODEL sections above and in the earlier Dashboard Specification Document; use expanders for the Bill Detail panel and the Data Quality Panel so they don't clutter the main view until opened.
5. **Data display:** use Streamlit's interactive dataframe display widget (supporting built-in sorting, column configuration, and reasonably-sized pagination/virtualized scrolling) for the Substation Summary, Status Breakdown, Employee Leaderboard, and Bill Register tables.
6. **State management:** use Streamlit's session state mechanism to hold the shared filter state, any user column-visibility preferences, and the currently "opened" bill (for the detail drawer/panel), so that interactions across reruns behave consistently rather than resetting unexpectedly.
7. **Query parameters:** use Streamlit's URL query parameter support to reflect the active filter state, enabling bookmarkable/shareable filtered views.
8. **File upload / ingestion trigger:** provide a file upload widget (or a scheduled/background ingestion mechanism — see ALL WEEKLY UPDATE REQUIREMENTS) for the data owner to supply each new weekly snapshot file; validate its structure immediately upon upload and give clear success/failure feedback within the Streamlit UI itself.
9. **Downloads:** use Streamlit's download-button capability for every export type described in ALL EXPORT FEATURES.
10. **Loading indicators:** use Streamlit's built-in spinner/status context for any operation that takes a perceptible amount of time (ingestion, export generation, large aggregation), consistent with ALL LOADING BEHAVIOR guidance below.
11. **Theming:** configure Streamlit's theming (via its config file) to apply the color palette and typography described in the earlier Dashboard Specification Document (deep blue primary, slate secondary, green/amber/red status colors, off-white background), rather than leaving the default Streamlit theme in place.
12. **Avoid unnecessary custom component/JavaScript injection** unless a specific requirement (e.g., a particular interaction pattern) genuinely cannot be achieved with Streamlit's native widget set — prefer native Streamlit components for maintainability, given this is meant to be an internally maintainable PSU tool rather than a heavily bespoke frontend build.

---

# ALL PLOTLY REQUIREMENTS

1. Use Plotly (via its Python graphing interface) for every chart listed in ALL CHARTS, rendered inside Streamlit via its Plotly chart display widget.
2. **Chart types required:** horizontal bar (Substation Value, Oldest Bills, Employee Leaderboard), donut/pie (MSE Split), stacked horizontal bar (Status Breakdown by Substation), histogram (Days Distribution), and line chart (Trend panel).
3. **Currency formatting on axes and hover tooltips:** must use Indian numbering conventions (Lakh/Crore grouping with the ₹ symbol) — configure custom tick/hover formatting rather than relying on Plotly's default Western number formatting.
4. **Interactivity:** enable Plotly's built-in click-event capture so that clicking a bar/segment can feed back into the shared Streamlit filter state (this is the mechanism underlying the cross-filtering interaction requirement); ensure hover tooltips are enabled and informative on every chart (showing exact values, not just visually estimated bar lengths).
5. **Color usage:** apply the color palette defined for the dashboard (deep blue primary series, slate gray secondary, and the specific green/amber/red semantic colors for SLA/status-related visual elements) consistently across all charts, and use a colorblind-safe categorical palette for any multi-category chart (e.g., Status Breakdown) that isn't using the reserved red/amber/green semantic scheme.
6. **Empty-state handling:** every chart-building function must gracefully handle a zero-row filtered input by returning/rendering a clear "No data for current filters" placeholder rather than raising an exception or rendering a blank/broken chart.
7. **Export:** rely on Plotly's native PNG image export capability for the "chart image export" feature in ALL EXPORT FEATURES.
8. **Accessibility:** provide the "View as table" alternative described in ALL CHARTS for every chart, since complex interactive charts are inherently difficult to expose meaningfully to screen readers; treat this table view as the primary accessible-data-access path rather than attempting extensive ARIA-labeling of the chart canvas itself.
9. **Performance:** avoid re-creating/re-rendering every chart from scratch on every single Streamlit rerun if the underlying filtered data hasn't changed — pair Plotly chart generation with the caching strategy described in ALL CACHING REQUIREMENTS wherever the chart-building step itself is non-trivial to compute.

---

# ALL CACHING REQUIREMENTS

Because Streamlit re-executes its script top-to-bottom on every user interaction by default, caching is essential to meet the performance targets in ALL PERFORMANCE REQUIREMENTS.

1. **Raw data ingestion/parsing** (reading the uploaded/scheduled source file and producing the cleaned fact table) must be cached using Streamlit's data-caching mechanism, keyed on the source file's identity/content (e.g., its filename + modification time, or a content hash) so that re-parsing only happens when a genuinely new snapshot is ingested — not on every filter click.
2. **Employee Master lookup table** should be loaded and cached once per snapshot ingestion (or once globally if it does not change weekly), not re-read on every interaction.
3. **Aggregations** (substation subtotals, status breakdowns, employee leaderboards, days-bucket histograms) should be cached functions parameterized by the current filter state, so that returning to a previously-seen filter combination within the same session can reuse a cached result rather than recomputing.
4. **Historical/trend data** (the time series across multiple ingested snapshots) should be cached separately from the "current snapshot" working data, since it is accessed far less frequently (only when the Trend panel is viewed) and can be comparatively larger over time.
5. **Cache invalidation rule:** caches tied to a specific snapshot must be invalidated/replaced only when a new snapshot is successfully ingested (per the weekly refresh cycle) — never invalidated on ordinary user filter interactions, and never allowed to silently serve stale data across two different snapshot dates without the UI clearly indicating which snapshot is currently being viewed.
6. **Do not cache** user-specific transient state (current filter selections, which row's detail panel is open, column-visibility preferences) using the data-caching mechanism — that belongs in Streamlit's session state instead, as described in ALL STREAMLIT REQUIREMENTS.
7. **Cache sizing:** since the current dataset is small (hundreds of rows per snapshot), aggressive in-memory caching is appropriate now; as historical snapshots accumulate over months/years, monitor memory usage and consider evicting or archiving older snapshot-level caches if the process's memory footprint becomes a concern.

---

# ALL FILE STRUCTURE REQUIREMENTS

A suggested project layout (illustrative, no code included):

```
bts-pending-dashboard/
├── app/
│   ├── main_app_entrypoint          # the primary Streamlit script that assembles the full page
│   ├── sections/
│   │   ├── kpi_section              # KPI card row logic
│   │   ├── substation_section       # Substation bar chart + summary table
│   │   ├── status_compliance_section# Status breakdown + MSE donut
│   │   ├── aging_ownership_section  # Oldest bills, employee leaderboard, days histogram
│   │   ├── bill_register_section    # Data grid + detail panel
│   │   ├── trend_section            # Trend line chart (conditional on ≥2 snapshots)
│   │   └── data_quality_section     # Data Quality Panel
│   ├── components/
│   │   ├── filter_sidebar           # All filter widget definitions
│   │   ├── charts/                  # One module per Plotly chart-building function
│   │   ├── tables/                  # One module per table-building function
│   │   └── export/                  # Excel/CSV/PDF/PNG export helpers
│   ├── data/
│   │   ├── ingestion/               # File reading, structural validation, cleansing rules
│   │   ├── business_rules/          # Pending-filter logic, status code mapping, MSE/owner/negative-amount flagging — each rule isolated and named per ALL BUSINESS RULES
│   │   ├── calculations/            # Total Days recomputation, bucket/SLA-flag derivation, aggregation functions
│   │   └── historical_store/        # Snapshot append/read logic for trend analysis
│   ├── config/
│   │   ├── sla_threshold_config     # The configurable SLA-breach day threshold (default 15)
│   │   ├── days_bucket_config       # The configurable aging bucket boundaries
│   │   ├── theme_config             # Color palette, typography tokens (aligned to Streamlit's theming config)
│   │   └── status_code_mapping      # The static 14-code BTS status lookup table
│   └── state/
│       └── filter_state             # Shared filter-state definition used across every component
├── docs/
│   ├── business_analysis_report.md
│   ├── dashboard_specification_document.md
│   ├── data_dictionary.md
│   └── antigravity_implementation_document.md   # this document
└── tests/
    ├── test_ingestion_against_reference_dataset  # validates the embedded reference dataset in this document reproduces the ₹17,89,32,851.68 / 174-bill / 26-substation checksum
    ├── test_business_rules                       # validates pending-filter logic, MSE blank handling, negative-amount flagging, owner-lookup flagging
    └── test_calculations                         # validates Total Days recomputation, bucket assignment, SLA flag logic
```

**Structural principles:**
- Keep **ingestion**, **business rules/cleansing**, **calculations/aggregation**, and **presentation (Streamlit UI)** in clearly separated modules — this is what allows the SLA threshold, aging buckets, and pending-status filter definition to be adjusted later without touching UI code.
- Every configurable business assumption called out elsewhere in this document (SLA threshold, aging bucket boundaries, the exact "pending" status-code filter) must live in the `config/` area, not hardcoded inline in UI or aggregation code.
- The `tests/` directory should specifically validate against the embedded reference dataset in this document (DATA DICTIONARY §D), since that is the only ground-truth data Antigravity has access to without the original Excel file.

---

# ALL WEEKLY UPDATE REQUIREMENTS

1. **Expected cadence:** a new source file is expected roughly weekly, following the naming pattern `Pending_BTS__DD_MM_YYYY.xls` (the reference file used to build this specification was dated 25.05.2026).
2. **Ingestion trigger:** support both (a) a manual upload path within the Streamlit app (a file uploader widget that a data owner uses to supply the new weekly file) and (b) the possibility of a scheduled/automated ingestion job if the file is later delivered via a shared folder or similar mechanism — build the ingestion logic as a standalone function/module (per ALL FILE STRUCTURE REQUIREMENTS) so it can be invoked either way without duplicating logic.
3. **Validation before ingestion is accepted:** confirm the expected sheet/column structure is present (per DATA DICTIONARY) before treating a new file as valid; if validation fails, reject the new file, keep serving the last known-good snapshot, and clearly report the validation failure (per ALL ERROR HANDLING).
4. **Cleansing applied on every ingestion:** normalize blank MSE flags (never default to "N"), flag rather than exclude "#N/A"/unresolved employee owners, flag rather than clip negative amounts, parse literal "null" text into true nulls, and trim/normalize employee name whitespace/punctuation — every rule from ALL BUSINESS RULES must run identically on every weekly ingestion, not just the first one.
5. **Append, never overwrite:** each successfully validated and cleansed snapshot must be appended to the historical data store, tagged with its Report Date, rather than overwriting the "current" dataset in place — this is what makes the Trend panel and week-over-week KPI deltas possible.
6. **Post-ingestion state update:** once a new snapshot is successfully ingested, the dashboard's "current/latest" view must automatically point to it, and any cached aggregates tied to the previous snapshot must be invalidated/refreshed (per ALL CACHING REQUIREMENTS).
7. **User-facing confirmation:** after a successful weekly ingestion, clearly display the new snapshot's date, its headline Total Pending Value, and (once history exists) the week-over-week delta, directly in the Streamlit app so the person performing the upload gets immediate confirmation the refresh worked correctly.
8. **Retention:** retain all historical snapshots indefinitely (or per whatever data-retention policy the organization specifies) — a single overwritten "latest" dataset would permanently destroy the ability to do trend analysis, which is an explicit business objective of this project.
9. **Manual re-check option:** provide a simple control for a user to manually confirm/re-trigger ingestion if a new file arrives off the expected weekly cycle, rather than requiring them to wait for any scheduled automation.

---

*End of Implementation Document for Antigravity. This document, together with the Business Analysis Report, the Dashboard Specification Document, and the Data Dictionary already produced for this project, constitutes the complete requirements package. No access to the original Excel workbook should be necessary to complete this build — every column, value, business rule, and reference dataset needed has been embedded above.*
