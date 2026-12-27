# Zippto Night Owl — Submission Checklist

**Submission:** India AI Open, Round 2 — Data Analyst (Build)

**Project:** Zippto Night Owl night-delivery analytics

**Checklist date:** 27 December 2026

---

## 1. Required deliverables

| # | Deliverable | Status | Evidence |
|---:|---|---|---|
| 1 | Answers to Q1–Q12 with definitions, calculations and sources | Done | [`ANALYTICAL_ANSWERS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/ANALYTICAL_ANSWERS.md) — all 12 answers, exact pandas calculations (no fabricated SQL), reconciliation section |
| 2 | Unit-economics documentation | Done | [`UNIT_ECONOMICS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/UNIT_ECONOMICS.md) — cost inputs, refund/discount rules, fixed-cost allocation, aggregate/per-order waterfalls, city economics |
| 3 | Experiment analysis | Done | [`EXPERIMENT_ANALYSIS.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/EXPERIMENT_ANALYSIS.md) — assignment integrity, causal vs descriptive metrics, CIs/p-values, novelty fade, balance, limitations, recommendation |
| 4 | Improved interactive dashboard | Done | [`app.py`](https://github.com/adithya9262/zippto-night-owl/blob/main/app.py) + `cleaned_data/dashboard_orders.parquet` — 7 sections, 7 ECharts charts, filters, validated independent sections, accessible alt text, Indian digit grouping |
| 5 | CFO decision memo | Done | [`CFO_DECISION_MEMO.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/CFO_DECISION_MEMO.md) — no blanket free-delivery expansion; protect Bengaluru/Mumbai; fix/reconsider Gurugram/Hyderabad |
| 6 | AI judgment note | Done | [`AI_JUDGMENT.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/AI_JUDGMENT.md) — where AI helped, verification steps, and one caught/corrected error with exact figures |
| 7 | Rewritten README / landing page | Done | [`README.md`](https://github.com/adithya9262/zippto-night-owl/blob/main/README.md) — complete A–P structure: project overview, prominent submission links, table of contents, business problem, objectives, dataset overview, tech stack, validated key findings, unit economics, experiment analysis, dashboard features, repository structure, Linux install/run commands, testing/validation results, limitations and all 7 supporting-doc links |
| 8 | Automated tests and validation | Done | `validate_project.py` (201 checks) and `tests/test_app.py` (7 AppTest tests) — results in Section 4 |
| 9 | Git commit and GitHub push | Done | Branch `main`, remote `https://github.com/adithya9262/zippto-night-owl`; final submission commit pushed to `origin/main`; no force-push, no history rewrite. Final commit SHA is reported in the hand-off response and `git log -1`. |
| 10 | Submission checklist | Done | This file |

---

## 2. Milestone evidence (M1–M7)

| Milestone | Status | Evidence |
|---|---|---|
| **M1 — Data cleaning and data-quality audit** | Complete | `clean_data.py`; `DATA_QUALITY_AUDIT.md`; `cleaned_data/data_quality_audit.csv`. 340,249 raw rows → 3,702 duplicates removed → 900 test rows excluded → 316,981 delivered orders; 10,005 refunds all matched; 102,224 UTC rows and 238,025 naive IST rows; 13 city variants → 4 cities. Duplicate differences are representation-only; 163 raw delivered `discount > gmv` rows are all `is_test=True` and excluded; 896/896 store-nights had orders. |
| **M2 — Answers to Q1–Q12** | Complete | `analysis_q1_q5.py`, `analysis_q6_q7.py`, `analysis_q8_q9.py`, `analysis_q12*.py`; validated outputs in `cleaned_data/`; `ANALYTICAL_ANSWERS.md`. All answers reconcile with `validate_project.py` (Q1 316,981; Q3 16.89%; Q8 85.72%; Q9 1.81%/2.72%; Q10 3,702; Q11 102,224; Q12 +14.85% lift). |
| **M3 — Unit economics (Q6/Q7)** | Complete | `analysis_q6_q7.py`; `cleaned_data/contribution_margin_day_night.csv` and `contribution_margin_by_city.csv`; `UNIT_ECONOMICS.md`. Night variable contribution +₹45.87/order, fixed cost ₹2,060,800 (₹70.23/order), fully loaded −₹24.36/order; day ₹94.88/order; Hyderabad −₹54.67/order is worst city. Fixed cost allocated once only. |
| **M4 — Free-delivery experiment (Q12)** | Complete | `analysis_q12.py`, `analysis_q12_stats.py`, `analysis_q12_randomization.py`, `analysis_q12_balance.py`, `analysis_q12_weekly.py`, `analysis_q12_economics.py`; `EXPERIMENT_ANALYSIS.md`. All 42,000 assigned customers retained (33,032 zero-order); frequency +14.85% (p = 1.66e-10), conversion +0.35 pp (p = 0.377, not significant), variable contribution/user −₹12.73 (p = 7.31e-54), weekly lift +36.57% → −0.03%. |
| **M5 — Streamlit dashboard** | Complete | `app.py`, `.streamlit/config.toml`, `requirements.txt`, `prepare_dashboard_data.py`, `cleaned_data/dashboard_orders.parquet`. Verified with headless AppTest (7 tests), seeded filter sweep (all cities/bands/groups/weeks, empty filters, combined filters, customer/order search), and light/dark browser screenshots. See `tests/test_app.py` and Section 4. |
| **M6 — Decision memo, README and AI judgment** | Complete | `CFO_DECISION_MEMO.md`, `README.md`, `AI_JUDGMENT.md`. Recommendation: do not expand blanket free delivery; narrow/stop and target tests with contribution guardrails. AI note records caught error (old `net_gmv = gmv − discount` and missing refunds; old experiment AOVs ~₹463.57/₹464.81 vs validated ₹474.54/₹475.54). |
| **M7 — Reproducibility, validation and submission hygiene** | Complete | Full pipeline reproduced all 14 `cleaned_data/` files byte-identically in a temporary copy from raw inputs (re-verified 27 December 2026; source `cleaned_data/` not overwritten by tests). `py_compile` passed; `validate_project.py` 201/201 PASS; `unittest discover -s tests -v` 7/7 PASS; live dashboard 28/28 checks PASS. Raw datasets, row-level cleaned CSVs, `.venv/`, backups, `inspect_data.py` scratch and secrets excluded from Git via `.gitignore` / explicit staging. |

---

## 3. Files in the final submission commit

**Added**
- `ANALYTICAL_ANSWERS.md`, `UNIT_ECONOMICS.md`, `EXPERIMENT_ANALYSIS.md`, `CFO_DECISION_MEMO.md`, `AI_JUDGMENT.md`, `SUBMISSION_CHECKLIST.md`
- `app.py`, `prepare_dashboard_data.py`, `validate_project.py`, `requirements.txt`
- `tests/test_app.py`, `.streamlit/config.toml`
- `cleaned_data/dashboard_orders.parquet` (compact validated dashboard artifact, ~6.4 MB)

**Modified**
- `README.md` (rewritten landing page)
- `DATA_QUALITY_AUDIT.md` (expanded audit and clarifications)
- `.gitignore` (excludes secrets, caches, backups, raw/row-level data; tracks dashboard parquet)

**Explicitly excluded from Git**
- Raw inputs: `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`
- Row-level cleaned outputs: `cleaned_data/cleaned_delivered_orders.csv`, `cleaned_refunds.csv`, `experiment_customer_results.csv`
- Local environment/tooling: `.venv/`, `__pycache__/`, `backups/`, `app_backup.py`, `inspect_data.py`, `.agents/`, `.claude/`, `.streamlit/secrets.toml`, logs and scratch files

**Unchanged validated outputs:** all 10 committed CSV outputs (plus the dashboard parquet) in `cleaned_data/` remain unchanged from the validated analysis.

**Final audit update (27 December 2026):** `README.md` was restructured to the mandatory A–P format and updated with the verified live dashboard and exact submission links; this checklist was updated to reconcile live deployment status, verification evidence and matching submission URLs. No analysis scripts, tests, dashboard code or validated outputs were changed.

---

## 4. Exact validation and test results

| Check | Command | Result |
|---|---|---|
| Project validation | `.venv/bin/python validate_project.py` | **201 checks run, 201 passed, 0 failed** — `ALL VALIDATION CHECKS PASSED` |
| Dashboard tests | `.venv/bin/python -m unittest discover -s tests -v` | **7 tests run, 7 passed, 0 failed** (`OK`) |
| Python compilation | `.venv/bin/python -m py_compile app.py prepare_dashboard_data.py validate_project.py tests/test_app.py clean_data.py analysis_q1_q5.py analysis_q6_q7.py analysis_q8_q9.py analysis_q12.py analysis_q12_stats.py analysis_q12_randomization.py analysis_q12_balance.py analysis_q12_weekly.py analysis_q12_economics.py` | Passed (`exit 0`) |
| Pipeline reproduction | Full clean → analyses → `prepare_dashboard_data.py` in temp copy | All 14 `cleaned_data/` files reproduced byte-identically (re-verified 27 December 2026; validated project outputs untouched) |
| Live local app smoke test | `streamlit run app.py --server.headless=true` + headless browser | App served, no exceptions, all 7 charts rendered and layout verified in light and dark themes |
| Live Streamlit dashboard | Headless Chrome against `https://zippto-nightowl-adithya.streamlit.app/` (27 December 2026, 13:14 UTC) | **28/28 checks passed** — title, 7 sections, 12 metrics, 7 ECharts charts, 10 dataframes, validated headline/Q6/Q7/Q12 figures; no runtime errors/tracebacks |
| Link and submission URL audit | Required-file, README anchor/doc-link, submission URL, obsolete-URL, credential-pattern and GitHub `main` path checks | Passed — README and checklist contain matching exact submission links; all GitHub file links use `main` and valid paths; no obsolete dashboard URL |

AppTest coverage (`tests/test_app.py`):
1. Default dashboard matches validated headline KPIs, Q6 day/night table, Q7 city table, experiment table, 7 ECharts charts, and Q1–Q12 reference table.
2. Since-launch toggle changes order KPIs but not experiment denominators.
3. City filter is independent of experiment and validated day/night table; city validated table follows City filter.
4. Hour-band filter updates filtered orders without changing experiment.
5. Experiment-group filter does not change experiment denominators.
6. Empty Week filter shows warning and still renders independent validated sections.
7. Customer search drilldown works.

`validate_project.py` independently checks:
- Required files, parquet row count/uniqueness/size
- Q1–Q12 figures from parquet and validated CSVs
- Refund linkage and net GMV row-level identity
- Contribution variable vs fully loaded reconciliation and fixed-cost calendar grid
- City night margins and worst city
- Experiment group sizes, zero-order customers, conversion, frequency, AOV, variable and fully loaded contribution, tests and weekly lift
- README/document tokens, new analytical/unit-economics/experiment docs and key figures

---

## 5. Optional bonuses — not implemented

These optional items were **not** built and are not claimed:

- [ ] Night-user day-ordering analysis — not implemented
- [ ] 4-week forecast — not implemented
- [ ] Ask-the-data chat interface — not implemented

The submission focuses on the 12 required questions and the required dashboard, analysis, validation and decision documentation.

---

## 6. GitHub and deployment status

| Submission resource | Exact URL |
|---|---|
| **Live Streamlit dashboard** | **https://zippto-nightowl-adithya.streamlit.app/** |
| **GitHub repository (`main`)** | **https://github.com/adithya9262/zippto-night-owl** |
| **Analytical report (Q1–Q12)** | **https://github.com/adithya9262/zippto-night-owl/blob/main/ANALYTICAL_ANSWERS.md** |

- **Branch:** `main`
- **Git author/account verified:** `adithya9262` (`gh auth status`)
- **History policy:** normal commits only; no force-push, no history rewrite, no fabricated commit dates or deployment claims
- **Pushed to GitHub:** the final submission commit is pushed to `origin/main`; verify the exact SHA with `git log -1 --format='%H %s'` (also reported in the hand-off response) and remote contents with `gh repo view adithya9262/zippto-night-owl`
- **Live dashboard status (verified 27 December 2026 at 13:14 UTC):** publicly accessible at the exact URL above. Headless Chrome loaded the live app (no login) and passed **28/28 checks**: page title; all 7 sections; 12 metrics; 7 Apache ECharts charts; 10 dataframes; delivered orders `1,73,726`; night share `16.89%`; net GMV `₹9,51,21,024`; AOV `₹558.37`; variable contribution/order `₹86.60`; on-time `68.90%`; validated day `₹94.88` vs night variable `₹45.87` / fully loaded `−₹24.36`; Hyderabad `−₹54.67`; experiment `42,000` assigned (`20,902` control / `21,098` free), `13,589` / `15,754` night orders, `33,032` zero-order customers, `+14.85%` lift, `+0.35 pp` conversion difference, `−₹12.73` variable contribution/user, weekly fade `+36.57%` to `−0.03%`; and no runtime errors or tracebacks.
- **Hosting configuration:** Streamlit Community Cloud serves `app.py` from `main`; no Streamlit secrets or API keys are required. `cleaned_data/dashboard_orders.parquet` (~6.4 MB) and the 10 validated CSV outputs are tracked on `main`.

### Redeployment / maintenance note

No manual deployment action is required for this submission. Any future push to `main` should be followed by re-running `python validate_project.py`, `python -m unittest discover -s tests -v`, and the live URL check in Section 4.

---

## 7. Final hand-off notes

- All validated numbers and metric definitions were preserved; no silent definition changes.
- No data, SQL, query outputs, AI usage, Git history or deployment evidence was fabricated.
- Source datasets and validated outputs were not overwritten by test or validation runs; full pipeline reproduction was verified in a temporary copy.
- `README.md` and this checklist contain matching submission links and no obsolete dashboard URL.
- Final commit SHA and push confirmation are reported in the hand-off response.
