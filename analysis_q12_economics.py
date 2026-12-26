import pandas as pd
import numpy as np
from scipy import stats
import json

# --------------------------------------------------
# 1. Load data
# --------------------------------------------------
customers = pd.read_csv("cleaned_data/experiment_customer_results.csv")
orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/cleaned_refunds.csv")
rider_costs = pd.read_csv("cost_rider_by_hour.csv")
stores = pd.read_csv("stores.csv")

with open("cost_sheet.json") as f:
    costs = json.load(f)

# --------------------------------------------------
# 2. Keep only post-launch night orders
# --------------------------------------------------
orders = orders[
    (orders["since_launch"] == True) &
    (orders["is_night"] == True)
].copy()

refunds = refunds[
    (refunds["original_since_launch"] == True) &
    (refunds["original_is_night"] == True)
].copy()

# Link refunds to their original orders
refund_totals = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .rename("refund_gmv")
)

orders = orders.merge(
    refund_totals,
    left_on="order_id",
    right_index=True,
    how="left"
)

orders["refund_gmv"] = orders["refund_gmv"].fillna(0)

# --------------------------------------------------
# 3. Calculate contribution per night order
# --------------------------------------------------
orders = orders.merge(
    rider_costs,
    left_on="order_hour_ist",
    right_on="hour",
    how="left"
)

orders["net_gmv"] = orders["gmv"] + orders["refund_gmv"]

orders["net_revenue"] = (
    costs["gross_margin_on_goods"] *
    (orders["net_gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["packaging_cost"] = costs["packaging_cost_per_order"]

orders["variable_contribution"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
)

# --------------------------------------------------
# 4. Attach experiment group to each order
# --------------------------------------------------
orders = orders.merge(
    customers[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

if orders["experiment_group"].isna().any():
    raise ValueError("Some night orders have no experiment assignment.")

# --------------------------------------------------
# 5. Aggregate order economics per customer
# --------------------------------------------------
customer_economics = (
    orders.groupby("customer_id")
    .agg(
        calculated_orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

customer_economics = customers.merge(
    customer_economics,
    left_on="customer_id",
    right_index=True,
    how="left",
    validate="one_to_one"
)

for col in [
    "calculated_orders",
    "gross_gmv",
    "net_gmv",
    "variable_contribution"
]:
    customer_economics[col] = customer_economics[col].fillna(0)

# Verify the customer file's order counts and GMV
assert (
    customer_economics["calculated_orders"].sum()
    == len(orders)
), "Order count mismatch"

assert np.isclose(
    customer_economics["gross_gmv"].sum(),
    customer_economics["night_gmv"].sum(),
    atol=0.02
), "Night GMV mismatch"

# --------------------------------------------------
# 6. Calculate shared fixed night-store cost
# --------------------------------------------------
night_stores = stores[stores["night_enabled"] == True]

night_dates = pd.date_range(
    orders["order_date_ist"].min(),
    orders["order_date_ist"].max(),
    freq="D"
)

store_nights = len(night_stores) * len(night_dates)

fixed_store_cost = (
    store_nights *
    costs["night_store_cost_per_store_per_night_inr"]
)

total_night_orders = len(orders)

# --------------------------------------------------
# 7. Group-level metrics
# --------------------------------------------------
results = []

for group in ["control", "free_delivery"]:
    c = customer_economics[
        customer_economics["experiment_group"] == group
    ]

    group_orders = int(c["calculated_orders"].sum())
    group_gmv = c["gross_gmv"].sum()
    group_net_gmv = c["net_gmv"].sum()
    variable_contribution = c["variable_contribution"].sum()

    # Allocate shared fixed cost by order share
    allocated_store_cost = (
        fixed_store_cost *
        group_orders / total_night_orders
    )

    fully_loaded_contribution = (
        variable_contribution - allocated_store_cost
    )

    results.append({
        "experiment_group": group,
        "assigned_users": len(c),
        "night_orders": group_orders,
        "customers_with_night_orders": int(
            (c["calculated_orders"] > 0).sum()
        ),
        "conversion_rate": (
            (c["calculated_orders"] > 0).mean()
        ),
        "orders_per_assigned_user": (
            c["calculated_orders"].mean()
        ),
        "gross_gmv": group_gmv,
        "net_gmv": group_net_gmv,
        "aov": (
            group_gmv / group_orders
            if group_orders else 0
        ),
        "variable_contribution": variable_contribution,
        "variable_contribution_per_user": (
            variable_contribution / len(c)
        ),
        "variable_contribution_per_order": (
            variable_contribution / group_orders
            if group_orders else 0
        ),
        "allocated_store_cost": allocated_store_cost,
        "fully_loaded_contribution": fully_loaded_contribution,
        "fully_loaded_contribution_per_order": (
            fully_loaded_contribution / group_orders
            if group_orders else 0
        )
    })

summary = pd.DataFrame(results)

# --------------------------------------------------
# 8. Statistical confidence intervals
# --------------------------------------------------
def welch_ci(a, b, confidence=0.95):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    difference = a.mean() - b.mean()

    va = a.var(ddof=1) / len(a)
    vb = b.var(ddof=1) / len(b)

    se = np.sqrt(va + vb)

    df = (va + vb) ** 2 / (
        va ** 2 / (len(a) - 1)
        + vb ** 2 / (len(b) - 1)
    )

    critical = stats.t.ppf(
        (1 + confidence) / 2, df
    )

    p_value = stats.ttest_ind(
        a, b, equal_var=False
    ).pvalue

    return (
        difference,
        difference - critical * se,
        difference + critical * se,
        p_value
    )

control = customer_economics[
    customer_economics["experiment_group"] == "control"
]

free = customer_economics[
    customer_economics["experiment_group"] == "free_delivery"
]

tests = []

metrics = {
    "orders_per_user": "calculated_orders",
    "gross_gmv_per_user": "gross_gmv",
    "variable_contribution_per_user": "variable_contribution"
}

for name, column in metrics.items():
    diff, low, high, p = welch_ci(
        free[column], control[column]
    )

    tests.append({
        "metric": name,
        "free_mean": free[column].mean(),
        "control_mean": control[column].mean(),
        "difference_free_minus_control": diff,
        "ci_95_lower": low,
        "ci_95_upper": high,
        "p_value": p
    })

# AOV comparison: order-level GMV, among purchasers
order_aov = orders.copy()

aov_diff, aov_low, aov_high, aov_p = welch_ci(
    order_aov.loc[
        order_aov["experiment_group"] == "free_delivery",
        "gmv"
    ],
    order_aov.loc[
        order_aov["experiment_group"] == "control",
        "gmv"
    ]
)

tests.append({
    "metric": "order_level_aov",
    "free_mean": order_aov.loc[
        order_aov["experiment_group"] == "free_delivery",
        "gmv"
    ].mean(),
    "control_mean": order_aov.loc[
        order_aov["experiment_group"] == "control",
        "gmv"
    ].mean(),
    "difference_free_minus_control": aov_diff,
    "ci_95_lower": aov_low,
    "ci_95_upper": aov_high,
    "p_value": aov_p
})

test_results = pd.DataFrame(tests)

# --------------------------------------------------
# 9. Save results
# --------------------------------------------------
summary.to_csv(
    "cleaned_data/experiment_economics_summary.csv",
    index=False
)

test_results.to_csv(
    "cleaned_data/experiment_economics_tests.csv",
    index=False
)

print("\n========== EXPERIMENT ECONOMICS ==========")
print(summary.round(4).to_string(index=False))

print("\n========== STATISTICAL TESTS ==========")
print(test_results.round(6).to_string(index=False))

print("\n========== FIXED COST VALIDATION ==========")
print("Night-enabled stores:", len(night_stores))
print("Calendar nights:", len(night_dates))
print("Store-nights:", store_nights)
print("Total fixed store cost: Rs.", round(fixed_store_cost, 2))
print("Night orders:", total_night_orders)

print("\nSaved:")
print("cleaned_data/experiment_economics_summary.csv")
print("cleaned_data/experiment_economics_tests.csv")
