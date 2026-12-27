# Zippto Night Owl — Data Quality Audit

This audit documents the cleaning decisions, data-quality checks, cost inputs, experiment assignment checks and reconciliation tests behind the validated outputs in `cleaned_data/`.

## 1. Dataset overview

- Raw order rows: **340,249**
- Raw unique order IDs: **336,547**
- Duplicate rows removed: **3,702**
- Raw UTC-formatted timestamps (`Z`): **102,224**
- Timestamps without timezone suffix (treated as IST): **238,025**
- Raw date range: **3 August 2026 06:00:31** to **23 November 2026 04:33:26** (raw string range)
- Cleaned delivered date range (IST): **3 August 2026 06:00:31** to **22 November 2026 23:59:33**
- Post-launch delivered range (IST): **28 September 2026 00:00:28** to **22 November 2026 23:59:33**
- Raw stores: **28** unique store IDs, all matched to the 28 stores in `stores.csv`
- Raw city spellings: **13** variants mapped to **4** canonical cities

## 2. Duplicate records

There were **3,702** duplicate rows based on `order_id` (7,404 rows formed 3,702 duplicate pairs; **3,477** delivered, **123** refunded and **102** cancelled order IDs).

Duplicate records were checked for conflicts across `customer_id`, `store_id`, `rider_id`, `status`, `gmv`, `discount`, `delivery_fee`, `promised_minutes`, `delivered_minutes`, `is_test` and normalized timestamp.

No conflicting duplicate groups were found. The only raw differences within duplicate pairs are representation-only: raw city spelling/case, raw timestamp string format (`Z` UTC vs naive IST) and/or `source_system` (`app` vs `legacy_pos`). After canonicalizing city and parsing timestamps with the documented timezone rule, every business field is identical, so one record per `order_id` was retained.

## 3. Test and cancelled orders

| Stage | Delivered | Refunded | Cancelled | Total |
|---|---:|---:|---:|---:|
| Raw | 321,328 | 10,128 | 8,793 | 340,249 |
| After deduplication | 317,851 | 10,005 | 8,691 | 336,547 |
| After test exclusion | 316,981 | 10,005 | 8,661 | 335,647 |

There were **917** test rows in the raw data. After deduplication, **900** test rows remained and were excluded: 870 delivered and 30 cancelled.

A data-validity check found **163** raw delivered rows with `discount > gmv` (all with `is_test = True`, `gmv = 1.00`, promo `SAVE15`). All 163 were removed by the test-order exclusion; **0** rows with `discount > gmv` remain in the cleaned delivered population. Cancelled orders were retained in the cleaning pipeline but excluded from delivered-order analysis.

## 4. Timestamp standardization

The `created_at` field contained two formats:

- Timestamps ending in `Z` were treated as UTC (**102,224** raw rows).
- Timestamps without a timezone suffix were interpreted as IST (Asia/Kolkata), based on the dataset assumption (**238,025** raw rows).

Both formats were standardized into UTC and converted to IST for business analysis.

This assumption should be revisited if the source system's timezone metadata becomes available.

Night orders are defined using IST hours 00:00 to 03:59.
The launch date is 28 September 2026, interpreted in IST.

## 5. City normalization

The raw orders contained **13** city spelling/case/whitespace variations, including BLR, Bangalore, Bombay, Gurgaon, Hyd, and variants with different capitalization or trailing spaces.

The store master contains four canonical cities:
Bengaluru, Gurugram, Hyderabad, and Mumbai.

All **28** unique order store IDs matched the **28** store IDs in the store master. City was therefore standardized using the store master.

## 6. Refund handling

Refunds were represented as separate negative-GMV records.

- Raw refund rows: **10,128**
- Duplicate refund rows removed: **123**
- Unique refund rows retained: **10,005**
- Unique refund IDs: **10,005**
- Unmatched refund rows: **0**
- Total linked refund GMV (all 16 weeks): **−₹3,374,553.45**
- Post-launch linked refund GMV: **−₹1,882,781.03**
- Refunds linked to post-launch orders: **5,677**
- Refunds linked to night orders: **1,357**; day orders: **8,648**

Refund IDs were linked to original orders. Refund timing was classified using the original order timestamp rather than the refund event timestamp, so night/day comparisons reflect the original purchase.

## 7. Final analysis population

- Final delivered orders: **316,981**
- Final unique refund records: **10,005**
- Cancelled orders after test exclusion: **8,661**
- Unmatched refunds: **0**
- Post-launch delivered orders: **173,726**
- Post-launch night orders: **29,343**
- Post-launch day orders: **144,383**
- Delivered orders with a linked refund: **10,005**

Only delivered orders were used for order-level business metrics.
Refunds were linked separately and incorporated into net GMV, refund rates and refund-inclusive variable contribution.

## 8. Missing values

Raw `orders.csv` missing counts:

| Column | Missing rows | Notes |
|---|---:|---|
| `promo_code` | 280,899 | Not used in the validated calculations |
| `delivered_minutes` | 18,921 | All belong to non-delivered rows: 10,128 refunded + 8,793 cancelled; **0 missing among delivered orders** |
| All other columns | 0 | — |

In `cleaned_delivered_orders.csv`, the only missing column is `promo_code` (259,991 rows); all analysis fields (including `delivered_minutes`, `promised_minutes`, GMV, discount, delivery fee, timestamps and city) are complete.

## 9. Cost inputs and fixed-cost reconciliation

Cost parameters come from `cost_sheet.json` and `cost_rider_by_hour.csv`:

- Gross margin on goods: **22%** of `(net GMV − discount)`
- Packaging cost: **₹7.00** per order
- Night-store fixed cost: **₹2,300** per night-enabled store per night
- Rider cost per order by IST hour: **₹58** at 00–03, **₹42** at 04–05 and 22–23, **₹34** at 06–21

Fixed night-store cost reconciliation:

- Stores: **28** total; **16** night-enabled (4 per city) and **12** non-night-enabled
- Calendar nights from 28 September 2026 to 22 November 2026: **56**
- Store-nights: 16 × 56 = **896** (includes nights with zero orders). On this dataset all **896 of 896** store-nights had at least one night order, so no empty store-night changes the total; the full calendar grid is still charged by construction.
- Total fixed night-store cost: 896 × ₹2,300 = **₹2,060,800**
- Allocated per city: 4 stores × 56 nights × ₹2,300 = **₹515,200**
- Night orders: **29,343**, all from night-enabled stores; fixed cost per night order = ₹2,060,800 / 29,343 = **₹70.23**
- Night variable contribution before fixed cost: **+₹45.87/order**; fully loaded night contribution: **−₹24.36/order**
- Day orders carry **₹0** night-store fixed cost in the validated Q6/Q7 allocation; day fully loaded contribution is **₹94.88/order**

## 10. Experiment assignment and balance

- Assigned customers: **42,000** (20,902 control; 21,098 free delivery)
- Customers with at least one post-launch night order: **8,968** (4,426 control; 4,542 free delivery)
- Customers with zero post-launch night orders: **33,032** (16,476 control; 16,556 free delivery)
- Post-launch night orders in experiment: **29,343** (13,589 control; 15,754 free delivery), matching Q3
- Every post-launch night order has an experiment assignment; every assigned customer is retained in the denominators
- City distribution balance: chi-square p = **0.4925** (no significant imbalance)
- Signup-date balance: Welch p = **0.0088**, mean difference **2.95 days**, standardized mean difference **0.0255** (below the 0.10 small-imbalance threshold; treated as a minor imbalance)

## 11. Reconciliation and validation checks

`validate_project.py` re-checks the following read-only:

- Dashboard parquet has **316,981** unique delivered orders and is about **6.4 MB**
- Post-launch totals: 173,726 delivered, 29,343 night, 144,383 day
- Q2 net GMV by city sums to **₹95,121,024.41**; net GMV equals GMV + linked refunds on every row
- Q3 night share 16.89%; Q4 AOV ₹575.30 day / ₹475.08 night; Q5 on-time 66.58% day / 80.31% night
- Dashboard refund-inclusive variable contribution totals match `contribution_margin_day_night.csv` `contribution_before_store_cost` for both day and night
- Q6 fully loaded contribution ₹94.88 day / −₹24.36 night; fixed cost ₹2,060,800; night total contribution −₹714,893.05
- Q7 city night orders, fully loaded margins and ₹515,200 per-city fixed costs; Hyderabad is the worst city
- Q8 repeat rate 85.72% (7,687 of 8,968); Q9 refund rates 1.81% day / 2.72% night
- Q10 duplicates 3,702; Q11 UTC rows 102,224; audit populations match
- Q12 experiment assigned users, night orders, conversion, orders/user, AOV, variable contribution/user, fully loaded contribution/user, tests and weekly totals
- Documentation contains all 12 questions, required sections and key figures

## 12. Limitations and assumptions

1. Timestamps without a timezone suffix were assumed to be IST.
2. Duplicate records were treated as duplicate orders after checking the selected business fields for conflicts.
3. City was taken from the store master when store IDs matched.
4. Refunds were attributed to the original order for night/day analysis.
5. The validated Q6/Q7 allocation assigns all fixed night-store cost to night orders and none to day orders; variable contribution is reported separately so the fixed-cost effect is transparent.
6. Fixed cost includes zero-order store-nights (all 16 night-enabled stores × 56 nights).
7. The experiment covers post-launch night orders only; conversion difference is not statistically significant, and signup dates show a small imbalance (SMD 0.0255) despite balanced city distribution.
8. Analysis ends 22 November 2026; results may change with additional weeks of data.
