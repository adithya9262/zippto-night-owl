
import pandas as pd
import numpy as np
from scipy import stats

# 1. Load the data
orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
experiment = pd.read_csv("experiment_assignment.csv")

# 2. Keep only delivered night orders since launch
night_orders = orders[
    (orders["since_launch"] == True)
    & (orders["is_night"] == True)
].copy()

# 3. Count night orders for each customer
customer_counts = (
    night_orders.groupby("customer_id")
    .agg(night_orders=("order_id", "nunique"))
    .reset_index()
)

# 4. Include every assigned customer, including those with zero orders
results = experiment.merge(
    customer_counts,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

results["night_orders"] = results["night_orders"].fillna(0)

free = results.loc[
    results["experiment_group"] == "free_delivery",
    "night_orders"
].to_numpy()

control = results.loc[
    results["experiment_group"] == "control",
    "night_orders"
].to_numpy()

# 5. Calculate average night orders per assigned customer
free_mean = free.mean()
control_mean = control.mean()

difference = free_mean - control_mean
lift = (difference / control_mean) * 100

# 6. Welch's t-test: compare average orders per customer
test = stats.ttest_ind(
    free,
    control,
    equal_var=False
)

# Calculate 95% confidence interval for the difference
n1, n0 = len(free), len(control)
var1, var0 = free.var(ddof=1), control.var(ddof=1)

se = np.sqrt(var1 / n1 + var0 / n0)

df = (var1 / n1 + var0 / n0) ** 2 / (
    ((var1 / n1) ** 2 / (n1 - 1))
    + ((var0 / n0) ** 2 / (n0 - 1))
)

critical = stats.t.ppf(0.975, df)

difference_low = difference - critical * se
difference_high = difference + critical * se

# Delta-method 95% confidence interval for percentage lift
lift_se = 100 * np.sqrt(
    var1 / (n1 * control_mean ** 2)
    + (free_mean ** 2 * var0) / (n0 * control_mean ** 4)
)

lift_low = lift - 1.96 * lift_se
lift_high = lift + 1.96 * lift_se

# 7. Compare night-order conversion rates
free_converted = np.sum(free > 0)
control_converted = np.sum(control > 0)

p1 = free_converted / n1
p0 = control_converted / n0

pooled = (free_converted + control_converted) / (n1 + n0)

conversion_se_test = np.sqrt(
    pooled * (1 - pooled) * (1 / n1 + 1 / n0)
)

z_score = (p1 - p0) / conversion_se_test
conversion_p = 2 * stats.norm.sf(abs(z_score))

conversion_se_ci = np.sqrt(
    p1 * (1 - p1) / n1
    + p0 * (1 - p0) / n0
)

conversion_low = (p1 - p0) - 1.96 * conversion_se_ci
conversion_high = (p1 - p0) + 1.96 * conversion_se_ci

# 8. Display results
print("\n========== EXPERIMENT STATISTICAL TEST ==========")

print(f"Free-delivery customers: {n1}")
print(f"Control customers: {n0}")

print("\n--- Night orders per assigned customer ---")
print(f"Free delivery: {free_mean:.4f}")
print(f"Control: {control_mean:.4f}")
print(f"Absolute difference: {difference:.4f}")
print(f"Percentage lift: {lift:.2f}%")

print(
    f"95% CI for difference: "
    f"[{difference_low:.4f}, {difference_high:.4f}]"
)

print(
    f"95% CI for percentage lift: "
    f"[{lift_low:.2f}%, {lift_high:.2f}%]"
)

print(f"Welch t-statistic: {test.statistic:.4f}")
print(f"Welch p-value: {test.pvalue:.8f}")

print("\n--- Night-order conversion ---")
print(f"Free delivery: {p1 * 100:.2f}%")
print(f"Control: {p0 * 100:.2f}%")
print(f"Difference: {(p1 - p0) * 100:.2f} percentage points")
print(
    f"95% CI for conversion difference: "
    f"[{conversion_low * 100:.2f}, {conversion_high * 100:.2f}] "
    "percentage points"
)
print(f"Conversion p-value: {conversion_p:.8f}")

print("\n--- Interpretation ---")
if test.pvalue < 0.05:
    print("Order-frequency difference is statistically significant.")
else:
    print("Order-frequency difference is NOT statistically significant.")

if conversion_p < 0.05:
    print("Conversion difference is statistically significant.")
else:
    print("Conversion difference is NOT statistically significant.")
