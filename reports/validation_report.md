# ClientMetrics — Automated Quality Assurance & Validation Report

**Date:** 2026-12-30  
**Test Runner:** `pytest -v tests/test_clientmetrics.py` → **8 passed / 0 failed**

## Automated Verification Summary

| Check | Status | Verified Result |
|---|---|---|
| Raw & Clean Dataset Integrity | PASS | 6,687 rows preserved across raw/clean/enriched; 6,687 unique Customer IDs; 0 nulls in `Churn Label` |
| PII Hygiene & Duplicate Flagging | PASS | Raw `Phone Number` removed from analytical tables; 20 rows (10 dup phones) flagged & masked `XXX-last4` |
| Missing Churn Reasons Handling | PASS | 27 churned accounts missing category/reason preserved as `'Not Recorded'` (never dropped) |
| Casing Standardization | PASS | `Intl Plan` standardized from `yes`/`no` to `Yes`/`No` |
| Geographic Validation | PASS | 51/51 unique US state + DC codes mapped cleanly (0 unmatched) |
| CSV ↔ SQLite Revenue & Churn Reconciliation | PASS | Exact match: 6,687 customers, 1,796 churned (26.86%), `$207,500` total MRR, `$141,406` active MRR, `$66,094` churned MRR |
| SQL Analytics Layer | PASS | All **35 / 35** analytical SQL queries executed with non-empty results |
| ML Leakage Prevention & Bounds | PASS | 0 overlap between forbidden/post-churn columns & model features; all 6,687 probabilities in `[0, 1]`; OOF scoring used for train set |
| ML Performance Verification | PASS | Gradient Boosting selected: Hold-Out ROC-AUC = `0.9554`, F1 = `0.8291` (@ thr `0.58`), Brier = `0.0672`; Ablation (no support calls) AUC = `0.9005` |
| Excel Workbook Structure & Formulas | PASS | 13/13 requested worksheets present; live `COUNTIFS`, `SUMIFS`, `AVERAGEIFS`, `INDEX/MATCH`, `IF`, `RANK` formulas verified |
| Tableau `.hyper` Extracts | PASS | 10/10 genuine `.hyper` extracts built via `tableauhyperapi 0.0.27579` |
| Tableau `.twb` & `.twbx` Packaging | PASS | Valid XML; 11 datasources, 60 worksheets, 12 fixed 1600×900 dashboards, 57 calculated fields, 9 parameters; `.twbx` ZIP integrity verified (`testzip() is None`, 529.1 KB) |
| Assets, PDF & Executed Notebook | PASS | `linkedin_thumbnail.png` exact `1200×627`; `logo.png` present; `executive_summary.pdf` (530.5 KB, 8 pages); `.ipynb` nbformat v4 executed with outputs |

## Transparent Manual Verification Notes & Known Disclosures

1. **Tableau Desktop GUI Rendering & Visual QA:** `tableau.exe` (Tableau Desktop 2026.2) is installed locally and launched during testing, but automated headless screenshot capture and interactive click-through validation inside Tableau's GUI were not completed in this non-interactive session. **Please open `tableau/ClientMetrics.twbx` in Tableau Desktop 2026.2 to visually inspect all 12 dashboards, verify layout spacing, test navigation buttons, and adjust any shelf pill formatting if desired.**
2. **Tableau Public Deployment:** Publishing to Tableau Public requires interactive account sign-in/SSO inside Tableau Desktop (`Server → Tableau Public → Save to Tableau Public`). No live Tableau Public URL is claimed until manually published.
3. **Excel Formula Recalculation:** Microsoft Excel COM automation returned `E_ACCESSDENIED` inside the sandbox, and LibreOffice is not installed. Formula syntax and references were verified programmatically via `openpyxl`; open `excel/ClientMetrics_Data.xlsx` in Excel to trigger live recalculation and save cached values.
4. **TreeSHAP Library Note:** The standalone `shap` Python package was unavailable offline on Python 3.14; exact **TreeSHAP** values were computed natively via XGBoost 3.3.0 `booster.predict(dmatrix, pred_contribs=True)` (mathematically identical algorithm to `shap.TreeExplainer`).
5. **Non-Causal Simulation Disclaimer:** Retention campaign ROI numbers (`Conservative` 66.1%, `Balanced` 69.6%, `Aggressive` 61.7%) are **SIMULATED** under synthetic assumptions — run randomized A/B holdouts before scaling budgets.
6. **Dataset Provenance:** Databel is a fictional telecom case study dataset created by DataCamp for educational analytics. Raw dataset is included strictly for educational portfolio demonstration.