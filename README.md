# Zippto Night Owl — Night Delivery Analytics & Dashboard

India AI Open, Round 2, Data Analyst (Build) submission for **Zippto Night Owl**.

Zippto launched night delivery (00:00–04:00 IST) on **28 September 2026** and ran a customer-level free-delivery experiment. This repository contains the cleaned-data pipeline, validated answers to all 12 business questions, unit-economics and experiment analysis, a Streamlit dashboard, automated validation and the supporting decision documents.

**Headline decision:** night delivery has strong demand and better on-time performance than day delivery, but it is **loss-making on a fully loaded basis** once the night-store fixed cost is included (night variable contribution is **+₹45.87/order**, fixed cost is **₹70.23/night order**, fully loaded night contribution is **−₹24.36/order**). Free delivery raised night orders per assigned user by **+14.85%** but did **not** significantly lift conversion (p = 0.377) and **reduced variable contribution per assigned user by ₹12.73** (p = 7.3e-54). **Do not expand blanket free delivery.**

---

## Start here — document map

| Document | What it covers |
|---|---|
| [`ANALYTICAL_ANSWERS.md`](ANALYTICAL_ANSWERS.md) | Q1–Q12 answers with metric definitions, numerator/denominator, exact pandas calculations, source files, interpretation and reconciliation |
| [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md) | Cost inputs, refund vs discount vs net GMV rules, fixed-cost calendar/allocation, aggregate and per-order contribution waterfalls, city economics |
| [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md) | Assignment integrity, causal customer-level vs descriptive order-level outcomes, statistical tests/CIs, weekly novelty fade, balance checks, limitations and recommendation |
| [`CFO_DECISION_MEMO.md`](CFO_DECISION_MEMO.md) | One-page recommendation for the CFO: stop blanket free-delivery expansion, protect Bengaluru/Mumbai, fix or reconsider Gurugram/Hyderabad |
| [`DATA_QUALITY_AUDIT.md`](DATA_QUALITY_AUDIT.md) | Cleaning, duplicates, timezones, test/cancelled orders, refund linkage, missing values, cost reconciliation and experiment balance |
| [`AI_JUDGMENT.md`](AI_JUDGMENT.md) | Where AI helped, how outputs were independently checked, and one incorrect AI suggestion that was caught and fixed |
| [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md) | Requirement-by-requirement evidence, files, exact test/validation results, commit and deployment status |
| `app.py` / `cleaned_data/dashboard_orders.parquet` | Interactive Streamlit dashboard and its compact validated dataset |

---

## The 12 business questions at a glance

Full definitions, code and reconciliation for each answer are in [`ANALYTICAL_ANSWERS.md`](ANALYTICAL_ANSWERS.md).

| # | Business question | Validated answer |
|---|---|---|
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **316,981** delivered orders |
| **Q2** | Net GMV (GMV minus refunds) by city since launch, ranked | **Bengaluru ₹32,123,771.74**; **Mumbai ₹29,164,027.49**; **Gurugram ₹17,017,372.66**; **Hyderabad ₹16,815,852.52**; total **₹95,121,024.41** |
| **Q3** | Share of since-launch orders that are night orders | **16.89%** (29,343 of 173,726) |
| **Q4** | Average order value (gross GMV) since launch | **Day ₹575.30**; **Night ₹475.08** |
| **Q5** | On-time delivery % since launch | **Day 66.58%**; **Night 80.31%** |
| **Q6** | Contribution margin per order since launch (fully loaded) | **Day ₹94.88**; **Night −₹24.36**. Night variable contribution before fixed cost is **+₹45.87/order**; fixed night-store cost is **₹2,060,800** (₹70.23/night order) |
| **Q7** | City with the most negative night contribution margin | **Hyderabad −₹54.67** per night order (fully loaded); Gurugram −₹53.49; Mumbai −₹12.34; Bengaluru −₹4.69 |
| **Q8** | Night repeat rate since launch | **85.72%** (7,687 of 8,968 night customers placed 2+ night orders) |
| **Q9** | Refund rate (refunded GMV ÷ GMV) since launch | **Day 1.81%**; **Night 2.72%** |
| **Q10** | Duplicate order rows removed | **3,702** |
| **Q11** | Raw rows with UTC timestamps | **102,224** (the other 238,025 were naive and treated as IST) |
| **Q12** | Experiment: night orders per assigned user and % lift | **Control 0.650129**; **Free delivery 0.746706**; **+14.8550% lift** (+14.85%; 95% CI for difference 0.0670–0.1262; Welch p = 1.66e-10) |

### Key findings

1. **Night is a meaningful channel:** 29,343 post-launch night orders (16.89% of 173,726 post-launch delivered orders), with higher on-time delivery than day (80.31% vs 66.58%).
2. **Night orders cover variable costs but not fixed night-store costs:** refund-inclusive variable contribution is **+₹45.87/night order**; the ₹2,060,800 fixed night-store cost adds ₹70.23/order, producing **−₹24.36 fully loaded per night order**. Day orders earn ₹94.88 fully loaded under the validated allocation.
3. **City economics differ sharply:** fully loaded night contribution is **−₹4.69** in Bengaluru, **−₹12.34** in Mumbai, **−₹53.49** in Gurugram and **−₹54.67** in Hyderabad; each city carries ₹515,200 of fixed night-store cost.
4. **Night customers repeat, but night refunds are higher:** 85.72% of night customers place 2+ night orders since launch; refund rate is 2.72% at night vs 1.81% during the day.
5. **Free delivery buys frequency, not profitable growth:** across all 42,000 assigned customers (including 33,032 with zero night orders), free delivery lifts orders per assigned user by +14.85% (p = 1.66e-10) and gross GMV per user by +₹46.57 (p = 3.47e-10), but conversion is not significantly different (+0.35 pp, p = 0.377), AOV is unchanged (p = 0.707), and variable contribution per assigned user falls **−₹12.73** (p = 7.3e-54). The weekly lift fades from **+36.57%** in launch week to **−0.03%** in the final week.

---

## Definitions used throughout

| Term | Definition |
|---|---|
| **Night** | Order placed 00:00–04:00 IST (hours 0–3); everything else is **day** |
| **Since launch** | Order placed on or after 28 September 2026, 00:00 IST |
| **Analysis population** | Cleaned delivered orders only (after duplicate removal, test-order exclusion and city normalization); cancelled orders excluded |
| **Net GMV** | Gross GMV plus linked refunds (refunds are negative rows); discounts are **not** subtracted from net GMV |
| **AOV** | Mean gross GMV per delivered order |
| **Variable contribution / order** | `22% × (net GMV − discount) + delivery fee − rider cost − ₹7 packaging`; includes linked refunds and excludes fixed night-store cost |
| **Fully loaded contribution / order** | Variable contribution minus allocated fixed night-store cost (subtracted once) |
| **Fixed night-store cost** | 16 night-enabled stores × 56 calendar nights × ₹2,300 = **₹2,060,800** (896 store-nights including any zero-order nights) |
| **Experiment population** | All 42,000 assigned customers (20,902 control; 21,098 free delivery), including 33,032 with zero post-launch night orders; post-launch night orders only |

Detailed methodology is in [`UNIT_ECONOMICS.md`](UNIT_ECONOMICS.md) and [`EXPERIMENT_ANALYSIS.md`](EXPERIMENT_ANALYSIS.md).

---

## Data quality at a glance

| Check | Result |
|---|---:|
| Raw order rows | 340,249 |
| Duplicate order rows removed | 3,702 (3,477 delivered, 123 refunded, 102 cancelled; representation-only differences, no business-field conflicts) |
| Raw UTC timestamps (`Z`) | 102,224 |
| Naive timestamps treated as IST | 238,025 |
| Test rows excluded after deduplication | 900 (870 delivered, 30 cancelled) |
| Final delivered orders | **316,981** |
| Final unique refund rows (all matched) | 10,005 |
| Unmatched refunds | 0 |
| Raw city variants → canonical cities | 13 → 4 |
| Stores matched to store master | 28 of 28 |
| Store-nights with at least one order | 896 of 896 |

Full cleaning decisions, missing-value counts, validity checks and reconciliation are in [`DATA_QUALITY_AUDIT.md`](DATA_QUALITY_AUDIT.md).

---

## Dashboard

`app.py` is a Streamlit dashboard using validated outputs and Apache ECharts:

1. **Performance overview** — filtered KPIs (delivered orders, night share, net GMV after refunds, AOV, pre-fixed variable contribution/order, on-time %, filtered repeat and refund rates) plus a filter-independent experiment summary.
2. **Day vs night performance** — filtered order-level table and charts; validated fully loaded day/night profitability table and chart (independent of filters), showing variable and fully loaded contribution side by side.
3. **Weekly order trend** — filtered weekly delivered orders by day/night.
4. **City performance** — filtered city table/chart; validated night contribution per order by city chart/table (follows only the City filter).
5. **Free delivery experiment** — filter-independent section using all 42,000 assigned customers: group table, significance tests, weekly trend and zero-order counts.
6. **Order explorer and customer drilldown** — searchable order table and customer summary for current filters.
7. **Validated answers reference** — Q1–Q12 table inside an expander.

A **Since launch** toggle, City, Hour band, Week and Experiment group filters affect only order-level sections. The experiment section and validated day/night comparison never change with sidebar filters; the validated city night chart follows only City. If filters return zero orders, a warning is shown while the independent sections remain available.

### How to run

Validated locally on **Python 3.14.4** with pinned dependencies in `requirements.txt` (Streamlit 1.69.0, pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, pyarrow 26.0.1).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at `http://localhost:8501` and needs `cleaned_data/dashboard_orders.parquet` plus the validated CSVs in `cleaned_data/`. Raw input CSVs are not needed at runtime.

Validation and tests:

```bash
python validate_project.py
python -m unittest discover -s tests -v
```

---

## Reproducing from raw data

Raw inputs (`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`) are not committed to Git; place them in the project root before running the pipeline. Each step overwrites its outputs in `cleaned_data/` (use a temporary copy if you want to preserve the committed validated outputs).

```bash
# 1. Clean raw data -> cleaned_delivered_orders.csv, cleaned_refunds.csv, audit
python clean_data.py

# 2. Core business questions Q1-Q9
python analysis_q1_q5.py
python analysis_q6_q7.py
python analysis_q8_q9.py

# 3. Experiment analysis Q12
python analysis_q12.py
python analysis_q12_stats.py          # prints tests and confidence intervals
python analysis_q12_randomization.py  # prints randomization checks
python analysis_q12_balance.py        # prints signup-date balance check
python analysis_q12_weekly.py
python analysis_q12_economics.py

# 4. Build the compact dashboard dataset (~6.4 MB)
python prepare_dashboard_data.py

# 5. Validate outputs and run dashboard tests
python validate_project.py
python -m unittest discover -s tests -v
```

Notes:

- The project is implemented in **pandas**; no SQL engine is used. [`ANALYTICAL_ANSWERS.md`](ANALYTICAL_ANSWERS.md) shows the actual Python calculations that produced each answer.
- Row-level cleaned CSVs, raw inputs, `.venv/`, backups and scratch files are ignored by `.gitignore`. `cleaned_data/dashboard_orders.parquet` is the small deployment artifact and is tracked.
- `prepare_dashboard_data.py` links refunds, builds true net GMV and refund-inclusive variable contribution from the source cost files, and asserts row/population guardrails.
- `validate_project.py` is read-only and exits non-zero if any check fails.

---

## Limitations

1. **Timezone assumption:** timestamps ending in `Z` were treated as UTC; timestamps without a timezone suffix were assumed to be IST. If source timezone metadata becomes available, re-run the pipeline.
2. **Fixed-cost allocation:** validated Q6/Q7 assigns 100% of night-store fixed cost to night orders and ₹0 to day orders. This conservative night-only view is shown alongside variable contribution so fixed costs are transparent and never double-counted.
3. **Calendar-grid fixed cost:** fixed cost covers 16 night-enabled stores × 56 calendar nights = 896 store-nights (₹2,060,800). All 896 store-nights had at least one order in this dataset, but any zero-order night would still be charged.
4. **Refund attribution:** refunds are attributed to the original order's timestamp/city for day/night and launch classification, not the refund event timestamp.
5. **Experiment scope and balance:** the experiment covers post-launch night orders over eight weeks; all 42,000 assigned customers remain in denominators. Signup dates show a small imbalance (Welch p = 0.0088, mean difference 2.95 days, SMD 0.0255) while city distribution is balanced (chi-square p = 0.4925).
6. **Novelty fade:** weekly free-delivery lift declines from +36.57% to −0.03%, so the cumulative +14.85% frequency lift may not persist; longer follow-up is needed.
7. **Cost coverage:** the provided cost sheet excludes customer acquisition and other overhead costs.
8. **Data window:** analysis ends 22 November 2026; results may change with additional weeks.
9. **Dashboard filters:** order-level sections respond to sidebar filters; the experiment and validated profitability sections are intentionally filter-independent as labelled.

---

## Deployment to Streamlit Community Cloud

**Status:** local validation and headless-browser checks are complete; a public Streamlit Community Cloud URL has **not** been created from this workspace because deployment requires interactive Streamlit Cloud sign-in. The repository is ready for a one-click manual deploy; see [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md) for the final commit/push and deployment status.

Manual steps (no secrets or API keys are required):

1. Confirm the committed repository contains `app.py`, `requirements.txt`, `.streamlit/config.toml`, `cleaned_data/dashboard_orders.parquet` and the small validated CSVs in `cleaned_data/`.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), choose **New app** → select the GitHub repository and `main` branch → set **Main file path** to `app.py`.
3. Select a Python version compatible with the pinned packages; the project was validated on Python 3.14.4. If Cloud does not offer 3.14, choose a supported Python version and re-run `python validate_project.py` and the AppTest suite in that environment.
4. Click **Deploy** (no secrets needed).
5. After deployment, verify the live URL: default KPIs (1,73,726 delivered orders; 16.89% night share; ₹9,51,21,024 net GMV), validated day/night table (₹94.88 vs −₹24.36), city chart (Hyderabad −₹54.67), and experiment table (42,000 assigned; +14.85% lift; −₹12.73 variable contribution/user).
6. If `dashboard_orders.parquet` is reported missing, confirm the file is tracked (it is not ignored) and redeploy.

---

## Project structure

```text
.
├── app.py                              # Streamlit dashboard
├── prepare_dashboard_data.py           # Builds compact dashboard parquet
├── clean_data.py                       # Raw -> cleaned delivered orders + refunds + audit
├── analysis_q1_q5.py                   # Q1-Q5
├── analysis_q6_q7.py                   # Q6-Q7 contribution and city margin
├── analysis_q8_q9.py                   # Q8-Q9 repeat and refund rates
├── analysis_q12.py                     # Q12 experiment group summary
├── analysis_q12_stats.py               # Experiment significance tests and CIs
├── analysis_q12_randomization.py       # Randomization checks
├── analysis_q12_balance.py             # Signup-date balance check
├── analysis_q12_weekly.py              # Weekly experiment summary and lift
├── analysis_q12_economics.py           # Experiment economics and tests
├── validate_project.py                 # Automated reconciliation and documentation checks
├── tests/test_app.py                   # Headless Streamlit AppTest suite
├── requirements.txt                    # Pinned Python dependencies
├── .streamlit/config.toml              # Dashboard theme
├── cost_sheet.json                     # Margin, packaging and night-store costs
├── cost_rider_by_hour.csv              # Hourly rider costs
├── questions.md                        # The 12 business questions
├── ANALYTICAL_ANSWERS.md               # Q1-Q12 answers with reproducible calculations
├── UNIT_ECONOMICS.md                   # Cost methodology and contribution waterfalls
├── EXPERIMENT_ANALYSIS.md              # Experiment inference, balance and recommendation
├── CFO_DECISION_MEMO.md                # One-page decision memo
├── DATA_QUALITY_AUDIT.md               # Cleaning and validation audit
├── AI_JUDGMENT.md                      # AI use, verification and caught error
├── SUBMISSION_CHECKLIST.md             # Final requirement, test and deployment checklist
└── cleaned_data/
    ├── dashboard_orders.parquet        # Compact app dataset (316,981 delivered orders)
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

---

## AI use

AI tools were used as a coding and drafting assistant for repository inspection, Streamlit/ECharts engineering, data-preparation fixes, tests and documentation. Every metric was recomputed from the actual project data and checked against the validated CSV outputs; no data, SQL or results were invented. One earlier AI mistake (mislabelling discount-adjusted GMV as net GMV and omitting refunds from experiment economics) was caught by independent reconciliation and fixed. Full details are in [`AI_JUDGMENT.md`](AI_JUDGMENT.md).
