
import pandas as pd

# Load cleaned datasets
orders = pd.read_csv(
    "cleaned_data/cleaned_delivered_orders.csv"
)

refunds = pd.read_csv(
    "cleaned_data/cleaned_refunds.csv"
)

# -----------------------------------
# FILTER: SINCE LAUNCH
# -----------------------------------

launch_orders = orders[orders["since_launch"] == True].copy()

launch_refunds = refunds[
    refunds["original_since_launch"] == True
].copy()

print("Delivered orders since launch:", len(launch_orders))


# -----------------------------------
# Q2: NET GMV BY CITY
# -----------------------------------

delivered_gmv = (
    launch_orders.groupby("city")["gmv"].sum()
)

refund_gmv = (
    launch_refunds.groupby("original_city")["gmv"].sum()
)

net_gmv = delivered_gmv.add(
    refund_gmv.rename_axis("city"),
    fill_value=0
)

q2 = net_gmv.sort_values(ascending=False)

print("\n========== Q2: NET GMV BY CITY ==========")
print(q2.round(2))


# -----------------------------------
# Q3: NIGHT ORDER SHARE
# -----------------------------------

night_orders = launch_orders["is_night"].sum()
total_orders = len(launch_orders)

night_share = (
    night_orders / total_orders * 100
)

print("\n========== Q3: NIGHT ORDER SHARE ==========")
print("Total orders:", total_orders)
print("Night orders:", night_orders)
print("Night order share:", round(night_share, 2), "%")


# -----------------------------------
# Q4: NIGHT VS DAY AOV
# -----------------------------------

aov = (
    launch_orders.groupby("is_night")["gmv"]
    .mean()
)

print("\n========== Q4: AVERAGE ORDER VALUE ==========")
print("Day AOV:", round(aov.get(False, 0), 2))
print("Night AOV:", round(aov.get(True, 0), 2))


# -----------------------------------
# Q5: ON-TIME DELIVERY %
# -----------------------------------

launch_orders["on_time"] = (
    launch_orders["delivered_minutes"]
    <= launch_orders["promised_minutes"]
)

on_time_rate = (
    launch_orders.groupby("is_night")["on_time"]
    .mean() * 100
)

print("\n========== Q5: ON-TIME DELIVERY ==========")
print("Day on-time:", round(on_time_rate.get(False, 0), 2), "%")
print("Night on-time:", round(on_time_rate.get(True, 0), 2), "%")


# -----------------------------------
# SAVE RESULTS
# -----------------------------------

results = pd.DataFrame({
    "question": ["Q2", "Q3", "Q4", "Q5"],
    "result": [
        q2.to_dict(),
        round(night_share, 2),
        aov.to_dict(),
        on_time_rate.to_dict()
    ]
})

results.to_csv(
    "cleaned_data/answers_q1_q5.csv",
    index=False
)

print("\nResults saved to cleaned_data/answers_q1_q5.csv")
