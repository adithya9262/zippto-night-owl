# AI Judgment Note — Zippto Night Owl

This note records where AI tools were used in this submission, how the outputs were checked, and one concrete example of an incorrect AI suggestion that was caught and corrected.

## 1. Where AI helped

- **Repository inspection:** summarising the existing cleaning and analysis scripts, validated CSV outputs and dashboard code before making changes.
- **Dashboard engineering:** drafting the Streamlit layout, Apache ECharts chart configurations, accessible `alt` text, cached data loaders and the filter-independent experiment section.
- **Data-preparation fix:** drafting the update to `prepare_dashboard_data.py` so linked refunds, true net GMV and refund-inclusive variable contribution are built from the source files.
- **Testing and validation:** drafting `validate_project.py` and the headless `AppTest` suite in `tests/test_app.py`.
- **Documentation:** drafting and structuring `README.md`, `DATA_QUALITY_AUDIT.md`, `CFO_DECISION_MEMO.md` and this note.

AI was used as a coding and drafting assistant only. **No data, metrics, assumptions or results were invented.** Every number in the dashboard and documents comes from the cleaned data, the validated CSV outputs in `cleaned_data/`, or the provided cost files.

## 2. How the results were checked

1. **Independent recomputation:** key figures were recomputed directly from the cleaned delivered orders and linked refunds (Q1–Q9, contribution totals, fixed-cost allocation, experiment counts and economics) and compared with the validated outputs.
2. **Source-of-truth reconciliation:** `validate_project.py` checks the dashboard parquet against `answers_q1_q5.csv`, `answers_q8_q9.csv`, `data_quality_audit.csv`, `contribution_margin_day_night.csv`, `contribution_margin_by_city.csv`, `experiment_group_summary.csv`, `experiment_economics_summary.csv`, `experiment_economics_tests.csv`, `experiment_weekly_summary.csv` and `experiment_weekly_lift.csv`.
3. **Dashboard tests:** `tests/test_app.py` runs the app headlessly with Streamlit `AppTest`, checks the displayed KPI cards, validated tables and chart count, and verifies that changing or emptying sidebar filters never changes the experiment denominators or the validated day/night table.
4. **Statistical checks:** the conversion two-proportion z-test, Welch t-tests, confidence intervals, lift and randomization/balance checks were recomputed from the validated counts and compared with `analysis_q12_stats.py`, `analysis_q12_randomization.py` and `analysis_q12_balance.py`.
5. **Runtime check:** the app was started in a headless Streamlit server and checked through the Streamlit `AppTest` suite and headless-browser screenshots (light and dark themes).

## 3. One incorrect AI suggestion that was caught

An earlier AI-generated version of `app.py` made two related mistakes:

1. It defined `net_gmv = gmv - discount` and labelled it "Net GMV". The validated definition in `questions.md` is **net GMV = GMV minus refunds** (refunds are negative rows linked to the original order); discounts belong inside contribution through net revenue.
2. It used that discount-adjusted value as the experiment AOV and excluded linked refunds from variable contribution.

The errors were material:

| Metric | Earlier AI dashboard | Validated result |
|---|---:|---:|
| Experiment control AOV | ~₹463.57 | **₹474.54** |
| Experiment free-delivery AOV | ~₹464.81 | **₹475.54** |
| Experiment control variable contribution / user | ₹40.30 | **₹38.44** |
| Experiment free-delivery variable contribution / user | ₹27.82 | **₹25.71** |
| Since-launch night variable contribution / order (before fixed cost) | ₹48.71 | **₹45.87** |

**How it was caught:** the dashboard values were recomputed independently from the cleaned delivered orders and linked refunds and compared with the validated outputs (`experiment_economics_summary.csv`, `contribution_margin_day_night.csv`). The mismatch was traced to the mislabelled `net_gmv` formula and the missing refund merge.

**How it was fixed:**

- `prepare_dashboard_data.py` now merges `cleaned_refunds.csv` onto delivered orders, sets `net_gmv = gmv + refund_gmv`, and computes refund-inclusive `variable_contribution` using the cost files.
- AOV is computed from **gross GMV** per delivered order, matching Q4 and the experiment economics.
- The dashboard shows **variable contribution** and **fully loaded contribution** as separate, clearly labelled metrics, so fixed night-store costs are never double-counted or silently mixed with variable contribution.
- `validate_project.py` and `tests/test_app.py` now guard these definitions and figures against regression.

A second, related risk was mixing variable and fully loaded contribution. The validated Q6/Q7 analysis allocates the entire ₹2,060,800 night-store fixed cost to night orders, so day fully loaded contribution equals day variable contribution (₹94.88) while night fully loaded contribution is −₹24.36 versus +₹45.87 variable. The dashboard now states this allocation explicitly rather than presenting the two metrics as interchangeable.
