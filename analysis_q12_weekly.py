
import pandas as pd

orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
experiment = pd.read_csv("experiment_assignment.csv")

# Keep delivered night orders since launch
night = orders[
    (orders["since_launch"] == True)
    & (orders["is_night"] == True)
].copy()

# Convert order date into a Monday-based week
night["order_date_ist"] = pd.to_datetime(night["order_date_ist"])
night["week_start"] = (
    night["order_date_ist"]
    .dt.to_period("W-SUN")
    .dt.start_time
)

# Count night orders by customer and week
weekly_customer = (
    night.groupby(["customer_id", "week_start"])
    .agg(night_orders=("order_id", "nunique"))
    .reset_index()
)

# Attach experiment group
weekly_customer = weekly_customer.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Weekly order totals by experiment group
weekly_summary = (
    weekly_customer.groupby(["week_start", "experiment_group"])
    .agg(
        total_night_orders=("night_orders", "sum"),
        customers_ordering=("customer_id", "nunique")
    )
    .reset_index()
)

# Add assigned-user denominators
group_sizes = experiment.groupby("experiment_group")["customer_id"].nunique()

weekly_summary["assigned_users"] = (
    weekly_summary["experiment_group"].map(group_sizes)
)

weekly_summary["orders_per_assigned_user"] = (
    weekly_summary["total_night_orders"]
    / weekly_summary["assigned_users"]
)

weekly_summary["conversion_percent"] = (
    weekly_summary["customers_ordering"]
    / weekly_summary["assigned_users"] * 100
)

# Compare free delivery with control for each week
pivot = weekly_summary.pivot(
    index="week_start",
    columns="experiment_group",
    values="orders_per_assigned_user"
).fillna(0)

pivot["absolute_lift"] = (
    pivot["free_delivery"] - pivot["control"]
)

pivot["percentage_lift"] = (
    pivot["absolute_lift"] / pivot["control"] * 100
)

print("\n========== WEEKLY EXPERIMENT RESULTS ==========")
print(pivot.round(4).to_string())

print("\n========== WEEKLY CONVERSION ==========")

conversion_pivot = weekly_summary.pivot(
    index="week_start",
    columns="experiment_group",
    values="conversion_percent"
).fillna(0)

print(conversion_pivot.round(2).to_string())

# Save results
weekly_summary.to_csv(
    "cleaned_data/experiment_weekly_summary.csv",
    index=False
)

pivot.to_csv(
    "cleaned_data/experiment_weekly_lift.csv"
)

print("\nWeekly experiment results saved successfully.")
