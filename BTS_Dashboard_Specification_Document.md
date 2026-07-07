# Dashboard Specification Document
## PGCIL NR03 — Pending BTS (Bill Tracking System) Dashboard
### Prepared for: Software Engineering Team
### Source of Truth: Sheet1 (Master Extract) → filtered/joined → Details → Summary
### Version: 1.0 | Based on snapshot: 25.05.2026

---

## 1. Dashboard Objective

**Primary objective:** Give PGCIL NR03 management (Regional Head, Finance Controller, Substation Engineers-in-Charge) a single, real-time view of every vendor bill currently stuck in the Bill Tracking System (BTS) workflow, so they can:

1. See the **total financial exposure** of pending/unpaid bills at any moment.
2. Identify **where** (which substation) and **with whom** (which employee/stage) bills are getting stuck.
3. Spot **aging/SLA breaches** before they become MSME-Act interest liabilities or audit findings.
4. Drill from a high-level number down to the **individual bill** in three clicks or fewer.
5. Track **week-over-week movement** — is the pending pile growing or shrinking, and where.

**Secondary objective:** Replace the current manual Excel pivot-and-refresh process (Summary sheet) with an automated, always-current dashboard fed directly from the SAP extract, removing manual pivot maintenance and the data-quality issues that come with it (broken lookups, stale totals, inconsistent formatting).

**Primary users:** Regional Finance/Commercial team, Site/Regional Engineers, Substation In-Charges, senior management (read-only summary view).

**Out of scope for v1:** Write-back into SAP, bill approval/workflow actions (this is a monitoring dashboard, not a workflow tool), predictive/ML forecasting (may be a v2 candidate once historical trend data accumulates).

---

## 2. Dashboard Layout

Single-page application (SPA) with a **fixed top header**, a **left-collapsible filter sidebar**, and a **scrollable main content area** organized into vertically stacked sections. No horizontal scrolling on the main canvas at any breakpoint.

```
┌─────────────────────────────────────────────────────────────────┐
│  HEADER: Logo | Title | Report Run Date | Refresh status | User │
├───────────┬───────────────────────────────────────────────────--┤
│           │  SECTION A: KPI Card Row (scorecards)               │
│           ├───────────────────────────────────────────────────--┤
│  FILTER   │  SECTION B: Substation Value Chart + Substation      │
│  SIDEBAR  │             Summary Table (side by side on desktop) │
│ (collaps- ├───────────────────────────────────────────────────--┤
│  ible)    │  SECTION C: Status Breakdown + MSE Compliance charts│
│           ├───────────────────────────────────────────────────--┤
│           │  SECTION D: Aging / Oldest Bills + Owner Leaderboard│
│           ├───────────────────────────────────────────────────--┤
│           │  SECTION E: Detailed Bill Register (data grid)      │
│           ├───────────────────────────────────────────────────--┤
│           │  SECTION F: Trend panel (appears once ≥2 snapshots) │
└───────────┴───────────────────────────────────────────────────--┘
```

**Section order rationale:** Executive summary (KPIs) first → "where is the problem" (substation) → "what kind of problem" (status/MSE) → "how bad/who" (aging/owner) → "show me everything" (grid) → "how are we trending" (time series). This mirrors a top-down analytical drill path so an executive can stop reading after Section A/B while an analyst continues to Section E.

**Grid system:** 12-column responsive grid. KPI cards span 2–3 columns each; charts span 6 columns (paired) or 12 columns (full-width); the data grid always spans 12 columns.

---

## 3. KPI Cards

Rendered as a horizontal row of compact scorecards (wraps to 2 rows on tablet, vertical stack on mobile). Each card: bold headline number, small label below, small trend indicator (▲/▼ vs. last snapshot, once historical data exists), and a subtle icon.

| # | Card | Metric | Format | Notes |
|---|------|--------|--------|-------|
| 1 | Total Pending Value | `SUM(Corrected BTS Amt.)` | ₹ in Cr/Lakh, 2 decimals | Headline card, largest/boldest |
| 2 | Total Pending Bills | `COUNT(DISTINCT BTS ID)` | Integer | |
| 3 | Substations Affected | `COUNT(DISTINCT PG_SUBSTATION)` | Integer | |
| 4 | MSE-Flagged Value | `SUM(Corrected BTS Amt.) WHERE MSE Status='Y'` | ₹ | Amber accent — compliance card |
| 5 | Average Days Pending | `AVG(Total Days)` | Decimal, 1 place | |
| 6 | Oldest Pending Bill | `MAX(Total Days)` | "X days" + BTS ID on hover | Click drills to that bill in grid |
| 7 | SLA Breaches (>15 days) | `COUNT WHERE Total Days > threshold` | Integer | Threshold configurable (default 15) |
| 8 | Data Issues Flagged | `COUNT WHERE Bill Pending with='#N/A' OR Corrected BTS Amt.<0` | Integer | Red accent, links to Data Quality panel |

**Interaction:** Every KPI card is clickable — clicking applies the corresponding filter to the rest of the dashboard (e.g., clicking "MSE-Flagged Value" filters everything below to MSE='Y'). Active filter state shown as a small "×" chip near the dashboard title.

---

## 4. Tables

### 4.1 Substation Summary Table (Section B, paired with chart)
Columns: Substation | Bill Count | Total Value (₹) | % of Grand Total | Avg Days Pending | Oldest Bill (days).
Sortable by any column (default sort: Total Value descending). Row click filters the whole dashboard to that substation. Grand Total row pinned at bottom, visually distinct (bold, shaded).

### 4.2 Status Breakdown Table (Section C, optional toggle vs. chart)
Columns: BTS Status | Count | Value (₹) | Avg Days in Status.
Default sort: Count descending.

### 4.3 Owner/Employee Leaderboard (Section D)
Columns: Employee Name | Designation | Substation | Bill Count | Total Value | Oldest Bill (days).
Top 10 by default with a "View all" expand. Row click filters to that employee.

### 4.4 Detailed Bill Register — Data Grid (Section E, the core operational table)
Columns (default visible): PG_SUBSTATION, BTS ID, Vendor Name, BTS Status, Bill Pending With, Total Days, MSE Status, Corrected BTS Amt.
Columns (available but hidden by default, user-togglable): Industry, GSTIN, PO Text, Engineer Days, Transit Days, Finance Days, Bill Type, Document Date.
Features required:
- Client-side or server-side pagination (25/50/100 rows per page).
- Column sort (multi-column shift-click sort is a nice-to-have, not mandatory).
- Row-level expand/detail drawer showing full Details-sheet fields for that BTS ID.
- Search box (free text across Vendor Name / BTS ID / Employee Name).
- Sticky header row while scrolling.
- Negative-amount rows visually flagged (see §8 Color Theme).
- Export button (see §12).

### 4.5 Data Quality Panel (small table, linked from KPI card #8)
Columns: BTS ID | Issue Type ("Unassigned Owner" / "Negative Amount" / "Missing MSE Flag") | Substation | Value.

---

## 5. Charts

| Chart | Type | Location | Data | Interaction |
|---|---|---|---|---|
| Pending Value by Substation | Horizontal bar, sorted descending, top 10 + "Others" bucket | Section B | Substation × SUM(Corrected BTS Amt.) | Click bar → filters dashboard to that substation |
| MSE vs Non-MSE Split | Donut | Section C | MSE Status × SUM(Corrected BTS Amt.) | Click segment → filters to MSE Y/N |
| Status Breakdown by Substation | Stacked horizontal bar | Section C | Substation × Status × Count (top 8 substations) | Click segment → filters to substation + status |
| Top 10 Oldest Pending Bills | Horizontal bar | Section D | BTS ID (labelled by Vendor) × Total Days | Click bar → opens bill detail drawer |
| Top 10 Employees by Pending Value | Horizontal bar | Section D | Employee × SUM(Corrected BTS Amt.) | Click bar → filters to employee |
| Days Pending Distribution | Histogram (bucketed: 0–5, 6–10, 11–15, 16–20, 20+) | Section D | Count of bills per bucket | Click bucket → filters grid to that range |
| Pending Value Trend | Line chart, one point per snapshot date | Section F (conditional — only renders once ≥2 historical snapshots exist) | Report Date × SUM(Corrected BTS Amt.) | Hover tooltip shows exact value + delta vs. prior period |

**General chart rules:**
- All charts respect the global filter state (cross-filtering) — selecting a filter in the sidebar updates every chart and table simultaneously.
- Currency values on axes/tooltips always formatted in Indian numbering (Lakh/Crore), not Western thousands/millions.
- Every chart has a "View as table" toggle for accessibility and for users who prefer numbers over visuals.
- Empty/zero-result states show a clear "No data for current filters" message with a "Clear filters" action — never a blank chart.

---

## 6. Filters

Located in the collapsible left sidebar (collapses to a filter icon + count badge on tablet/mobile, opening as an overlay drawer).

| Filter | Type | Default | Notes |
|---|---|---|---|
| Substation (PG_SUBSTATION) | Multi-select checklist with search | All selected | 26 options |
| BTS Status | Multi-select checklist | All selected | ~13 options |
| MSE Status | Segmented toggle: All / Y / N / Blank | All | |
| Bill Pending With (Employee) | Searchable multi-select | All | Typeahead for 700+ employees |
| Total Days Range | Dual-handle slider | Full range (0 to max) | Also selectable via histogram click |
| Amount Range | Dual-handle slider (log scale) | Full range | Values span ₹1,472 to ₹8.7 Cr — log scale prevents slider from being unusable |
| Report/Snapshot Date | Date picker or dropdown of available snapshots | Latest | Only shown once historical files are loaded |
| Data Quality Flag | Toggle: "Show only flagged records" | Off | Quick-access to anomalies |

**Filter behavior:**
- All filters combine with AND logic across categories, OR logic within a multi-select category.
- A persistent "Active Filters" chip bar sits directly under the header, listing every non-default filter with an individual "×" to remove it, plus a single "Clear All" action.
- Filter state is reflected in the URL (query string) so a filtered view can be bookmarked/shared.
- Filter sidebar shows a live, updating count next to each option (e.g., "Kanpur (38)") reflecting counts under the *current* combination of other filters (standard faceted-search behavior).

---

## 7. User Interactions

1. **Cross-filtering:** clicking any chart segment, table row, or KPI card applies a filter that updates all other components on the page.
2. **Drill-through:** clicking a BTS ID anywhere opens a **Bill Detail Drawer** (slide-in panel) showing the full record (all Details-sheet fields, formatted and labeled) without navigating away from the dashboard.
3. **Sort:** every table column header is clickable to sort ascending/descending.
4. **Search:** global search box in the data grid filters across key text fields instantly (debounced, client-side for datasets this size — ~175–450 rows).
5. **Hover tooltips:** every chart data point and KPI card shows a tooltip with exact values, formulas used, and (where applicable) the underlying record count.
6. **Column toggle:** the data grid lets users show/hide optional columns via a "Columns" gear menu; preference persists in local browser storage (not server-side) for that user's session.
7. **Reset view:** a single "Reset Dashboard" control clears all filters, column customizations, and sort state back to defaults.
8. **Keyboard navigation:** tab order flows logically through filters → KPI cards → charts → table; Enter/Space activates buttons; Escape closes drawers/overlays.

---

## 8. Color Theme

A restrained, high-contrast palette appropriate for a government/PSU financial-monitoring tool — professional, not playful.

| Role | Color | Usage |
|---|---|---|
| Primary brand | Deep blue (#0B3D62 or organization's official brand blue) | Header, primary buttons, chart primary series |
| Secondary/neutral | Slate gray (#4A5568) | Body text, secondary chart series, table borders |
| Success / Healthy | Green (#2F855A) | Aging within SLA, positive trend |
| Warning / MSE & Aging Amber | Amber (#DD8B00) | MSE-flagged rows, mid-range aging (6–15 days) |
| Danger / Breach | Red (#C53030) | SLA breaches (>15/20 days), negative amounts, "#N/A" owners |
| Background | Off-white (#F7F9FC) | Page background |
| Card/Panel background | White (#FFFFFF) with subtle 1px border/shadow | KPI cards, chart containers, table container |
| Text primary | Near-black (#1A202C) | Headings, key numbers |
| Text secondary | Mid-gray (#718096) | Labels, captions, helper text |

**Rules:**
- Color is never the *sole* signal for status — always paired with an icon or text label (accessibility requirement, see §19).
- Charts use a consistent, colorblind-safe categorical palette for multi-series charts (avoid pure red/green pairing for categorical distinctions; reserve red/green/amber specifically for the SLA/status semantic meaning described above).
- Dark mode is a nice-to-have, not a v1 requirement, but color tokens should be defined as variables/theme tokens from day one so dark mode can be added later without rework.

---

## 9. Typography

- **Font family:** a clean, highly legible sans-serif (e.g., Inter, Roboto, or the organization's standard corporate font if one exists) for both UI chrome and data. Avoid decorative fonts entirely — this is a financial monitoring tool.
- **Numeric figures (currency, counts):** use a font/number style with tabular (fixed-width) figures so columns of numbers align cleanly in tables and KPI cards.
- **Type scale (suggested):**
  - Dashboard title: 24px / bold
  - Section headers: 18px / semi-bold
  - KPI card headline number: 28–32px / bold
  - KPI card label: 12–13px / medium, uppercase or title case, secondary color
  - Table/body text: 14px / regular
  - Table header: 13px / semi-bold, uppercase, secondary color
  - Captions/footnotes (e.g., "as of 25.05.2026"): 12px / regular, secondary color
- **Line height:** 1.4–1.6 for body/table text for readability at density.
- **Currency formatting:** always show the ₹ symbol, Indian digit grouping (e.g., ₹1,78,93,285.68, not ₹17,893,285.68), and consistent decimal precision (2 places) across every card, table, and tooltip.

---

## 10. Responsive Behavior

| Breakpoint | Layout Behavior |
|---|---|
| Desktop (≥1200px) | Full layout as described in §2: sidebar always visible, charts paired side-by-side, KPI cards in one row of 8 |
| Laptop (992–1199px) | KPI cards wrap to 2 rows of 4; charts remain paired but narrower; sidebar remains visible but narrower |
| Tablet (768–991px) | Sidebar collapses behind a filter icon (opens as overlay/drawer); KPI cards scroll horizontally or wrap to 2×4; paired charts stack vertically |
| Mobile (<768px) | Single-column stack throughout; KPI cards become a horizontally swipeable carousel; charts render full-width and simplify (e.g., top-10 bar charts show top-5 with a "see more" link); data grid switches from a table to a **stacked card list** (one card per bill, key fields only, tap to expand) since a wide table is unusable on a small screen |

**General responsive rules:**
- No component should require horizontal scrolling to read, except the data grid on very small screens, which should instead prefer the stacked-card pattern above.
- Touch targets (buttons, filter checkboxes, chart legend items) must be at least 44×44px on touch devices.
- Charts must re-flow (not just shrink) at each breakpoint — e.g., a horizontal bar chart with 26 categories should paginate/scroll rather than compress labels unreadably.

---

## 11. Navigation

This is conceived as a **single-page dashboard**, not a multi-page app, to keep the "3 clicks to any bill" objective intact. Navigation elements:

- **Top header** stays fixed on scroll and contains: organization logo, dashboard title, current report/snapshot date, a manual "Refresh" button with last-refreshed timestamp, and a user/account icon (if authentication is in scope).
- **In-page anchor navigation:** an optional slim secondary nav bar (or a floating "jump to section" menu) with links to each of the six sections (KPIs / Substation / Status & Compliance / Aging & Owners / Bill Register / Trend) for quick scroll-to on long pages.
- **Breadcrumb-style filter trail:** described in §6, functions as a lightweight "you are here" navigation showing the current filtered state.
- **Bill Detail Drawer** (from §7) acts as the only "second level" of navigation — it opens as an overlay, not a page transition, so the user's place and filter state on the main dashboard is never lost.
- If in the future this dashboard is embedded in a larger PGCIL intranet portal with multiple reports, the header should include a simple report-switcher dropdown; this is out of scope for v1 but the header should be built to accommodate it.

---

## 12. Download Functionality

| Export | Format | Scope | Notes |
|---|---|---|---|
| Full Bill Register export | Excel (.xlsx) and CSV | Respects currently applied filters | Primary export use case — matches the working habits of the current Excel-based process |
| Substation Summary export | Excel (.xlsx) | Respects filters | Mirrors the existing Summary sheet structure for familiarity |
| Chart image export | PNG | Single chart | For inclusion in PPT/email reports |
| Full dashboard snapshot | PDF | Entire current view (KPIs + charts + tables as rendered) | For offline/management circulation — should include the report date and active filter summary printed at the top of the PDF |
| Data Quality Issues export | CSV | Flagged records only | For sending to IT/data-owner for correction |

**Rules:**
- Every export must clearly stamp the **report/snapshot date** and the **active filter criteria** in the exported file (as a header row or PDF cover text) so exported data is never mistaken for "live"/unfiltered.
- Currency values in exports use the same Indian-format, 2-decimal convention as the UI.
- Export actions should not block the UI — show a loading indicator on the export button and, for larger exports, a toast notification when the file is ready.

---

## 13. Weekly Refresh Strategy

Given the source is a periodically-generated SAP extract file (filename pattern indicates a dated snapshot, e.g., `Pending_BTS__25_05_2026.xls`), the recommended refresh strategy is:

1. **Ingestion cadence:** A new source file is expected weekly (or as generated by SAP/the responsible team). An automated or semi-automated ingestion job should:
   - Detect/receive the new file (via a shared folder, SFTP drop, or manual upload UI for the data owner).
   - Validate structure (expected sheets/columns present; row counts sane; no critical column renamed) before ingesting — reject and alert on structural mismatch (see §14).
   - Apply the same cleansing rules identified in the BA report (§6 of the prior analysis): normalize blank/missing MSE flags, flag but do not silently drop `#N/A` owners, flag negative amounts rather than excluding them.
   - Append the cleaned snapshot to a historical data store (see §17) tagged with its Report Date, rather than overwriting — this preserves history for trend charts.
2. **Dashboard data refresh:** On successful ingestion, the dashboard's "latest" view automatically points to the newest snapshot; the header's "last refreshed" timestamp updates accordingly.
3. **Manual refresh option:** A "Check for new data" button in the header lets a user manually trigger a re-check without waiting for the scheduled job, for cases where the file arrived off-cycle.
4. **Notification (optional, recommended):** On successful weekly refresh, send a summary notification (email/Teams) to the finance/regional team stating the new Total Pending Value and week-over-week delta, so stakeholders don't need to open the dashboard to get the headline number.
5. **Retention:** Keep historical snapshots indefinitely (or per organizational data-retention policy) since trend analysis (§4.7 of BA report) depends on accumulated history — a single overwritten "latest" table would destroy this capability.

---

## 14. Error Handling

| Scenario | Behavior |
|---|---|
| Source file fails to ingest (missing sheet, renamed column, corrupt file) | Dashboard continues showing the **last successfully ingested snapshot**, with a visible banner: "Latest data (as of [date]) could not be refreshed — showing data as of [last good date]." Alert sent to data/IT owner. |
| A required lookup fails (e.g., employee code not found → "#N/A") | Do not crash or drop the record — display as "Unassigned / Data Issue" and increment the Data Quality KPI card; never silently hide affected bills, since that would understate total pending exposure. |
| Filter combination yields zero results | Show a clear empty-state message ("No bills match the current filters") with a one-click "Clear Filters" action — never an unexplained blank page. |
| Network/API failure while loading dashboard | Show a full-page friendly error state with a "Retry" button; cache the last successful payload client-side (where feasible) so a transient failure doesn't force a fully blank screen on reload. |
| Export generation failure | Toast/alert: "Export failed, please try again" with a retry option; log the failure server-side for diagnosis. |
| Malformed/negative amount values | Never suppress — surface via the Data Quality panel and a distinct visual flag, since these represent real anomalies (credit notes/reversals) that finance needs visibility into, not silent exclusion. |
| Partial data load (some sheets/rows fail validation but others succeed) | Ingest and display the valid subset; clearly report the count and nature of excluded/failed records in an admin-visible log and, ideally, a small "N records excluded due to validation errors" note visible to end users. |

**General principle:** Fail loudly to the data owner/admin, fail gracefully and transparently to the end user — never fail silently.

---

## 15. Loading Behavior

- **Initial dashboard load:** Show skeleton placeholders (gray animated blocks matching the shape of KPI cards, charts, and table rows) rather than a spinner — gives the user immediate visual structure and perceived performance.
- **Progressive rendering:** KPI cards (fastest to compute) render first, followed by charts, followed by the (potentially larger) data grid — so the user gets the headline numbers within roughly 1 second even if the full detailed grid takes a moment longer.
- **Filter-triggered updates:** When a filter changes, affected components show a brief, subtle loading state (e.g., a light overlay with a small spinner on just the chart/table being updated) rather than re-loading the entire page — this should feel close to instantaneous given the dataset size (a few hundred rows).
- **Export/download actions:** Button shows an inline spinner and becomes disabled during generation; a toast confirms completion.
- **Trend panel (Section F):** If fewer than 2 historical snapshots exist yet, show an informative placeholder ("Trend analysis will appear here once at least 2 weekly snapshots are available") instead of a broken/empty chart.
- **Timeout handling:** If any data fetch exceeds a reasonable threshold (e.g., 8–10 seconds), show a "This is taking longer than usual" message with the option to keep waiting or retry, rather than an indefinite spinner.

---

## 16. Component Hierarchy

```
DashboardApp
├── Header
│   ├── Logo/Title
│   ├── SnapshotDateBadge
│   ├── RefreshControl (last-refreshed timestamp + manual refresh button)
│   └── UserMenu (if auth in scope)
├── FilterSidebar
│   ├── SubstationFilter
│   ├── StatusFilter
│   ├── MSEStatusToggle
│   ├── EmployeeFilter
│   ├── DaysRangeSlider
│   ├── AmountRangeSlider
│   ├── SnapshotDatePicker (conditional on history availability)
│   └── DataQualityToggle
├── ActiveFilterChipBar
├── MainContent
│   ├── KPICardRow
│   │   └── KPICard × 8
│   ├── SectionB_SubstationOverview
│   │   ├── SubstationBarChart
│   │   └── SubstationSummaryTable
│   ├── SectionC_StatusAndCompliance
│   │   ├── MSEDonutChart
│   │   └── StatusBreakdownChart (+ table toggle)
│   ├── SectionD_AgingAndOwnership
│   │   ├── OldestBillsChart
│   │   ├── EmployeeLeaderboardChart
│   │   ├── EmployeeLeaderboardTable
│   │   └── DaysHistogram
│   ├── SectionE_BillRegister
│   │   ├── GridToolbar (search, column toggle, export button)
│   │   ├── DataGrid
│   │   └── BillDetailDrawer (overlay, mounted on demand)
│   ├── SectionF_TrendPanel (conditional)
│   │   └── PendingValueTrendChart
│   └── DataQualityPanel (linked from KPI #8)
└── GlobalComponents
    ├── ToastNotificationHost
    ├── LoadingSkeletons (per-section)
    └── ErrorBanner (global, for stale-data/refresh-failure states)
```

**Design principle:** Every chart/table component subscribes to a single shared **FilterState** object (see §17) rather than maintaining independent local filter copies — this is what enables consistent cross-filtering across the whole page.

---

## 17. Data Flow

```
[Weekly SAP Export File]
        │  (ingestion job: validate → cleanse → tag with Report Date)
        ▼
[Historical Data Store]  (append-only, one record set per snapshot date)
        │
        ▼
[Backend API / Data Service]
   - Serves the "latest" snapshot by default
   - Serves aggregated endpoints (by substation, by status, by employee, by day-bucket)
   - Serves the raw/detailed bill-register endpoint (paginated)
   - Serves historical time-series endpoint (for trend panel)
        │
        ▼
[Frontend: FilterState (shared/global store)]
        │
        ├──> KPICardRow (subscribes, recalculates on filter change)
        ├──> Charts (subscribe, request/recompute aggregates on filter change)
        ├──> Tables/DataGrid (subscribe, request/recompute filtered rows)
        └──> URL Query Sync (reflects FilterState for bookmarking/sharing)
```

**Key data-flow principles:**
1. **Single source of truth for filters:** a centralized filter/state store (e.g., a context/store pattern) that every component reads from and dispatches updates to — no component computes its own independent filtered subset from raw data.
2. **Aggregation location:** for a dataset this size (hundreds of rows), aggregation (sums, counts, group-bys) can reasonably happen client-side once the base dataset is loaded; if the historical store grows very large (many years of weekly snapshots × hundreds of rows), aggregation should move server-side with the frontend requesting only pre-aggregated results per filter state.
3. **Data transformation/cleansing happens once, at ingestion** (§13/§14), not repeatedly in the frontend — the frontend should always work with an already-cleaned, already-flagged dataset (e.g., `ownerResolved: false` as an explicit field rather than the frontend needing to detect "#N/A" strings itself).
4. **Historical snapshots are immutable** once ingested — corrections to a past snapshot's data should be modeled as a new corrective record/note, not an in-place edit, to preserve trend integrity.

---

## 18. Performance Requirements

| Requirement | Target |
|---|---|
| Initial dashboard load (KPI cards visible) | < 1.5 seconds on a standard office network connection |
| Full dashboard load (all charts + first page of grid) | < 3 seconds |
| Filter-change response time | < 500ms perceived update for any single filter change, given current dataset scale (hundreds of rows) |
| Data grid scroll/pagination | No jank; virtualized rendering recommended if displaying more than ~100 rows at once |
| Export generation (Excel/PDF) | < 5 seconds for current dataset scale; show progress indicator beyond 2 seconds |
| Historical data growth | Design the data store and aggregation approach to remain performant as snapshots accumulate weekly over multiple years (tens of thousands of historical rows) — this is the main long-term scaling risk given the small current dataset |
| Concurrent users | Should comfortably support the expected internal user base (regional finance + engineering staff, likely tens of concurrent users) without degradation |

**Recommendations:**
- Cache aggregated results (e.g., substation totals) server-side with a short TTL or invalidate-on-refresh strategy, rather than recomputing from raw rows on every request.
- Use pagination/virtualization for the Bill Register grid from day one, even though current row counts (~174–450) don't strictly require it — this future-proofs against dataset growth.
- Lazy-load the Trend panel and its historical dataset only when the user scrolls to/opens that section, since it is the least frequently needed view on a day-to-day basis.

---

## 19. Accessibility Considerations

- **WCAG 2.1 AA** as the minimum compliance target, appropriate for a PSU/government-adjacent internal tool.
- **Color independence:** every status/severity indicator (SLA breach, MSE flag, negative amount, data-quality issue) must be conveyed by an icon and/or text label in addition to color — never color alone (directly relevant given the red/amber/green scheme in §8).
- **Keyboard navigation:** every interactive element (filters, chart data points where feasible, table rows, drawer, export buttons) must be reachable and operable via keyboard alone, with a visible focus indicator.
- **Screen reader support:** all KPI cards, chart summaries, and table headers must have descriptive ARIA labels; each chart should offer a "View as table" alternative (per §5) as the primary accessible-data-access path, since complex charts are difficult to expose meaningfully to screen readers otherwise.
- **Text contrast:** minimum 4.5:1 contrast ratio for body text and 3:1 for large text/graphical elements against their backgrounds, validated against the color theme in §8.
- **Resizable text:** UI must remain usable with browser text zoomed to 200% without breaking layout or hiding content.
- **Motion/animation:** keep transitions (drawer slide-in, skeleton loaders) subtle and respect a user's OS-level "reduce motion" preference.
- **Form/filter labeling:** every filter control has a visible, programmatically associated label (not placeholder-text-only), and slider controls announce their current selected range to assistive technology.
- **Error messaging:** all error/empty states (§14/§15) must be announced to screen readers (e.g., via ARIA live regions), not conveyed by visual styling alone.

---

## 20. Suggested Project Structure

A high-level, framework-agnostic folder structure (illustrative naming only — no code provided, per instructions):

```
bts-pending-dashboard/
├── data-ingestion/
│   ├── ingestion-job/              # scheduled/triggered job that reads the weekly source file
│   ├── validators/                 # schema/structure validation rules (expected sheets/columns)
│   ├── cleansing-rules/            # MSE-blank handling, #N/A owner flagging, negative-amount flagging
│   └── historical-store-writer/    # appends cleaned snapshot with Report Date tag
│
├── backend-api/
│   ├── endpoints/
│   │   ├── kpi-summary/
│   │   ├── substation-aggregates/
│   │   ├── status-aggregates/
│   │   ├── employee-aggregates/
│   │   ├── bill-register/          # paginated detailed records
│   │   ├── bill-detail/            # single BTS ID full record, for the drawer
│   │   ├── trend-timeseries/
│   │   └── data-quality/
│   ├── services/                   # aggregation/business-logic layer
│   └── data-access/                # historical store query layer
│
├── frontend-app/
│   ├── components/
│   │   ├── header/
│   │   ├── filter-sidebar/
│   │   ├── kpi-cards/
│   │   ├── charts/
│   │   │   ├── substation-bar-chart/
│   │   │   ├── mse-donut-chart/
│   │   │   ├── status-stacked-bar/
│   │   │   ├── oldest-bills-chart/
│   │   │   ├── employee-leaderboard-chart/
│   │   │   ├── days-histogram/
│   │   │   └── trend-line-chart/
│   │   ├── tables/
│   │   │   ├── substation-summary-table/
│   │   │   ├── status-breakdown-table/
│   │   │   ├── employee-leaderboard-table/
│   │   │   └── data-quality-table/
│   │   ├── data-grid/              # Bill Register + Bill Detail Drawer
│   │   └── shared/                 # buttons, toasts, skeleton loaders, chips
│   ├── state/
│   │   ├── filter-store/           # centralized FilterState
│   │   └── url-sync/
│   ├── services/                   # API client layer
│   ├── theme/                      # color tokens, typography scale (from §8/§9)
│   └── utils/
│       ├── currency-formatting/    # Indian numbering, ₹ formatting
│       └── date-formatting/
│
├── exports/
│   ├── excel-export/
│   ├── csv-export/
│   ├── pdf-export/
│   └── chart-image-export/
│
├── docs/
│   ├── business-analysis-report.md      # the prior BA document
│   ├── dashboard-specification.md       # this document
│   └── data-dictionary.md               # field-level definitions from source workbook
│
└── config/
    ├── refresh-schedule-config/
    ├── sla-threshold-config/            # e.g., the 15-day breach threshold, made configurable
    └── environment-config/
```

**Structural principles:**
- Clear separation between **ingestion** (batch, scheduled), **backend API** (serving/aggregation), and **frontend** (presentation) so each can be developed, tested, and scaled independently.
- Configuration (SLA thresholds, refresh schedule) is externalized, not hardcoded, since business stakeholders are likely to adjust the "SLA breach" day threshold after seeing the live dashboard.
- `docs/` keeps the BA report and this specification alongside the codebase so requirements traceability is maintained as the project evolves.

---

*End of Dashboard Specification Document.*
