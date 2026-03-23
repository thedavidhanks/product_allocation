# Anaplan Blueprint: Insurance Product Expense Allocation Model

## Overview

This document describes how to implement the expense allocation model in Anaplan. The model allocates company expenses across 15 insurance products using 22 expense pools with volume-based drivers, then calculates product-level profitability.

---

## 1. List Definitions

### Products List
- **List Name:** `Products`
- **Type:** Flat list (no hierarchy needed initially; add LOB hierarchy later if desired)
- **Members:** Auto Personal, Auto Commercial, Homeowners, Renters, Umbrella, General Liability, Professional Liability, Workers Comp, Commercial Property, BOP, Life Term, Life Whole, Disability, Health Group, Health Individual
- **Properties:**
  - `Line of Business` (text) — e.g., Personal, Commercial, Life, Health
  - `Active` (boolean)

### Expense Pools List
- **List Name:** `Expense Pools`
- **Type:** Flat list with parent hierarchy
- **Members:** 22 pools (Claims Adjusting, Claims Legal, ... Compliance)
- **Properties:**
  - `Category` (text) — Claims, Underwriting, Policy Admin, IT, Sales & Marketing, Corporate
  - `Assigned Driver` (list-formatted, references Volume Drivers list)
  - `Pool Total Amount` (number) — or sourced from a module

### Volume Drivers List
- **List Name:** `Volume Drivers`
- **Type:** Flat list
- **Members:** claim_count, submission_count, policy_count, certificate_count, new_business_count, premium_volume, fte_count, headcount, policy_count_weighted, equal_spread
- **Properties:**
  - `Description` (text)
  - `Source Module` (text) — where actuals are maintained

### Versions List (System)
- Use Anaplan's built-in **Versions** dimension
- Members: Actual, Budget, Forecast
- Switchover settings for Actual vs. Forecast by month

---

## 2. Module Structure

### Module 1: `EXP01 — Expense Pool Totals`
- **Dimensions:** Expense Pools × Versions
- **Time:** Monthly or Annual (depending on reporting needs)
- **Line Items:**
  - `Pool Total` (number, currency) — total expense for each pool
  - `Assigned Driver` (list-formatted → Volume Drivers) — lookup from list property or editable here
- **Data Entry:** Import actuals from GL; manually enter budget
- **Notes:** This is the source of truth for how much each pool costs

### Module 2: `VOL01 — Volume Driver Data`
- **Dimensions:** Products × Volume Drivers × Versions
- **Time:** Monthly or Annual
- **Line Items:**
  - `Driver Volume` (number) — the raw volume value per product per driver
- **Data Entry:** Import from operational systems or manual entry
- **Notes:** One cell per product-driver combination. For "equal_spread," enter 1 for every product.

### Module 3: `VOL02 — Driver Totals`
- **Dimensions:** Volume Drivers × Versions
- **Time:** Matches VOL01
- **Line Items:**
  - `Total Volume` = `SUM(VOL01.Driver Volume)` across Products dimension
- **Purpose:** Denominator for share calculations

### Module 4: `ALLOC01 — Allocation Ratios`
- **Dimensions:** Products × Expense Pools × Versions
- **Time:** Matches above
- **Line Items:**
  - `Applicable Driver` = `Expense Pools.Assigned Driver` (lookup from list property)
  - `Product Driver Volume` = `VOL01.Driver Volume[LOOKUP: Applicable Driver]`
  - `Total Driver Volume` = `VOL02.Total Volume[LOOKUP: Applicable Driver]`
  - `Allocation Share` = `Product Driver Volume / Total Driver Volume`
    - Handle division by zero: `IF Total Driver Volume = 0 THEN 0 ELSE Product Driver Volume / Total Driver Volume`
- **Notes:** This is the core calculation module. Uses LOOKUP to dynamically reference the correct driver per pool.

### Module 5: `ALLOC02 — Allocated Expenses`
- **Dimensions:** Products × Expense Pools × Versions
- **Time:** Matches above
- **Line Items:**
  - `Pool Total` = `EXP01.Pool Total` (lookup across Expense Pools)
  - `Allocation Share` = `ALLOC01.Allocation Share`
  - `Allocated Expense` = `Pool Total × Allocation Share`
- **Notes:** This gives the dollar allocation per product per pool.

### Module 6: `PROF01 — Product Profitability`
- **Dimensions:** Products × Versions
- **Time:** Matches above
- **Line Items:**
  - `Premium Volume` (number, currency) — imported or entered
  - `Incurred Losses` (number, currency) — imported or entered
  - `Total Allocated Expenses` = `SUM(ALLOC02.Allocated Expense)` across Expense Pools
  - `Underwriting Profit` = `Premium Volume - Incurred Losses - Total Allocated Expenses`
  - `Loss Ratio` = `Incurred Losses / Premium Volume`
  - `Expense Ratio` = `Total Allocated Expenses / Premium Volume`
  - `Combined Ratio` = `Loss Ratio + Expense Ratio`
  - `Profit Margin` = `Underwriting Profit / Premium Volume`
- **Notes:** Summary-level profitability. Add conditional formatting for combined ratio > 100%.

### Module 7: `VALID01 — Validation & Balancing`
- **Dimensions:** Expense Pools × Versions
- **Line Items:**
  - `Pool Total` = `EXP01.Pool Total`
  - `Sum of Allocations` = `SUM(ALLOC02.Allocated Expense)` across Products
  - `Variance` = `Pool Total - Sum of Allocations`
  - `Is Balanced` (boolean) = `ABS(Variance) < 0.01`
- **Purpose:** Audit check — every pool must fully allocate. Flag any variance.

---

## 3. Key Anaplan Formulas

### Allocation Share (ALLOC01)
```
Allocation Share = IF VOL02.Total Volume[LOOKUP: Applicable Driver] = 0
    THEN 0
    ELSE VOL01.Driver Volume[LOOKUP: Applicable Driver]
         / VOL02.Total Volume[LOOKUP: Applicable Driver]
```

### Allocated Expense (ALLOC02)
```
Allocated Expense = EXP01.Pool Total × ALLOC01.Allocation Share
```

### Combined Ratio (PROF01)
```
Combined Ratio = IF Premium Volume = 0 THEN 0
    ELSE (Incurred Losses + Total Allocated Expenses) / Premium Volume
```

---

## 4. Dashboard Layout

### Page 1: Allocation Overview
- **Grid 1 (top):** Expense Pool Totals — show EXP01 with pool name, category, assigned driver, and total amount
- **Grid 2 (bottom):** Allocation pivot — ALLOC02 pivoted with Expense Pools on rows, Products on columns, showing Allocated Expense
- **Filter bar:** Version selector (Actual / Budget / Forecast)

### Page 2: Product Profitability
- **Chart (top):** Horizontal bar chart of Underwriting Profit by Product, color-coded by positive/negative
- **Grid (bottom):** PROF01 full detail — Premium, Losses, Expenses, UW Profit, Loss %, Expense %, Combined %, Margin
- **KPI cards:** Total company premium, total expenses, overall combined ratio
- **Conditional formatting:** Combined ratio > 100% in red

### Page 3: Driver Analysis
- **Grid:** VOL01 — Volume Driver Data, Products on rows, Volume Drivers on columns
- **Chart:** Stacked bar showing allocation share by expense category per product
- **Purpose:** Understand what drives each product's expense load

### Page 4: Validation
- **Grid:** VALID01 — one row per expense pool showing Pool Total, Allocated Total, and Variance
- **Conditional formatting:** Variance != 0 highlighted red
- **Purpose:** Audit and sign-off

### Page 5: Driver Maintenance
- **Input grid:** Editable view of VOL01 for budget/forecast entry
- **Dropdown:** Filter by Volume Driver to focus entry
- **Purpose:** Planning team enters projected volumes for budget scenarios

---

## 5. Import Sources

| Import Name | Target Module | Source | Format |
|---|---|---|---|
| GL Expense Actuals | EXP01 — Pool Total | Flat file from GL system | CSV: Pool Name, Period, Amount |
| Policy Counts | VOL01 — Driver Volume (policy_count) | Policy admin system | CSV: Product, Period, Count |
| Claim Counts | VOL01 — Driver Volume (claim_count) | Claims system | CSV: Product, Period, Count |
| Submission Counts | VOL01 — Driver Volume (submission_count) | UW system | CSV: Product, Period, Count |
| Premium Actuals | PROF01 — Premium Volume | Finance/actuarial | CSV: Product, Period, Premium |
| Loss Actuals | PROF01 — Incurred Losses | Claims/actuarial | CSV: Product, Period, Losses |
| Headcount/FTE | VOL01 — Driver Volume (fte_count, headcount) | HR system | CSV: Product, Period, Count |
| New Business | VOL01 — Driver Volume (new_business_count) | Sales system | CSV: Product, Period, Count |

---

## 6. Key Considerations

### Versioning
- Use Anaplan's native **Versions** dimension with at least: Actual, Budget, Forecast
- Configure switchover so months in the past use Actual, future months use Forecast
- Budget version is a separate planning cycle — lock after approval

### Time Dimensionality
- Model at **monthly** granularity to align with GL close
- Use Anaplan time settings: fiscal year start, weekly vs. monthly
- Summary line items auto-roll up to quarters and years
- Driver volumes may come in monthly or need to be spread from annual plans

### Driver Maintenance
- The mapping of Expense Pool → Driver is a critical business decision
- Store the mapping as a list property on Expense Pools so it can be changed without formula edits
- Consider allowing the mapping to vary by Version (e.g., Budget uses different drivers than Actual)
- Document driver definitions and data sources for audit trail

### Scalability
- Current model: 15 Products × 22 Pools = 330 allocation cells (very small)
- Can easily scale to 50+ products and 50+ pools
- If adding sub-product granularity (e.g., state-level), consider using a composite list or subsidiary model to avoid workspace bloat

### Security & Access
- Finance team: full read/write on EXP01, PROF01
- Operations teams: read/write on VOL01 for their respective drivers
- Executive dashboards: read-only on Pages 1–2
- Model builders: full access to ALLOC01, ALLOC02, VALID01

### Audit Trail
- Enable Anaplan's audit log for all data entry modules
- Use the VALID01 module as a sign-off checkpoint each period
- Consider adding a "Last Updated" timestamp line item to key modules

### Future Enhancements
- **Multi-step allocation:** Some pools could first allocate to departments, then to products
- **Activity-based costing:** Replace simple volume drivers with activity-based rates
- **What-if scenarios:** Add scenario versions to test different driver mixes or expense levels
- **Trend analysis:** Add YoY comparison line items in PROF01
- **Sub-product detail:** Break products into sub-segments (e.g., Auto Personal by state)
