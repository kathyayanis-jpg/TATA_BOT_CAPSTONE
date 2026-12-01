# Tata Play capstone project

 This is my Tata Play custmer churn prediction project. The main idea is simple: look at past customer data up to **March 31, 2026**, and predict which customers might stop using Tata Play ("churn") in April 2026 so the business can step in early.

To keep things organized and honest (no peeking at future data!), I split the project into **Part A**, **Part B**,**part C** and**part D**.



--
------

## Part A: Data Auditing, Cleaning & SQLite Database

When you start with raw CSV files, there are lots of little mistakes hiding inside. In **Part A**, I checked the raw data, fixed the messy parts, saved everything into a SQLite database (`data/tataplay.db`), and explored patterns using SQL.

### What Problems I Found & Fixed
1. **Duplicate rows** — Removed repeated rows in `subscribers` and `recharges`.
2. **Messy city names** — Fixed old or short spellings like `madras`, `bombay`, `hyd`, and `bangalore` into proper city names.
3. **Yes/No values** — Made `auto_renew` clean (`Yes` or `No`).
4. **Wrong ages & blanks** — Removed invalid ages (0 or below, or above 120) and filled blank `payment_mode` values with `"Unknown"`.
5. **Recharge amounts & IDs** — Removed `"INR "` from `amount_inr`, made `status` lowercase, and kept only valid `subscriber_id` rows.

### Final Row Counts in SQLite (`data/tataplay.db`)
- `plans`: 6 rows
- `subscribers`: 2,400 rows
- `recharges`: 12,985 rows
- `tickets`: 150 rows

### What I Noticed in Part A
- **Cheaper plans had higher churn:** Basic Lite (`INR 199`) had **26.32%** churn, while Premium Plus (`INR 999`) had **11.40%**.
- **Failed recharges + support calls = high risk:** Customers with failed recharges (1 or more) and multiple support calls (3 or more) churned at **48.87%**, compared to **9.72%** for low-risk customers.

---

## Part B: Leak-Free Machine Learning & Cost Check

In **Part B**, I used the cleaned data to build machine learning models that predict churn fairly—without letting the model cheat by looking at post-cutoff or future information.

### How I Kept It Fair ("No Peeking")
- **Cutoff date (`2026-03-31`):** Only used information before April 1, 2026.
- **Dropped leaky columns:** Removed columns like `closure_request_logged` and `next_cycle_recharge_inr` that could give away future/post-cutoff info.
- **Separate test set (`20%`):** Split the data with `random_state=42` so **20%** (`480` rows) stayed untouched until the final test check.
- **Clean pipelines:** Fitted scalers, imputers, and encoders only on the training set so there is zero data leakage.

### Business Cost & Final Test Results
Missing a customer who is about to leave costs **INR 1,200**, while giving a retention offer to someone who wasn't going to leave costs **INR 300**. Picking threshold **0.20** with **Gradient Boosting** gave strong test results on `480` unseen test customers (`103` churners):
- **ROC-AUC:** `0.8350`
- **Recall:** `0.7864` (caught **81 out of 103** churners—above the `0.55` target)
- **F1-Score:** `0.5664` (above the `0.50` target)
- **Business Cost:** `INR 57,000.00` (saves **INR 17,160.00** compared to the `INR 74,160.00` no-action cost, though still above the `INR 44,496.00` 60% target)

---

## Folders and Files in `TATA_BOT_CAPSTONE`

- `generate_data.py` — Creates the raw CSV files inside `data/raw/`.
- `mock_llm.py` and `Bot/` — Helper files for support and policy responses.
- `pipeln/Audit_.py` — Checks raw CSV files for data problems (Part A).
- `pipeln/build_db.py` — Cleans CSV files and saves them into SQLite (`data/tataplay.db`) (Part A).
- `sql/queries.sql` — SQL queries used to check patterns in the database (Part A).
- `prepare_features.py` — Prepares pre-cutoff features and drops leaky columns (Part B).
- `spliting_data.py` — Splits data into train, validation, and 20% test sets (Part B).
- `train_models.py` — Trains Logistic Regression, Random Forest, and Gradient Boosting pipelines (Part B).
- `tune_threshold.py` — Checks thresholds from `0.10` to `0.90` on validation using business cost (Part B).
- `evaluate_test.py` — Runs the final check once on the held-out test set (Part B).
- `models/` — Saved trained model files (`.joblib`).
- `requirements.txt` — Lists the Python libraries needed to run the project.

---
---

## Part C: Customer Segments, Spend Forecast & Revenue at Risk

Knowing *who* might leave is helpful, but businesses also need to know *how much recharge money* is at risk and *which types of subscribers* look similar. In **Part C**, I grouped subscribers into clusters, predicted next-cycle recharge spend in INR, and ranked subscribers by expected revenue at risk.

### What Part C Does
- **4 subscriber segments (`k=4` K-Means):** Groups subscribers by usage, tenure, and recharge behavior so we can tell higher-risk cohorts (such as Segment 0) apart from higher-value/higher-spend cohorts (such as Segment 2).

- **Next-cycle spend model (`Ridge` regression):** Predicts next-cycle recharge spend (`pred_next_spend_inr`) in Indian Rupees (`INR`).

  - **Validation MAE:** `INR 20.34` (`RMSE = INR 24.90`)

  - **Test MAE:** `INR 19.50` (`RMSE = INR 24.24`)
  
- **Expected revenue at risk (`expected_revenue_at_risk_inr`):** Calculated as `p_churn * pred_next_spend_inr` and saved in sorted rank order (`risk_rank = 1` highest) in `data/processed/revenue_at_risk.csv`. For example, `TP00915` ranks #1 with an expected revenue at risk of roughly **INR 1,203.73**.

---

## Part D: Support Copilot, Policy Lookup & Pydantic v2 Validation

In **Part D**, I built a lightweight, eco-friendly retention copilot (`support_copilot.py`) that focuses outreach on the top high-risk subscribers rather than wasting effort or compute across every single account.

### How Part D Works
1. **Reads the ranked risk table once:** Loads `data/processed/revenue_at_risk.csv` and selects the top `5` highest revenue-at-risk subscribers (`TP00915`, `TP00770`, `TP00198`, `TP00085`, and `TP00778`).
2. **Retrieves matching support & retention policies:** Matches each subscriber's risk level, support call count, recharge history, and plan/viewing profile against retention policy rules.
3. **Calls `mock_llm.py` safely:** Uses `mock_llm.py` without editing it, with a clean fallback note if a helper is unavailable.
4. **Validates structure with Pydantic v2:** Every retention brief is checked against a strict `RetentionBrief` Pydantic v2 model (checking field types, ranges, risk tiers, non-empty talking points/policies, and clean text) before saving to `data/processed/retention_briefs.json`.

All top `5` subscribers in the current run are flagged `[HIGH]` risk with `escalation_required = True` so support agents can resolve service/closure issues first and align plans with actual viewing habits.

---

## Project Files & Folders

- `generate_data.py` — Generates the raw CSV files in `data/raw/` (kept untouched).
- `mock_llm.py` and `Bot/` — Support copilot helper and bot resources (kept untouched).
- `pipeln/Audit_.py` — Audits raw CSV files for data quality problems (Part A).
- `pipeln/build_db.py` — Cleans raw data and creates `data/tataplay.db` (Part A).
- `sql/queries.sql` — SQL queries used to inspect churn and usage patterns (Part A).
- `prepare_features.py` — Builds pre-cutoff features and removes leaky columns (Part B).
- `spliting_data.py` — Splits data into train, validation, and 20% test sets (Part B).
- `train_models.py` — Trains Logistic Regression, Random Forest, and Gradient Boosting models (Part B).
- `tune_threshold.py` — Tunes classification thresholds on validation data using business cost (Part B).
- `evaluate_test.py` — Evaluates the final model once on the held-out test set (Part B).
- `revenuerisk_.py` — Runs `k=4` K-Means clustering, `Ridge` spend prediction, and saves `data/processed/revenue_at_risk.csv` (Part C).
- `support_copilot.py` — Retrieves policies, queries `mock_llm.py`, validates briefs with Pydantic v2, and saves `data/processed/retention_briefs.json` (Part D).
- `data/processed/revenue_at_risk.csv` — Ranked subscribers with churn probability, predicted spend, and expected revenue at risk (Part C).
- `data/processed/retention_briefs.json` — Pydantic-validated retention briefs for the top 5 high-risk subscribers (Part D).
- `models/` — Saved trained model artifacts (`.joblib`).
- `requirements.txt` — Python packages required for the project.

---

## How to Run This Project

Open PowerShell inside this folder and run the steps in order:

1. Turn on your virtual environment and install libraries:
   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
