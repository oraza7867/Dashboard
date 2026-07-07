# Data Dictionary
## PGCIL NR03 — Pending BTS Workbook (`Pending_BTS__25_05_2026.xls`)
### Companion document to: Business Analysis Report & Dashboard Specification Document
### Version: 1.0

---

## How to Read This Document

For every column, in every sheet, this dictionary lists:
- **Data Type** — as it should be modeled in the dashboard's data layer (not necessarily Excel's raw type)
- **Description** — business meaning
- **Allowed Values** — the actual observed value set/range, or "Free text" / "Unbounded numeric" where not categorical
- **Null Handling** — what an empty/missing value means and how the dashboard should treat it
- **Used in KPI / Chart / Table / Filter** — direct traceability to the Dashboard Specification Document (Sections 3–6); "—" means not used in that dashboard element

Sheets covered: **Sheet1**, **Summary**, **Sheet2**, **emplist**, **Sheet3**, **Details**.

Calculated/derived fields are marked **[CALCULATED]** and explained in detail in Section 7.

---

## 1. Sheet1 — Master Transaction Extract (437 rows × 48 columns)

This is the richest sheet and the recommended primary data source for the dashboard (per the Dashboard Specification, Section 17). All KPI/chart/table/filter mappings below assume the dashboard is built on Sheet1 (filtered to pending statuses), not the static Summary pivot.

| Column Name | Data Type | Description | Allowed Values | Null Handling | Used in KPI | Used in Chart | Used in Table | Used in Filter |
|---|---|---|---|---|---|---|---|---|
| BTS ID | Text (16-digit numeric string) | Unique identifier for a bill tracking record | Unbounded unique string | Never null — primary key | Total Pending Bills (count) | Oldest Pending Bills chart (label) | Bill Register, Substation Summary (grain) | Search box |
| Report Date | Date | Date the SAP snapshot was generated | Single value per file (e.g. 25.05.2026); varies across weekly files | Never null | — | Pending Value Trend chart (x-axis, across snapshots) | — | Snapshot Date picker |
| REGION | Text (categorical) | Regional business unit code | Observed: "NR03" only (single-region file) | Never null | — | — | Bill Register (hidden col) | — (not useful as filter — single value) |
| Vendor | Text/numeric code | SAP vendor account code | Unbounded numeric string | Never null | — | — | Bill Register (hidden col) | — |
| Name 1 | Text | Vendor/supplier company name | Free text | Never null | — | — | Bill Register, Substation Summary (via top vendor drill), Owner Leaderboard (n/a) | Search box |
| MSE Status | Text (flag) | Whether vendor is a registered Micro/Small Enterprise under MSMED Act | "Y", "N" (blank observed in 3 records in the pending subset) | **Blank ≠ "N."** Must display as "Unknown/Unspecified," never silently defaulted to "N" | MSE-Flagged Value, MSE-Flagged Bill Count | MSE vs Non-MSE Donut | Bill Register, Data Quality Panel (blank flag) | MSE Status toggle (All/Y/N/Blank) |
| Industry | Text (code) | Vendor industry classification code | "0001"–"0017" observed, or blank | Blank means "Not Classified" — common (317 of 437 rows blank); display as such, don't hide | — | — | Bill Register (hidden col) | — (optional secondary filter, low priority) |
| Industry Key | Text | Human-readable label for Industry code | "Small Ent. General", "Micro Ent. General", "Medium Ent. General", "To Be Verified", "Women Micro Ent. Gen", "Joint Venture", "PSU (Central)", "PSU (State)", "Govt (Central)", "Small Ent. OBC", "Micro Ent. SC/ST", or blank | Same as Industry — blank is a valid "not classified" state | — | — | Bill Register (hidden col), Bill Detail Drawer | — |
| Purchasing Document | Text/numeric | Purchase Order (PO) number | Unbounded numeric string | Never null | — | — | Bill Detail Drawer | — |
| Purchasing Doc. Type | Text (categorical) | SAP PO document type code | "ZNB", "ZSER", "ZOFF", "ZOM", "ZSUN", "ZSPE", "ZFO", "ZRCO", "ZOTH", "ZCO", "ZWK", or blank (1 record) | Blank = data gap, flag as Data Quality issue | — | — | Bill Register (hidden col) | Optional secondary filter |
| Document Date | Date | Date the PO/document was created | Any valid date, historically ranging back several years | Never null | — | — | Bill Detail Drawer | Date range filter (optional, v2) |
| PG_SUBSTATION | Text (categorical) | Substation/site responsible for the bill — **primary grouping dimension** | 26 distinct values in pending subset (e.g. "Kanpur", "RHQ-Lucknow", "Aligarh", "Agra", "Orai", "Ballia", etc.) | Never null | Substations Affected (count) | Substation Bar Chart, Status Breakdown by Substation | Substation Summary Table, Bill Register | Substation multi-select filter |
| Acknowledgment Date | Date | Date the bill was acknowledged/entered into workflow | Any valid date | Can be blank for very early-stage bills (not yet acknowledged) — treat blank as "Not yet acknowledged," not an error | — | — | Bill Detail Drawer | — |
| NO_DAYS | Numeric (integer) | Days elapsed — observed equal to Total Days in all cross-checked rows | 0 to ~20+ (unbounded in theory) | Never null in pending records | (redundant with Total Days — see §7) | — | Bill Detail Drawer (reference/QA field) | — |
| Amt.-INR < 45 days | Currency (₹, 2 decimals) | Bill amount, populated only if the bill's age bucket is under 45 days | ≥0, or 0 if bill falls in a different bucket | 0 is a valid "not in this bucket" value, not missing data | — | Aging bucket variant chart (optional, alternate to Total Days histogram) | Bill Detail Drawer | — |
| Amt.-INR 45 to 90 days | Currency (₹, 2 decimals) | Bill amount, populated only if aged 45–90 days | ≥0, or 0 | Same as above | — | Same as above | Bill Detail Drawer | — |
| Amt.-INR > 90 days | Currency (₹, 2 decimals) | Bill amount, populated only if aged over 90 days | ≥0, or 0 | Same as above | — | Same as above | Bill Detail Drawer | — |
| New BTS Status | Text (numeric status code) | Internal SAP status code, maps 1:1 to `BTS current Status` | "14","15","16","17","18","19","20","23","24","27","60","70","72","73" (full code map in §7.2) | Never null | — | — | Bill Detail Drawer (reference) | — (use `BTS current Status` text as the user-facing filter instead) |
| Pending Reason | Text | Free-text reason for delay, when captured | Free text or blank | Mostly blank in this extract — display "Not specified" | — | — | Bill Detail Drawer | — |
| Bill marked by Vendor to | Text/code | Employee code the vendor last routed the bill to | Employee code (joins to Sheet2/emplist) | Can be blank if not yet routed by vendor | — | — | Bill Detail Drawer | — |
| Bill currently with | Text/code | Employee code currently holding the bill (raw, pre-name-resolution) | Employee code, or unresolvable code producing #N/A downstream | Never truly null, but may not match employee master → resolves to "#N/A" in `Bill Pending with` | Data Issues Flagged (count) | — | Data Quality Panel | — |
| PO Currency | Text (categorical) | Currency of the original PO | "INR" (433), "USD" (2), "EUR" (1) | Never null | — | — | Bill Detail Drawer | Optional secondary filter (rare foreign-currency bills) |
| Amt. PO Currency | Currency (native currency, 2 decimals) | PO amount in its original currency | ≥0 | 0 is valid if PO had no value captured this way | — | — | Bill Detail Drawer | — |
| Ex. Rate | Numeric (decimal) | Exchange rate applied to convert PO Currency → INR | Typically 1.0 for INR bills; varies for USD/EUR | 0 observed for some records — indicates conversion not applied/needed; do not treat as data error unless PO Currency ≠ INR | — | — | Bill Detail Drawer | — |
| PO Amt. in INR | Currency (₹, 2 decimals) | PO amount converted to INR | ≥0 (can be large, e.g. crores) | 0 is valid for administrative/zero-value POs | — | — | Bill Detail Drawer | — |
| BTS current Status | Text (categorical) | Human-readable current workflow stage — **primary status dimension** | See full list in §7.2 (13 stages) | Never null | SLA Breaches (indirectly, via Total Days) | Status Breakdown Chart, Status Breakdown by Substation | Status Breakdown Table, Bill Register | BTS Status multi-select filter |
| PO_TEXT | Text | Free-text PO description/narrative | Free text | Rarely blank | — | — | Bill Detail Drawer | Search box (secondary) |
| BTS Amt. by Vendor | Currency (₹, 2 decimals) | Bill amount as originally submitted by the vendor | ≥0 typically; can differ from Corrected BTS Amt. | Never null | — | — | Bill Detail Drawer (compare vs. Corrected) | — |
| Corrected BTS Amt. | Currency (₹, 2 decimals) | **Verified/corrected bill amount — the authoritative pending-value figure used across the dashboard** | Observed range: –₹12,99,318.84 to ₹8,78,56,560.00 | Never null; **negative values are valid data (credit/debit reversals), not errors** — must be flagged, not excluded | Total Pending Value, MSE-Flagged Value, all substation/status/employee value aggregates | Every value-based chart in §5 of Dashboard Spec | Every table's "Value" column | Amount range slider filter |
| Total Days **[CALCULATED]** | Numeric (integer) | Total days the bill has been pending, summed across all workflow stages | 0 to 21+ observed | Never null | Average Days Pending, Oldest Pending Bill, SLA Breaches | Oldest Bills Chart, Days Histogram | Bill Register, Owner Leaderboard | Days Range slider filter |
| Engineer Days | Numeric (integer) | Days the bill spent specifically with the Site/Regional Engineer stage | 0 to 20+ | Never null; 0 is valid (bill skipped or just entered this stage) | — (component of Total Days) | — | Bill Detail Drawer (stage breakdown) | — |
| PGCIL Transit Engineer days | Numeric (integer) | Days spent in transit/routing at the engineer level (between officers) | 0 to a few days typically | Never null; 0 is common/valid | — (component of Total Days) | — | Bill Detail Drawer | — |
| PGCIL Transit Finance days | Numeric (integer) | Days spent in transit/routing at the finance level | 0 to a few days typically | Never null; 0 is common/valid | — (component of Total Days) | — | Bill Detail Drawer | — |
| Finance Days | Numeric (integer) | Days the bill spent specifically with the Finance stage | 0 to 20+ | Never null; 0 is valid | — (component of Total Days) | — | Bill Detail Drawer | — |
| PAID_AMT | Currency (₹, 2 decimals) | Amount actually paid to date | 0 for genuinely pending bills; >0 would indicate partial payment | 0 is the expected/valid value for records in the "pending" filter | — | — | Bill Detail Drawer | — |
| DOCUMENT | Text | Document reference number | Free text, mostly blank in this extract | Blank = "Not yet generated" | — | — | Bill Detail Drawer | — |
| BTS status as on rundate (appears twice — duplicate header) | Text (numeric code) | Status code snapshot as of report run date | Same code set as New BTS Status | Never null | — | — | Bill Detail Drawer (reference) | — |
| Bill Type | Text (categorical) | Budget/accounting classification | "TR_OPEX", "TR_CAPEX", "CONS_OPEX", "CONS_CAPEX", "TEL_OPEX" | Never null | — | Optional Bill-Type breakdown chart (v2 candidate) | Bill Register (hidden col) | Bill Type filter (optional, v2) |
| Ven. Amt. | Currency (₹ or vendor currency, 2 decimals) | Vendor-side amount | ≥0 typically; negative in the 2 known reversal cases (matches Corrected BTS Amt.) | Never null | — | — | Bill Detail Drawer | — |
| Ven. Amt. INR | Currency (₹, 2 decimals) | Vendor amount converted to INR | Same range considerations as Corrected BTS Amt. | Never null | — | — | Bill Detail Drawer | — |
| Company Code | Text (categorical) | SAP company code | "1101" (majority), "1122", "1114", "1127", "1113" | Never null | — | — | Bill Register (hidden col) | Optional secondary filter |
| GSTIN | Text | Vendor's GST registration number | 15-character alphanumeric GSTIN format, or blank | Blank = vendor not GST-registered or data not captured — flag as informational, not an error | — | — | Bill Detail Drawer | — |
| STATUS | Text (categorical) | Vendor master status | "ACT" (Active), "CNL" (Cancelled), or blank | Blank = status not set in vendor master — treat as "Unknown," worth a Data Quality note if paired with a large pending amount | — | — | Bill Detail Drawer, Data Quality Panel (if CNL vendor still has pending value) | Optional filter (exclude cancelled vendors) |
| Date of Registration | Date | Vendor master creation/registration date | Any valid date | Never null typically | — | — | Bill Detail Drawer | — |
| Date of De-Registration | Date | Vendor master de-registration date | Valid date, or literal text "null" | Literal string "null" observed — must be parsed/normalized to a true null, not displayed as text "null" | — | — | Bill Detail Drawer | — |
| GeM PO | Text | Reference if procured via Government e-Marketplace | GEMC-xxxxxxxxxxxxx format, or blank | Blank = not a GeM procurement (majority case: 432 of 437) | — | — | Bill Detail Drawer | Optional filter ("GeM Only") |
| Bill Pending with **[CALCULATED / LOOKUP]** | Text (employee name) | Human-readable name of the bill's current owner, resolved from `Bill currently with` via Employee Master lookup | Any employee name in Sheet2/emplist, or literal "#N/A" if lookup fails | **"#N/A" must be treated as "Unassigned/Data Issue," never hidden or silently excluded** | Data Issues Flagged (count) | Employee Leaderboard Chart | Employee Leaderboard Table, Data Quality Panel | Employee (Bill Pending With) searchable filter |

---

## 2. Summary Sheet (204 rows × 8 columns)

This sheet is a **pivot-style rollup** of Sheet1/Details, retained here mainly as the legacy reference view. The dashboard should not query this sheet directly (per Dashboard Spec §17) but every column here maps directly to a Sheet1 equivalent.

| Column Name | Data Type | Description | Allowed Values | Null Handling | Used in KPI | Used in Chart | Used in Table | Used in Filter |
|---|---|---|---|---|---|---|---|---|
| PG_SUBSTATION | Text (categorical) | Substation name — shown only on the first row of each group (Excel outline style) | 26 distinct + "Grand Total" label row | **Blank on all rows except the group's first row — this is a display artifact, not missing data.** The dashboard's underlying model must carry the substation value on every row (already true in Sheet1/Details) | Substations Affected | Substation Bar Chart | Substation Summary Table | Substation filter |
| BTS ID | Text | Bill identifier | Same as Sheet1 | Blank on subtotal/Grand Total rows (structural, not missing) | Total Pending Bills | — | Bill Register | Search box |
| Name 1 | Text | Vendor name | Same as Sheet1 | Blank on subtotal/Grand Total rows | — | — | Bill Register | Search box |
| BTS status as on rundate2 | Text (categorical) | Current workflow stage label | Same 13-value set as Sheet1's `BTS current Status` (naming differs only by a trailing "2" in the header, a labeling inconsistency to normalize) | Blank on subtotal/Grand Total rows | — | Status Breakdown Chart | Status Breakdown Table | BTS Status filter |
| Bill Pending with | Text | Employee name currently holding the bill | Same as Sheet1's derived field, including "#N/A" | Blank on subtotal/Grand Total rows; "#N/A" is a genuine data issue (4 known instances) | Data Issues Flagged | Employee Leaderboard Chart | Employee Leaderboard Table | Employee filter |
| Total Days | Numeric (integer) | Days pending | Same as Sheet1 | Blank on subtotal/Grand Total rows | Average/Oldest/SLA KPIs | Oldest Bills Chart, Days Histogram | Bill Register | Days Range slider |
| MSE Status | Text (flag) | MSE registration flag | "Y"/"N", blank for 3 UP55 rows | Blank ≠ "N" — same rule as Sheet1 | MSE KPIs | MSE Donut Chart | Bill Register | MSE toggle |
| Sum of Corrected BTS Amt. **[CALCULATED — pivot aggregate]** | Currency (₹, 2 decimals) | Bill value; on detail rows this equals Sheet1's `Corrected BTS Amt.`; on subtotal/Grand Total rows it is the **SUM** of that field across the group | Individual bill: same range as Sheet1. Substation subtotal: up to ₹8.76 Cr (Kanpur). Grand Total: ₹17,89,32,851.68 | Never blank — always a computed number, even for zero-value groups (won't occur here since no group sums to exactly zero) | Total Pending Value (Grand Total row = this KPI directly) | Every value-based chart | Every value-based table | Amount range filter |

---

## 3. Sheet2 — Employee Master, "Designation" version (740 rows × 9 columns)

Reference/lookup table. **Recommended as the single authoritative employee master** for the dashboard (see Data Quality Issue #1 in the BA report — `emplist` is a redundant near-duplicate, see §4 below).

| Column Name | Data Type | Description | Allowed Values | Null Handling | Used in KPI | Used in Chart | Used in Table | Used in Filter |
|---|---|---|---|---|---|---|---|---|
| S.No. | Numeric (integer) | Row sequence number | 1 to 740 | Never null | — | — | — | — |
| Name | Text | Employee full name | Free text | Never null | — | Employee Leaderboard Chart (label) | Employee Leaderboard Table | Employee filter (display label) |
| Employee | Numeric (code) | Unique employee ID — **join key** to `Bill currently with` in Sheet1 | Unbounded numeric code (e.g., 60000085) | Never null — primary key of this table | — | — | — (join key, not directly displayed) | — |
| Designation | Text | Job title | Free text (e.g., "Dy Mgr (HR)", "Tech Gr-I", "DGM") | Never null | — | — | Employee Leaderboard Table | Optional filter: Designation/Grade (v2) |
| Level | Text (categorical) | Pay grade/level code | e.g., "E4", "W7", "E7" | Never null | — | — | Employee Leaderboard Table (optional column) | Optional filter: Level (v2, for escalation-by-seniority views) |
| Department | Text | Department/section name | Free text (e.g., "Human Resources", "TLM-Gorakhpur") | Never null | — | — | Employee Leaderboard Table (optional column) | Optional filter (v2) |
| Regi | Text (categorical) | Region code | "NR03" (single value observed) | Never null | — | — | — | — (not useful — single value) |
| Location | Text (categorical) | Employee's posting location/substation | Same value domain as `PG_SUBSTATION` | Never null | — | — | Employee Leaderboard Table (cross-reference to substation) | — |
| Blood Gp | Text (categorical) | Employee blood group | Standard blood group values (A+, B+, O+, etc.) | Never null typically | — | — | — | — (HR welfare data, not relevant to BTS dashboard — exclude from data model) |

---

## 4. emplist Sheet (743 rows × 9 columns)

Near-duplicate of Sheet2. **Flagged in the BA report as a governance issue** — column 4 is mislabeled "Name" (repeating employee name) instead of "Designation," and the row count differs by 3 records from Sheet2.

| Column Name | Data Type | Description | Allowed Values | Null Handling | Used in KPI | Used in Chart | Used in Table | Used in Filter |
|---|---|---|---|---|---|---|---|---|
| S.No. | Numeric (integer) | Row sequence | 1 to 743 | Never null | — | — | — | — |
| Name | Text | Employee full name | Free text | Never null | — | — | — | — |
| Employee | Numeric (code) | Employee ID | Same domain as Sheet2's `Employee` | Never null | — | — | — | — |
| Name (4th column, mislabeled — should read "Designation") | Text | **Data quality defect:** this column repeats the employee's name a second time instead of containing their designation | Free text (duplicate of column 2) | N/A — this is a labeling/content defect, not a null-handling case; **do not use this column in the dashboard** | — | — | — | — |
| Level | Text (categorical) | Pay grade/level code | Same domain as Sheet2 | Never null | — | — | — | — |
| Department | Text | Department name | Same domain as Sheet2 | Never null | — | — | — | — |
| Regi | Text (categorical) | Region code | "NR03" | Never null | — | — | — | — |
| Location | Text (categorical) | Posting location | Same domain as Sheet2 | Never null | — | — | — | — |
| Blood Gp | Text (categorical) | Blood group | Same domain as Sheet2 | Never null | — | — | — | — |

**Recommendation:** Do not build any dashboard component against `emplist`. Use **Sheet2** as the sole employee master; if any of the 3 extra records in `emplist` represent employees genuinely missing from Sheet2 (e.g., new joiners), reconcile and add them to Sheet2 rather than maintaining two parallel master lists.

---

## 5. Sheet3 (0 rows × 0 columns)

No columns exist. This sheet is empty and out of scope for the data model entirely. **No dictionary entries apply.** Confirm with the data owner that it can be safely excluded/dropped from future ingestion; if it was intended for some purpose (e.g., a chart sheet or a deleted working area), that should be clarified but does not currently affect the dashboard build.

---

## 6. Details Sheet (175 rows × 50 columns)

Structurally identical to Sheet1 (same 48 core fields) but represents only the **pending subset** (~174 bills) and includes 2 additional trailing "Employee Name" columns. Column definitions are otherwise identical to Sheet1 (§1) — only the differences are listed below to avoid duplication.

| Column Name | Data Type | Description | Allowed Values | Null Handling | Used in KPI | Used in Chart | Used in Table | Used in Filter |
|---|---|---|---|---|---|---|---|---|
| *(Columns 1–38, 40–48)* | *(same as Sheet1)* | *(same as Sheet1)* | *(same as Sheet1)* | *(same as Sheet1)* | *(same as Sheet1)* | *(same as Sheet1)* | *(same as Sheet1)* | *(same as Sheet1)* |
| Column 39 (header defect — displays a raw BTS ID value "2100051471000007" instead of a field name) | Currency (₹, 2 decimals), inferred | Positionally corresponds to Sheet1's "Ven. Amt. INR" field | Same value domain as Sheet1's Ven. Amt. INR | **This is a header/labeling defect, not a null-handling case.** Before ingesting this sheet, the field name must be corrected/confirmed with the data owner — do not build a dashboard field directly off this raw header text | — | — | — | — |
| Employee Name (1st occurrence, trailing column) | Text | Resolved employee name — appears to be a VLOOKUP output equivalent to Sheet1's `Bill Pending with` | Same domain as `Bill Pending with`, including "#N/A" cases | Same handling as `Bill Pending with` | (duplicate of Bill Pending with — see below) | — | — | — |
| Employee Name (2nd occurrence, trailing column — exact duplicate of the 1st) | Text | Redundant repeat of the same lookup | Same as above | Same as above; **this duplicate column should be dropped during ingestion cleansing** — it adds no new information and is a minor data quality/redundancy issue alongside the `emplist` duplication noted in §4 | — | — | — | — |

**Recommendation:** Because Details is structurally a subset of Sheet1 filtered to pending-only status, and because Sheet1 additionally contains closed/paid bills useful for future cycle-time/trend analysis, **Sheet1 (filtered) is still the recommended base table** — Details can serve as a secondary validation/reconciliation source to confirm the pending-filter logic produces the same ~174-row result.

---

## 7. Calculated Fields — Full Explanation

### 7.1 Total Days (Sheet1, Details, Summary)

**Formula:**
```
Total Days = Engineer Days + PGCIL Transit Engineer days + PGCIL Transit Finance days + Finance Days
```

This was verified by cross-checking multiple rows in Sheet1 and Details — the four stage-level day counters sum exactly to the `Total Days` value (and also match the `NO_DAYS` field, which appears to be an earlier/alternate calculation of the same total, retained for reference/QA purposes rather than as an independent metric).

**Business meaning:** This is the bill's total end-to-end aging since it entered pending status, broken down by which stage/owner is responsible for how much of that time — the single most important metric for both the "Average Days Pending" KPI and any SLA-breach logic.

**Dashboard implication:** Because this is a sum of four component fields, the dashboard's ingestion layer should either (a) recompute this value from the four components at load time as a validation check (flagging any row where the stored `Total Days` doesn't match the recomputed sum, as a data-quality signal), or (b) trust the source value directly if validation consistently passes. Recommendation: do (a) — recompute and compare — for at least the first several ingestion cycles to build confidence in source data integrity.

### 7.2 BTS current Status ↔ New BTS Status (code-to-label mapping)

**Not a mathematical calculation but a lookup/mapping** that the dashboard must encode as a static reference table (since the source workbook does not appear to include this mapping as a separate lookup sheet — it is embedded implicitly as parallel columns). Full mapping observed in the source data:

| Code | Status Label |
|---|---|
| 14 | Bill accepted by Site Engineer |
| 15 | Bill parked by Site Engineer |
| 16 | Bill forwarded to Finance |
| 17 | Bill acknowledged by Finance |
| 18 | Bill forwarded to another Finance |
| 19 | Document posted *(this status marks a bill as closed/complete — excluded from the "pending" filter)* |
| 20 | Bill forwarded to another Engineer |
| 23 | Bill returned by Finance |
| 24 | Bill Marked as Retention by Site Engineer |
| 27 | Bill Registered by Site Engineer |
| 60 | BTS not parked as per DOP (By Competent Authority) |
| 70 | Documents uploaded by Vendor through SRM |
| 72 | Documents uploaded by Employee |
| 73 | Soft copies verified by PPPFC |

**Business rule derived from this mapping:** The "pending bills" filter used to produce Details/Summary from Sheet1 is, functionally, **`New BTS Status ≠ 19` (i.e., status label ≠ "Document posted")** combined with excluding any other fully-closed/paid terminal states present in the wider Sheet1 dataset (e.g., "Bill forwarded to another Finance," "Bill acknowledged by Finance," and "Document posted" account for the bulk of the 437 − 174 = 263 records present in Sheet1 but absent from Details/Summary). **This exact filter logic should be confirmed with the business/data owner before being hardcoded**, since the dashboard's definition of "pending" must exactly reproduce the intent behind the existing manual Summary sheet.

### 7.3 Bill Pending With (name resolution via employee lookup)

**Formula (conceptual, not literally present as an Excel formula but clearly the underlying logic):**
```
Bill Pending With = LOOKUP(Bill currently with [employee code], Sheet2.Employee) → Sheet2.Name
                     IF no match found → "#N/A"
```

**Business meaning:** Converts an internal SAP employee code into a human-readable name for display. This is the field most exposed to data-quality failure in the workbook (4 known "#N/A" instances in the current snapshot).

**Dashboard implication:** This lookup must be re-implemented server-side at ingestion time (not left as a spreadsheet formula), against the cleaned, de-duplicated employee master recommended in §4 (i.e., Sheet2, not emplist). Any code that fails to resolve should be stored with an explicit `ownerResolved: false` flag (as recommended in the Dashboard Specification, §17) rather than the literal text "#N/A," so the frontend can render a clear "Unassigned/Data Issue" state and increment the Data Quality KPI reliably, rather than pattern-matching for the string "#N/A" throughout the frontend code.

### 7.4 Sum of Corrected BTS Amt. (Summary sheet pivot aggregate)

**Formula:**
```
Sum of Corrected BTS Amt. (per substation) = SUM(Corrected BTS Amt.) for all bills WHERE PG_SUBSTATION = <that substation>
Grand Total = SUM(Corrected BTS Amt.) for all bills (all substations)
```

This is a standard Excel PivotTable aggregation (the field name "Sum of X" is Excel's default pivot-generated label, confirming Summary was built via PivotTable rather than manual formulas). **Includes negative values** (the two known credit/debit reversal bills) in the sum without separating them out — meaning the Grand Total of ₹17,89,32,851.68 is already a **net** figure. The dashboard should replicate this net-sum behavior by default for the headline "Total Pending Value" KPI, while separately surfacing gross reversals via the Data Quality Panel so users understand the net figure includes offsetting adjustments.

### 7.5 Implied / Recommended Derived Fields (not present in source, but needed for the dashboard per the Specification Document)

These are not in the source workbook but must be computed by the dashboard's backend/aggregation layer, per the Dashboard Specification Document:

- **% of Grand Total (by substation)** = `Substation Subtotal ÷ Grand Total × 100`
- **Days Bucket** (for the histogram/aging filter) = a categorical bucketing of `Total Days` into ranges: 0–5, 6–10, 11–15, 16–20, 20+ (bucket boundaries confirmable/adjustable with the business, same configurable-threshold principle as the SLA breach threshold in the Dashboard Specification, §6/§20)
- **SLA Breach Flag** = `Total Days > SLA_Threshold_Days` (threshold configurable, default 15 per the Dashboard Specification)
- **Week-over-Week Delta** (Trend panel only, once ≥2 snapshots exist) = `Current Snapshot Total Pending Value − Previous Snapshot Total Pending Value`, expressed both as an absolute ₹ figure and a % change

---

*End of Data Dictionary.*
