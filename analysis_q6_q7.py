
import pandas as pd
import json

# ==========================================
# 1. LOAD DATA
# ==========================================

orders = pd.read_csv(
    "cleaned_data/cleaned_delivered_orders.csv"
)

refunds = pd.read_csv(
    "cleaned_data/cleaned_refunds.csv"
)

stores = pd.read_csv("stores.csv")

rider_cost = pd.read_csv("cost_rider_by_hour.csv")

with open("cost_sheet.json", "r") as file:
    cost_sheet = json.load(file)

GROSS_MARGIN = cost_sheet["gross_margin_on_goods"]
PACKAGING_COST = cost_sheet["packaging_cost_per_order"]
NIGHT_STORE_COST = cost_sheet[
    "night_store_cost_per_store_per_night_inr"
]

LAUNCH_DATE = pd.Timestamp(
    "2026-09-28",
    tz="Asia/Kolkata"
)

# ==========================================
# 2. FILTER ORDERS SINCE LAUNCH
# ==========================================

orders["timestamp_ist"] = pd.to_datetime(
    orders["timestamp_ist"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

refunds["original_timestamp_ist"] = pd.to_datetime(
    refunds["original_timestamp_ist"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

launch_orders = orders[
    orders["since_launch"] == True
].copy()

launch_refunds = refunds[
    refunds["original_since_launch"] == True
].copy()

print("Delivered orders since launch:", len(launch_orders))


# ==========================================
# 3. ACCOUNT FOR REFUNDS
# ==========================================

refund_totals = (
    launch_refunds
    .groupby("original_order_id")["gmv"]
    .sum()
    .reset_index()
)

refund_totals = refund_totals.rename(
    columns={"gmv": "refund_gmv"}
)

launch_orders = launch_orders.merge(
    refund_totals,
    left_on="order_id",
    right_on="original_order_id",
    how="left",
    validate="one_to_one"
)

launch_orders["refund_gmv"] = (
    launch_orders["refund_gmv"].fillna(0)
)

# GMV after refunds
launch_orders["net_gmv"] = (
    launch_orders["gmv"] + launch_orders["refund_gmv"]
)


# ==========================================
# 4. CALCULATE NET REVENUE
# ==========================================

launch_orders["net_revenue"] = (
    GROSS_MARGIN
    * (launch_orders["net_gmv"] - launch_orders["discount"])
    + launch_orders["delivery_fee"]
)


# ==========================================
# 5. ADD RIDER COST
# ==========================================

launch_orders = launch_orders.merge(
    rider_cost,
    left_on="order_hour_ist",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

if launch_orders["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders have no rider cost.")

launch_orders["packaging_cost"] = PACKAGING_COST

launch_orders["variable_cost"] = (
    launch_orders["rider_cost_per_order"]
    + launch_orders["packaging_cost"]
)


# ==========================================
# 6. CALCULATE NIGHT STORE COST
# ==========================================

# Find the last date in the analysis period
last_date = launch_orders["timestamp_ist"].max().normalize()

# Generate every calendar night from launch to last date
night_dates = pd.date_range(
    start=LAUNCH_DATE.normalize(),
    end=last_date,
    freq="D"
)

# Only night-enabled stores incur this cost
enabled_stores = stores[
    stores["night_enabled"] == True
][["store_id", "city"]].copy()

# Create every store-night combination,
# including nights with zero orders
dates_df = pd.DataFrame({
    "night_date": night_dates.date
})

store_nights = enabled_stores.merge(
    dates_df,
    how="cross"
)

store_nights["night_store_cost"] = NIGHT_STORE_COST

print("\nNight-enabled stores:", len(enabled_stores))
print("Calendar nights:", len(night_dates))
print("Total store-nights:", len(store_nights))

total_night_store_cost = (
    store_nights["night_store_cost"].sum()
)

print(
    "Total night store cost: ₹",
    round(total_night_store_cost, 2)
)

# Store-night cost by city
city_store_cost = (
    store_nights.groupby("city")["night_store_cost"]
    .sum()
)


# ==========================================
# 7. CALCULATE CONTRIBUTION MARGIN
# ==========================================

launch_orders["contribution_before_store_cost"] = (
    launch_orders["net_revenue"]
    - launch_orders["variable_cost"]
)

# DAY VS NIGHT
summary = (
    launch_orders.groupby("is_night")
    .agg(
        orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
)

summary["night_store_cost"] = 0.0

# Apply all night store costs to night contribution
summary.loc[True, "night_store_cost"] = (
    total_night_store_cost
)

summary["total_contribution"] = (
    summary["contribution_before_store_cost"]
    - summary["night_store_cost"]
)

summary["contribution_margin_per_order"] = (
    summary["total_contribution"]
    / summary["orders"]
)

print("\n========== Q6: DAY VS NIGHT ==========")
print(summary.round(2).to_string())


# ==========================================
# 8. Q7: CITY WITH WORST NIGHT MARGIN
# ==========================================

night_orders = launch_orders[
    launch_orders["is_night"] == True
].copy()

city_summary = (
    night_orders.groupby("city")
    .agg(
        orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
)

city_summary["night_store_cost"] = (
    city_store_cost.reindex(city_summary.index).fillna(0)
)

city_summary["total_contribution"] = (
    city_summary["contribution_before_store_cost"]
    - city_summary["night_store_cost"]
)

city_summary["contribution_margin_per_order"] = (
    city_summary["total_contribution"]
    / city_summary["orders"]
)

city_summary = city_summary.sort_values(
    "contribution_margin_per_order"
)

print("\n========== Q7: CITY NIGHT MARGIN ==========")
print(city_summary.round(2).to_string())

print("\nCity with most negative night margin:")
print(city_summary["contribution_margin_per_order"].idxmin())


# ==========================================
# 9. SAVE RESULTS
# ==========================================

summary.to_csv(
    "cleaned_data/contribution_margin_day_night.csv"
)

city_summary.to_csv(
    "cleaned_data/contribution_margin_by_city.csv"
)

print("\nResults saved inside cleaned_data/")
