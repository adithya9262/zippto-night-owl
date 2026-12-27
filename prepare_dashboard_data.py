"""Build the compact dashboard dataset from the cleaned delivered orders.

Run after ``clean_data.py``::

    python prepare_dashboard_data.py

The output ``cleaned_data/dashboard_orders.parquet`` contains delivered
orders only (all 16 weeks) with:

* refunds linked to their original orders (``refund_gmv``),
* true net GMV = GMV + linked refunds (refunds are negative in the raw data),
* variable contribution = 22% of (net GMV - discount) + delivery fee
  - rider cost - packaging cost. It includes refunds and excludes the fixed
  night-store cost (that cost is allocated at day/night and city level in
  ``analysis_q6_q7.py`` and the experiment level in
  ``analysis_q12_economics.py``),
* time fields, on-time flag, week label, hour band and experiment group.

Rider costs, packaging cost and gross margin are read from the source cost
files so the dashboard cannot silently drift from the validated analysis.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
CLEANED_DIR = ROOT / "cleaned_data"


def main() -> None:
    orders = pd.read_csv(CLEANED_DIR / "cleaned_delivered_orders.csv")
    refunds = pd.read_csv(
        CLEANED_DIR / "cleaned_refunds.csv",
        usecols=["original_order_id", "gmv"],
    )
    customers = pd.read_csv(
        CLEANED_DIR / "experiment_customer_results.csv",
        usecols=["customer_id", "experiment_group"],
    )
    rider_cost = pd.read_csv(ROOT / "cost_rider_by_hour.csv")
    with open(ROOT / "cost_sheet.json", encoding="utf-8") as file:
        cost_sheet = json.load(file)

    gross_margin = cost_sheet["gross_margin_on_goods"]
    packaging_cost = cost_sheet["packaging_cost_per_order"]

    # Link refunds (negative GMV rows) to their original delivered orders.
    refund_totals = (
        refunds.groupby("original_order_id", as_index=False)["gmv"]
        .sum()
        .rename(columns={"gmv": "refund_gmv"})
    )
    unmatched_refunds = int(
        (~refund_totals["original_order_id"].isin(orders["order_id"])).sum()
    )
    if unmatched_refunds:
        raise ValueError(
            f"{unmatched_refunds} refund records do not match a delivered order."
        )

    orders = orders.merge(
        refund_totals,
        left_on="order_id",
        right_on="original_order_id",
        how="left",
        validate="one_to_one",
    )
    orders = orders.drop(columns=["original_order_id"])
    orders["refund_gmv"] = orders["refund_gmv"].fillna(0.0)

    # Rider cost comes from the official hourly cost table.
    orders = orders.merge(
        rider_cost,
        left_on="order_hour_ist",
        right_on="hour",
        how="left",
        validate="many_to_one",
    )
    orders = orders.drop(columns=["hour"])
    if orders["rider_cost_per_order"].isna().any():
        raise ValueError("Some orders have no rider cost for their hour.")
    orders = orders.rename(columns={"rider_cost_per_order": "rider_cost"})

    # Experiment group for every delivered order.
    orders = orders.merge(
        customers,
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    if orders["experiment_group"].isna().any():
        raise ValueError("Some delivered orders have no experiment assignment.")

    # Time fields and derived business labels.
    orders["timestamp_ist"] = pd.to_datetime(orders["timestamp_ist"], utc=True).dt.tz_convert(
        "Asia/Kolkata"
    )
    orders["order_date_ist"] = pd.to_datetime(orders["order_date_ist"]).dt.tz_localize(None)
    orders["week"] = (
        orders["order_date_ist"].dt.to_period("W-SUN").dt.start_time.dt.strftime("%Y-%m-%d")
    )
    orders["hour_band"] = orders["is_night"].map({True: "Night", False: "Day"})
    orders["on_time"] = orders["delivered_minutes"] <= orders["promised_minutes"]

    # Contribution economics (refund-inclusive variable contribution).
    orders["net_gmv"] = orders["gmv"] + orders["refund_gmv"]
    orders["net_revenue"] = (
        gross_margin * (orders["net_gmv"] - orders["discount"])
        + orders["delivery_fee"]
    )
    orders["packaging_cost"] = packaging_cost
    orders["variable_contribution"] = (
        orders["net_revenue"]
        - orders["rider_cost"]
        - orders["packaging_cost"]
    )

    # Compact dtypes for deployment; money columns remain exact float64.
    for column in [
        "customer_id",
        "store_id",
        "city",
        "hour_band",
        "experiment_group",
        "week",
    ]:
        orders[column] = orders[column].astype("category")
    orders["order_hour_ist"] = orders["order_hour_ist"].astype("int8")
    orders["promised_minutes"] = orders["promised_minutes"].astype("int8")

    # Drop timestamp_ist and net_revenue from the app artifact: order_date_ist,
    # order_hour_ist and the cost columns already carry everything the
    # dashboard and validation need, and this keeps the deployable file smaller.
    columns = [
        "order_id",
        "customer_id",
        "store_id",
        "city",
        "gmv",
        "discount",
        "refund_gmv",
        "net_gmv",
        "delivery_fee",
        "rider_cost",
        "packaging_cost",
        "variable_contribution",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "since_launch",
        "promised_minutes",
        "delivered_minutes",
        "on_time",
        "week",
        "hour_band",
        "experiment_group",
    ]
    orders = orders[columns].copy()

    # Guardrails against accidental population changes.
    assert len(orders) == 316_981, len(orders)
    assert orders["order_id"].is_unique
    assert orders["experiment_group"].notna().all()
    assert orders["rider_cost"].notna().all()
    assert orders["on_time"].notna().all()

    output_path = CLEANED_DIR / "dashboard_orders.parquet"
    orders.to_parquet(output_path, index=False, compression="brotli")

    launch = orders[orders["since_launch"]]
    night = orders[orders["is_night"] & orders["since_launch"]]
    print("Dashboard dataset created.")
    print("Rows:", len(orders))
    print("Columns:", len(orders.columns))
    print("Post-launch delivered orders:", len(launch))
    print("Post-launch night orders:", len(night))
    print(
        "Refund-linked orders:",
        int((orders["refund_gmv"] != 0).sum()),
        "(all refund rows matched:",
        unmatched_refunds == 0,
        ")",
    )
    print(
        "File size (MB):",
        round(os.path.getsize(output_path) / (1024 * 1024), 2),
    )


if __name__ == "__main__":
    main()
