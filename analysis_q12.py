
import pandas as pd

# ==========================================
# 1. LOAD DATA
# ==========================================

orders = pd.read_csv(
    "cleaned_data/cleaned_delivered_orders.csv"
)

experiment = pd.read_csv("experiment_assignment.csv")

# ==========================================
# 2. FILTER POST-LAUNCH NIGHT ORDERS
# ==========================================

night_orders = orders[
    (orders["since_launch"] == True)
    & (orders["is_night"] == True)
].copy()

print("Post-launch night orders:", len(night_orders))

# ==========================================
# 3. COUNT NIGHT ORDERS PER CUSTOMER
# ==========================================

customer_orders = (
    night_orders.groupby("customer_id")
    .agg(
        night_orders=("order_id", "nunique"),
        night_gmv=("gmv", "sum")
    )
    .reset_index()
)

# ==========================================
# 4. JOIN TO ALL ASSIGNED CUSTOMERS
# ==========================================

# Left join preserves customers with zero orders
experiment_results = experiment.merge(
    customer_orders,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)

experiment_results["night_gmv"] = (
    experiment_results["night_gmv"].fillna(0)
)

# ==========================================
# 5. CALCULATE GROUP METRICS
# ==========================================

group_summary = (
    experiment_results.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        customers_with_night_orders=(
            "night_orders",
            lambda x: (x > 0).sum()
        ),
        total_night_orders=("night_orders", "sum"),
        total_night_gmv=("night_gmv", "sum")
    )
)

group_summary["night_orders_per_user"] = (
    group_summary["total_night_orders"]
    / group_summary["assigned_users"]
)

group_summary["conversion_rate_percent"] = (
    group_summary["customers_with_night_orders"]
    / group_summary["assigned_users"] * 100
)

group_summary["night_aov"] = (
    group_summary["total_night_gmv"]
    / group_summary["total_night_orders"]
)

print("\n========== Q12: EXPERIMENT RESULTS ==========")
print(group_summary.round(4).to_string())

# ==========================================
# 6. CALCULATE PERCENTAGE LIFT
# ==========================================

free_delivery_rate = group_summary.loc[
    "free_delivery", "night_orders_per_user"
]

control_rate = group_summary.loc[
    "control", "night_orders_per_user"
]

lift = (
    (free_delivery_rate - control_rate)
    / control_rate * 100
)

print("\n========== Q12: PERCENTAGE LIFT ==========")
print("Free-delivery orders per user:",
      round(free_delivery_rate, 4))

print("Control orders per user:",
      round(control_rate, 4))

print("Percentage lift:",
      round(lift, 2), "%")

# ==========================================
# 7. SAVE RESULTS
# ==========================================

experiment_results.to_csv(
    "cleaned_data/experiment_customer_results.csv",
    index=False
)

group_summary.to_csv(
    "cleaned_data/experiment_group_summary.csv"
)

print("\nExperiment results saved successfully.")
