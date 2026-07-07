# Business Analysis Report
## Pending BTS (Bill Tracking System) — Status as on 25.05.2026
### Prepared for: Dashboard Development Team
### Source File: `Pending_BTS__25_05_2026.xls` (Power Grid Corporation of India Ltd. — SAP-sourced report, Northern Region NR03)

---

## 1. Executive Summary

This workbook is a SAP-generated **Bill Tracking System (BTS) aging report** for pending vendor payment bills in PGCIL's Northern Region (NR03). It tracks every stage of a vendor's bill from raising a Purchase Order to final payment, measuring how long each bill sits with each stakeholder (Site Engineer, Regional Engineer, Finance) and highlighting bills that have breached processing timelines — an area of direct relevance to the **MSME Development Act, 2006** (which mandates 45-day payment to Micro/Small Enterprises, or MSE, vendors, beyond which penal interest accrues).

The workbook has **6 worksheets**, of which:
- **Sheet1** and **Details** are raw/detailed transactional extracts from SAP.
- **Summary** is a manually curated pivot-style rollup (this is the dashboard's primary data source).
- **Sheet2** and **emplist** are HR/employee master lists used to resolve employee names.
- **Sheet3** is empty (0 rows) — likely a placeholder or deleted working sheet.

**Total pending bill value tracked in Summary: ₹17,89,32,851.68 (~₹17.89 crore)** across **26 substations/locations** and **~174 individual pending bills**.

---

## 2. Worksheet-by-Worksheet Analysis

### 2.1 Sheet1 — "Master Transaction Extract" (437 rows × 48 columns)

**Purpose:** This is the full, unfiltered SAP export of all BTS (Bill Tracking) records — including bills that are still pending AND bills that have already completed processing (e.g., "Document posted"). It is the richest and most granular sheet in the workbook and appears to be the source system-of-record from which both `Details` and `Summary` are derived/filtered.

**Key Columns and Data Types:**

| Column | Data Type | Business Meaning |
|---|---|---|
| BTS ID | Text (numeric string, 16-digit) | Unique identifier for each bill tracking record |
| Report Date | Date (serial) | The date this SAP report snapshot was generated |
| REGION | Text (categorical, single value "NR03") | Regional business unit code — Northern Region here |
| Vendor | Text/Numeric code | Vendor account code in SAP |
| Name 1 | Text | Vendor/supplier company name |
| MSE Status | Text (Y/N flag) | Whether vendor is a registered Micro/Small Enterprise (MSME Act relevance) |
| Industry / Industry Key | Text | Vendor's industry classification |
| Purchasing Document | Text/numeric | PO number |
| Purchasing Doc. Type | Text (ZSUN, ZNB, ZRCO, etc.) | SAP PO document type/category |
| Document Date | Date (serial) | Date the PO/document was created |
| PG_SUBSTATION | Text (categorical) | The substation/site location responsible for the bill — **key dimension for grouping** |
| Acknowledgment Date | Date (serial) | Date bill was acknowledged/received into workflow |
| NO_DAYS | Numeric | Days elapsed (appears to equal Total Days) |
| Amt.-INR < 45 days | Currency (numeric) | Bill amount if aged under 45 days |
| Amt.-INR 45 to 90 days | Currency (numeric) | Bill amount if aged 45–90 days |
| Amt.-INR > 90 days | Currency (numeric) | Bill amount if aged over 90 days |
| New BTS Status | Text (numeric code, e.g. "18","60","73") | Internal SAP status code mapped to `BTS current Status` |
| Pending Reason | Text | Free-text/blank reason for delay |
| Bill marked by Vendor to / Bill currently with | Text | Employee code the bill is currently assigned to |
| PO Currency / Amt. PO Currency / Ex. Rate / PO Amt. in INR | Currency/Numeric | Original PO currency details and INR conversion |
| BTS current Status | Text (categorical, 12 values) | Human-readable current workflow stage (see §2.1.1) |
| PO_TEXT | Text | PO description/narrative |
| BTS Amt. by Vendor | Currency | Amount as submitted by vendor |
| Corrected BTS Amt. | Currency | Amount after internal correction/verification — **the amount used in Summary** |
| Total Days | Numeric | Total days pending = Engineer Days + PGCIL Transit (Engineer) + PGCIL Transit (Finance) + Finance Days |
| Engineer Days / PGCIL Transit Engineer days / PGCIL Transit Finance days / Finance Days | Numeric | Stage-wise day breakdown — **critical for bottleneck/SLA analysis** |
| PAID_AMT | Currency | Amount actually paid (0 if unpaid/pending) |
| DOCUMENT | Text | Document reference (mostly blank) |
| BTS status as on rundate (×2, duplicate header) | Text | Status snapshot as of the report run date |
| Bill Type | Text (categorical: TR_OPEX, TR_CAPEX, CONS_OPEX, CONS_CAPEX, TEL_OPEX) | Budget/accounting classification |
| Ven. Amt. / Ven. Amt. INR | Currency | Vendor-side amount and INR equivalent |
| Company Code | Text (e.g. "1101") | SAP company code |
| GSTIN | Text | Vendor's GST registration number |
| STATUS | Text (ACT/CNL/blank) | Vendor master status — Active/Cancelled |
| Date of Registration / De-Registration | Date | Vendor master validity dates |
| GeM PO | Text | Flag/reference if procured via Government e-Marketplace |
| Bill Pending with | Text (employee name) | **Human-readable name of the current bill owner** — resolved from `Bill currently with` employee code, likely via VLOOKUP against `emplist`/`Sheet2` |

**Relationships:**
- `Bill Pending with` (name) ↔ `Bill currently with` (employee code) ↔ `Sheet2`/`emplist` (Employee master) — a lookup relationship.
- `PG_SUBSTATION` is the grouping key used in `Summary`.
- `Corrected BTS Amt.` is the amount field carried into `Summary`.
- Row count (437) > `Details` (175) confirms Sheet1 includes both closed/paid and open/pending bills, while `Details`/`Summary` are a **filtered subset of pending-only bills**.

**Business Meaning:** This is the complete audit trail of the bill lifecycle from PO raised → engineer verification → finance processing → payment, with full financial, vendor, and compliance (MSME, GST) attributes.

---

### 2.2 Summary Sheet (204 rows × 8 columns) — **PRIMARY DASHBOARD SOURCE**

Covered in full detail in Section 3.

---

### 2.3 Sheet2 — "Employee Master (Designation)" (740 rows × 9 columns)

**Purpose:** HR master list of all PGCIL NR03 employees, used as a lookup table to resolve employee codes to names/designations throughout the workbook.

**Columns:**
| Column | Data Type | Meaning |
|---|---|---|
| S.No. | Numeric | Row sequence |
| Name | Text | Employee full name |
| Employee | Numeric (code, e.g. 60000085) | Unique employee ID — **join key** to `Bill currently with` in Sheet1 |
| Designation | Text (e.g. "Dy Mgr (HR)", "Tech Gr-I") | Job title |
| Level | Text (e.g. "E4", "W7") | Grade/pay level |
| Department | Text | Department/section name |
| Regi | Text ("NR03") | Region code |
| Location | Text | Posting location (substation/RHQ) |
| Blood Gp | Text | Blood group (HR welfare data, not relevant to BTS analytics) |

**Relationship:** Joins to Sheet1/Details via `Employee` code = `Bill currently with`/`Bill marked by Vendor to`. Also links to `PG_SUBSTATION` via `Location`.

**Business Meaning:** Provides organizational context — designation and grade of the person currently holding up a bill, useful for escalation and accountability reporting (e.g., "how many pending bills sit with E7-and-above officers").

---

### 2.4 Sheet4 — "emplist" (743 rows × 9 columns)

**Purpose:** Near-duplicate of Sheet2 (743 vs 740 rows — 3 additional records), but the 4th column is labeled "Name" again (repeating employee name) instead of "Designation," suggesting this is either an older/alternate version of the employee master or was used for a different lookup purpose (e.g., a simple ID→Name mapping without designation).

**Business Meaning:** Redundant reference data. For a clean dashboard data model, only **one** authoritative employee master should be used — recommend Sheet2 (has Designation, richer) unless `emplist`'s extra 3 records are needed for completeness. This duplication should be flagged as a **data quality/governance item**.

---

### 2.5 Sheet3 (0 rows × 0 columns)

**Purpose:** Empty sheet — no data, no headers. Likely a leftover/blank tab from workbook creation or a deleted working area. No dashboard relevance; can be ignored or removed.

---

### 2.6 Details Sheet (175 rows × 50 columns)

**Purpose:** This is the **detailed, row-level backing data behind the Summary pivot** — i.e., the exact same ~174 pending bills that appear in Summary, but with all 50 raw SAP columns (same structure as Sheet1) rather than the 8 summarized columns. This sheet is the direct source Summary was built from (via PivotTable or manual grouping).

**Columns:** Identical structure to Sheet1 (48 core columns) plus 2 extra "Employee Name" columns at the end (likely VLOOKUP results resolving `Bill Pending with` codes to names, done twice/redundantly), and a duplicate header quirk in column 39 where the header cell mistakenly shows a BTS ID value ("2100051471000007") instead of a proper column name — **this is a data quality defect** (the actual field is "Ven. Amt. INR" based on position matching Sheet1).

**Relationship to Summary:** Every unique combination of `PG_SUBSTATION`, `BTS ID`, `Name 1`, `BTS status as on rundate`, `Bill Pending with`, `Total Days`, `MSE Status`, and `Corrected BTS Amt.` in Details maps 1:1 to a data row in Summary. Details is the **fact table**; Summary is the **grouped/aggregated report** built on top of it.

**Business Meaning:** Provides full underlying detail (GSTIN, PO text, industry, aging buckets, stage-wise days) for any bill that needs deep-dive investigation beyond what Summary shows.

---

## 3. Summary Sheet — Deep-Dive Analysis (Dashboard Primary Source)

### 3.1 Structure

- **Row 1 (Title):** "Status of Pending Bills as on 25.05.2026" — a dynamic report title; the date should be treated as a **parameter/refresh date**, not hardcoded.
- **Row 2:** Blank spacer row.
- **Row 3 (Header):** `PG_SUBSTATION | BTS ID | Name 1 | BTS status as on rundate2 | Bill Pending with | Total Days | MSE Status | Sum of Corrected BTS Amt.`
- **Rows 4–203:** Detail rows interspersed with **subtotal rows** (one per substation, labeled "`<Substation> Total`") and a final **Grand Total** row (row 204).
- This is a **classic Excel Pivot-Table-style "Subtotal Report"** layout: `PG_SUBSTATION` is populated only on the first row of each group (merged-cell/outline visual style), and every group ends with a bold total row.

### 3.2 Column-Level Definitions

| Column | Data Type | Definition |
|---|---|---|
| **PG_SUBSTATION** | Text (categorical, 26 distinct + Grand Total) | Substation/site name — the **grouping/dimension** field. Only shown on first row of each group. |
| **BTS ID** | Text (16-digit numeric string) | Unique bill identifier — the **grain** of this table (one row = one pending bill) |
| **Name 1** | Text | Vendor/supplier name |
| **BTS status as on rundate2** | Text (categorical, ~13 distinct values) | Current workflow stage of the bill as of report run date (see §3.4 for full list) |
| **Bill Pending with** | Text (employee name, or "#N/A") | Person currently holding the bill for action |
| **Total Days** | Numeric (integer) | Number of days the bill has been pending in total |
| **MSE Status** | Text (Y/N, blank for 3 UP55 rows) | Whether vendor is a registered Micro/Small Enterprise |
| **Sum of Corrected BTS Amt.** | Currency (₹, 2 decimals) | Pending bill amount (aggregated field name confirms this sheet was built via Pivot Table — "Sum of X" is Excel's default pivot field label) |

### 3.3 KPIs, Metrics, Totals, Calculations & Formulas Identified

1. **Grand Total Pending Value** — Row 204: **₹17,89,32,851.68**. This is `SUM(Sum of Corrected BTS Amt.)` across all rows — a straightforward SUM aggregation (or pivot subtotal).
2. **Substation-wise Subtotal** — 26 subtotal rows, each = `SUBTOTAL(9, ...)` / `SUM()` of `Corrected BTS Amt.` for that substation's rows only. This is a **hierarchical rollup formula** (region → substation → bill).
3. **Bill Count per Substation** (implicit, not explicitly shown but derivable) — `COUNT()` of BTS ID rows between one substation header and its Total row.
4. **Total Days per bill** — sourced from Sheet1/Details, itself a calculated field: `Total Days = Engineer Days + PGCIL Transit Engineer Days + PGCIL Transit Finance Days + Finance Days` (verified by cross-checking Details sheet — the components sum exactly to `Total Days`/`NO_DAYS`).
5. **MSE Flag (Y/N)** — a business rule flag, not a calculation, but drives a **compliance metric**: count/value of pending bills where `MSE Status = Y`, which is subject to the 45-day MSME interest-penalty rule.
6. **Implicit % of Total by Substation** — not present in the sheet but a natural derived metric = `Substation Subtotal / Grand Total`.
7. **Implicit Aging Buckets** — `Total Days` can be bucketed (e.g., 0–5, 6–10, 11–15, 16–20, >20 days) to flag SLA breaches; Sheet1 already has an analogous concept (<45 / 45–90 / >90 day amount buckets) that could be reused or referenced for consistency.
8. **Data Quality Flags identified (business rules to encode):**
   - `MSE Status` blank for all 3 "UP55" substation rows — inconsistent data entry, dashboard should treat blank as "Unknown," not "N."
   - `Bill Pending with = "#N/A"` for 4 records (Sitarganj, Aligarh ×1, Mainpuri ×2) — indicates a broken lookup (employee code not found in Sheet2/emplist master) — should be flagged as **"Unassigned/Data Issue"** rather than silently excluded.
   - **Negative amount** on one bill (Lucknow 765 KV, BTS ID 2100014143002935: **–₹94,770.66**) and one in Garautha (BTS ID 2100014667002396: **–₹12,99,318.84**) — these are almost certainly **credit/debit note reversals**; the dashboard must decide whether to net these against gross pending value or display separately, and should flag them for user attention (a large negative can visually distort a "Top Pending" chart).
   - `Bill Pending with` names occasionally contain trailing periods (e.g., "Sulender .", "Anamika .") — minor text cleanup needed for consistent name matching against the employee master.

### 3.4 Business Rules — BTS Status Categories (from Summary/Details)

The bill can be in one of these workflow stages (each represents a **process stage owner** and is a critical dimension for both KPI cards and drill-down):

- Bill Registered by Site Engineer
- Documents uploaded by Employee / by Vendor through SRM
- Bill parked by Site Engineer
- Bill accepted by Site Engineer
- Bill Marked as Retention by Site Engineer
- Bill forwarded to another Engineer
- BTS not parked as per DOP (By Competent Authority) — *Delegation of Powers breach flag*
- Soft copies verified by PPPFC
- Bill returned by Finance
- (From Sheet1, additional stages not in current Summary subset: Bill forwarded to Finance / to another Finance, Bill acknowledged by Finance, Document posted — these represent bills that have progressed further/closed and are correctly excluded from the "Pending" summary.)

This confirms **Summary is a filtered view of Sheet1/Details showing only bills NOT YET at "Document posted"/fully closed stage** — an important business rule for the dashboard's underlying query/filter logic.

### 3.5 Dependencies

- Summary **depends on** Details (or directly on Sheet1 via pivot) for its row-level data — any dashboard refresh logic must pull from Sheet1 (freshest raw extract) or Details, then reproduce the same filter (pending-only) and grouping (by PG_SUBSTATION) logic currently done manually/via pivot in Summary.
- `Bill Pending with` depends on the Employee Master (Sheet2/emplist) join — a broken/missing employee code produces "#N/A," a known data quality issue to handle.
- `MSE Status` depends on vendor master data (not shown in this workbook) — likely fed from SAP vendor classification.

---

## 4. Dashboard Requirements Specification

### 4.1 Required KPI Cards (Top-of-dashboard scorecards)

| KPI Card | Formula | Notes |
|---|---|---|
| **Total Pending Bill Value** | `SUM(Corrected BTS Amt.)` | Headline number: ₹17.89 Cr as of 25.05.2026 |
| **Total Pending Bills (Count)** | `COUNT(BTS ID)` (distinct) | ~174 bills |
| **Number of Substations with Pending Bills** | `COUNT(DISTINCT PG_SUBSTATION)` | 26 |
| **MSE (Y) Pending Value** | `SUM(Corrected BTS Amt.) WHERE MSE Status = "Y"` | Compliance-critical — 45-day interest risk exposure |
| **MSE (Y) Bill Count** | `COUNT WHERE MSE Status = "Y"` | |
| **Average Days Pending** | `AVG(Total Days)` | Overall turnaround health |
| **Max Days Pending (Oldest Bill)** | `MAX(Total Days)` | Oldest outstanding bill — escalation candidate |
| **Bills Pending > X days (SLA breach count)** | `COUNT WHERE Total Days > threshold` (e.g., 15/20 days) | Needs business input on the SLA threshold |
| **Unassigned Bills (#N/A owner)** | `COUNT WHERE Bill Pending with = "#N/A"` | Data-quality / process-gap metric |
| **Negative/Reversal Amount Bills** | `COUNT/SUM WHERE Corrected BTS Amt. < 0` | Flag for finance review |

### 4.2 Required Tables

1. **Substation-wise Summary Table** — Substation, Bill Count, Total Pending Value, % of Grand Total, Avg Days Pending — replicating and enhancing the existing subtotal structure (sortable, with conditional formatting).
2. **Detailed Bill Register (drill-through)** — all 8 Summary columns plus, on click-through, the extended Details columns (Vendor GSTIN, Industry, PO Text, stage-wise day split) for root-cause investigation.
3. **Bill-Status (Workflow Stage) Breakdown Table** — Status, Count, Value, Avg Days in that status.
4. **Owner/Employee-wise Pending Table** — Bill Pending with (Name), Designation (joined from Sheet2), Count, Value, Oldest Bill Age — for accountability and escalation.
5. **Aging Bucket Table** — e.g., 0–5, 6–10, 11–15, 16–20, >20 days — Count and Value per bucket, mirroring the <45/45–90/>90 day convention already used in Sheet1.

### 4.3 Required Charts

1. **Bar/Column Chart — Pending Value by Substation** (sorted descending, top-N + "Others"), the single most important visual since Summary is built around this grouping.
2. **Donut/Pie Chart — MSE (Y) vs Non-MSE (N) Value Split** — compliance visibility.
3. **Stacked Bar — Bill Status Breakdown by Substation** — shows which stage is bottlenecking where.
4. **Horizontal Bar — Top 10 Oldest Pending Bills** (by Total Days) — actionable escalation list.
5. **Horizontal Bar — Top 10 Employees by Pending Bill Value/Count** — ownership accountability.
6. **Histogram — Distribution of Total Days** — visualizes overall aging spread.
7. **Trend Line (requires historical snapshots)** — Total Pending Value over successive report-run dates, since this workbook is a single point-in-time (25.05.2026) snapshot; **trend analysis requires archiving each periodic file** (see §4.5).

### 4.4 Required Filters (Slicers)

- **PG_SUBSTATION** (multi-select)
- **BTS status as on rundate2** (workflow stage, multi-select)
- **MSE Status** (Y/N/Blank)
- **Bill Pending with** (employee, searchable)
- **Total Days range** (slider, e.g. 0–5, 6–10, 11–20, 20+)
- **Amount range** (slider/bucket, since values range from ₹1,472 to ₹8.7 crore — a log-scale or bucketed filter is advisable)
- **Report/Run Date** (once multiple periodic files are loaded, for trend comparison)

### 4.5 Trend Analysis Opportunities

This single workbook is a **snapshot**, so true trend analysis needs multiple dated files (the filename pattern `Pending_BTS__DD_MM_YYYY.xls` suggests this report is generated periodically). Recommendations:
- Build a small **historical data mart**: append each period's Summary/Details extract with a `Report_Date` column into one consolidated dataset.
- Track **week-over-week / month-over-month movement** in: Total Pending Value, Bill Count, Average Days Pending, MSE-exposure value, and substation-level trend (which sites are improving vs. worsening).
- Track **bill-level aging progression** — the same BTS ID should show increasing `Total Days` across periods until it disappears from the pending list (i.e., gets closed) — enabling a "days-to-close" cycle-time KPI once historical data accumulates.

### 4.6 Conditional Formatting Opportunities

- **Total Days column:** Green (0–5 days), Amber (6–15 days), Red (>15 days) — or aligned to whatever SLA threshold the business confirms.
- **MSE Status = "Y" rows:** highlight distinctly (e.g., light orange background) since these carry statutory interest-penalty risk if delayed.
- **Negative "Sum of Corrected BTS Amt."** values: highlight in red/flag icon — these are anomalies (credit reversals) that should not be summed into "pending payable" totals without review.
- **"Bill Pending with" = "#N/A":** highlight in gray/red with a warning icon — indicates a broken employee-lookup and needs data-fix.
- **Substation Total rows:** bold + top border (already visually implied in the source) with a heat-map color scale on the Total value, so the largest exposure substations (e.g., Kanpur ₹8.76 Cr, RHQ-Lucknow ₹1.67 Cr, Aligarh ₹1.1 Cr) stand out immediately.
- **Data-bar / heat-map** on "Sum of Corrected BTS Amt." at the row level to visually rank individual bill sizes within a substation group.

### 4.7 Key Business Insights Already Evident From the Data

1. **Extreme concentration risk:** Kanpur alone accounts for ₹8,75,58,575.86 — roughly **49% of the entire Grand Total** — driven almost entirely by a single bill from "TRANSFORMERS & RECTIFIERS (INDIA)" worth ₹7,88,56,560. This single bill is a major outlier the dashboard should surface prominently, not bury inside an aggregate.
2. **"Bill forwarded to another Engineer"** is the most common blocking status among pending bills — suggesting **engineer-to-engineer handoff** is a frequent bottleneck stage worth process review.
3. Several substations (Sitarganj, Aligarh, Mainpuri) have **unresolved employee-lookup issues (#N/A)**, meaning ownership/accountability tracking is currently broken for those bills.
4. **MSE-flagged vendors** appear across many locations with wide-ranging days-pending (0 to 20 days) — since MSME law imposes penal interest beyond 45 days from acceptance, even though current `Total Days` values are all under 45, this is a **leading indicator to monitor**, not yet a breach.
5. Two **negative-value bills** (credit/debit adjustments) inflate/deflate the group totals in Garautha and Lucknow 765 KV — these should be investigated and clearly labeled as adjustments in the dashboard rather than presented as "new pending liabilities."

---

## 5. Data Model / Relationship Summary (for the Development Team)

```
Sheet2 / emplist (Employee Master)
   Employee (code) ───────────┐
                               │  join
Sheet1 (Master Extract, all bills) ── filter (status ≠ closed) ──> Details (pending bills, full columns)
   │                                                                     │
   │  BTS ID, PG_SUBSTATION, Corrected BTS Amt., Total Days, MSE Status  │  group by PG_SUBSTATION
   └─────────────────────────────────────────────────────────────────────┴──> Summary (pivot rollup) — DASHBOARD SOURCE
```

- **Grain of Summary/Details:** 1 row = 1 pending BTS bill.
- **Grain of Sheet1:** 1 row = 1 BTS bill (pending or closed).
- **Grain of Sheet2/emplist:** 1 row = 1 employee.
- **Primary Key:** `BTS ID` (bill-level); `Employee` code (employee-level).
- **Recommended single source of truth for the dashboard build:** **Sheet1** (most complete, includes closed bills for historical/cycle-time context) filtered to pending statuses, joined to **Sheet2** for employee designation — rather than relying on the manually-maintained Summary pivot, so that the dashboard logic is reproducible and auditable rather than dependent on a static Excel pivot.

---

## 6. Data Quality Issues to Resolve Before Build

1. Duplicate/near-duplicate employee master (`Sheet2` vs `emplist`) — consolidate to one source.
2. Broken employee lookups producing `"#N/A"` in `Bill Pending with` (4 known instances).
3. Blank `MSE Status` for 3 records (UP55 substation) — should not default to "N."
4. Two negative `Corrected BTS Amt.` values — confirm whether these are legitimate credit notes and how they should net against gross totals.
5. Mislabeled/duplicate column header in `Details` sheet (column shows a BTS ID as its header instead of a field name) — confirm correct field name (appears to be "Ven. Amt. INR" based on Sheet1 structure) before mapping.
6. `Sheet3` is empty — confirm it can be safely excluded from the data model.
7. Trailing periods and inconsistent spacing in some employee names ("Sulender .") — normalize for reliable filtering/joins.

---

*End of report.*
