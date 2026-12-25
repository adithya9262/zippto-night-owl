
import os
import pandas as pd

# ==========================================
# 1. SETTINGS
# ==========================================

OUTPUT_DIR = "cleaned_data"
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==========================================
# 2. LOAD DATA
# ==========================================

orders = pd.read_csv("orders.csv")
stores = pd.read_csv("stores.csv")

raw_rows = len(orders)
raw_utc_count = orders["created_at"].astype(str).str.endswith("Z").sum()
raw_test_count = int(orders["is_test"].sum())

print("Raw order rows:", raw_rows)


# ==========================================
# 3. CONVERT TIMESTAMPS
# ==========================================

def convert_to_utc(series):

    text = series.astype(str)
    is_utc = text.str.endswith("Z")

    result = pd.Series(
        pd.NaT,
        index=series.index,
        dtype="datetime64[ns, UTC]"
    )

    # Timestamps ending in Z are already UTC
    result.loc[is_utc] = pd.to_datetime(
        text.loc[is_utc],
        utc=True
    )

    # Timestamps without Z are interpreted as IST
    naive_dates = pd.to_datetime(
        text.loc[~is_utc],
        format="mixed"
    )

    result.loc[~is_utc] = (
        naive_dates
        .dt.tz_localize("Asia/Kolkata")
        .dt.tz_convert("UTC")
    )

    return result


orders["timestamp_utc"] = convert_to_utc(
    orders["created_at"]
)

orders["timestamp_ist"] = (
    orders["timestamp_utc"]
    .dt.tz_convert("Asia/Kolkata")
)


# ==========================================
# 4. VERIFY DUPLICATES
# ==========================================

duplicate_rows = orders.duplicated(
    subset=["order_id"]
).sum()

duplicate_groups = orders[
    orders.duplicated("order_id", keep=False)
].copy()

check_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
    "timestamp_utc"
]

if not duplicate_groups.empty:

    conflicts = (
        duplicate_groups.groupby("order_id")[check_columns]
        .nunique(dropna=False)
        .gt(1)
        .any(axis=1)
    )

    if conflicts.any():
        raise ValueError(
            "Conflicting duplicate records found. "
            "Investigate before cleaning."
        )

# Remove duplicate records across the complete dataset
orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
)

print("Duplicate rows removed:", duplicate_rows)


# ==========================================
# 5. SEPARATE BUSINESS DATA
# ==========================================

test_rows_removed = int(orders["is_test"].sum())

orders = orders[orders["is_test"] == False].copy()

delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

print("Test rows excluded:", test_rows_removed)
print("Delivered rows:", len(delivered))
print("Refund rows:", len(refunds))


# ==========================================
# 6. STANDARDIZE CITY NAMES
# ==========================================

store_mapping = stores[
    ["store_id", "city"]
].copy()

delivered = delivered.drop(
    columns=["city"]
).merge(
    store_mapping,
    on="store_id",
    how="left",
    validate="many_to_one"
)

refunds = refunds.drop(
    columns=["city"]
).merge(
    store_mapping,
    on="store_id",
    how="left",
    validate="many_to_one"
)

if delivered["city"].isna().any():
    raise ValueError("Delivered orders have unmatched stores.")

if refunds["city"].isna().any():
    raise ValueError("Refunds have unmatched stores.")


# ==========================================
# 7. ADD TIME COLUMNS
# ==========================================

def add_time_columns(data):

    data["order_date_ist"] = (
        data["timestamp_ist"].dt.date
    )

    data["order_hour_ist"] = (
        data["timestamp_ist"].dt.hour
    )

    data["is_night"] = (
        (data["order_hour_ist"] >= 0)
        & (data["order_hour_ist"] < 4)
    )

    data["since_launch"] = (
        data["timestamp_ist"] >= LAUNCH_DATE
    )

    return data


delivered = add_time_columns(delivered)
refunds = add_time_columns(refunds)


# ==========================================
# 8. LINK REFUNDS TO ORIGINAL ORDERS
# ==========================================

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

original_orders = delivered[
    [
        "order_id",
        "customer_id",
        "store_id",
        "city",
        "timestamp_ist",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "since_launch"
    ]
].copy()

original_orders = original_orders.rename(
    columns={
        "order_id": "original_order_id",
        "city": "original_city",
        "timestamp_ist": "original_timestamp_ist",
        "order_date_ist": "original_order_date_ist",
        "order_hour_ist": "original_order_hour_ist",
        "is_night": "original_is_night",
        "since_launch": "original_since_launch"
    }
)

refunds = refunds.merge(
    original_orders,
    on="original_order_id",
    how="left",
    validate="many_to_one",
    suffixes=("", "_original")
)

if refunds["original_timestamp_ist"].isna().any():
    raise ValueError(
        "Some refunds do not match a cleaned delivered order. "
        "Investigate before proceeding."
    )

print(
    "Refunds successfully linked:",
    refunds["original_timestamp_ist"].notna().sum()
)


# ==========================================
# 9. SAVE CLEANED DATA
# ==========================================

delivered.to_csv(
    f"{OUTPUT_DIR}/cleaned_delivered_orders.csv",
    index=False
)

refunds.to_csv(
    f"{OUTPUT_DIR}/cleaned_refunds.csv",
    index=False
)


# ==========================================
# 10. DATA QUALITY AUDIT
# ==========================================

audit = pd.DataFrame({
    "metric": [
        "Raw order rows",
        "Raw UTC timestamp rows",
        "Duplicate rows removed",
        "Test rows excluded",
        "Final delivered orders",
        "Final refund rows",
        "Unique refund IDs",
        "Unmatched refund rows"
    ],

    "count": [
        raw_rows,
        raw_utc_count,
        duplicate_rows,
        test_rows_removed,
        len(delivered),
        len(refunds),
        refunds["order_id"].nunique(),
        refunds["original_timestamp_ist"].isna().sum()
    ]
})

audit.to_csv(
    f"{OUTPUT_DIR}/data_quality_audit.csv",
    index=False
)

print("\n========== CLEANING COMPLETE ==========")
print(audit.to_string(index=False))

print("\nCity distribution:")
print(delivered["city"].value_counts())

print("\nNight/day distribution:")
print(delivered["is_night"].value_counts())

print("\nFiles saved inside:", OUTPUT_DIR)
