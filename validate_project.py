"""Validate Zippto Night Owl outputs, dashboard data and documentation.

Run from the project root::

    python validate_project.py

The script is read-only: it never edits the validated analysis outputs.
Exit code is 0 only when every check passes.
"""

from __future__ import annotations

import ast
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "cleaned_data"

results: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    passed = bool(condition)
    results.append((name, passed, detail))
    status = "PASS" if passed else "FAIL"
    suffix = f" — {detail}" if detail else ""
    print(f"[{status}] {name}{suffix}")


def close(name: str, actual: float, expected: float, tolerance: float = 0.01) -> None:
    check(
        name,
        abs(float(actual) - float(expected)) <= tolerance,
        f"actual={float(actual):,.4f}, expected={float(expected):,.4f}, tol={tolerance}",
    )


def pct_close(name: str, actual: float, expected: float, tol: float = 0.01) -> None:
    close(name, actual, expected, tol)


# ---------------------------------------------------------------------------
# 1. Required files
# ---------------------------------------------------------------------------

required_files = [
    "app.py",
    "prepare_dashboard_data.py",
    "clean_data.py",
    "analysis_q1_q5.py",
    "analysis_q6_q7.py",
    "analysis_q8_q9.py",
    "analysis_q12.py",
    "analysis_q12_stats.py",
    "analysis_q12_randomization.py",
    "analysis_q12_balance.py",
    "analysis_q12_weekly.py",
    "analysis_q12_economics.py",
    "validate_project.py",
    "README.md",
    "ANALYTICAL_ANSWERS.md",
    "UNIT_ECONOMICS.md",
    "EXPERIMENT_ANALYSIS.md",
    "DATA_QUALITY_AUDIT.md",
    "CFO_DECISION_MEMO.md",
    "AI_JUDGMENT.md",
    "SUBMISSION_CHECKLIST.md",
    "requirements.txt",
    "questions.md",
    "cost_sheet.json",
    "cost_rider_by_hour.csv",
    "cleaned_data/dashboard_orders.parquet",
    "cleaned_data/contribution_margin_day_night.csv",
    "cleaned_data/contribution_margin_by_city.csv",
    "cleaned_data/experiment_economics_summary.csv",
    "cleaned_data/experiment_economics_tests.csv",
    "cleaned_data/experiment_group_summary.csv",
    "cleaned_data/experiment_weekly_summary.csv",
    "cleaned_data/experiment_weekly_lift.csv",
    "cleaned_data/data_quality_audit.csv",
    "cleaned_data/answers_q1_q5.csv",
    "cleaned_data/answers_q8_q9.csv",
]
missing_files = [name for name in required_files if not (ROOT / name).exists()]
check("Required project files exist", not missing_files, f"missing={missing_files}")

# ---------------------------------------------------------------------------
# 2. Dashboard dataset and Q1-Q9 reconciliation
# ---------------------------------------------------------------------------

df = pd.read_parquet(DATA / "dashboard_orders.parquet")
check("Dashboard parquet has 316,981 delivered orders", len(df) == 316981, f"rows={len(df):,}")
check("Dashboard order IDs are unique", df["order_id"].is_unique)
check("Dashboard parquet size is compact (<12 MB)", (DATA / "dashboard_orders.parquet").stat().st_size < 12 * 1024 * 1024)

launch = df[df["since_launch"]]
night_launch = launch[launch["is_night"]]
day_launch = launch[~launch["is_night"]]

check("Post-launch delivered orders = 173,726", len(launch) == 173726, f"rows={len(launch):,}")
check("Post-launch night orders = 29,343", len(night_launch) == 29343, f"rows={len(night_launch):,}")
close("Night order share (Q3)", launch["is_night"].mean() * 100, 16.89)
close("Day AOV (Q4)", day_launch["gmv"].mean(), 575.30)
close("Night AOV (Q4)", night_launch["gmv"].mean(), 475.08)
close("Day on-time rate (Q5)", day_launch["on_time"].mean() * 100, 66.58)
close("Night on-time rate (Q5)", night_launch["on_time"].mean() * 100, 80.31)
close("Total net GMV since launch (Q2 sum)", launch["net_gmv"].sum(), 95121024.41, 0.05)
close("Total refund GMV linked to delivered orders", df["refund_gmv"].sum(), -3374553.45, 0.05)
check(
    "Only 10,005 delivered orders have linked refunds",
    int((df["refund_gmv"] != 0).sum()) == 10005,
    f"orders={int((df['refund_gmv'] != 0).sum()):,}",
)
check("Net GMV = GMV + refund_gmv on every row", np.allclose(df["net_gmv"], df["gmv"] + df["refund_gmv"]))

answers_q1_q5 = pd.read_csv(DATA / "answers_q1_q5.csv").set_index("question")["result"]
q2_answers = ast.literal_eval(answers_q1_q5["Q2"])
q2_dashboard = launch.groupby("city", observed=True)["net_gmv"].sum()
for city, expected in q2_answers.items():
    close(f"Q2 net GMV {city}", q2_dashboard.get(city, float("nan")), expected, 0.05)

q4_answers = ast.literal_eval(answers_q1_q5["Q4"])
close("Q4 day AOV matches answers_q1_q5.csv", day_launch["gmv"].mean(), q4_answers[False])
close("Q4 night AOV matches answers_q1_q5.csv", night_launch["gmv"].mean(), q4_answers[True])
q5_answers = ast.literal_eval(answers_q1_q5["Q5"])
close("Q5 day on-time matches answers_q1_q5.csv", day_launch["on_time"].mean() * 100, q5_answers[False])
close("Q5 night on-time matches answers_q1_q5.csv", night_launch["on_time"].mean() * 100, q5_answers[True])

# Contribution reconciliation: dashboard variable contribution (refund-inclusive,
# before fixed cost) must equal the validated Q6 contribution before store cost.
day_night = pd.read_csv(DATA / "contribution_margin_day_night.csv")
dn = day_night.set_index("is_night")
close("Day variable contribution total matches Q6 contribution_before_store_cost",
      day_launch["variable_contribution"].sum(), dn.loc[False, "contribution_before_store_cost"], 0.05)
close("Night variable contribution total matches Q6 contribution_before_store_cost",
      night_launch["variable_contribution"].sum(), dn.loc[True, "contribution_before_store_cost"], 0.05)
for flag, label, expected in [
    (False, "Day", 94.88),
    (True, "Night", -24.36),
]:
    close(f"Q6 {label} fully loaded contribution/order", dn.loc[flag, "contribution_margin_per_order"], expected)
    close(
        f"Q6 {label} orders",
        dn.loc[flag, "orders"],
        144383 if not flag else 29343,
        0.1,
    )
close("Q6 Day variable contribution/order", dn.loc[False, "contribution_before_store_cost"] / dn.loc[False, "orders"], 94.88)
close("Q6 Night variable contribution/order", dn.loc[True, "contribution_before_store_cost"] / dn.loc[True, "orders"], 45.87)
close("Q6 total night-store fixed cost", dn.loc[True, "night_store_cost"], 2060800.0, 0.1)
close("Q6 day night-store fixed cost is zero", dn.loc[False, "night_store_cost"], 0.0, 0.001)
close("Q6 night total contribution", dn.loc[True, "total_contribution"], -714893.0512, 0.05)

# Store-night fixed cost reconciliation (independent of zero-order store-nights).
with open(ROOT / "cost_sheet.json", encoding="utf-8") as file:
    cost_sheet = json.load(file)
stores_path = ROOT / "stores.csv"
if stores_path.exists():
    stores = pd.read_csv(stores_path)
    night_stores = stores[stores["night_enabled"] == True]
    calendar_nights = pd.date_range("2026-09-28", launch["order_date_ist"].max(), freq="D")
    expected_fixed_cost = (
        len(night_stores)
        * len(calendar_nights)
        * cost_sheet["night_store_cost_per_store_per_night_inr"]
    )
    check("16 night-enabled stores (4 per city)", len(night_stores) == 16 and night_stores.groupby("city").size().eq(4).all())
    check("56 calendar nights from launch to last order date", len(calendar_nights) == 56, f"nights={len(calendar_nights)}")
    close("Fixed night-store cost includes every store-night (zero-order nights too)", expected_fixed_cost, 2060800.0, 0.1)
    close("Q6 night-store cost equals store-night calculation", dn.loc[True, "night_store_cost"], expected_fixed_cost, 0.1)

# Q7 city night contribution.
night_city = pd.read_csv(DATA / "contribution_margin_by_city.csv")
expected_city = {
    "Bengaluru": (10070, -4.69),
    "Mumbai": (8973, -12.34),
    "Gurugram": (5239, -53.49),
    "Hyderabad": (5061, -54.67),
}
city_indexed = night_city.set_index("city")
for city, (orders_expected, margin_expected) in expected_city.items():
    check(f"Q7 {city} night orders", int(city_indexed.loc[city, "orders"]) == orders_expected, f"orders={int(city_indexed.loc[city, 'orders']):,}")
    close(f"Q7 {city} fully loaded night contribution/order", city_indexed.loc[city, "contribution_margin_per_order"], margin_expected)
    close(f"Q7 {city} allocated night-store cost", city_indexed.loc[city, "night_store_cost"], 515200.0, 0.1)
close("Q7 city night-store costs sum to total fixed cost", night_city["night_store_cost"].sum(), 2060800.0, 0.1)
close("Q7 city night orders sum to total night orders", night_city["orders"].sum(), 29343, 0.1)
close("Q7 city total contribution sums to Q6 night total contribution", night_city["total_contribution"].sum(), dn.loc[True, "total_contribution"], 0.05)
worst_city = night_city.sort_values("contribution_margin_per_order").iloc[0]["city"]
check("Q7 worst city is Hyderabad", worst_city == "Hyderabad", f"worst={worst_city}")

# Q8 repeat rate and Q9 refund rate.
q8_q9 = pd.read_csv(DATA / "answers_q8_q9.csv").set_index("metric")["value"]
customer_night_counts = night_launch.groupby("customer_id", observed=True)["order_id"].nunique()
night_customers = len(customer_night_counts)
repeat_customers = int((customer_night_counts >= 2).sum())
repeat_rate = repeat_customers / night_customers * 100
check("Q8 night customers = 8,968", night_customers == int(q8_q9["Night customers"]) == 8968, f"customers={night_customers:,}")
check("Q8 repeat customers = 7,687", repeat_customers == int(q8_q9["Night repeat customers"]) == 7687, f"repeat={repeat_customers:,}")
close("Q8 night repeat rate", repeat_rate, q8_q9["Night repeat rate percent"], 0.01)
close("Q8 night repeat rate validated", repeat_rate, 85.72, 0.01)
day_refund_rate = -day_launch["refund_gmv"].sum() / day_launch["gmv"].sum() * 100
night_refund_rate = -night_launch["refund_gmv"].sum() / night_launch["gmv"].sum() * 100
close("Q9 day refund rate", day_refund_rate, 1.81, 0.01)
close("Q9 night refund rate", night_refund_rate, 2.72, 0.01)
close("Q9 day refund rate matches answers file", day_refund_rate, q8_q9["Day refund rate percent"], 0.01)
close("Q9 night refund rate matches answers file", night_refund_rate, q8_q9["Night refund rate percent"], 0.01)

# ---------------------------------------------------------------------------
# 3. Data quality audit (Q10, Q11 and populations)
# ---------------------------------------------------------------------------

audit = pd.read_csv(DATA / "data_quality_audit.csv").set_index("metric")["count"]
expected_audit = {
    "Raw order rows": 340249,
    "Raw UTC timestamp rows": 102224,
    "Duplicate rows removed": 3702,
    "Test rows excluded": 900,
    "Final delivered orders": 316981,
    "Final refund rows": 10005,
    "Unique refund IDs": 10005,
    "Unmatched refund rows": 0,
}
for metric, expected in expected_audit.items():
    check(f"Audit: {metric}", int(audit.get(metric, -1)) == expected, f"value={int(audit.get(metric, -1)):,}")
check("Q10 duplicate rows removed = 3,702", int(audit["Duplicate rows removed"]) == 3702)
check("Q11 raw UTC timestamp rows = 102,224", int(audit["Raw UTC timestamp rows"]) == 102224)

# ---------------------------------------------------------------------------
# 4. Experiment validation (all 42,000 assigned, post-launch night only)
# ---------------------------------------------------------------------------

exp = pd.read_csv(DATA / "experiment_economics_summary.csv").set_index("experiment_group")
group_summary = pd.read_csv(DATA / "experiment_group_summary.csv").set_index("experiment_group")
tests = pd.read_csv(DATA / "experiment_economics_tests.csv").set_index("metric")
weekly = pd.read_csv(DATA / "experiment_weekly_summary.csv")
weekly_lift = pd.read_csv(DATA / "experiment_weekly_lift.csv")

check("Experiment includes both groups", set(exp.index) == {"control", "free_delivery"})
check("Experiment assigned users total 42,000", int(exp["assigned_users"].sum()) == 42000, f"total={int(exp['assigned_users'].sum()):,}")
for group, assigned, orders, converters in [
    ("control", 20902, 13589, 4426),
    ("free_delivery", 21098, 15754, 4542),
]:
    row = exp.loc[group]
    check(f"Experiment {group} assigned users", int(row["assigned_users"]) == assigned, f"assigned={int(row['assigned_users']):,}")
    check(f"Experiment {group} night orders", int(row["night_orders"]) == orders, f"orders={int(row['night_orders']):,}")
    check(f"Experiment {group} converting users", int(row["customers_with_night_orders"]) == converters, f"converters={int(row['customers_with_night_orders']):,}")
    close(f"Experiment {group} conversion rate", row["conversion_rate"] * 100, 21.18 if group == "control" else 21.53)
    close(f"Experiment {group} order frequency", row["orders_per_assigned_user"], 0.650 if group == "control" else 0.747, 0.0005)
    close(f"Experiment {group} night AOV", row["aov"], 474.54 if group == "control" else 475.54)
    close(f"Experiment {group} variable contribution/user", row["variable_contribution_per_user"], 38.44 if group == "control" else 25.71)
    close(
        f"Experiment {group} fully loaded contribution/user",
        row["fully_loaded_contribution"] / row["assigned_users"],
        -7.22 if group == "control" else -26.73,
        0.01,
    )
    close(
        f"Experiment {group} group_summary file order total matches economics",
        group_summary.loc[group, "total_night_orders"],
        orders,
        0.1,
    )
    close(
        f"Experiment {group} conversion matches group_summary file",
        group_summary.loc[group, "conversion_rate_percent"],
        row["conversion_rate"] * 100,
        0.01,
    )

zero_order_total = int(exp["assigned_users"].sum() - exp["customers_with_night_orders"].sum())
check("Experiment zero-order assigned customers = 33,032", zero_order_total == 33032, f"zero_order={zero_order_total:,}")
check("Experiment night orders total 29,343 (all post-launch night orders)", int(exp["night_orders"].sum()) == 29343)
close("Experiment allocated store cost sums to total fixed store cost", exp["allocated_store_cost"].sum(), 2060800.0, 0.1)
check(
    "Experiment fully loaded contribution = variable contribution - allocated store cost",
    np.allclose(
        exp["fully_loaded_contribution"],
        exp["variable_contribution"] - exp["allocated_store_cost"],
    ),
)

lift = (
    exp.loc["free_delivery", "orders_per_assigned_user"]
    / exp.loc["control", "orders_per_assigned_user"]
    - 1
) * 100
close("Q12 order frequency lift", lift, 14.85, 0.01)
close("Q12 order frequency lift matches weekly/group summary", lift, 14.854997818945147, 0.001)

check("Order-frequency test is significant and positive", tests.loc["orders_per_user", "p_value"] < 0.001 and tests.loc["orders_per_user", "ci_95_lower"] > 0)
check("Variable contribution test is significant and negative", tests.loc["variable_contribution_per_user", "p_value"] < 0.001 and tests.loc["variable_contribution_per_user", "ci_95_upper"] < 0)
check("AOV test is not statistically significant", tests.loc["order_level_aov", "p_value"] > 0.05)
check("Gross GMV/user test is significant and positive", tests.loc["gross_gmv_per_user", "p_value"] < 0.001 and tests.loc["gross_gmv_per_user", "ci_95_lower"] > 0)

x_free = int(exp.loc["free_delivery", "customers_with_night_orders"])
n_free = int(exp.loc["free_delivery", "assigned_users"])
x_control = int(exp.loc["control", "customers_with_night_orders"])
n_control = int(exp.loc["control", "assigned_users"])
p_free = x_free / n_free
p_control = x_control / n_control
pooled = (x_free + x_control) / (n_free + n_control)
z_score = (p_free - p_control) / math.sqrt(pooled * (1 - pooled) * (1 / n_free + 1 / n_control))
conversion_p = math.erfc(abs(z_score) / math.sqrt(2))
check("Night conversion difference is not statistically significant", conversion_p > 0.05, f"p={conversion_p:.6f}")
close("Night conversion difference (percentage points)", (p_free - p_control) * 100, 0.35, 0.005)

check("Weekly experiment has 8 weeks x 2 groups", len(weekly) == 16 and weekly["week_start"].nunique() == 8)
check(
    "Weekly experiment group order totals match experiment summary",
    weekly.groupby("experiment_group")["total_night_orders"].sum().to_dict()
    == {
        "control": 13589.0,
        "free_delivery": 15754.0,
    },
)
check(
    "Weekly denominators stay fixed at assigned group sizes",
    weekly.groupby("experiment_group")["assigned_users"].nunique().eq(1).all()
    and weekly.groupby("experiment_group")["assigned_users"].first().to_dict()
    == {"control": 20902, "free_delivery": 21098},
)
check("Weekly lift table has 8 weeks", len(weekly_lift) == 8)
close("First-week lift", weekly_lift.sort_values("week_start").iloc[0]["percentage_lift"], 36.57, 0.02)
close("Last-week lift", weekly_lift.sort_values("week_start").iloc[-1]["percentage_lift"], -0.03, 0.02)

# Optional row-level cross-check when the cleaned assignment file is present.
experiment_customers_path = DATA / "experiment_customer_results.csv"
if experiment_customers_path.exists():
    exp_customers = pd.read_csv(experiment_customers_path)
    check("experiment_customer_results.csv has 42,000 assigned customers", len(exp_customers) == 42000)
    check(
        "experiment_customer_results.csv group sizes match validated summary",
        exp_customers["experiment_group"].value_counts().to_dict()
        == {"free_delivery": 21098, "control": 20902},
    )
    check(
        "experiment_customer_results.csv includes all zero-order customers",
        int((exp_customers["night_orders"] == 0).sum()) == 33032,
    )
    check(
        "experiment_customer_results.csv night orders sum to 29,343",
        int(exp_customers["night_orders"].sum()) == 29343,
    )

# ---------------------------------------------------------------------------
# 5. Documentation checks
# ---------------------------------------------------------------------------

readme = (ROOT / "README.md").read_text(encoding="utf-8")
for token in ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10", "Q11", "Q12"]:
    check(f"README documents {token}", token in readme)
for phrase in ["Streamlit Community Cloud", "CFO", "Limitations", "How to run", "AI"]:
    check(f"README covers '{phrase}'", phrase.lower() in readme.lower())
for phrase in ["3,702", "102,224"]:
    check(f"README includes data-quality result '{phrase}'", phrase in readme)
for name in [
    "ANALYTICAL_ANSWERS.md",
    "UNIT_ECONOMICS.md",
    "EXPERIMENT_ANALYSIS.md",
    "DATA_QUALITY_AUDIT.md",
    "CFO_DECISION_MEMO.md",
    "AI_JUDGMENT.md",
    "SUBMISSION_CHECKLIST.md",
]:
    check(f"README links {name}", name in readme)

answers_doc = (ROOT / "ANALYTICAL_ANSWERS.md").read_text(encoding="utf-8")
for i in range(1, 13):
    check(f"ANALYTICAL_ANSWERS documents Q{i}", f"## Q{i} " in answers_doc)
for phrase in [
    "316,981",
    "32,123,771.74",
    "29,164,027.49",
    "17,017,372.66",
    "16,815,852.52",
    "16.89%",
    "575.30",
    "475.08",
    "66.58%",
    "80.31%",
    "94.88",
    "24.36",
    "54.67",
    "85.72%",
    "1.81%",
    "2.72%",
    "3,702",
    "102,224",
    "0.650129",
    "0.746706",
    "14.8550%",
]:
    check(f"ANALYTICAL_ANSWERS includes '{phrase}'", phrase in answers_doc)

unit_doc = (ROOT / "UNIT_ECONOMICS.md").read_text(encoding="utf-8")
for phrase in [
    "2,060,800",
    "515,200",
    "896",
    "22%",
    "₹7.00",
    "No double-counting",
    "net GMV",
]:
    check(f"UNIT_ECONOMICS includes '{phrase}'", phrase in unit_doc)

experiment_doc = (ROOT / "EXPERIMENT_ANALYSIS.md").read_text(encoding="utf-8")
for phrase in [
    "42,000",
    "33,032",
    "20,902",
    "21,098",
    "0.3773",
    "1.661e-10",
    "7.309e-54",
    "0.096577",
    "14.8550%",
    "36.57%",
    "0.0255",
]:
    check(f"EXPERIMENT_ANALYSIS includes '{phrase}'", phrase in experiment_doc)

memo = (ROOT / "CFO_DECISION_MEMO.md").read_text(encoding="utf-8")
for phrase in ["Recommendation", "42,000", "₹24.36", "₹12.73", "14.85%"]:
    check(f"CFO memo includes '{phrase}'", phrase in memo)

ai_doc = (ROOT / "AI_JUDGMENT.md").read_text(encoding="utf-8")
for phrase in ["AI", "checked" if "checked" in ai_doc.lower() else "verif", "incorrect"]:
    check(f"AI judgment document addresses '{phrase}'", phrase.lower() in ai_doc.lower())

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

failed = [name for name, passed, _ in results if not passed]
print("\n" + "=" * 72)
print(f"Checks run: {len(results)} | Passed: {len(results) - len(failed)} | Failed: {len(failed)}")
if failed:
    print("Failed checks:")
    for name in failed:
        print(" -", name)
    sys.exit(1)
print("ALL VALIDATION CHECKS PASSED")
