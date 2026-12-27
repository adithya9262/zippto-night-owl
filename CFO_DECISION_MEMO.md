# CFO Decision Memo — Zippto Night Owl

**To:** CFO, Zippto

**From:** Data Analytics (Round 2 submission)

**Date:** 27 December 2026

**Subject:** Night delivery economics and whether to expand free delivery

---

## Recommendation

**Do not expand blanket free delivery for night orders.** Night delivery currently loses **₹24.36 per order on a fully loaded basis**, and the free-delivery experiment reduced variable contribution per assigned user by **₹12.73** while increasing order frequency by **14.85%** without a statistically significant conversion gain.

Instead:

1. **Stop or narrow blanket free delivery** and redirect budget to targeted tests with contribution guardrails.
2. **Protect and grow night delivery in Bengaluru and Mumbai**, where fully loaded losses are smallest (−₹4.69 and −₹12.34 per night order).
3. **Fix or reconsider night operations in Gurugram and Hyderabad**, where fully loaded losses are −₹53.49 and −₹54.67 per night order.
4. **Investigate the night refund rate** (2.72% vs 1.81% for day) and protect the strong night repeat rate (85.72%).

---

## What the data says

- **Scale:** 29,343 night orders since launch, **16.89%** of 173,726 post-launch delivered orders. Night AOV is ₹475.08 vs ₹575.30 for day; night on-time delivery is better (80.31% vs 66.58%).
- **Variable economics are positive at night:** refund-inclusive variable contribution is **+₹45.87 per night order** before fixed store costs.
- **Fixed costs turn night negative:** 16 night-enabled stores × 56 nights × ₹2,300 = **₹2,060,800** (₹515,200 per city), including zero-order store-nights. That is **₹70.23 per night order**, producing **−₹24.36 fully loaded per night order** and a total night contribution of **−₹714,893**. Day orders earn **₹94.88 fully loaded** per order (₹13.70 million total) and carry no night-store fixed cost in the validated allocation.
- **City detail (night, fully loaded):**

| City | Night orders | Fully loaded contribution / order | Night-store fixed cost |
|---|---:|---:|---:|
| Bengaluru | 10,070 | −₹4.69 | ₹515,200 |
| Mumbai | 8,973 | −₹12.34 | ₹515,200 |
| Gurugram | 5,239 | −₹53.49 | ₹515,200 |
| Hyderabad | 5,061 | −₹54.67 | ₹515,200 |

- **Experiment (all 42,000 assigned customers, including 33,032 with zero night orders):**

| Metric | Control | Free delivery | Difference |
|---|---:|---:|---:|
| Assigned customers | 20,902 | 21,098 | +196 |
| Night orders | 13,589 | 15,754 | +2,165 |
| Conversion | 21.18% | 21.53% | +0.35 pp (p = 0.377, not significant) |
| Night orders / assigned user | 0.650 | 0.747 | **+14.85%** (p = 1.66e-10) |
| Night AOV | ₹474.54 | ₹475.54 | +₹0.99 (p = 0.707, not significant) |
| Variable contribution / assigned user | ₹38.44 | ₹25.71 | **−₹12.73** (p = 7.31e-54) |
| Fully loaded contribution / assigned user | −₹7.22 | −₹26.73 | −₹19.51 |

Free delivery bought frequency, not new customers, and the lift faded from +36.57% in launch week to −0.03% in the final week.

---

## Decision requested

1. **Approve no expansion of blanket free delivery.**
2. **Approve a city-level night review:** retain/grow Bengaluru and Mumbai; model reducing night-store coverage or renegotiating fixed costs in Gurugram and Hyderabad before further night investment.
3. **Approve targeted experiments** (e.g., minimum-basket or first-order incentives) with pre-agreed success metrics: conversion, variable contribution per assigned user and fully loaded contribution per order.

**Caveats:** the validated Q6/Q7 view allocates all night-store fixed cost to night orders; variable contribution is shown separately. Fixed cost is charged on the full calendar grid (16 stores × 56 nights = 896 store-nights; all 896 had at least one order on this dataset). The experiment covers eight post-launch weeks; conversion was not significantly different and signup dates showed a small imbalance (SMD 0.0255), though city distribution was balanced. Free-delivery variable contribution per assigned user is measured on all 42,000 assigned customers, including zero-order customers.

**Evidence:** [`ANALYTICAL_ANSWERS.md`](ANALYTICAL_ANSWERS.md) (Q1–Q12 with reproducible code), [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md) (cost waterfall and allocation), [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md) (experiment inference, balance and limitations), [`DATA_QUALITY_AUDIT.md`](DATA_QUALITY_AUDIT.md) and the validated outputs in `cleaned_data/`.
