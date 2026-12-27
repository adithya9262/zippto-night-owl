# Zippto Night Owl — Analytical Answers to Q1–Q12

This document answers all 12 questions in [`questions.md`](questions.md) with the exact metric definitions, populations, numerators/denominators, reproducible Python calculations from the actual project scripts, source/output files and a short business interpretation. Every number reconciles with the validated files in `cleaned_data/` and with the independent raw-data audit described in [`DATA_QUALITY_AUDIT.md`](DATA_QUALITY_AUDIT.md).

The project is implemented in pandas, not SQL. The code excerpts below are taken from the project scripts (only shortened where noted to remove printing/formatting) and are the calculations that produced the validated outputs. No generated SQL is presented as project code.

---

## Summary of validated answers

| # | Question (short form) | Final validated answer | Primary source / output |
|---|---|---|---|
| Q1 | Delivered orders after cleaning (all 16 weeks) | **316,981 delivered orders** | `clean_data.py` → `cleaned_data/data_quality_audit.csv` |
| Q2 | Net GMV (GMV − refunds) by city since launch, ranked | **Bengaluru ₹32,123,771.74**; **Mumbai ₹29,164,027.49**; **Gurugram ₹17,017,372.66**; **Hyderabad ₹16,815,852.52**; total **₹95,121,024.41** | `analysis_q1_q5.py` → `cleaned_data/answers_q1_q5.csv` (Q2) |
| Q3 | Night share of since-launch delivered orders | **16.89%** (29,343 of 173,726) | `analysis_q1_q5.py` → `cleaned_data/answers_q1_q5.csv` (Q3) |
| Q4 | AOV (gross GMV) since launch, day vs night | **Day ₹575.30; Night ₹475.08** | `analysis_q1_q5.py` → `cleaned_data/answers_q1_q5.csv` (Q4) |
| Q5 | On-time delivery % since launch, day vs night | **Day 66.58%; Night 80.31%** | `analysis_q1_q5.py` → `cleaned_data/answers_q1_q5.csv` (Q5) |
| Q6 | Contribution margin per order since launch, day vs night | **Day ₹94.88; Night −₹24.36 fully loaded**. Night variable contribution before fixed cost is **+₹45.87/order**; night fixed cost is **₹2,060,800** (₹70.23/night order) | `analysis_q6_q7.py` → `cleaned_data/contribution_margin_day_night.csv` |
| Q7 | City with most negative night contribution margin | **Hyderabad −₹54.67/night order** (fully loaded). Gurugram −₹53.49; Mumbai −₹12.34; Bengaluru −₹4.69 | `analysis_q6_q7.py` → `cleaned_data/contribution_margin_by_city.csv` |
| Q8 | Night repeat rate since launch | **85.72%** (7,687 of 8,968 night customers placed 2+ night orders) | `analysis_q8_q9.py` → `cleaned_data/answers_q8_q9.csv` |
| Q9 | Refund rate (refunded GMV / GMV) since launch | **Day 1.81%; Night 2.72%** | `analysis_q8_q9.py` → `cleaned_data/answers_q8_q9.csv` |
| Q10 | Duplicate order rows removed | **3,702** duplicate rows removed | `clean_data.py` → `cleaned_data/data_quality_audit.csv` |
| Q11 | Raw rows with UTC timestamps | **102,224** raw rows (the other 238,025 were naive and treated as IST) | `clean_data.py` → `cleaned_data/data_quality_audit.csv` |
| Q12 | Experiment: night orders per assigned user and % lift | **Control 0.650129; Free delivery 0.746706; +14.8550% lift (+14.85%)**; difference +0.096577 (95% CI 0.066960–0.126193; Welch p = 1.66e-10) | `analysis_q12.py`, `analysis_q12_stats.py` → `cleaned_data/experiment_group_summary.csv`, `experiment_economics_tests.csv` |

Shared conventions from `questions.md` and the cleaning pipeline:

- **Night** = order placed 00:00–04:00 IST (`order_hour_ist` 0–3). All other hours are **day**.
- **Since launch** = order timestamp on or after **28 September 2026, 00:00 IST** (`since_launch == True`).
- Analysis population is **cleaned delivered orders only** (after duplicate removal, test-order removal and city normalization). Cancelled orders are excluded from order-level answers. Refunds are separate negative-GMV rows linked to the original delivered order by removing the `-R` suffix (`original_order_id`).
- All timestamps are converted to IST: raw timestamps ending in `Z` are UTC; naive timestamps are treated as IST.

---

## Q1 — Delivered orders after cleaning (all 16 weeks)

**Original question (`questions.md`):** *How many **delivered orders** are there after cleaning (all 16 weeks)?*

**Final answer:** **316,981 delivered orders.**

**Metric definition:** Count of unique cleaned delivered orders across the full 16-week analysis window, after removing duplicate `order_id` rows, excluding `is_test == True`, excluding non-delivered statuses (cancelled and refunded rows), and normalizing city/timestamps.

**Numerator / denominator:** Numerator = 316,981 delivered orders; denominator = not applicable (count). For context, 340,249 raw rows − 3,702 duplicate rows = 336,547 unique order IDs; 900 test rows remain after deduplication and are excluded; of the remaining 335,647 business rows, 316,981 are delivered, 10,005 are refunds and 8,661 are cancelled.

**Date and population filters:** All cleaned delivered orders from **3 August 2026 06:00:31 IST** through **22 November 2026 23:59:33 IST** (16 Monday-starting weeks). No launch-date filter for Q1.

**Reproducible Python calculation** (from `clean_data.py`):

```python
import pandas as pd

orders = pd.read_csv("orders.csv")
orders = orders.drop_duplicates(subset=["order_id"], keep="first")
orders = orders[orders["is_test"] == False].copy()
delivered = orders[orders["status"] == "DELIVERED"].copy()

len(delivered)  # 316,981
```

`clean_data.py` also converts timestamps to UTC/IST, replaces raw city names with the store-master city, links refunds and writes `cleaned_data/data_quality_audit.csv`.

**Source script and output file:** `clean_data.py`; `cleaned_data/data_quality_audit.csv` (metric `Final delivered orders` = 316981); row-level output `cleaned_data/cleaned_delivered_orders.csv` (excluded from Git; rebuilt by the pipeline).

**Business interpretation:** The cleaned delivered-order base is large and consistent across the 16 weeks; this 316,981-order population is the denominator for all-time views and the parent population from which the 173,726 post-launch delivered orders are selected.

---

## Q2 — Net GMV by city since launch, ranked

**Original question:** *What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.*

**Final answer (ranked):**

| Rank | City | Net GMV (₹) |
|---:|---|---:|
| 1 | Bengaluru | 32,123,771.74 |
| 2 | Mumbai | 29,164,027.49 |
| 3 | Gurugram | 17,017,372.66 |
| 4 | Hyderabad | 16,815,852.52 |
| | **Total** | **95,121,024.41** |

**Metric definition:** Net GMV = sum of delivered-order gross GMV plus linked refund GMV (refunds are negative rows), grouped by the **original order's city** for since-launch orders. Discounts are **not** subtracted from net GMV; discounts enter contribution through net revenue (Q6).

**Numerator / denominator:** Numerator = city-level post-launch gross GMV + city-level linked refunds (negative); denominator = not applicable (currency total). Reconciliation: total post-launch gross GMV ₹97,003,805.44 + post-launch linked refunds −₹1,882,781.03 = ₹95,121,024.41.

**Date and population filters:** Delivered orders with `since_launch == True` (28 September 2026 00:00 IST onward) and their linked refunds whose **original order** is since launch; all cities, all hour bands, all post-launch weeks.

**Reproducible Python calculation** (from `analysis_q1_q5.py`):

```python
import pandas as pd

orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/cleaned_refunds.csv")

launch_orders = orders[orders["since_launch"] == True].copy()
launch_refunds = refunds[refunds["original_since_launch"] == True].copy()

delivered_gmv = launch_orders.groupby("city")["gmv"].sum()
refund_gmv = launch_refunds.groupby("original_city")["gmv"].sum()
net_gmv = delivered_gmv.add(refund_gmv.rename_axis("city"), fill_value=0)
q2 = net_gmv.sort_values(ascending=False)

q2.round(2)
# Bengaluru    32123771.74
# Mumbai       29164027.49
# Gurugram     17017372.66
# Hyderabad    16815852.52
```

**Source script and output file:** `analysis_q1_q5.py`; `cleaned_data/answers_q1_q5.csv` row `Q2`; also reconciled in `cleaned_data/dashboard_orders.parquet` and `validate_project.py`.

**Business interpretation:** Bengaluru and Mumbai contribute roughly 64% of post-launch net GMV and are the largest night markets; any city-level night investment or fixed-cost decision should prioritize understanding these two cities first. Hyderabad and Gurugram are smaller by net GMV and also have the weakest night unit economics (Q7).

---

## Q3 — Night share of orders since launch

**Original question:** *What **share of orders** since launch are night orders (%)?*

**Final answer:** **16.89%** (29,343 night orders out of 173,726 post-launch delivered orders; exact 16.8904%).

**Metric definition:** Percentage of since-launch delivered orders whose IST placement hour is 00:00–03:59 (`is_night == True`).

**Numerator / denominator:** Numerator = 29,343 post-launch night delivered orders; denominator = 173,726 post-launch delivered orders. Day orders = 144,383 (83.11%).

**Date and population filters:** Delivered orders since 28 September 2026 00:00 IST; all cities, all weeks; delivered orders only.

**Reproducible Python calculation** (from `analysis_q1_q5.py`):

```python
orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
launch_orders = orders[orders["since_launch"] == True].copy()

night_orders = launch_orders["is_night"].sum()
total_orders = len(launch_orders)
night_share = night_orders / total_orders * 100

night_orders, total_orders, round(night_share, 2)
# (29343, 173726, 16.89)
```

**Source script and output file:** `analysis_q1_q5.py`; `cleaned_data/answers_q1_q5.csv` row `Q3` (16.89). The parquet also yields 29,343 / 173,726.

**Business interpretation:** Night delivery is a meaningful but secondary daypart: about one in six post-launch delivered orders is placed between midnight and 04:00 IST. This scale is large enough to evaluate operationally but still small relative to day volume, so fixed night-store costs are spread over a relatively small order base.

---

## Q4 — Average order value (gross GMV) for day vs night since launch

**Original question:** *What is the **average order value** (GMV) of night orders and of day orders since launch?*

**Final answer:** **Day AOV ₹575.30; Night AOV ₹475.08.**

**Metric definition:** AOV = mean **gross GMV** per delivered order, excluding linked refunds from the order's GMV (refunds are separate rows) and including all delivered orders regardless of whether they later received a refund. This is the definition used consistently in `analysis_q1_q5.py`, the experiment AOV and the dashboard.

**Numerator / denominator:** Day: gross GMV of 144,383 day orders ÷ 144,383 = ₹575.3008. Night: gross GMV of 29,343 night orders ÷ 29,343 = ₹475.0760.

**Date and population filters:** Delivered orders with `since_launch == True` (28 September 2026 00:00 IST onward); all cities; split by `is_night`.

**Reproducible Python calculation** (from `analysis_q1_q5.py`):

```python
orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
launch_orders = orders[orders["since_launch"] == True].copy()

aov = launch_orders.groupby("is_night")["gmv"].mean()
aov.get(False), aov.get(True)
# (575.3007707278558, 475.07597246361996)
```

**Source script and output file:** `analysis_q1_q5.py`; `cleaned_data/answers_q1_q5.csv` row `Q4`; the values are rounded to 2 decimals in `README.md`, the dashboard help text and `validate_project.py`.

**Business interpretation:** Night orders are about ₹100 (17.4%) smaller than day orders, consistent with a lighter late-night basket. Smaller baskets make the same fixed delivery and store costs harder to cover at night, which is central to the Q6/Q7 economics.

---

## Q5 — On-time delivery % for day vs night since launch

**Original question:** *What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?*

**Final answer:** **Day 66.58%; Night 80.31%.**

**Metric definition:** On-time rate = percentage of delivered orders where `delivered_minutes <= promised_minutes`. There are zero missing `delivered_minutes` values among delivered orders (missing values occur only on non-delivered rows).

**Numerator / denominator:** Day: 96,136 on-time ÷ 144,383 = 66.5840%. Night: 23,566 on-time ÷ 29,343 = 80.3122%. `validate_project.py` and the dashboard recompute the rates directly from the parquet.

**Date and population filters:** Delivered orders with `since_launch == True` (28 September 2026 00:00 IST onward); all cities, split by `is_night`; delivered orders only.

**Reproducible Python calculation** (from `analysis_q1_q5.py`):

```python
orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
launch_orders = orders[orders["since_launch"] == True].copy()

launch_orders["on_time"] = (
    launch_orders["delivered_minutes"] <= launch_orders["promised_minutes"]
)
on_time_rate = launch_orders.groupby("is_night")["on_time"].mean() * 100
on_time_rate.get(False), on_time_rate.get(True)
# (66.58401612378188, 80.31216985311659)
```

**Source script and output file:** `analysis_q1_q5.py`; `cleaned_data/answers_q1_q5.csv` row `Q5`; `cleaned_data/dashboard_orders.parquet` includes the derived `on_time` flag used by the dashboard and validation.

**Business interpretation:** Night delivery outperforms day delivery on promise adherence by about 13.7 percentage points (80.31% vs 66.58%), likely reflecting lighter traffic and lower order volume overnight. This operational strength is an asset, but it does not by itself fix the night unit-economics gap from fixed store costs.

---

## Q6 — Contribution margin per order for day vs night since launch

**Original question:** *What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?*

**Final answer:** **Day ₹94.88 per order; Night −₹24.36 per order (fully loaded).**

Supporting values from the validated output:

| Component (since launch, all cities) | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Net revenue (₹) | 19,736,432.55 | 3,253,201.95 |
| Rider cost (₹) | 5,026,270.00 | 1,701,894.00 |
| Packaging cost (₹) | 1,010,681.00 | 205,401.00 |
| Contribution before store cost / variable contribution (₹) | 13,699,481.55 | 1,345,906.95 |
| Night-store fixed cost (₹) | 0.00 | 2,060,800.00 |
| Total contribution (₹) | 13,699,481.55 | −714,893.05 |
| Contribution margin per order (₹) | **94.88** | **−24.36** |
| Variable contribution per order before fixed cost (₹) | 94.88 | **45.87** |
| Night-store fixed cost per night order (₹) | 0.00 | **70.23** |

**Metric definition:** Contribution per order = `(net revenue − rider cost − packaging cost − night-store fixed cost) / delivered orders`. Net revenue = `22% × (net GMV − discount) + delivery fee`, where net GMV = gross GMV + linked refunds (refunds are negative). Rider cost comes from `cost_rider_by_hour.csv` based on the order's IST hour; packaging is ₹7.00 per order. All night-store fixed cost is assigned to night orders in Q6 (day orders carry ₹0), making this a conservative night-only loaded view. See [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md) for the full waterfall.

**Numerator / denominator:** For each band: contribution after all costs ÷ delivered order count. Day = ₹13,699,481.5542 ÷ 144,383 = ₹94.8829. Night = −₹714,893.0512 ÷ 29,343 = −₹24.3633.

**Date and population filters:** Delivered orders with `since_launch == True` (28 September 2026 00:00 IST onward) and linked refunds attributed to post-launch original orders; all cities; fixed-cost calendar covers **28 September 2026 through 22 November 2026 = 56 nights**, all **16 night-enabled stores** (4 per city), totaling 896 store-nights regardless of order volume.

**Reproducible Python calculation** (from `analysis_q6_q7.py`, core steps):

```python
import json
import pandas as pd

orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/cleaned_refunds.csv")
stores = pd.read_csv("stores.csv")
rider_cost = pd.read_csv("cost_rider_by_hour.csv")
with open("cost_sheet.json") as f:
    cost_sheet = json.load(f)

GROSS_MARGIN = cost_sheet["gross_margin_on_goods"]                  # 0.22
PACKAGING_COST = cost_sheet["packaging_cost_per_order"]             # 7.0
NIGHT_STORE_COST = cost_sheet["night_store_cost_per_store_per_night_inr"]  # 2300.0
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

orders["timestamp_ist"] = pd.to_datetime(orders["timestamp_ist"], utc=True).dt.tz_convert("Asia/Kolkata")
refunds["original_timestamp_ist"] = pd.to_datetime(refunds["original_timestamp_ist"], utc=True).dt.tz_convert("Asia/Kolkata")
launch_orders = orders[orders["since_launch"] == True].copy()
launch_refunds = refunds[refunds["original_since_launch"] == True].copy()

# Link refunds (negative GMV rows) to the original delivered order.
refund_totals = (
    launch_refunds.groupby("original_order_id")["gmv"].sum()
    .reset_index().rename(columns={"gmv": "refund_gmv"})
)
launch_orders = launch_orders.merge(
    refund_totals, left_on="order_id", right_on="original_order_id",
    how="left", validate="one_to_one"
)
launch_orders["refund_gmv"] = launch_orders["refund_gmv"].fillna(0)
launch_orders["net_gmv"] = launch_orders["gmv"] + launch_orders["refund_gmv"]

launch_orders["net_revenue"] = (
    GROSS_MARGIN * (launch_orders["net_gmv"] - launch_orders["discount"])
    + launch_orders["delivery_fee"]
)
launch_orders = launch_orders.merge(
    rider_cost, left_on="order_hour_ist", right_on="hour", how="left",
    validate="many_to_one"
)
launch_orders["packaging_cost"] = PACKAGING_COST
launch_orders["variable_cost"] = (
    launch_orders["rider_cost_per_order"] + launch_orders["packaging_cost"]
)

# Every calendar night from launch through the last launch order date,
# for every night-enabled store (includes zero-order store-nights).
last_date = launch_orders["timestamp_ist"].max().normalize()
night_dates = pd.date_range(start=LAUNCH_DATE.normalize(), end=last_date, freq="D")
enabled_stores = stores[stores["night_enabled"] == True][["store_id", "city"]]
store_nights = enabled_stores.merge(pd.DataFrame({"night_date": night_dates.date}), how="cross")
store_nights["night_store_cost"] = NIGHT_STORE_COST
total_night_store_cost = store_nights["night_store_cost"].sum()  # 2,060,800

launch_orders["contribution_before_store_cost"] = (
    launch_orders["net_revenue"] - launch_orders["variable_cost"]
)

summary = launch_orders.groupby("is_night").agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    contribution_before_store_cost=("contribution_before_store_cost", "sum"),
)
summary["night_store_cost"] = 0.0
summary.loc[True, "night_store_cost"] = total_night_store_cost
summary["total_contribution"] = (
    summary["contribution_before_store_cost"] - summary["night_store_cost"]
)
summary["contribution_margin_per_order"] = summary["total_contribution"] / summary["orders"]
```

**Source script and output file:** `analysis_q6_q7.py`; `cleaned_data/contribution_margin_day_night.csv`. Inputs: `cost_sheet.json`, `cost_rider_by_hour.csv`, `stores.csv`, cleaned orders/refunds. `validate_project.py` reconciles totals and fixed cost.

**Business interpretation:** Night orders are **variable-contribution positive** (+₹45.87 per order after refunds, discounts, rider and packaging), so each incremental night order contributes something toward overheads. However, the full ₹2,060,800 fixed night-store cost adds ₹70.23 per night order, turning night into a **−₹24.36 fully loaded loss per order**. Day orders earn ₹94.88 per order under the same validated allocation. This is why the dashboard shows variable and fully loaded contribution separately and never subtracts fixed cost twice (see [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md)).

---

## Q7 — City with the most negative night contribution margin

**Original question:** *Which **city** has the most negative contribution margin per night order?*

**Final answer:** **Hyderabad, at −₹54.67 per night order (fully loaded).**

| City | Night orders | Variable contribution (₹) | Night-store fixed cost (₹) | Total contribution (₹) | Fully loaded contribution / order (₹) |
|---|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 238,499.58 | 515,200 | −276,700.42 | **−54.67** |
| Gurugram | 5,239 | 234,978.10 | 515,200 | −280,221.90 | −53.49 |
| Mumbai | 8,973 | 404,482.13 | 515,200 | −110,717.87 | −12.34 |
| Bengaluru | 10,070 | 467,947.14 | 515,200 | −47,252.86 | −4.69 |

**Metric definition:** City-level fully loaded night contribution per order = `(night contribution before store cost − city night-store fixed cost) / city night orders`, where contribution before store cost uses refund-inclusive net revenue minus hourly rider cost and ₹7 packaging cost. Each city has 4 night-enabled stores × 56 nights × ₹2,300 = **₹515,200** fixed night-store cost.

**Numerator / denominator:** Hyderabad: −₹276,700.4164 total contribution ÷ 5,061 night orders = −₹54.6731 per night order. (Least-negative city is Bengaluru at −₹4.6924.)

**Date and population filters:** Post-launch (`since_launch == True`) delivered **night** orders (29,343 total across cities) plus linked post-launch refunds attributed to night original orders; fixed cost covers 56 calendar nights (28 September–22 November 2026) for the 4 night-enabled stores in each city.

**Reproducible Python calculation** (from `analysis_q6_q7.py`, continuing from the Q6 setup):

```python
# city_store_cost from store_nights: 4 night-enabled stores x 56 nights x 2300 = 515,200 per city
city_store_cost = store_nights.groupby("city")["night_store_cost"].sum()

night_orders = launch_orders[launch_orders["is_night"] == True].copy()
city_summary = night_orders.groupby("city").agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    contribution_before_store_cost=("contribution_before_store_cost", "sum"),
)
city_summary["night_store_cost"] = city_store_cost.reindex(city_summary.index).fillna(0)
city_summary["total_contribution"] = (
    city_summary["contribution_before_store_cost"] - city_summary["night_store_cost"]
)
city_summary["contribution_margin_per_order"] = (
    city_summary["total_contribution"] / city_summary["orders"]
)
city_summary.sort_values("contribution_margin_per_order")
# Hyderabad  -54.6731  (most negative)
# Gurugram   -53.4877
# Mumbai     -12.3390
# Bengaluru   -4.6924
```

**Source script and output file:** `analysis_q6_q7.py`; `cleaned_data/contribution_margin_by_city.csv`. The city fixed costs sum to ₹2,060,800 and the city total contributions sum to −₹714,893.05, matching Q6.

**Business interpretation:** Hyderabad is the weakest city on a fully loaded night basis, followed closely by Gurugram. Both carry the same ₹515,200 fixed cost as Bengaluru and Mumbai but generate far fewer night orders and lower variable contribution, so the fixed cost per order is much higher. Bengaluru and Mumbai are closer to break-even; city-specific night coverage or fixed-cost renegotiation should be considered for Hyderabad and Gurugram before further blanket investment.

---

## Q8 — Night repeat rate since launch

**Original question:** *What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?*

**Final answer:** **85.72%** (7,687 of 8,968 customers with at least one post-launch night order placed 2+ night orders; exact 85.7159%).

**Metric definition:** Among customers with at least one delivered night order since launch, the share with at least two delivered night orders since launch. Counting is on distinct `order_id` values ("placed 2 or more" night orders).

**Numerator / denominator:** Numerator = 7,687 repeat night customers (2+ post-launch night delivered orders); denominator = 8,968 customers with 1+ post-launch night delivered order.

**Date and population filters:** Delivered orders with `since_launch == True` and `is_night == True`; customers with at least one such order; all cities.

**Reproducible Python calculation** (from `analysis_q8_q9.py`):

```python
import pandas as pd

orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
launch_orders = orders[orders["since_launch"] == True].copy()
night_orders = launch_orders[launch_orders["is_night"] == True].copy()

customer_night_orders = night_orders.groupby("customer_id")["order_id"].nunique()
night_customers = len(customer_night_orders)                 # 8,968
repeat_customers = (customer_night_orders >= 2).sum()        # 7,687
repeat_rate = repeat_customers / night_customers * 100       # 85.7159
```

**Source script and output file:** `analysis_q8_q9.py`; `cleaned_data/answers_q8_q9.csv` (`Night customers`, `Night repeat customers`, `Night repeat rate percent`); also recomputed from `cleaned_data/dashboard_orders.parquet` in `validate_project.py` and the dashboard.

**Business interpretation:** Night customers are highly repeat-oriented after their first night order: 85.72% place at least two night orders within the eight post-launch weeks. Retention is a strength to protect; the question for growth is acquiring/activating more night customers without eroding contribution margins.

---

## Q9 — Refund rate for day vs night since launch

**Original question:** *What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?*

**Final answer:** **Day 1.81%; Night 2.72%.**

Supporting exact values:

| Band | Delivered gross GMV (₹) | Linked refunded GMV (₹) | Refund rate |
|---|---:|---:|---:|
| Day | 83,063,651.18 | −1,503,782.75 | 1.8104% → **1.81%** |
| Night | 13,940,154.26 | −378,998.28 | 2.7188% → **2.72%** |

**Metric definition:** Refund rate = absolute linked refunded GMV for post-launch orders in a band ÷ gross GMV of post-launch delivered orders in that band × 100. Refund rows have negative GMV; `refunded_gmv = -refunds["gmv"]` converts them to positive magnitudes. Refunds are attributed to the **original order's** night/day classification, not the refund event time.

**Numerator / denominator:** Day: ₹1,503,782.75 ÷ ₹83,063,651.18 = 1.8104%. Night: ₹378,998.28 ÷ ₹13,940,154.26 = 2.7188%. Post-launch linked refunds total 5,677 rows (4,320 day + 1,357 night); all 1,357 night refunds are post-launch because night orders only exist after launch.

**Date and population filters:** Delivered orders with `since_launch == True` and linked refunds whose original order is since launch; all cities; split by original order `is_night`.

**Reproducible Python calculation** (from `analysis_q8_q9.py`):

```python
import pandas as pd

orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/cleaned_refunds.csv")

launch_orders = orders[orders["since_launch"] == True].copy()
refunds["refunded_gmv"] = -refunds["gmv"]
launch_refunds = refunds[refunds["original_since_launch"] == True].copy()

gmv_by_period = launch_orders.groupby("is_night")["gmv"].sum()
refund_by_period = launch_refunds.groupby("original_is_night")["refunded_gmv"].sum()
refund_rate = refund_by_period / gmv_by_period * 100

refund_rate.get(False), refund_rate.get(True)
# (1.8103980846462955, 2.718752410706824)
```

**Source script and output file:** `analysis_q8_q9.py`; `cleaned_data/answers_q8_q9.csv` (`Day refund rate percent`, `Night refund rate percent`); also recomputed in `validate_project.py` from the parquet.

**Business interpretation:** Night refunds are about 0.91 percentage points higher than day (2.72% vs 1.81%), a ~50% relative difference. The absolute rate is still modest, but it is worth investigating whether late-night order issues, wrong items or cancellations drive the gap; reducing night refund leakage would directly improve night contribution.

---

## Q10 — Duplicate order rows removed

**Original question:** *How many **duplicate order rows** did you remove?*

**Final answer:** **3,702 duplicate rows removed.**

**Metric definition:** Number of rows beyond the first occurrence of each duplicated `order_id` in raw `orders.csv` (`DataFrame.duplicated(subset=["order_id"]).sum()`). In other words, 7,404 rows belonged to 3,702 duplicate order-ID groups; keeping one per order removed 3,702 rows.

**Numerator / denominator:** Count; raw 340,249 rows − unique 336,547 order IDs = 3,702 duplicate rows removed. Duplicate groups were checked across business fields in `clean_data.py`; no conflicting groups were found. The independent audit confirmed raw differences are representation-only (city spelling/case, timestamp format and/or `source_system`); normalized timestamps, canonical city, customer/store/rider, status, GMV, discount, delivery fee, promised/delivered minutes, promo code and `is_test` are identical within every duplicate group.

**Date and population filters:** All raw order rows across the full file; duplicate detection is by `order_id` before test/status filtering.

**Reproducible Python calculation** (from `clean_data.py`):

```python
import pandas as pd

orders = pd.read_csv("orders.csv")
raw_rows = len(orders)                                      # 340,249
duplicate_rows = orders.duplicated(subset=["order_id"]).sum()  # 3,702

# Conflict check across business fields:
check_columns = [
    "customer_id", "store_id", "rider_id", "status", "gmv", "discount",
    "delivery_fee", "promised_minutes", "delivered_minutes", "is_test",
    "timestamp_utc",
]
duplicate_groups = orders[orders.duplicated("order_id", keep=False)].copy()
conflicts = (
    duplicate_groups.groupby("order_id")[check_columns]
    .nunique(dropna=False).gt(1).any(axis=1)
)
assert not conflicts.any()
```

**Source script and output file:** `clean_data.py`; `cleaned_data/data_quality_audit.csv` (`Duplicate rows removed` = 3702); row-level detail in `DATA_QUALITY_AUDIT.md`.

**Business interpretation:** Roughly 1.1% of raw rows are duplicates from overlapping sources (app and legacy POS with different timestamp formats/city spellings). Removing them prevents double-counting orders and GMV; no conflicting duplicates required a resolution rule.

---

## Q11 — Raw rows with UTC timestamps

**Original question:** *How many **raw rows** have timestamps stamped in UTC?*

**Final answer:** **102,224 raw rows.**

**Metric definition:** Count of raw `orders.csv` rows whose `created_at` string ends with `Z` (UTC designator). The remaining 238,025 raw rows have no timezone suffix and were interpreted as IST (`Asia/Kolkata`) per the dataset assumption. All `Z` rows come from `legacy_pos`; all naive rows come from `app` (confirmed in the data-quality audit).

**Numerator / denominator:** Count; 102,224 UTC rows out of 340,249 raw rows; 238,025 naive IST rows (102,224 + 238,025 = 340,249).

**Date and population filters:** All raw order rows in `orders.csv`, before deduplication/filtering.

**Reproducible Python calculation** (from `clean_data.py`):

```python
import pandas as pd

orders = pd.read_csv("orders.csv")
raw_utc_count = orders["created_at"].astype(str).str.endswith("Z").sum()
raw_utc_count  # 102,224
```

The same script implements `convert_to_utc(series)`: rows ending in `Z` are parsed with `pd.to_datetime(..., utc=True)`; the rest are parsed as mixed naive timestamps, localized to `Asia/Kolkata`, then converted to UTC before deriving IST business fields.

**Source script and output file:** `clean_data.py`; `cleaned_data/data_quality_audit.csv` (`Raw UTC timestamp rows` = 102224); detailed in `DATA_QUALITY_AUDIT.md`.

**Business interpretation:** About 30% of raw timestamps use UTC (`legacy_pos`) and 70% use naive local strings (`app`). Without explicit timezone handling, night/day classification and the launch cutoff would be shifted for a large share of orders; standardizing both formats to IST is essential for every time-based answer.

---

## Q12 — Free-delivery experiment: night orders per assigned user and lift

**Original question:** *Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?*

**Final answer:** **Control 0.650129; Free delivery 0.746706; percentage lift +14.8550% (reported +14.85%).**

Supporting validated counts (all assigned customers included):

| Metric | Control | Free delivery | Difference (free − control) |
|---|---:|---:|---:|
| Assigned customers | 20,902 | 21,098 | +196 |
| Post-launch night orders | 13,589 | 15,754 | +2,165 |
| Customers with ≥1 night order | 4,426 | 4,542 | +116 |
| Customers with zero night orders | 16,476 | 16,556 | +80 |
| Night orders per assigned user | **0.650129** | **0.746706** | **+0.096577 (+14.8550%)** |
| Night conversion rate | 21.1750% | 21.5281% | +0.3531 pp (p = 0.3773, not significant) |
| Night AOV (gross GMV) | ₹474.54 | ₹475.54 | +₹0.99 (p = 0.7072, not significant) |
| Variable contribution per assigned user | ₹38.44 | ₹25.71 | −₹12.73 (p = 7.31e-54) |
| Fully loaded contribution per assigned user | −₹7.22 | −₹26.73 | −₹19.51 |

Statistical test for the primary frequency outcome: difference +0.096577 night orders per assigned user, 95% CI **0.066960–0.126193**, Welch t = 6.3914, **p = 1.661e-10**. Full experiment documentation, including weekly lift, balance checks, confidence intervals and limitations, is in [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md).

**Metric definition:** Night orders per assigned user = total post-launch delivered night orders placed by customers in a group ÷ **all** customers assigned to that group (including zero-order customers). Lift = `(free_delivery_rate / control_rate − 1) × 100`. Conversion uses the same assigned-user denominator; AOV is a descriptive order-level metric among night orders. The experiment is evaluated on post-launch night orders only; all 42,000 assigned customers are retained.

**Numerator / denominator:** Control: 13,589 night orders ÷ 20,902 assigned users = 0.650129. Free delivery: 15,754 night orders ÷ 21,098 assigned users = 0.746706. Lift = (0.746706 / 0.650129 − 1) × 100 = 14.8550%.

**Date and population filters:** All 42,000 customers in `experiment_assignment.csv` (20,902 control, 21,098 free delivery), assigned 28 September 2026; post-launch (`since_launch == True`) delivered night (`is_night == True`) orders; 29,343 post-launch night orders total, every one assigned to a group, including 33,032 zero-order assigned customers in denominators.

**Reproducible Python calculation** (from `analysis_q12.py`; statistical test from `analysis_q12_stats.py`):

```python
import pandas as pd
from scipy import stats

orders = pd.read_csv("cleaned_data/cleaned_delivered_orders.csv")
experiment = pd.read_csv("experiment_assignment.csv")

night_orders = orders[
    (orders["since_launch"] == True) & (orders["is_night"] == True)
].copy()

customer_orders = (
    night_orders.groupby("customer_id")
    .agg(night_orders=("order_id", "nunique"), night_gmv=("gmv", "sum"))
    .reset_index()
)

# Left join preserves zero-order assigned customers in every denominator.
experiment_results = experiment.merge(
    customer_orders, on="customer_id", how="left", validate="one_to_one"
)
experiment_results["night_orders"] = experiment_results["night_orders"].fillna(0)

group_summary = (
    experiment_results.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        customers_with_night_orders=("night_orders", lambda x: (x > 0).sum()),
        total_night_orders=("night_orders", "sum"),
        total_night_gmv=("night_gmv", "sum"),
    )
)
group_summary["night_orders_per_user"] = (
    group_summary["total_night_orders"] / group_summary["assigned_users"]
)
group_summary["conversion_rate_percent"] = (
    group_summary["customers_with_night_orders"] / group_summary["assigned_users"] * 100
)
group_summary["night_aov"] = group_summary["total_night_gmv"] / group_summary["total_night_orders"]

free_rate = group_summary.loc["free_delivery", "night_orders_per_user"]
control_rate = group_summary.loc["control", "night_orders_per_user"]
lift = (free_rate - control_rate) / control_rate * 100

# Welch t-test across all assigned customers:
free = experiment_results.loc[experiment_results["experiment_group"] == "free_delivery", "night_orders"].to_numpy()
control = experiment_results.loc[experiment_results["experiment_group"] == "control", "night_orders"].to_numpy()
welch = stats.ttest_ind(free, control, equal_var=False)
```

**Source script and output file:** `analysis_q12.py` (group summary, saved to `cleaned_data/experiment_group_summary.csv` and row-level `cleaned_data/experiment_customer_results.csv`); `analysis_q12_stats.py` (Welch tests/CIs); `analysis_q12_economics.py` (`cleaned_data/experiment_economics_summary.csv`, `experiment_economics_tests.csv`); `validate_project.py` reconciles all counts and lift.

**Business interpretation:** Free delivery increased night order frequency by ~14.85% (statistically significant), but it did so by increasing orders per existing night customer rather than significantly expanding the customer base (conversion +0.35 pp, p = 0.377) and without changing AOV. The same experiment reduced refund-inclusive variable contribution per assigned user by ₹12.73 (about −33%, p = 7.31e-54), so the frequency gain does not translate into profitable growth; blanket free delivery should not be expanded. See [`CFO_DECISION_MEMO.md`](CFO_DECISION_MEMO.md) and [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md).

---

## Reconciliation and reproducibility

- Every answer above matches the validated files in `cleaned_data/` and is independently recomputed from raw data in the audit documented in `DATA_QUALITY_AUDIT.md`.
- Run `python validate_project.py` from the project root to re-check the outputs, dashboard parquet, documentation references and fixed-cost reconciliation without overwriting any analysis outputs.
- The full pipeline order and commands are in [`README.md`](README.md). For detailed cost assumptions and the contribution waterfall see [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md); for experiment methodology see [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md).
