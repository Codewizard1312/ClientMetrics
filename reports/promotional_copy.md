# ClientMetrics — LinkedIn, GitHub & Resume Promotional Copy

## 1. GitHub Repository Description (< 350 chars)
`Enterprise customer retention & telecom intelligence platform analyzing 6,687 Databel accounts: 12-dashboard Tableau 2026.2 workbook (57 calcs, 10 Hyper extracts), 13-sheet Excel model, SQLite star schema (35 SQL queries), leakage-free ML (0.9554 ROC-AUC) + XGBoost TreeSHAP, and retention ROI simulator.`

*(Length: 299 characters)*

## 2. LinkedIn Project Description
**ClientMetrics — Customer Retention & Telecom Intelligence**  
Built an end-to-end enterprise BI and predictive analytics platform extending the DataCamp Databel telecom churn case study into a full-stack decision-intelligence system using Tableau 2026.2, Excel, SQLite, and Python. Engineered a 13-sheet dynamic Excel workbook, a normalized SQLite star schema with 35 validated analytical queries, a 5-model leakage-free ML pipeline (Gradient Boosting, Test ROC-AUC 0.9554, exact TreeSHAP explainability), and a 12-dashboard Tableau workbook packaged with 10 real Hyper extracts, 57 calculated fields, and a what-if retention ROI simulator.

## 3. LinkedIn Launch Post
I just built **ClientMetrics — Customer Retention & Telecom Intelligence**, an end-to-end BI & predictive analytics portfolio project designed to answer the questions telecom executives actually ask: *who is leaving, why, how much revenue is at risk, and which retention offers actually pay off?*

Key highlights from analyzing **6,687 Databel customer accounts**:
- **Baseline:** 26.86% churn rate ($793,128 est. annualized revenue loss)
- **Contract Gap:** Month-to-Month churns at 46.3% vs 2.8% on Two-Year contracts
- **Service Call Cliff:** Churn jumps from 8.9% (0 calls) to 87.5% (3 calls) and 100% (5 calls)
- **Bill-Shock Upsell Gap:** 2,097 active international callers have no International Plan
- **Predictive ML (zero leakage):** Benchmarked 5 models with stratified 5-fold CV — Gradient Boosting achieved **0.9554 hold-out ROC-AUC** (0.9005 even without support calls!) with exact XGBoost TreeSHAP explanations
- **Retention Simulator:** Balanced campaign targeting 132 High/Critical active accounts projects a **69.6% simulated ROI** under explicit, editable assumptions

**Tech Stack:** Tableau 2026.2 (12 dashboards, 57 calculated fields, 9 parameters, 10 Hyper extracts) | Excel (13 sheets, live formulas) | SQLite (Star Schema, 35 queries) | Python (Scikit-Learn, XGBoost TreeSHAP, pytest)

Full code, SQL, Excel workbook, PDF executive report, and Tableau packaged workbook on GitHub: https://github.com/Codewizard1312/ClientMetrics

#DataAnalytics #Tableau #BusinessIntelligence #SQL #Python #MachineLearning #CustomerRetention #PortfolioProject

## 4. Resume-Ready Bullet Points
- Architected **ClientMetrics**, an end-to-end telecom churn BI platform (**Tableau 2026.2, Excel, SQLite, Python**) across 6,687 accounts, surfacing **$793K** annualized churn loss and **2,097** international plan upsell opportunities.
- Designed a normalized **SQLite star schema** and **35 analytical SQL queries** (CTEs, window functions, `NTILE`, `RANK`) reconciled to 100% accuracy against Python and a 13-sheet dynamic **Excel** workbook (`COUNTIFS`, `SUMIFS`, `INDEX/MATCH`).
- Built a leakage-free **5-model ML pipeline** (Logistic Regression, Decision Tree, Random Forest, Gradient Boosting, XGBoost) achieving **0.9554 Test ROC-AUC** (**0.9005** ablation without service calls) with out-of-fold scoring and exact **TreeSHAP** drivers.
- Developed a **12-dashboard Tableau workbook** (57 calculated fields including `FIXED`/`INCLUDE`/`EXCLUDE` LODs, 9 parameters, 10 `.hyper` extracts) and a **retention ROI simulator** modeling Conservative/Balanced/Aggressive scenarios (**69.6%** est. ROI).

## 5. Interview-Ready Walkthrough (60 Seconds)
"ClientMetrics extends the classic Databel churn case study into a production-style BI and data science platform. First, I audited the 6,687-row snapshot and fixed real quality quirks—standardizing casing, flagging 10 duplicate phone numbers and masking PII, and keeping 27 churned accounts with missing reasons as `'Not Recorded'`. Next, I built a star-schema SQLite DB with 35 window/CTE queries and a 13-sheet Excel workbook with live formulas, all reconciled cleanly. For prediction, I strictly excluded post-churn fields (`Churn Reason`/`Category`), trained 5 models with stratified 5-fold CV, generated out-of-fold probabilities so training rows aren't overfit, and hit 0.9554 hold-out ROC-AUC with Gradient Boosting—plus ran an ablation without `Customer Service Calls` (0.9005 AUC) to prove structural signal. I used exact XGBoost TreeSHAP for per-customer risk drivers, packaged 10 real `.hyper` extracts into a 12-dashboard Tableau 2026.2 `.twbx` with 57 calculated fields, and separated actual revenue from simulated retention ROI assumptions."