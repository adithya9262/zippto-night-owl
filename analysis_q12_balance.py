
import pandas as pd
import numpy as np

customers = pd.read_csv("customers.csv")
experiment = pd.read_csv("experiment_assignment.csv")

data = experiment.merge(
    customers,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

data["signup_date"] = pd.to_datetime(data["signup_date"])

free = data.loc[
    data["experiment_group"] == "free_delivery",
    "signup_date"
].map(lambda x: x.toordinal())

control = data.loc[
    data["experiment_group"] == "control",
    "signup_date"
].map(lambda x: x.toordinal())

# Calculate average and standard deviation
free_mean = free.mean()
control_mean = control.mean()

free_std = free.std()
control_std = control.std()

# Calculate pooled standard deviation
pooled_std = np.sqrt(
    (free_std ** 2 + control_std ** 2) / 2
)

# Standardized mean difference
smd = (free_mean - control_mean) / pooled_std

print("\n========== SIGNUP DATE BALANCE ==========")

print(f"Free-delivery average signup date: {data.loc[data['experiment_group'] == 'free_delivery', 'signup_date'].mean()}")
print(f"Control average signup date: {data.loc[data['experiment_group'] == 'control', 'signup_date'].mean()}")
print(f"Mean difference: {free_mean - control_mean:.2f} days")
print(f"Free-delivery standard deviation: {free_std:.2f} days")
print(f"Control standard deviation: {control_std:.2f} days")
print(f"Standardized mean difference: {smd:.4f}")

print("\n--- Interpretation ---")

if abs(smd) < 0.10:
    print("Small imbalance: signup-date difference is likely minor.")
elif abs(smd) < 0.20:
    print("Moderate imbalance: adjustment is recommended.")
else:
    print("Large imbalance: adjustment is strongly recommended.")
