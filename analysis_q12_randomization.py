
import pandas as pd
from scipy import stats

# Load customer and experiment data
customers = pd.read_csv("customers.csv")
experiment = pd.read_csv("experiment_assignment.csv")

# Combine customer details with experiment assignment
data = experiment.merge(
    customers,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

print("\n========== RANDOMIZATION CHECK ==========")

# 1. Group sizes
print("\n--- Group sizes ---")
print(data["experiment_group"].value_counts())

# 2. City distribution
print("\n--- Customer distribution by city ---")
city_table = pd.crosstab(
    data["city"],
    data["experiment_group"]
)

print(city_table)

# Chi-square test checks whether city distribution differs
chi2, city_p, dof, expected = stats.chi2_contingency(city_table)

print(f"\nCity distribution chi-square p-value: {city_p:.6g}")

# 3. Signup date comparison
data["signup_date"] = pd.to_datetime(data["signup_date"])

free_dates = data.loc[
    data["experiment_group"] == "free_delivery",
    "signup_date"
].map(lambda x: x.toordinal())

control_dates = data.loc[
    data["experiment_group"] == "control",
    "signup_date"
].map(lambda x: x.toordinal())

signup_test = stats.ttest_ind(
    free_dates,
    control_dates,
    equal_var=False
)

print("\n--- Signup date comparison ---")
print(f"Free delivery mean signup date: {data.loc[data['experiment_group'] == 'free_delivery', 'signup_date'].mean()}")
print(f"Control mean signup date: {data.loc[data['experiment_group'] == 'control', 'signup_date'].mean()}")
print(f"Signup date comparison p-value: {signup_test.pvalue:.6g}")

# 4. Basic interpretation
print("\n--- Interpretation ---")

if city_p >= 0.05:
    print("City distribution: no statistically significant imbalance detected.")
else:
    print("City distribution: statistically significant imbalance detected.")

if signup_test.pvalue >= 0.05:
    print("Signup dates: no statistically significant imbalance detected.")
else:
    print("Signup dates: statistically significant imbalance detected.")
