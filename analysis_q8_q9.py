
import pandas as pd

# ==========================================
# 1. LOAD CLEANED DATA
# ==========================================

orders = pd.read_csv(
    "cleaned_data/cleaned_delivered_orders.csv"
)

refunds = pd.read_csv(
    "cleaned_data/cleaned_refunds.csv"
)

stores = pd.read_csv("stores.csv")

# Only post-launch delivered orders
launch_orders = orders[
    orders["since_launch"] == True
].copy()

# Only refunds belonging to post-launch orders
launch_refunds = refunds[
    refunds["original_since_launch"] == True
].copy()


# ==========================================
# Q8: NIGHT REPEAT RATE
# ==========================================

night_orders = launch_orders[
    launch_orders["is_night"] == True
].copy()

# Count night orders placed by each customer
customer_night_orders = (
    night_orders.groupby("customer_id")["order_id"]
    .nunique()
)

# Customers with at least one night order
night_customers = len(customer_night_orders)

# Customers with at least two night orders
repeat_customers = (
    customer_night_orders >= 2
).sum()

repeat_rate = (
    repeat_customers / night_customers * 100
)

print("\n========== Q8: NIGHT REPEAT RATE ==========")

print("Customers with at least one night order:",
      night_customers)

print("Customers with 2 or more night orders:",
      repeat_customers)

print("Night repeat rate:",
      round(repeat_rate, 2), "%")


# ==========================================
# Q9: REFUND RATE NIGHT VS DAY
# ==========================================

# Total delivered GMV by night/day
gmv_by_period = (
    launch_orders.groupby("is_night")["gmv"]
    .sum()
)

# Refund GMV is negative in the dataset.
# Use absolute value for reporting refunded GMV.
refunds["refunded_gmv"] = -refunds["gmv"]

launch_refunds = refunds[
    refunds["original_since_launch"] == True
].copy()

refund_by_period = (
    launch_refunds.groupby("original_is_night")[
        "refunded_gmv"
    ].sum()
)

# Calculate refund rate
refund_rate = (
    refund_by_period / gmv_by_period * 100
)

print("\n========== Q9: REFUND RATE ==========")

print("Day GMV:",
      round(gmv_by_period.get(False, 0), 2))

print("Night GMV:",
      round(gmv_by_period.get(True, 0), 2))

print("Day refunded GMV:",
      round(refund_by_period.get(False, 0), 2))

print("Night refunded GMV:",
      round(refund_by_period.get(True, 0), 2))

print("Day refund rate:",
      round(refund_rate.get(False, 0), 2), "%")

print("Night refund rate:",
      round(refund_rate.get(True, 0), 2), "%")


# ==========================================
# EXTRA VALIDATION: NIGHT-ENABLED STORES
# ==========================================

night_store_check = night_orders.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

print("\n========== NIGHT STORE VALIDATION ==========")

print("Night orders from night-enabled stores:",
      night_store_check["night_enabled"].sum())

print("Night orders from non-enabled stores:",
      (~night_store_check["night_enabled"]).sum())


# ==========================================
# SAVE RESULTS
# ==========================================

summary = pd.DataFrame({
    "metric": [
        "Night customers",
        "Night repeat customers",
        "Night repeat rate percent",
        "Day refund rate percent",
        "Night refund rate percent"
    ],
    "value": [
        night_customers,
        repeat_customers,
        round(repeat_rate, 2),
        round(refund_rate.get(False, 0), 2),
        round(refund_rate.get(True, 0), 2)
    ]
})

summary.to_csv(
    "cleaned_data/answers_q8_q9.csv",
    index=False
)

print("\nResults saved to cleaned_data/answers_q8_q9.csv")
