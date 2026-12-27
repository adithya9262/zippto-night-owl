# Zippto Night Owl — Free-Delivery Experiment Analysis

This document consolidates the randomized free-delivery experiment: assignment integrity, group sizes, causal customer-level outcomes, descriptive order-level metrics, statistical tests, randomization balance, weekly novelty trend, limitations and the business recommendation. All numbers reconcile with the validated outputs in `cleaned_data/` and the project scripts.

**Every customer-level calculation uses all 42,000 randomized customers in the denominator, including the 33,032 customers who placed zero post-launch night orders.** Orders are post-launch (on or after 28 September 2026, 00:00 IST) delivered night orders (00:00–04:00 IST) only.

---

## 1. Assignment integrity

Source: `experiment_assignment.csv`, `customers.csv`, `cleaned_data/cleaned_delivered_orders.csv`.

| Check | Result |
|---|---|
| Assigned customers | **42,000** rows, 42,000 unique `customer_id` values |
| One-to-one with customer master | Every assigned customer exists in `customers.csv`; every customer in `customers.csv` is assigned |
| Assignment date | All rows have `assigned_at = 2026-09-28` (single value) |
| Assignment before activity | 0 customers have `signup_date` after the assignment date |
| Allowed groups | Only `control` and `free_delivery`; no missing/unknown groups |
| Control group | **20,902** customers |
| Free-delivery group | **21,098** customers |
| Post-launch night orders | **29,343**; every order's customer has an experiment assignment |
| All delivered orders | Every delivered order customer has an experiment assignment |
| Zero-order assigned customers | **33,032** (16,476 control; 16,556 free delivery) — retained in all assigned-user denominators |

Group sizes differ by 196 customers (50.47% free vs 49.53% control), consistent with random assignment (the city chi-square test is also non-significant; see Section 6).

---

## 2. Outcomes: causal customer-level vs descriptive order-level

Because assignment is at the **customer** level, outcomes aggregated to assigned customers are the randomized causal comparisons. Outcomes aggregated at the order level are descriptive metrics conditional on an order occurring; they are not randomized treatment effects on order composition.

### 2.1 Causal customer-level outcomes (denominator = all assigned users)

| Metric | Control | Free delivery | Difference (free − control) | Statistical test |
|---|---:|---:|---:|---|
| Assigned users | 20,902 | 21,098 | +196 | — |
| Customers with ≥1 night order (conversion) | 4,426 | 4,542 | +116 | — |
| **Conversion rate** | **21.1750%** | **21.5281%** | **+0.3531 pp** (95% CI −0.4307 to +1.1369 pp) | Two-proportion z = 0.8829; **p = 0.3773** — not significant |
| **Night orders per assigned user** | **0.650129** | **0.746706** | **+0.096577** (95% CI 0.066960–0.126193); **+14.8550% lift** (delta-method 95% CI +9.99% to +19.72%) | Welch t = 6.3914; **p = 1.661e-10** — significant |
| **Gross GMV per assigned user** | ₹308.5141 | ₹355.0855 | **+₹46.5714** (95% CI ₹32.0306–₹61.1122) | Welch **p = 3.473e-10** — significant |
| **Variable contribution per assigned user** | **₹38.4422** | **₹25.7081** | **−₹12.7341** (95% CI −₹14.3469 to −₹11.1213) | Welch **p = 7.309e-54** — significant decline |
| **Fully loaded contribution per assigned user** | **−₹7.2173** | **−₹26.7341** | **−₹19.5168** | Descriptive from validated economics; fixed cost allocated by group order share |

Key facts behind the customer-level outcomes:

- 29,343 post-launch night orders split **13,589 control / 15,754 free delivery** (+2,165 orders).
- Conversion rose by only 0.35 percentage points and is **not statistically significant** (p = 0.377; 95% CI crosses zero: −0.43 to +1.14 pp).
- Orders per assigned user rose **14.85%**, statistically significant (p = 1.66e-10), so free delivery increased order frequency among assigned users.
- Variable contribution per assigned user fell **₹12.73 (−33.1%)**, statistically significant (p = 7.31e-54), meaning the extra orders earned substantially lower contribution each.
- Fully loaded contribution per assigned user is more negative under free delivery (−₹26.73 vs −₹7.22) because variable contribution fell and the treatment group also bears a larger share of the shared night-store fixed cost through its larger order share (₹1,106,425.49 vs ₹954,374.51; shares sum to ₹2,060,800).

### 2.2 Descriptive order-level outcomes (conditional on night orders)

These are useful for understanding **why** variable contribution fell, but they are not randomized customer-level treatment effects because they compare the composition of orders that occurred in each arm.

| Metric | Control | Free delivery | Difference (free − control) | Test / note |
|---|---:|---:|---:|---|
| Post-launch night orders | 13,589 | 15,754 | +2,165 | Counts |
| **Night AOV (gross GMV per order)** | **₹474.5427** | **₹475.5359** | **+₹0.9932** (95% CI −₹4.1892 to ₹6.1756) | Welch p = 0.7072 — not significant |
| Variable contribution per night order | ₹59.1301 | ₹34.4286 | −₹24.7014 | Descriptive; includes refunds, excludes fixed cost |
| Fully loaded contribution per night order | −₹11.1013 | −₹35.8028 | −₹24.7014 | Descriptive; group allocated fixed cost ÷ group orders |
| Group variable contribution total | ₹803,518.29 | ₹542,388.66 | **−₹261,129.63** | Descriptive group totals |
| Group fully loaded contribution total | −₹150,856.22 | −₹564,036.83 | **−₹413,180.62** | Descriptive group totals |

**Interpretation:** AOV did not change materially, so the frequency gain was not driven by larger baskets. Instead, variable contribution **per order** fell from ₹59.13 to ₹34.43 (−₹24.70/order) in the free-delivery arm, overwhelming the +2,165 order volume increase: the free-delivery group generated **₹2.61 lakh less** variable contribution overall. Order-level tests (such as the AOV Welch test) treat orders as independent observations and ignore repeated orders by the same customer; the customer-level randomized tests in Section 2.1 are the primary causal evidence.

---

## 3. Statistical methods

### 3.1 Order frequency (primary outcome)

- Unit of analysis: all 42,000 assigned customers; `night_orders` = post-launch delivered night order count per customer (zero for non-orderers).
- Difference in means with Welch's unequal-variance t-test and 95% confidence interval: difference = **0.096577** (95% CI **0.066960–0.126193**), Welch t = 6.3914, two-sided **p = 1.661e-10**.
- Percentage lift = `(free_mean / control_mean − 1) × 100` = **+14.8550%**. Delta-method 95% CI for percentage lift: **+9.99% to +19.72%** (`analysis_q12_stats.py`).
- Implemented in `analysis_q12_stats.py` and `analysis_q12_economics.py`; test row stored in `cleaned_data/experiment_economics_tests.csv` (`orders_per_user`).

### 3.2 Conversion

- Conversion = customers with ≥1 post-launch night order ÷ all assigned customers.
- Control: 4,426 / 20,902 = **21.1750%**; free delivery: 4,542 / 21,098 = **21.5281%**.
- Difference = **+0.3531 percentage points**; unpooled 95% CI **−0.4307 to +1.1369 pp**; pooled two-proportion z = 0.8829; two-sided **p = 0.3773** — not statistically significant (`analysis_q12_stats.py` and `app.py` compute it from validated group counts).

### 3.3 Gross GMV and contribution per assigned user

- Gross GMV per assigned user: +₹46.57, 95% CI ₹32.03–₹61.11, Welch p = 3.47e-10.
- Variable contribution per assigned user: −₹12.73, 95% CI −₹14.35 to −₹11.12, Welch p = 7.31e-54.
- Order-level AOV: +₹0.99, 95% CI −₹4.19 to ₹6.18, Welch p = 0.7072 (descriptive).
- Stored in `cleaned_data/experiment_economics_tests.csv`.

### 3.4 Weekly inference

Weekly metrics are deliberately **descriptive** (not separate significance tests): each week divides that week's night orders by the **fixed full group denominators** (20,902 control; 21,098 free delivery), including zero-order customers. This avoids the misleading pattern where week-by-week denominators shrink to only active customers.

---

## 4. Weekly novelty trend

Source: `cleaned_data/experiment_weekly_summary.csv`, `cleaned_data/experiment_weekly_lift.csv`.

| Week starting (Mon) | Control orders/assigned user | Free delivery orders/assigned user | Absolute lift | Percentage lift |
|---|---:|---:|---:|---:|
| 28 Sep 2026 | 0.0794 | 0.1084 | +0.0290 | **+36.57%** |
| 05 Oct 2026 | 0.0789 | 0.1003 | +0.0214 | +27.19% |
| 12 Oct 2026 | 0.0851 | 0.0954 | +0.0103 | +12.05% |
| 19 Oct 2026 | 0.0790 | 0.0904 | +0.0114 | +14.42% |
| 26 Oct 2026 | 0.0801 | 0.0883 | +0.0082 | +10.19% |
| 02 Nov 2026 | 0.0815 | 0.0917 | +0.0102 | +12.51% |
| 09 Nov 2026 | 0.0819 | 0.0880 | +0.0061 | +7.47% |
| 16 Nov 2026 | 0.0843 | 0.0842 | −0.00002 | **−0.03%** |

The lift declines from **+36.57%** in the launch week to **−0.03%** in the final week. Free delivery appears to have created an initial novelty/activation bump that faded toward zero; the cumulative +14.85% lift is largely driven by the early weeks. Weekly counts sum back to the overall 13,589 control and 15,754 free-delivery orders.

---

## 5. Fixed-cost allocation in the experiment

- Total night-store fixed cost: 16 night-enabled stores × 56 calendar nights × ₹2,300 = **₹2,060,800** (same as Q6; see [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md)).
- Allocation by each group's share of the 29,343 post-launch night orders:
  - Control: 13,589 / 29,343 = 46.3109% → **₹954,374.51**
  - Free delivery: 15,754 / 29,343 = 53.6891% → **₹1,106,425.49**
  - Sum = **₹2,060,800**.
- Fully loaded contribution = group variable contribution − allocated fixed cost, computed **once**. Variable contribution per user does not include fixed costs; fully loaded contribution per user subtracts the allocation once.

---

## 6. Randomization balance

Sources: `analysis_q12_randomization.py`, `analysis_q12_balance.py`, `DATA_QUALITY_AUDIT.md`.

### 6.1 City distribution

| City | Control | Free delivery |
|---|---:|---:|
| Bengaluru | 7,119 | 7,255 |
| Gurugram | 3,798 | 3,729 |
| Hyderabad | 3,731 | 3,727 |
| Mumbai | 6,254 | 6,387 |

Chi-square test: χ² = 2.4062, df = 3, **p = 0.4925** — no statistically significant city imbalance.

### 6.2 Signup date

- Mean signup date: free delivery **2026-01-17**, control **2026-01-14**; mean difference **+2.95 days**.
- Standard deviations: 115.25 days (free) and 115.80 days (control).
- Welch t-test: **p = 0.0088** (nominally significant due to the large sample size).
- Standardized mean difference (SMD): **0.0255**, well below the conventional 0.10 small-imbalance threshold. Treated as a **small/minor imbalance**, disclosed rather than ignored.

### 6.3 Pre-launch baseline behaviour (additional independent audit check)

As an extra sanity check beyond the project's signup/city scripts, pre-launch order behaviour was also balanced between groups:

- Pre-launch orders per assigned user: 3.4076 control vs 3.4141 free delivery, Welch p = 0.8257.
- Pre-launch GMV per assigned user: p = 0.5337.
- Pre-launch active rate: 85.77% control vs 86.82% free delivery.

These checks were performed independently during the project audit and are consistent with random assignment; no baseline behavioural imbalance was detected. No regression adjustment was applied to the reported primary results; the signup-date SMD is small.

---

## 7. Limitations

1. **Order-level comparisons are descriptive, not randomized effects.** AOV and contribution per order are conditioned on orders occurring; treatment can shift which customers order and the composition of orders. The randomized causal unit is the assigned customer. Order-level Welch tests also assume independent orders and ignore within-customer correlation across repeated orders.
2. **Conversion was not significantly increased.** The frequency lift came from more orders per assigned user, not a statistically significant expansion of the customer base. Conversion confidence interval includes zero.
3. **Novelty/fade and horizon.** The experiment covers eight post-launch weeks; the weekly lift falls from +36.57% to −0.03%, so the cumulative +14.85% reflects early-week effects and may not persist. Longer follow-up is needed for retention conclusions.
4. **Free-delivery cost and pricing scope.** Free delivery removes delivery-fee revenue while rider costs remain (night rider cost ₹58/order); contribution per order is materially lower. The analysis does not include acquisition/marketing cost or any operational changes outside the provided cost sheet.
5. **Fixed-cost allocation assumption.** The experiment shares fixed night-store cost in proportion to each group's night-order share, so the free-delivery arm carries a larger allocated fixed cost with its volume. The total fixed cost is unchanged by treatment.
6. **Minor signup-date imbalance.** Signup dates differ by 2.95 days on average (p = 0.0088; SMD 0.0255), although city distribution and pre-launch behaviour are balanced. This small imbalance does not explain the order-frequency or contribution results, but is disclosed.
7. **Generalization.** Results apply to the randomized population and eight-week window; extrapolating to a wider customer base or different incentive design requires a new test.

---

## 8. Business recommendation

**Do not expand blanket free delivery for night orders.**

The validated evidence is mixed on volume and clearly negative on economics:

- Frequency per assigned user rose **+14.85%** (p = 1.66e-10), but conversion did not significantly improve (+0.35 pp, p = 0.377), AOV was unchanged (p = 0.707), and the lift faded to −0.03% by the final week.
- Variable contribution per assigned user fell **₹12.73 (−33.1%)** (p = 7.31e-54), and the treated group generated ₹2.61 lakh less total variable contribution and ₹4.13 lakh more fully loaded loss over the eight weeks.
- Night delivery is already variable-positive but fully loaded negative (−₹24.36/order in Q6); subsidizing delivery fees does not fix the fixed-cost coverage gap and makes it worse per order.

Recommended path:

1. Protect the strong night repeat behaviour (85.72%) and high on-time rate (80.31%) without blanket fee subsidies.
2. If testing incentives, use targeted, bounded pilots (e.g., minimum-basket thresholds, first-order activation) with pre-agreed guardrails on **variable contribution per assigned user**, **conversion**, and **fully loaded contribution per order**. Stop rules should trigger if variable contribution per assigned user declines materially.
3. Focus city-level attention on Hyderabad and Gurugram fixed-cost coverage/operations (Q7).
4. Investigate the higher night refund rate (2.72% vs 1.81% day, Q9) to reduce leakage.

See [`CFO_DECISION_MEMO.md`](CFO_DECISION_MEMO.md) for the decision summary and [`ANALYTICAL_ANSWERS.md`](ANALYTICAL_ANSWERS.md) for Q12's calculation source.

---

## 9. Reproducibility

Run from the project root (requires raw `orders.csv`, `customers.csv` and `experiment_assignment.csv` for a full rebuild; validated outputs can be regenerated in a copy):

```bash
python clean_data.py
python analysis_q12.py            # cleaned_data/experiment_group_summary.csv + experiment_customer_results.csv
python analysis_q12_stats.py      # prints frequency/conversion tests and CIs
python analysis_q12_randomization.py
python analysis_q12_balance.py
python analysis_q12_weekly.py     # cleaned_data/experiment_weekly_summary.csv + experiment_weekly_lift.csv
python analysis_q12_economics.py  # cleaned_data/experiment_economics_summary.csv + experiment_economics_tests.csv
python validate_project.py
```

Key source files: `analysis_q12.py`, `analysis_q12_stats.py`, `analysis_q12_randomization.py`, `analysis_q12_balance.py`, `analysis_q12_weekly.py`, `analysis_q12_economics.py`.
