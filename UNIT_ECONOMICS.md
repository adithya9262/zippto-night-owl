# Zippto Night Owl — Unit Economics

This note explains the contribution-margin methodology behind Q6 and Q7, the free-delivery experiment economics, and the fixed-cost allocation rules. All values reconcile with `analysis_q6_q7.py`, `cleaned_data/contribution_margin_day_night.csv`, `cleaned_data/contribution_margin_by_city.csv`, `analysis_q12_economics.py` and `cleaned_data/experiment_economics_summary.csv`.

**Key principle:** fixed night-store cost is subtracted **once and only once** in fully loaded metrics. Variable contribution **excludes** fixed cost. No table, dashboard card or experiment metric subtracts fixed cost twice.

---

## 1. Cost inputs

### 1.1 `cost_sheet.json`

| Parameter | Value | Treatment |
|---|---:|---|
| `gross_margin_on_goods` | **22%** | Applied to `(net GMV − discount)` |
| `packaging_cost_per_order` | **₹7.00** | Per delivered order |
| `night_store_cost_per_store_per_night_inr` | **₹2,300** | Per night-enabled store, per calendar night, for every night from launch through the last launch date |

### 1.2 Rider cost by IST hour (`cost_rider_by_hour.csv`)

| IST hour(s) | Rider cost per order |
|---|---:|
| 00:00–03:59 (night) | **₹58** |
| 04:00–05:59 and 22:00–23:59 | **₹42** |
| 06:00–21:59 | **₹34** |

Every cleaned order matches exactly one hour row; no order has a missing rider cost. All 29,343 night orders fall in the ₹58 band.

### 1.3 Packaging cost

₹7.00 per delivered order: 144,383 day orders × ₹7 = **₹1,010,681**; 29,343 night orders × ₹7 = **₹205,401**. Both match `contribution_margin_day_night.csv`.

---

## 2. Revenue, refunds and discounts

### 2.1 Refund treatment

Refunds are separate negative-GMV rows in `orders.csv` with status `REFUNDED`; their `order_id` ends in `-R`. Cleaning strips the suffix to obtain `original_order_id`, links each refund one-to-one to a delivered order, and checks that the original exists.

- Unique cleaned refund rows: **10,005** (all matched; 0 unmatched; 0 duplicate refund IDs).
- Linked refund GMV (all 16 weeks): **−₹3,374,553.45**; post-launch linked refunds: **−₹1,882,781.03** from **5,677** refund rows (4,320 day + 1,357 night).
- Refunds are partial or full; negative GMV is added to the original order's gross GMV. Refund timing is attributed to the **original order's** timestamp for night/day and launch classification, not the refund event date.

### 2.2 Discounts vs refunds vs net GMV

These are distinct and are not double-counted:

- **Gross GMV** = the delivered order's `gmv` (before refunds, before subtracting discount).
- **Net GMV** = gross GMV + linked refund GMV (refund rows are negative). **Discounts are not subtracted from net GMV.** This is the validated Q2 definition.
- **Net revenue** = `22% × (net GMV − discount) + delivery fee`. The discount is applied once here because the 22% gross margin is earned on the discounted merchandise value.
- **Variable contribution** = net revenue − rider cost − ₹7 packaging. It includes refunds via net GMV and excludes fixed night-store cost.
- **Fully loaded contribution** = variable contribution − allocated fixed night-store cost (subtracted once).

---

## 3. Night-store fixed cost and allocation

### 3.1 Calendar-grid calculation

- Launch: **28 September 2026, 00:00 IST**.
- Last post-launch delivered order date: **22 November 2026**.
- Calendar nights: `pd.date_range("2026-09-28", "2026-11-22", freq="D")` = **56 nights**.
- Night-enabled stores in `stores.csv`: **16** (4 in each of Bengaluru, Gurugram, Hyderabad, Mumbai; 12 additional stores are not night-enabled).
- Store-nights: 16 stores × 56 nights = **896**, constructed as a full cross-join of night-enabled stores and calendar dates **before** looking at order counts, so zero-order store-nights would still be charged.
- Total fixed night-store cost: 896 × ₹2,300 = **₹2,060,800**.
- Per city: 4 stores × 56 nights × ₹2,300 = **₹515,200**; the four cities sum to ₹2,060,800.

**Zero-order store-nights on this dataset:** all **896** possible store-nights had at least one night order (0 zero-order store-nights). The method still includes the complete calendar grid and would charge any night with no orders; on this dataset that rule does not change the ₹2,060,800 total.

### 3.2 Allocation rules

| Analysis | Fixed-cost allocation | Why |
|---|---|---|
| Q6 day vs night (`contribution_margin_day_night.csv`) | 100% of ₹2,060,800 to **night** orders; ₹0 to day orders | Conservative night-only loaded view: night bears the cost of keeping stores open at night; day only bears its own variable costs |
| Q7 city night margin (`contribution_margin_by_city.csv`) | ₹515,200 to each city's **night** orders (4 stores × 56 nights × ₹2,300) | Each city has 4 night-enabled stores; city margins sum back to Q6 night total |
| Experiment (`experiment_economics_summary.csv`) | ₹2,060,800 allocated across all 29,343 post-launch night orders and split by each group's share of those orders: control 13,589/29,343 = 46.3109% → **₹954,374.51**; free delivery 15,754/29,343 = 53.6891% → **₹1,106,425.49** | Fixed cost is shared by night order volume; the two allocations sum to ₹2,060,800 and are used only for the experiment's fully loaded metrics |

The validated Q6/Q7 view is intentionally conservative for night: day orders carry no night-store fixed cost. The variable contribution line is shown alongside fully loaded contribution so the fixed-cost effect is transparent and a reader can see both operating views.

---

## 4. Contribution waterfall — since launch, all cities

### 4.1 Aggregate waterfall (₹)

| Step | Day | Night | Total |
|---|---:|---:|---:|
| Delivered orders | 144,383 | 29,343 | 173,726 |
| Net revenue (22% × (net GMV − discount) + delivery fee) | 19,736,432.55 | 3,253,201.95 | 22,989,634.50 |
| Less rider cost | −5,026,270.00 | −1,701,894.00 | −6,728,164.00 |
| Less packaging cost (₹7/order) | −1,010,681.00 | −205,401.00 | −1,216,082.00 |
| **= Variable contribution before fixed cost** | **13,699,481.55** | **1,345,906.95** | **15,045,388.50** |
| Less night-store fixed cost (allocated to night only) | 0.00 | −2,060,800.00 | −2,060,800.00 |
| **= Total contribution (fully loaded)** | **13,699,481.55** | **−714,893.05** | **12,984,588.50** |
| **Contribution margin per order** | **₹94.88** | **−₹24.36** | **₹74.74** |

The per-order total ₹74.74 is total contribution ÷ all 173,726 post-launch orders, shown for arithmetic transparency only; the validated Q6 comparison is the day-vs-night split.

### 4.2 Per-order waterfall (weighted averages, ₹)

| Step | Day | Night |
|---|---:|---:|
| Gross GMV per order | 575.3008 | 475.0760 |
| Average discount per order (enters net revenue, not net GMV) | 11.7265 | 10.8400 |
| Linked refunds per order (negative) | −10.4152 | −12.9161 |
| **Net GMV per order** | **564.8855** | **462.1598** |
| Gross-margin revenue (22% × (net GMV − discount)) | 121.6950 | 99.2904 |
| Plus delivery fee per order | 15.0000 | 11.5777 |
| **Net revenue per order** | **136.6950** | **110.8681** |
| Less rider cost per order | −34.8121 | −58.0000 |
| Less packaging per order | −7.0000 | −7.0000 |
| **= Variable contribution per order** | **94.8829** | **45.8681** |
| Less allocated night-store fixed cost per order | 0.0000 | −70.2314 |
| **= Fully loaded contribution per order** | **94.8829** | **−24.3633** |

Night-store fixed cost per night order = ₹2,060,800 ÷ 29,343 = **₹70.2314**. Night variable contribution of +₹45.87 does not cover that ₹70.23, producing the −₹24.36 fully loaded result. At the current average night variable contribution, covering ₹2,060,800 would require about **44,929 night orders** (vs 29,343 actual), before considering any change in mix or incentives; free delivery lowers variable contribution per order and therefore does not close this gap.

---

## 5. City-level night profitability (Q7, fully loaded)

Each city bears ₹515,200 night-store fixed cost (4 night-enabled stores × 56 nights × ₹2,300).

| City | Night orders | Net revenue (₹) | Rider cost (₹) | Packaging (₹) | Variable contribution (₹) | Variable / order (₹) | Fixed cost (₹) | Total contribution (₹) | Fully loaded / order (₹) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hyderabad | 5,061 | 567,464.58 | 293,538 | 35,427 | 238,499.58 | 47.1250 | 515,200 | −276,700.42 | **−54.67** |
| Gurugram | 5,239 | 575,513.10 | 303,862 | 36,673 | 234,978.10 | 44.8517 | 515,200 | −280,221.90 | **−53.49** |
| Mumbai | 8,973 | 987,727.13 | 520,434 | 62,811 | 404,482.13 | 45.0777 | 515,200 | −110,717.87 | **−12.34** |
| Bengaluru | 10,070 | 1,122,497.14 | 584,060 | 70,490 | 467,947.14 | 46.4694 | 515,200 | −47,252.86 | **−4.69** |
| **Total** | **29,343** | **3,253,201.95** | **1,701,894** | **205,401** | **1,345,906.95** | **45.8681** | **2,060,800** | **−714,893.05** | **−24.36** |

Observations:

- Variable contribution per night order is fairly similar across cities (₹44.85–₹47.13), but night order volume differs sharply: Bengaluru has nearly twice Hyderabad's night orders and carries the same fixed cost, so its fixed cost per order is far lower.
- Hyderabad and Gurugram are the two most negative cities; Mumbai and Bengaluru are closest to break-even. The city-level total contributions sum exactly to Q6's night total contribution of −₹714,893.05.
- The city table uses **fully loaded** night contribution (variable − city fixed cost) and does not subtract fixed cost anywhere else in the same figure.

---

## 6. Experiment economics (all 42,000 assigned customers)

The experiment uses customer-level variable contribution summed across each group's post-launch night orders, merged by `customer_id` from `experiment_customer_results.csv` (zero-order customers contribute 0 and remain in the assigned-user denominators). Fixed cost is allocated by each group's share of the 29,343 night orders.

| Metric | Control | Free delivery | Difference (free − control) |
|---|---:|---:|---:|
| Assigned users | 20,902 | 21,098 | +196 |
| Post-launch night orders | 13,589 | 15,754 | +2,165 |
| Gross GMV (₹) | 6,448,561.05 | 7,491,593.21 | +1,043,032.16 |
| Net GMV after refunds (₹) | 6,272,198.78 | 7,288,957.20 | +1,016,758.42 |
| Variable contribution (₹) | 803,518.29 | 542,388.66 | **−261,129.63** |
| Variable contribution / assigned user (₹) | 38.44 | 25.71 | **−12.73** |
| Variable contribution / night order (₹) | 59.13 | 34.43 | −24.70 |
| Allocated fixed night-store cost (₹) | 954,374.51 | 1,106,425.49 | +152,050.98 |
| Fully loaded contribution (₹) | −150,856.22 | −564,036.83 | **−413,180.62** |
| Fully loaded contribution / assigned user (₹) | −7.22 | −26.73 | −19.51 |
| Fully loaded contribution / night order (₹) | −11.10 | −35.80 | −24.70 |

The fixed-cost allocations sum to ₹2,060,800, matching Q6. The free-delivery arm produced 2,165 more night orders but ₹261,130 less total variable contribution and ₹413,181 more fully loaded loss over the eight weeks; it did not create a profitable volume increase.

---

## 7. No double-counting checklist

| Location | What is shown | Fixed night-store cost included? |
|---|---|---|
| Variable contribution metrics (dashboard KPI, filtered tables, order explorer, experiment variable contribution) | Net revenue − rider − packaging | **No** — explicitly labelled "before fixed cost" |
| Q6/Q7 validated tables and city chart | Variable contribution and fully loaded contribution side by side; fully loaded subtracts fixed cost | **Once** in the fully loaded / total contribution columns only |
| Experiment fully loaded summary | Group variable contribution − allocated fixed cost (allocation shares sum to total fixed cost) | **Once**; allocated by order share |
| Day orders in Q6/Q7 | Day variable contribution = day fully loaded contribution; day fixed cost = ₹0 | Not allocated to day under the validated conservative allocation |

`validate_project.py` checks that Q6 night-store cost equals the independent store-night calculation (₹2,060,800), Q7 city fixed costs sum to ₹2,060,800, experiment fixed allocations sum to ₹2,060,800, and fully loaded experiment contribution equals variable contribution minus allocated store cost on every row.

For the full business answer narrative see [`ANALYTICAL_ANSWERS.md`](ANALYTICAL_ANSWERS.md) (Q6/Q7) and [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md).
