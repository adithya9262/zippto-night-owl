# Zippto Night Owl — Data Quality Audit

## 1. Dataset overview

- Raw order rows: 340,249
- Raw unique order IDs: 336,547
- Duplicate rows removed: 3,702
- Raw UTC-formatted timestamps: 102,224
- Timestamps without timezone suffix: 238,025

## 2. Duplicate records

There were 3,702 duplicate rows based on order_id.

Duplicate records were checked for conflicts across customer_id, store_id,
rider_id, status, GMV, discount, delivery fee, promised and delivered
minutes, test flag, and normalized timestamp.

No conflicting duplicate groups were found. One record per order_id
was retained.

## 3. Test and cancelled orders

| Stage | Delivered | Refunded | Cancelled | Total |
|---|---:|---:|---:|---:|
| Raw | 321,328 | 10,128 | 8,793 | 340,249 |
| After deduplication | 317,851 | 10,005 | 8,691 | 336,547 |
| After test exclusion | 316,981 | 10,005 | 8,661 | 335,647 |

There were 917 test rows in the raw data. After deduplication, 900
test rows remained and were excluded: 870 delivered and 30 cancelled.

Cancelled orders were retained in the cleaning pipeline but excluded
from delivered-order analysis.

## 4. Timestamp standardization

The created_at field contained two formats:

- Timestamps ending in Z were treated as UTC.
- Timestamps without a timezone suffix were interpreted as IST
  (Asia/Kolkata), based on the dataset assumption.

Both formats were standardized into UTC and converted to IST for
business analysis.

This assumption should be revisited if the source system's timezone
metadata becomes available.

Night orders are defined using IST hours 00:00 to 03:59.
The launch date is 28 September 2026, interpreted in IST.

## 5. City normalization

The raw orders contained 13 city spelling/case/whitespace variations,
including BLR, Bangalore, Bombay, Gurgaon, and variants with
different capitalization or trailing spaces.

The store master contains four canonical cities:
Bengaluru, Gurugram, Hyderabad, and Mumbai.

All 28 unique order store IDs matched the 28 store IDs in the store
master. City was therefore standardized using the store master.

## 6. Refund handling

Refunds were represented as separate negative-GMV records.

- Raw refund rows: 10,128
- Duplicate refund rows removed: 123
- Unique refund rows retained: 10,005
- Unmatched refund rows: 0

Refund IDs were linked to original orders. Refund timing was classified
using the original order timestamp rather than the refund event
timestamp, so night/day comparisons reflect the original purchase.

## 7. Final analysis population

- Final delivered orders: 316,981
- Final unique refund records: 10,005
- Cancelled orders after test exclusion: 8,661
- Unmatched refunds: 0

Only delivered orders were used for order-level business metrics.
Refunds were linked separately and incorporated into net GMV and
refund-rate calculations.

## 8. Limitations and assumptions

1. Timestamps without a timezone suffix were assumed to be IST.
2. Duplicate records were treated as duplicate orders after checking
   the selected business fields for conflicts.
3. City was taken from the store master when store IDs matched.
4. Refunds were attributed to the original order for night/day analysis.
