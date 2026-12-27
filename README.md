# Zippto Night Owl — Night Delivery Analytics & Dashboard

**India AI Open, Round 2 — Data Analyst (Build) submission for Zippto Night Owl.**

> **Quick links:** [Live Streamlit dashboard](https://zippto-nightowl-adithya.streamlit.app/) · [GitHub repository (`main`)](https://github.com/adithya9262/zippto-night-owl) · [Analytical report (Q1–Q12)](https://github.com/adithya9262/zippto-night-owl/blob/main/ANALYTICAL_ANSWERS.md)

## A. Project Overview and Business Problem

Zippto launched night delivery (**00:00–04:00 IST**) on **28 September 2026** and ran a customer-level free-delivery experiment across 42,000 assigned customers. This repository contains the cleaned-data pipeline, validated answers to all 12 business questions, unit-economics and experiment analysis, an interactive Streamlit dashboard, automated validation and the supporting decision documents.

The core business problem is whether night delivery can be scaled profitably and whether blanket free delivery should be expanded. The evidence says night delivery has real demand and strong service performance, but it is **loss-making on a fully loaded basis** once the night-store fixed cost is included: night variable contribution is **+₹45.87/order**, fixed cost is **₹70.23/night order**, and fully loaded night contribution is **−₹24.36/order**. Free delivery raised night orders per assigned user by **+14.85%** but did **not** significantly lift conversion (p = 0.377) and reduced variable contribution per assigned user by **₹12.73** (p = 7.31e-54). **Recommendation: do not expand blanket free delivery.**

## B. Submission Links

| Submission resource | Exact URL |
|---|---|
| **Live Streamlit dashboard** | **https://zippto-nightowl-adithya.streamlit.app/** |
| **GitHub repository (`main`)** | **https://github.com/adithya9262/zippto-night-owl** |
| **Analytical report (Q1–Q12)** | **https://github.com/adithya9262/zippto-night-owl/blob/main/ANALYTICAL_ANSWERS.md** |

All GitHub file links in this README point to the `main` branch and valid repository paths. The live dashboard was independently verified on **27 December 2026** (see [N. Testing and Validation Results](#n-testing-and-validation-results)).

## C. Table of Contents

- [A. Project Overview and Business Problem](#a-project-overview-and-business-problem)
- [B. Submission Links](#b-submission-links)
- [C. Table of Contents](#c-table-of-contents)
- [D. Business Problem](#d-business-problem)
- [E. Objectives](#e-objectives)
- [F. Dataset Overview](#f-dataset-overview)
- [G. Tech Stack](#g-tech-stack)
- [H. Validated Key Findings](#h-validated-key-findings)
- [I. Unit Economics](#i-unit-economics)
- [J. Experiment Analysis](#j-experiment-analysis)
- [K. Dashboard Features](#k-dashboard-features)
- [L. Repository Structure](#l-repository-structure)
- [M. Installation and Run on Linux](#m-installation-and-run-on-linux)
- [N. Testing and Validation Results](#n-testing-and-validation-results)
- [O. Limitations](#o-limitations)
- [P. Supporting Documentation](#p-supporting-documentation)

## D. Business Problem

Night delivery is a new operating window with different demand, basket size, rider cost and store-opening costs. Before expanding it, Zippto's leadership needs to answer six practical questions from the data:

1. **Demand and service:** How many night orders are there, what share of post-launch demand do they represent, and does night delivery meet its promised delivery time?
2. **Profitability:** Do night orders cover their variable costs, and do they cover the fixed cost of keeping night-enabled stores open?
3. **City economics:** Which cities create or destroy contribution at night, and where should operations focus?
4. **Customer quality:** Do night customers repeat, and is refund leakage higher at night?
5. **Free-delivery experiment:** Does free delivery create incremental, profitable demand, or does it subsidise orders that would have happened anyway?
6. **Data quality:** Which cleaning, deduplication, timezone and refund decisions materially affect the answers?

The 12 required questions are listed in [`questions.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/questions.md) and answered with calculations in the analytical report.

## E. Objectives

- Clean and reconcile raw orders: duplicates, test/cancelled orders, mixed timestamp formats, city spelling variants and linked refunds.
- Answer Q1–Q12 with reproducible pandas calculations and validated CSV/parquet outputs.
- Quantify variable and fully loaded contribution per order without double-counting the night-store fixed cost.
- Evaluate the free-delivery experiment at the assigned-customer level, with balance checks, confidence intervals, p-values and a weekly trend.
- Build an interactive Streamlit dashboard with filters, validated reference tables, experiment results and an order/customer explorer.
- Validate the repository with automated checks and tests, document limitations, and provide a clear CFO recommendation plus an AI-use and verification note.

## F. Dataset Overview

The analysis covers **16 Monday-starting weeks** of delivered orders, from **3 August 2026** through **22 November 2026** (IST), across four cities: Bengaluru, Mumbai, Gurugram and Hyderabad. Raw inputs (`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`) are intentionally excluded from Git; the validated outputs and dashboard parquet are committed.

| Data-quality / population check | Result |
|---|---:|
| Raw order rows | 340,249 |
| Raw unique order IDs | 336,547 |
| Duplicate order rows removed | **3,702** |
| Raw timestamp rows ending in `Z` (UTC) | **102,224** |
| Raw timestamp rows with no suffix (treated as IST) | 238,025 |
| Raw order statuses (delivered / refunded / cancelled) | 321,328 / 10,128 / 8,793 |
| Test rows excluded after deduplication | 900 (870 delivered, 30 cancelled) |
| Final delivered orders | **316,981** |
| Post-launch delivered orders (28 Sep 2026 onward) | 173,726 |
| Post-launch night orders | 29,343 |
| Post-launch day orders | 144,383 |
| Unique refund rows retained (all matched) | 10,005 |
| Unmatched refund rows | 0 |
| City spelling variants mapped to canonical cities | 13 → 4 |
| Store IDs matched to store master | 28 of 28 (16 night-enabled, 4 per city) |
| Night-enabled store-nights with at least one order | 896 of 896 |

**Cleaning and data-quality decisions**

- **Duplicates (Q10):** 3,702 duplicate rows were removed by `order_id` (7,404 rows formed 3,702 pairs: 3,477 delivered, 123 refunded, 102 cancelled). No conflicting duplicate groups were found across customer, store, rider, status, GMV, discount, delivery fee, promised/delivered minutes, test flag or normalized timestamp. Remaining raw differences were representation-only: city spelling/case, `Z` versus naive timestamp representation, and/or `source_system` (`app` vs `legacy_pos`). One row per order ID was retained.
- **Test and cancelled orders:** 917 raw test rows became 900 after deduplication and were excluded: 870 delivered and 30 cancelled. A validity check found 163 raw delivered rows with `discount > gmv`; all were `is_test = True` and all were removed by the test exclusion, leaving 0 in the cleaned delivered population. Cancelled orders are excluded from delivered-order analysis (8,661 cancelled rows remain after cleaning).
- **Timezone standardization (Q11):** timestamps ending in `Z` were treated as UTC (102,224 raw rows); timestamps without a suffix were assumed to be IST (238,025 raw rows). Both were standardized to UTC and converted to IST for analysis. Night is IST hours 00:00–03:59 and launch is 28 September 2026 00:00 IST. This timezone assumption is a disclosed limitation.
- **City normalization:** raw city values included spelling, case and whitespace variants (for example BLR, Bangalore, Bombay, Gurgaon, Hyd). All 28 store IDs matched `stores.csv`, so canonical city names were taken from the store master.
- **Refunds:** refunds are separate negative-GMV rows with `order_id` suffix `-R`. There were 10,128 raw refund rows; after removing 123 duplicates, **10,005 unique refunds** remained and all 10,005 matched an original delivered order (0 unmatched). Total linked refund GMV was **−₹3,374,553.45** across all 16 weeks; post-launch linked refund GMV was **−₹1,882,781.03** across 5,677 refunds (4,320 day + 1,357 night). Refunds are attributed to the original order's timestamp/city for night/day and launch classification, are not counted as delivered orders, and are included in net GMV, refund rates and contribution.
- **Missing values:** raw `promo_code` is missing in 280,899 rows (259,991 rows in the cleaned delivered file) and is not used in any validated calculation. `delivered_minutes` is missing only for non-delivered rows (10,128 refunded + 8,793 cancelled); there are 0 missing values among delivered orders. All other analysis fields are complete.
- **Data limitations:** the main assumptions are the timezone rule, refund attribution to the original order, allocation of all night-store fixed cost to night orders, and the analysis window ending 22 November 2026. See [O. Limitations](#o-limitations) and `DATA_QUALITY_AUDIT.md`.

## G. Tech Stack

| Layer | Actual tools used |
|---|---|
| Language | Python **3.14.4** (locally validated runtime) |
| Data processing | pandas **3.1.2**, NumPy **2.5.5** |
| Statistical tests | SciPy **1.18.1** (Welch t-tests, chi-square, confidence intervals) |
| File formats / storage | CSV inputs and outputs; compact Apache Parquet dashboard artifact via PyArrow **26.0.1** (~6.4 MB) |
| Dashboard | Streamlit **1.69.0**, native `st.echarts_chart` (Apache ECharts), `.streamlit/config.toml` light/dark theme |
| Testing and validation | Python `unittest`, Streamlit `AppTest`, `validate_project.py`, `py_compile` |
| Delivery / hosting | Git and GitHub (`main`), Streamlit Community Cloud |
| Database / SQL | **None** — all cleaning, joins and calculations are implemented in pandas; no SQL engine or fabricated SQL is used |

Exact versions are pinned in `requirements.txt`.

## H. Validated Key Findings

**Definitions:** night = orders placed 00:00–04:00 IST; day = all other hours. Since launch = on or after 28 September 2026 00:00 IST. Analysis population = cleaned delivered orders only; refunds are linked negative rows. Net GMV = gross GMV + linked refunds (discounts are **not** subtracted from net GMV). AOV uses gross GMV. Experiment metrics use all 42,000 assigned customers, including zero-order customers.

| # | Business question | Validated answer | Primary validated output |
|---|---|---|---|
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **316,981** delivered orders | `cleaned_data/data_quality_audit.csv` |
| **Q2** | Net GMV (GMV minus refunds) by city since launch, ranked | **Bengaluru ₹32,123,771.74**; **Mumbai ₹29,164,027.49**; **Gurugram ₹17,017,372.66**; **Hyderabad ₹16,815,852.52**; total **₹95,121,024.41** | `cleaned_data/answers_q1_q5.csv` |
| **Q3** | Share of since-launch orders that are night orders | **16.89%** (29,343 of 173,726) | `cleaned_data/answers_q1_q5.csv` |
| **Q4** | Average order value (gross GMV) since launch | **Day ₹575.30**; **Night ₹475.08** | `cleaned_data/answers_q1_q5.csv` |
| **Q5** | On-time delivery % since launch | **Day 66.58%**; **Night 80.31%** | `cleaned_data/answers_q1_q5.csv` |
| **Q6** | Contribution margin per order since launch (fully loaded) | **Day ₹94.88**; **Night −₹24.36**. Night variable contribution before fixed cost is **+₹45.87/order**; fixed night-store cost is **₹2,060,800** (**₹70.23/night order**) | `cleaned_data/contribution_margin_day_night.csv` |
| **Q7** | City with the most negative night contribution margin | **Hyderabad −₹54.67/night order** (fully loaded); Gurugram −₹53.49; Mumbai −₹12.34; Bengaluru −₹4.69 | `cleaned_data/contribution_margin_by_city.csv` |
| **Q8** | Night repeat rate since launch | **85.72%** (7,687 of 8,968 night customers placed 2+ night orders) | `cleaned_data/answers_q8_q9.csv` |
| **Q9** | Refund rate (refunded GMV ÷ GMV) since launch | **Day 1.81%**; **Night 2.72%** | `cleaned_data/answers_q8_q9.csv` |
| **Q10** | Duplicate order rows removed | **3,702** | `cleaned_data/data_quality_audit.csv` |
| **Q11** | Raw rows with UTC timestamps | **102,224** (the other 238,025 rows were naive and treated as IST) | `cleaned_data/data_quality_audit.csv` |
| **Q12** | Experiment: night orders per assigned user and % lift | **Control 0.650129**; **Free delivery 0.746706**; **+14.8550% lift** (+14.85%; difference +0.096577, 95% CI 0.066960–0.126193; Welch p = 1.661e-10) | `cleaned_data/experiment_group_summary.csv`, `experiment_economics_tests.csv` |

**Key findings**

1. **Night is a meaningful channel with strong service:** 29,343 post-launch night orders represent **16.89%** of 173,726 post-launch delivered orders, and night on-time delivery is **80.31%** vs **66.58%** for day. Night AOV is lower (₹475.08 vs ₹575.30).
2. **Night covers variable costs but not fixed night-store costs:** refund-inclusive variable contribution is **+₹45.87/night order**; the ₹2,060,800 fixed night-store cost adds ₹70.23/order, producing **−₹24.36 fully loaded per night order** and total night contribution of **−₹714,893.05**. Day orders earn **₹94.88** fully loaded under the validated allocation.
3. **City economics differ sharply:** fully loaded night contribution is **−₹4.69** in Bengaluru, **−₹12.34** in Mumbai, **−₹53.49** in Gurugram and **−₹54.67** in Hyderabad; each city carries ₹515,200 of fixed night-store cost.
4. **Night customers repeat, but refunds are higher:** **85.72%** of night customers place 2+ night orders since launch; the refund rate is **2.72% at night** vs **1.81% during the day**.
5. **Free delivery buys frequency, not profitable growth:** across all 42,000 assigned customers (including 33,032 with zero night orders), free delivery lifts orders per assigned user by **+14.85%** (p = 1.661e-10) and gross GMV per user by **+₹46.57** (p = 3.473e-10), but conversion is not significantly different (**+0.3531 pp**, p = 0.3773), AOV is unchanged (p = 0.7072), and variable contribution per assigned user falls **−₹12.73** (p = 7.309e-54). Weekly lift fades from **+36.57%** in launch week to **−0.03%** in the final week.

## I. Unit Economics

**Methodology (no double-counting):**

- **Net GMV** = delivered gross GMV + linked refund GMV (refunds are negative; discounts are not subtracted from net GMV).
- **Net revenue** = `22% × (net GMV − discount) + delivery fee`.
- **Variable contribution** = net revenue − rider cost − ₹7 packaging. It includes linked refunds and **excludes** fixed night-store cost.
- **Fully loaded contribution** = variable contribution − allocated fixed night-store cost, with fixed cost subtracted **once and only once**.

**Cost inputs:** gross margin on goods **22%**; packaging **₹7.00/order**; rider cost by IST hour **₹58** at 00–03, **₹42** at 04–05 and 22–23, **₹34** at 06–21. Night-store fixed cost is **₹2,300 per night-enabled store per calendar night**.

**Fixed night-store cost:** 16 night-enabled stores × 56 calendar nights (28 Sep–22 Nov 2026) × ₹2,300 = **₹2,060,800** = **896 store-nights** (all 896 had at least one order; the full calendar grid is charged by construction). Per city: 4 stores × 56 nights × ₹2,300 = **₹515,200**. Per night order: ₹2,060,800 ÷ 29,343 = **₹70.2314**. The validated Q6/Q7 view allocates 100% of this fixed cost to night orders and ₹0 to day orders; variable contribution is shown alongside fully loaded contribution so the allocation is transparent.

| Since launch, all cities | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Net revenue (₹) | 19,736,432.55 | 3,253,201.95 |
| Rider cost (₹) | 5,026,270.00 | 1,701,894.00 |
| Packaging cost (₹) | 1,010,681.00 | 205,401.00 |
| **Variable contribution total (₹)** | **13,699,481.55** | **1,345,906.95** |
| **Variable contribution / order (₹)** | **94.88** | **45.87** |
| Night-store fixed cost (₹) | 0.00 | 2,060,800.00 |
| **Total contribution (₹)** | **13,699,481.55** | **−714,893.05** |
| **Fully loaded contribution / order (₹)** | **94.88** | **−24.36** |

| Q7 city night economics | Night orders | Variable contribution (₹) | Night-store fixed cost (₹) | Total contribution (₹) | Fully loaded / order (₹) |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 10,070 | 467,947.14 | 515,200 | −47,252.86 | **−4.69** |
| Mumbai | 8,973 | 404,482.13 | 515,200 | −110,717.87 | −12.34 |
| Gurugram | 5,239 | 234,978.10 | 515,200 | −280,221.90 | −53.49 |
| **Hyderabad** | 5,061 | 238,499.58 | 515,200 | −276,700.42 | **−54.67** |
| **Total** | **29,343** | **1,345,906.95** | **2,060,800** | **−714,893.05** | **−24.36** |

Full cost rules, the complete waterfall, city details and the no-double-counting checklist are in [`UNIT_ECONOMICS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/UNIT_ECONOMICS.md).

## J. Experiment Analysis

**Design:** customer-level randomization of **42,000 assigned customers** — **20,902 control** and **21,098 free delivery** — with every assigned customer retained in the denominator, including **33,032 with zero post-launch night orders** (16,476 control; 16,556 free delivery). Outcomes use post-launch delivered night orders only: 13,589 control and 15,754 free delivery, totaling 29,343 night orders (all Q3 night orders). Customer-level comparisons are causal; order-level AOV is descriptive.

| Outcome | Control | Free delivery | Difference (free − control) | Statistical test |
|---|---:|---:|---:|---|
| Assigned customers | 20,902 | 21,098 | +196 | Randomized groups |
| Post-launch night orders | 13,589 | 15,754 | +2,165 | Counts |
| Customers with zero night orders | 16,476 | 16,556 | +80 | Retained in denominators |
| Night conversion rate | 21.1750% | 21.5281% | **+0.3531 pp** | Two-proportion z = 0.8829; **p = 0.3773** (not significant; 95% CI −0.4307 to +1.1369 pp) |
| **Night orders per assigned user** | **0.650129** | **0.746706** | **+0.096577 (+14.8550%)** | Welch t = 6.3914; **p = 1.661e-10**; 95% CI 0.066960–0.126193 |
| Night AOV (gross GMV; descriptive, order-level) | ₹474.5427 | ₹475.5359 | +₹0.9932 | Welch **p = 0.7072** (not significant; 95% CI −₹4.1892 to +₹6.1756) |
| Gross GMV per assigned user | ₹308.5141 | ₹355.0855 | +₹46.5714 | Welch **p = 3.473e-10**; 95% CI ₹32.0306–₹61.1122 |
| **Variable contribution per assigned user** | **₹38.4422** | **₹25.7081** | **−₹12.7341** | Welch **p = 7.309e-54**; 95% CI −₹14.3469 to −₹11.1213 |
| Fully loaded contribution per assigned user | −₹7.2173 | −₹26.7341 | −₹19.5168 | Descriptive after fixed-cost allocation |

- **Frequency without profitable conversion:** free delivery significantly increased orders per assigned user (+14.85%) but not conversion (+0.35 pp, p = 0.377) or AOV (p = 0.707). Variable contribution per assigned user fell ₹12.73 (−33.1%); total group variable contribution was ₹542,388.66 for free delivery vs ₹803,518.29 for control (−₹261,129.63).
- **Novelty fade:** weekly lift (fixed assigned-user denominators, descriptive) declined from **+36.57%** in the week starting 28 Sep 2026 to **−0.03%** in the week starting 16 Nov 2026. The cumulative +14.85% lift is largely driven by early weeks.
- **Fixed-cost allocation:** the ₹2,060,800 night-store fixed cost is allocated by each group's share of the 29,343 night orders: control ₹954,374.51 (46.3109%), free delivery ₹1,106,425.49 (53.6891%); the group allocations sum to the total fixed cost.
- **Balance checks:** city distribution is balanced (chi-square p = 0.4925). Signup dates show a small imbalance (mean difference +2.95 days, Welch p = 0.0088, standardized mean difference 0.0255, below the 0.10 threshold), disclosed as a limitation; pre-launch orders per assigned user are balanced (3.4076 vs 3.4141, p = 0.8257).
- **Recommendation:** **do not expand blanket free delivery**. Protect Bengaluru/Mumbai, review or fix Gurugram/Hyderabad fixed-cost coverage, investigate night refunds (2.72% vs 1.81%), and if testing incentives use targeted, bounded pilots with pre-agreed variable-contribution and conversion guardrails. See [`EXPERIMENT_ANALYSIS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/EXPERIMENT_ANALYSIS.md) and [`CFO_DECISION_MEMO.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/CFO_DECISION_MEMO.md).

## K. Dashboard Features

The live app (`app.py`) uses the committed compact dataset `cleaned_data/dashboard_orders.parquet` (316,981 orders, ~6.4 MB) plus the validated CSVs in `cleaned_data/`. Raw input CSVs are not needed at runtime. It has seven sections and seven Apache ECharts charts:

1. **Performance overview** — filtered KPIs (delivered orders, night share, net GMV after refunds, AOV, pre-fixed variable contribution/order, on-time %, filtered repeat and refund rates) plus a filter-independent experiment summary.
2. **Day vs night performance** — filtered order-level table and charts; validated fully loaded day/night profitability table and chart independent of sidebar filters, showing variable and fully loaded contribution side by side.
3. **Weekly order trend** — filtered weekly delivered orders by day/night.
4. **City performance** — filtered city table/chart; validated night contribution per order by city chart/table that follows only the City filter.
5. **Free delivery experiment** — filter-independent section using all 42,000 assigned customers: group table, significance tests, weekly trend and zero-order counts.
6. **Order explorer and customer drilldown** — search by customer ID or order ID; shows up to 500 matching orders plus a customer summary, with an expander for full order fields (costs, fees, timing).
7. **Validated answers reference** — Q1–Q12 validated answer table inside an expander.

Sidebar controls: **Since launch** checkbox (default on), **City**, **Hour band** (Day/Night), **Week** (16 weeks) and **Experiment group** (`control` / `free_delivery`). These filters affect order-level sections only. The experiment section and validated day/night comparison never change with sidebar filters; the validated city night chart follows only City. If filters return zero orders, a warning appears while the independent sections remain available. The app includes light/dark theming, accessible chart alt text, help tooltips and Indian digit grouping (lakh/crore).

## L. Repository Structure

The final repository contains **39 tracked files**. Local raw inputs, row-level cleaned CSVs, environments, caches, backups and scratch files are intentionally ignored by `.gitignore`.

```text
.
├── .gitignore
├── .streamlit/
│   └── config.toml
├── README.md
├── SUBMISSION_CHECKLIST.md
├── requirements.txt
├── app.py
├── prepare_dashboard_data.py
├── clean_data.py
├── validate_project.py
├── analysis_q1_q5.py
├── analysis_q6_q7.py
├── analysis_q8_q9.py
├── analysis_q12.py
├── analysis_q12_stats.py
├── analysis_q12_randomization.py
├── analysis_q12_balance.py
├── analysis_q12_weekly.py
├── analysis_q12_economics.py
├── cost_sheet.json
├── cost_rider_by_hour.csv
├── questions.md
├── ANALYTICAL_ANSWERS.md
├── UNIT_ECONOMICS.md
├── EXPERIMENT_ANALYSIS.md
├── CFO_DECISION_MEMO.md
├── DATA_QUALITY_AUDIT.md
├── AI_JUDGMENT.md
├── tests/
│   └── test_app.py
└── cleaned_data/
    ├── dashboard_orders.parquet
    ├── answers_q1_q5.csv
    ├── answers_q8_q9.csv
    ├── data_quality_audit.csv
    ├── contribution_margin_day_night.csv
    ├── contribution_margin_by_city.csv
    ├── experiment_group_summary.csv
    ├── experiment_economics_summary.csv
    ├── experiment_economics_tests.csv
    ├── experiment_weekly_summary.csv
    └── experiment_weekly_lift.csv
```

Ignored locally and excluded from GitHub: raw datasets (`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`), row-level cleaned files (`cleaned_data/cleaned_delivered_orders.csv`, `cleaned_refunds.csv`, `experiment_customer_results.csv`), `.venv/`, `__pycache__/`, backups, logs, secrets and scratch files.

## M. Installation and Run on Linux

Validated locally on **Linux** with **Python 3.14.4** and the pinned versions in `requirements.txt` (Streamlit 1.69.0, pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, pyarrow 26.0.1).

### How to run locally (Linux)

```bash
git clone https://github.com/adithya9262/zippto-night-owl.git
cd zippto-night-owl
python3 --version          # validated with Python 3.14.4
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open **http://localhost:8501**. For a headless server, use `streamlit run app.py --server.headless true`. The app reads `cleaned_data/dashboard_orders.parquet` and the validated CSVs in `cleaned_data/`; no raw inputs or secrets are required at runtime.

### Validation and tests

```bash
python validate_project.py
python -m unittest discover -s tests -v
```

### Hosted dashboard

The dashboard is hosted on **Streamlit Community Cloud** from the `main` branch with entrypoint `app.py`: **https://zippto-nightowl-adithya.streamlit.app/**. No Streamlit secrets or API keys are required.

### Rebuilding validated outputs from raw data (optional)

Place `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv` and `experiment_assignment.csv` in the project root. Each analysis step writes into `cleaned_data/`; use a temporary copy if you want to preserve the committed validated outputs.

```bash
python clean_data.py
python analysis_q1_q5.py
python analysis_q6_q7.py
python analysis_q8_q9.py
python analysis_q12.py
python analysis_q12_stats.py
python analysis_q12_randomization.py
python analysis_q12_balance.py
python analysis_q12_weekly.py
python analysis_q12_economics.py
python prepare_dashboard_data.py
python validate_project.py
python -m unittest discover -s tests -v
```

## N. Testing and Validation Results

Final audit run on **27 December 2026**:

| Check | Command / method | Result |
|---|---|---|
| Project validation | `.venv/bin/python validate_project.py` | **201 checks run, 201 passed, 0 failed** — `ALL VALIDATION CHECKS PASSED` |
| Dashboard AppTest suite | `.venv/bin/python -m unittest discover -s tests -v` | **7 tests run, 7 passed, 0 failed** (`OK`) |
| Python compilation | `.venv/bin/python -m py_compile` across app, pipeline, analysis, validation and test scripts (14 files) | Passed (`exit 0`) |
| Local dashboard startup | `streamlit run app.py --server.headless true` + local health/HTTP check | App served with no startup exception |
| Live dashboard verification | Headless Chrome against `https://zippto-nightowl-adithya.streamlit.app/` | **28/28 checks passed** — title, 12 metrics, 7 ECharts charts, 10 dataframes, all 7 sections, validated figures and no runtime errors/tracebacks (checked 13:14 UTC) |
| Reproducibility | Full pipeline in a temporary copy from raw inputs, then compare `cleaned_data/` | **All 14 files reproduced byte-identically** to committed/source validated outputs (11 tracked outputs + 3 ignored row-level files) |
| Documentation / link audit | Required-file, README anchor/doc link, submission URL, obsolete-URL and remote-branch checks | Passed; all GitHub file links use `main` and valid paths |

`tests/test_app.py` covers: default dashboard KPIs and validated Q6/Q7/Q12 tables; since-launch toggle changing order KPIs but not experiment denominators; city filter independence plus city validated table; hour-band filter; experiment-group filter not changing denominators; empty week filter warning while independent sections remain; and customer search drilldown.

`validate_project.py` independently checks required files; parquet row count/uniqueness/size; Q1–Q12 figures from parquet and validated CSVs; refund linkage and net GMV identity; contribution reconciliation and fixed-cost calendar grid; city night margins; experiment group sizes, zero-order customers, conversion, frequency, AOV, variable/fully loaded contribution, tests and weekly lift; and key documentation tokens.

## O. Limitations

1. **Timezone assumption:** `Z` timestamps were treated as UTC and naive timestamps as IST. If source timezone metadata becomes available, re-run the pipeline.
2. **Fixed-cost allocation:** the validated Q6/Q7 view assigns 100% of night-store fixed cost to night orders and ₹0 to day orders. This conservative night-only view is shown alongside variable contribution; a different allocation would change fully loaded margins.
3. **Calendar-grid fixed cost:** fixed cost covers 16 night-enabled stores × 56 calendar nights = 896 store-nights (₹2,060,800), including any zero-order night. All 896 store-nights had at least one order here, but the method still charges the full grid.
4. **Refund attribution:** refunds are attributed to the original order's timestamp/city for night/day and launch classification, not the refund event timestamp.
5. **Experiment scope and balance:** the experiment covers post-launch night orders over eight weeks; all 42,000 assigned customers remain in denominators. Signup dates show a small imbalance (Welch p = 0.0088, mean difference 2.95 days, SMD 0.0255) while city distribution and pre-launch behaviour are balanced. Order-level metrics (AOV, per-order contribution) are descriptive, not randomized causal effects.
6. **Novelty fade and horizon:** weekly free-delivery lift falls from +36.57% to −0.03%, so the cumulative +14.85% lift may not persist; longer follow-up is needed.
7. **Cost coverage:** the provided cost sheet excludes customer acquisition, marketing and other overhead costs.
8. **Data window:** analysis ends 22 November 2026; results may change with additional weeks.
9. **Dashboard filters:** order-level sections respond to sidebar filters; the experiment and validated day/night profitability sections are intentionally filter-independent as labelled, and the validated city chart follows only City.
10. **Scope:** optional bonus features (night-user day-ordering analysis, 4-week forecast, ask-the-data chat) are not implemented and not claimed. `promo_code` is unused because of missingness.

## P. Supporting Documentation

All seven supporting documents are public on `main`:

1. [`ANALYTICAL_ANSWERS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/ANALYTICAL_ANSWERS.md) — Q1–Q12 answers with metric definitions, exact pandas calculations, sources, interpretation and reconciliation.
2. [`UNIT_ECONOMICS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/UNIT_ECONOMICS.md) — cost inputs, refund/discount/net GMV rules, fixed-cost allocation, contribution waterfalls and city economics.
3. [`EXPERIMENT_ANALYSIS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/EXPERIMENT_ANALYSIS.md) — assignment integrity, causal vs descriptive outcomes, tests/CIs, weekly fade, balance checks, limitations and recommendation.
4. [`DATA_QUALITY_AUDIT.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/DATA_QUALITY_AUDIT.md) — cleaning, duplicates, tests, timezones, refunds, missing values, cost reconciliation and limitations.
5. [`CFO_DECISION_MEMO.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/CFO_DECISION_MEMO.md) — one-page decision memo: no blanket free-delivery expansion; protect Bengaluru/Mumbai; fix or reconsider Gurugram/Hyderabad; investigate night refunds.
6. [`AI_JUDGMENT.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/AI_JUDGMENT.md) — where AI helped, how outputs were independently checked, and one incorrect AI suggestion that was caught and fixed.
7. [`SUBMISSION_CHECKLIST.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/SUBMISSION_CHECKLIST.md) — requirement-by-requirement deliverable evidence, validation results, deployment verification and submission links.
