"""
Insurance Product Expense Allocation Model
============================================
Allocates company expenses across 15 products using 22 expense pools
with volume-based drivers. Produces profitability analysis per product.
"""

import numpy as np
import pandas as pd
from tabulate import tabulate

np.random.seed(42)

# =============================================================================
# Section 1: Define Products, Expense Pools, and Volume Driver Mappings
# =============================================================================

PRODUCTS = [
    "Auto Personal",
    "Auto Commercial",
    "Homeowners",
    "Renters",
    "Umbrella",
    "General Liability",
    "Professional Liability",
    "Workers Comp",
    "Commercial Property",
    "BOP",
    "Life Term",
    "Life Whole",
    "Disability",
    "Health Group",
    "Health Individual",
]

EXPENSE_POOLS = {
    # Category: Claims
    "Claims Adjusting":       {"category": "Claims",           "total": 18_500_000, "driver": "claim_count"},
    "Claims Legal":           {"category": "Claims",           "total":  9_200_000, "driver": "claim_count"},
    "Claims Processing":      {"category": "Claims",           "total":  7_800_000, "driver": "claim_count"},
    # Category: Underwriting
    "UW Salaries":            {"category": "Underwriting",     "total": 14_000_000, "driver": "submission_count"},
    "UW Systems":             {"category": "Underwriting",     "total":  6_500_000, "driver": "submission_count"},
    "UW Data/Analytics":      {"category": "Underwriting",     "total":  4_200_000, "driver": "policy_count"},
    # Category: Policy Admin
    "Policy Servicing":       {"category": "Policy Admin",     "total":  8_000_000, "driver": "policy_count"},
    "Billing":                {"category": "Policy Admin",     "total":  5_500_000, "driver": "policy_count"},
    "Document Management":    {"category": "Policy Admin",     "total":  3_200_000, "driver": "certificate_count"},
    # Category: IT
    "Infrastructure":         {"category": "IT",               "total": 11_000_000, "driver": "policy_count_weighted"},
    "App Development":        {"category": "IT",               "total":  8_500_000, "driver": "policy_count_weighted"},
    "Cybersecurity":          {"category": "IT",               "total":  5_000_000, "driver": "headcount"},
    # Category: Sales & Marketing
    "Agent Commissions":      {"category": "Sales & Marketing","total": 22_000_000, "driver": "premium_volume"},
    "Advertising":            {"category": "Sales & Marketing","total":  6_000_000, "driver": "new_business_count"},
    "Digital Marketing":      {"category": "Sales & Marketing","total":  4_500_000, "driver": "new_business_count"},
    # Category: Corporate
    "Finance":                {"category": "Corporate",        "total":  5_800_000, "driver": "premium_volume"},
    "HR":                     {"category": "Corporate",        "total":  4_000_000, "driver": "fte_count"},
    "Legal":                  {"category": "Corporate",        "total":  3_500_000, "driver": "premium_volume"},
    "Facilities":             {"category": "Corporate",        "total":  6_200_000, "driver": "fte_count"},
    "Executive":              {"category": "Corporate",        "total":  7_500_000, "driver": "equal_spread"},
    "Compliance":             {"category": "Corporate",        "total":  3_800_000, "driver": "premium_volume"},
    "Actuarial":              {"category": "Corporate",        "total":  4_500_000, "driver": "policy_count"},
}

# =============================================================================
# Section 2: Generate Realistic Sample Data
# =============================================================================

def generate_sample_data():
    """Generate realistic volume driver data, premiums, and losses per product."""

    # Base volumes per product (tuned for realism)
    data = {
        "product": PRODUCTS,
        #                          AutoP   AutoC   Home   Rent   Umbr   GL     PL     WC     CP     BOP    LT     LW     Dis    HG     HI
        "policy_count":           [85000,  22000,  52000, 38000,  9500, 12000,  8000, 15000, 10000, 14000, 20000, 12000, 11000, 6000,  18000],
        "claim_count":            [28000,   7500, 12000,  4200,   800,  3500,  1800,  6200,  2800,  3000,  1500,   900,  2200,  8500,   5500],
        "submission_count":       [95000,  28000, 58000, 45000, 11000, 15000, 10000, 18000, 13000, 17000, 25000, 15000, 14000, 7500,  22000],
        "certificate_count":     [85000,  25000, 52000, 38000,  9500, 18000, 12000, 22000, 15000, 20000, 20000, 12000, 11000, 8000,  18000],
        "new_business_count":    [18000,   4500, 10000,  9500,  2000,  2500,  1600,  3000,  2200,  3200,  5000,  2800,  2500,  1200,   4500],
        "premium_volume":        [380e6,  145e6, 260e6,  42e6,  28e6, 110e6,  85e6, 165e6,  95e6,  72e6, 130e6, 105e6,  55e6, 210e6,  88e6],
        "fte_count":             [   85,    35,    55,    25,    10,    30,    22,    40,    25,    28,    32,    20,    18,    45,    30],
        "headcount":             [  120,    50,    75,    30,    12,    40,    28,    55,    32,    35,    40,    25,    22,    60,    38],
    }

    df = pd.DataFrame(data)

    # IT weight: commercial lines get 1.3x weight, personal 1.0x, life/health 0.8x
    it_weights = [1.0, 1.3, 1.0, 1.0, 1.0, 1.3, 1.3, 1.3, 1.3, 1.3, 0.8, 0.8, 0.8, 0.8, 0.8]
    df["policy_count_weighted"] = df["policy_count"] * it_weights

    # Equal spread driver (each product gets equal share)
    df["equal_spread"] = 1.0

    # Loss data: loss ratio varies by product line
    loss_ratios = [0.68, 0.65, 0.62, 0.48, 0.35, 0.60, 0.55, 0.70, 0.58, 0.56,
                   0.42, 0.38, 0.65, 0.82, 0.78]
    df["loss_ratio_assumed"] = loss_ratios
    df["incurred_losses"] = df["premium_volume"] * df["loss_ratio_assumed"]

    return df


# =============================================================================
# Section 3: Proportional Allocation Engine
# =============================================================================

def run_allocation(product_data):
    """Allocate each expense pool to products based on volume drivers."""

    allocation_results = []

    for pool_name, pool_info in EXPENSE_POOLS.items():
        driver = pool_info["driver"]
        pool_total = pool_info["total"]
        category = pool_info["category"]

        driver_values = product_data[driver].values
        driver_total = driver_values.sum()

        if driver_total == 0:
            shares = np.zeros(len(PRODUCTS))
        else:
            shares = driver_values / driver_total

        allocated = shares * pool_total

        for i, product in enumerate(PRODUCTS):
            allocation_results.append({
                "expense_pool": pool_name,
                "category": category,
                "driver": driver,
                "pool_total": pool_total,
                "product": product,
                "driver_value": driver_values[i],
                "driver_total": driver_total,
                "share_pct": shares[i],
                "allocated_expense": allocated[i],
            })

    return pd.DataFrame(allocation_results)


# =============================================================================
# Section 4: Calculate Profitability Metrics
# =============================================================================

def calculate_profitability(product_data, allocation_df):
    """Compute per-product profitability metrics."""

    product_expenses = (
        allocation_df.groupby("product")["allocated_expense"]
        .sum()
        .reset_index()
        .rename(columns={"allocated_expense": "total_allocated_expenses"})
    )

    prof = product_data[["product", "premium_volume", "incurred_losses", "loss_ratio_assumed"]].copy()
    prof = prof.merge(product_expenses, on="product")

    prof["underwriting_profit"] = prof["premium_volume"] - prof["incurred_losses"] - prof["total_allocated_expenses"]
    prof["expense_ratio"] = prof["total_allocated_expenses"] / prof["premium_volume"]
    prof["loss_ratio"] = prof["incurred_losses"] / prof["premium_volume"]
    prof["combined_ratio"] = prof["loss_ratio"] + prof["expense_ratio"]
    prof["profit_margin"] = prof["underwriting_profit"] / prof["premium_volume"]

    prof = prof.sort_values("underwriting_profit", ascending=False).reset_index(drop=True)
    return prof


# =============================================================================
# Section 5: Output Formatted Tables and Export to CSV
# =============================================================================

def print_pool_summary(allocation_df):
    """Print summary showing each pool's total and verify full allocation."""
    pool_summary = (
        allocation_df.groupby(["category", "expense_pool"])
        .agg(pool_total=("pool_total", "first"),
             total_allocated=("allocated_expense", "sum"),
             driver=("driver", "first"))
        .reset_index()
    )
    pool_summary["variance"] = pool_summary["pool_total"] - pool_summary["total_allocated"]

    print("\n" + "=" * 90)
    print("EXPENSE POOL ALLOCATION SUMMARY")
    print("=" * 90)

    display = pool_summary[["category", "expense_pool", "driver", "pool_total", "total_allocated", "variance"]].copy()
    display["pool_total"] = display["pool_total"].map("${:,.0f}".format)
    display["total_allocated"] = display["total_allocated"].map("${:,.0f}".format)
    display["variance"] = display["variance"].map("${:,.2f}".format)
    display.columns = ["Category", "Expense Pool", "Driver", "Pool Total", "Allocated", "Variance"]

    print(tabulate(display, headers="keys", tablefmt="grid", showindex=False))

    total_expenses = pool_summary["pool_total"].sum()
    total_allocated = pool_summary["total_allocated"].sum()
    print(f"\nTotal Expenses: ${total_expenses:,.0f}")
    print(f"Total Allocated: ${total_allocated:,.0f}")
    print(f"Variance: ${total_expenses - total_allocated:,.2f}")


def print_allocation_detail(allocation_df):
    """Print a pivot table of allocations: pools as rows, products as columns."""
    pivot = allocation_df.pivot_table(
        index="expense_pool", columns="product", values="allocated_expense", aggfunc="sum"
    )

    print("\n" + "=" * 90)
    print("ALLOCATION DETAIL (Pool x Product) — Top-level view")
    print("=" * 90)

    # Show abbreviated version (formatted in thousands)
    display = (pivot / 1000).round(0).astype(int)
    display["TOTAL"] = display.sum(axis=1)
    print(tabulate(display, headers="keys", tablefmt="grid", showindex=True))
    print("(Values in $thousands)")


def print_profitability(profitability_df):
    """Print formatted profitability summary."""
    print("\n" + "=" * 90)
    print("PRODUCT PROFITABILITY SUMMARY (sorted by underwriting profit)")
    print("=" * 90)

    display = profitability_df.copy()
    display["premium_volume"] = display["premium_volume"].map("${:,.0f}".format)
    display["incurred_losses"] = display["incurred_losses"].map("${:,.0f}".format)
    display["total_allocated_expenses"] = display["total_allocated_expenses"].map("${:,.0f}".format)
    display["underwriting_profit"] = display["underwriting_profit"].map("${:,.0f}".format)
    display["expense_ratio"] = display["expense_ratio"].map("{:.1%}".format)
    display["loss_ratio"] = display["loss_ratio"].map("{:.1%}".format)
    display["combined_ratio"] = display["combined_ratio"].map("{:.1%}".format)
    display["profit_margin"] = display["profit_margin"].map("{:.1%}".format)

    display = display.rename(columns={
        "product": "Product",
        "premium_volume": "Premium",
        "incurred_losses": "Losses",
        "total_allocated_expenses": "Expenses",
        "underwriting_profit": "UW Profit",
        "expense_ratio": "Expense %",
        "loss_ratio": "Loss %",
        "combined_ratio": "Combined %",
        "profit_margin": "Margin",
    })

    cols = ["Product", "Premium", "Losses", "Expenses", "UW Profit",
            "Loss %", "Expense %", "Combined %", "Margin"]
    print(tabulate(display[cols], headers="keys", tablefmt="grid", showindex=False))


def export_csv(allocation_df, profitability_df):
    """Export results to CSV files."""
    allocation_df.to_csv("product_allocation/allocation_detail.csv", index=False)
    profitability_df.to_csv("product_allocation/profitability_summary.csv", index=False)

    # Also export pivot
    pivot = allocation_df.pivot_table(
        index="expense_pool", columns="product", values="allocated_expense", aggfunc="sum"
    )
    pivot.to_csv("product_allocation/allocation_pivot.csv")

    print("\nExported CSV files:")
    print("  - product_allocation/allocation_detail.csv")
    print("  - product_allocation/profitability_summary.csv")
    print("  - product_allocation/allocation_pivot.csv")


# =============================================================================
# Main
# =============================================================================

def main():
    print("Insurance Product Expense Allocation Model")
    print("=" * 50)

    # Generate data
    product_data = generate_sample_data()
    print(f"\nProducts: {len(PRODUCTS)}")
    print(f"Expense Pools: {len(EXPENSE_POOLS)}")
    total_expenses = sum(p["total"] for p in EXPENSE_POOLS.values())
    print(f"Total Expenses to Allocate: ${total_expenses:,.0f}")
    total_premium = product_data["premium_volume"].sum()
    print(f"Total Premium Volume: ${total_premium:,.0f}")

    # Run allocation
    allocation_df = run_allocation(product_data)

    # Calculate profitability
    profitability_df = calculate_profitability(product_data, allocation_df)

    # Print results
    print_pool_summary(allocation_df)
    print_allocation_detail(allocation_df)
    print_profitability(profitability_df)

    # Export
    export_csv(allocation_df, profitability_df)

    print("\nDone.")


if __name__ == "__main__":
    main()
