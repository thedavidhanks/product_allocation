# Insurance Product Expense Allocation Model

Allocates company expenses across 15 insurance products using 22 expense pools with volume-based drivers, then produces per-product profitability analysis.

## What It Does

The model takes total expense amounts for 22 cost pools (Claims, Underwriting, Policy Admin, IT, Sales & Marketing, Corporate) and distributes them proportionally across 15 insurance product lines based on volume drivers like policy count, claim count, premium volume, headcount, and others.

It then calculates profitability metrics for each product:
- Underwriting profit
- Loss ratio, expense ratio, combined ratio
- Profit margin

## Products

Auto Personal, Auto Commercial, Homeowners, Renters, Umbrella, General Liability, Professional Liability, Workers Comp, Commercial Property, BOP, Life Term, Life Whole, Disability, Health Group, Health Individual

## Expense Categories & Drivers

| Category | Example Pools | Drivers Used |
|---|---|---|
| Claims | Adjusting, Legal, Processing | claim_count |
| Underwriting | Salaries, Systems, Data/Analytics | submission_count, policy_count |
| Policy Admin | Servicing, Billing, Document Mgmt | policy_count, certificate_count |
| IT | Infrastructure, App Dev, Cybersecurity | policy_count_weighted, headcount |
| Sales & Marketing | Commissions, Advertising, Digital | premium_volume, new_business_count |
| Corporate | Finance, HR, Legal, Facilities, etc. | premium_volume, fte_count, equal_spread |

## Requirements

- Python 3.x
- pandas
- numpy
- tabulate

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```bash
python product_allocation/allocation_model.py
```

The script will:

1. Generate sample volume and premium data for all 15 products
2. Allocate $161.2M in total expenses across products using proportional drivers
3. Print three formatted reports to the console:
   - **Expense Pool Allocation Summary** — verifies each pool is fully allocated with zero variance
   - **Allocation Detail** — pivot table showing allocated dollars (in $thousands) by pool and product
   - **Product Profitability Summary** — premium, losses, expenses, underwriting profit, and key ratios per product
4. Export results to CSV files:
   - `allocation_detail.csv` — one row per pool-product combination with driver values and shares
   - `profitability_summary.csv` — per-product profitability metrics
   - `allocation_pivot.csv` — pool-by-product allocation matrix

## Output Files

| File | Description |
|---|---|
| `allocation_detail.csv` | Full allocation detail: pool, category, driver, driver values, share %, and allocated expense per product |
| `profitability_summary.csv` | Product-level profitability: premium, losses, allocated expenses, UW profit, ratios |
| `allocation_pivot.csv` | Expense pools as rows, products as columns, allocated dollars as values |

## Anaplan Blueprint

See `anaplan_blueprint.md` for a detailed guide on implementing this model in Anaplan, including list definitions, module structure, formulas, dashboard layouts, and import source specifications.

## Customization

- **Products**: Edit the `PRODUCTS` list in `allocation_model.py`
- **Expense pools**: Modify the `EXPENSE_POOLS` dictionary to change pool names, totals, categories, or driver assignments
- **Volume data**: Update `generate_sample_data()` with actual operational data or replace it with a CSV import
- **Drivers**: Add new drivers by including them in the sample data and referencing them in `EXPENSE_POOLS`
