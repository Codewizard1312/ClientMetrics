<div align="center">

<img src="assets/logo.png" alt="ClientMetrics Logo" width="84" />

# ClientMetrics — Customer Retention & Telecom Intelligence

**Enterprise-grade BI, predictive churn modeling, SQL analytics, Excel financial modeling & retention ROI simulator built on the Databel telecom case study.**

![Tableau 2026.2](https://img.shields.io/badge/Tableau-2026.2-E97627?style=for-the-badge&logo=tableau)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python)
![SQLite](https://img.shields.io/badge/SQLite-Star_Schema-003B57?style=for-the-badge&logo=sqlite)
![Excel](https://img.shields.io/badge/Excel-13_Sheets-217346?style=for-the-badge&logo=microsoftexcel)
![Pytest](https://img.shields.io/badge/QA_Tests-8%2F8_Passed-10B981?style=for-the-badge)

</div>

![ClientMetrics Thumbnail](assets/linkedin_thumbnail.png)

---

## Executive Summary

**ClientMetrics** transforms the DataCamp *Analyzing Customer Churn in Tableau* (Databel) case study into an end-to-end decision-intelligence platform. Across **6,687 customer accounts**, it quantifies recurring revenue attrition, isolates root causes, predicts individual churn risk without data leakage, explains predictions via exact **TreeSHAP**, and simulates retention campaign ROI under explicit financial assumptions.

| Metric | Verified Value | Classification |
|---|---:|---|
| Total Customers | **6,687** | Actual (Databel snapshot) |
| Churned / Retained Customers | **1,796 / 4,891** | Actual |
| Baseline Churn / Retention Rate | **26.86% / 73.14%** | Actual |
| Active MRR (Retained) | **$141,406** | Actual |
| Churned Monthly Revenue | **$66,094** | Actual |
| Estimated Annualized Churn Loss | **$793,128** | Estimated (`Churned MRR × 12`) |
| Active High / Critical Risk Pool | **165 accounts** | Predicted (`OOF Prob ≥ 0.58`) |
| Expected Monthly Revenue at Risk | **$17,022.75** | Predicted (all active accounts) |
| Selected ML Model Hold-Out ROC-AUC | **0.9554** | Gradient Boosting (5-fold CV) |

---

## Analytical Previews

> *Visualizations below are Python/Matplotlib verified analytical renders built from the exact processed data, SQL layer, and ML artifacts. Native Tableau Desktop workbook files live in [`tableau/ClientMetrics.twb`](tableau/ClientMetrics.twb) and [`tableau/ClientMetrics.twbx`](tableau/ClientMetrics.twbx).*

### 01 Executive Command Center Overview
![Executive Command Center](screenshots/01_executive_command_center.png)

### 02–05 Churn Drivers, Geography, Demographics & Contracts
![Drivers Geography Contracts](screenshots/02_04_drivers_geography_contracts.png)

### 09 Predictive Churn Intelligence (5-Model Benchmark & Exact TreeSHAP)
![Predictive Churn ML](screenshots/09_predictive_churn_ml.png)

### 08–11 Customer Segmentation, Retention Simulator (SIMULATED) & Strategy
![Segmentation Simulator Strategy](screenshots/08_10_11_segments_simulator_strategy.png)

---

## Data Architecture (Star Schema)

```mermaid
flowchart LR
    RAW["Databel_Data.csv<br/>(6,687 rows × 29 cols)"] --> PREP["preprocessing.py<br/>Clean, Mask PII, Audit"]
    PREP --> ML["train_model.py<br/>5 Models + CV + TreeSHAP"]
    ML --> SEG["segmentation.py<br/>7 Segments + K-Means (k=4)"]
    SEG --> SIM["retention_simulator.py<br/>3 Scenarios + Sensitivity"]
    SIM --> DB[("clientmetrics.db<br/>Star Schema + 35 SQL")]
    SIM --> XL["ClientMetrics_Data.xlsx<br/>13 Sheets + Live Formulas"]
    SIM --> HYP["10 Real .hyper Extracts"]
    HYP --> TWB["ClientMetrics.twb / .twbx<br/>12 Dashboards • 57 Calcs • 9 Params"]
```

---

## Predictive Model Benchmark (Zero Data Leakage)

Excluded strictly from training: `Customer ID`, `Phone Number`, `Churn Label`, `Churn_Flag`, `Churn Category`, `Churn Reason`, and post-churn flags. All training probabilities exported to BI are **strictly out-of-fold (5-fold stratified CV)**.

| Model | CV ROC-AUC | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC | Test PR-AUC | Test Brier | Selected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **Gradient Boosting** | **0.9487** | 0.9088 | 0.8537 | 0.7967 | **0.8242** | **0.9554** | 0.9164 | **0.0672** | **Yes** |
| XGBoost | 0.9486 | 0.8901 | 0.7512 | 0.8830 | 0.8118 | 0.9540 | 0.9142 | 0.0831 | No |
| Random Forest | 0.9428 | 0.8797 | 0.7403 | 0.8496 | 0.7912 | 0.9444 | 0.8854 | 0.0900 | No |
| Logistic Regression | 0.9367 | 0.8685 | 0.7038 | 0.8802 | 0.7822 | 0.9421 | 0.8859 | 0.0986 | No |
| Decision Tree | 0.9227 | 0.8535 | 0.6840 | 0.8440 | 0.7556 | 0.9253 | 0.8652 | 0.1062 | No |

*Exact full table with Precision, Recall & PR-AUC: [`reports/model_evaluation.md`](reports/model_evaluation.md).*  
*Sensitivity Ablation (**without** `Customer Service Calls`): **Test ROC-AUC = `0.9005`**, confirming structural signal beyond the support-call cliff.*

---

## Retention Scenario Simulator (SIMULATED — Non-Causal)

Target pool: **165 active High/Critical risk customers** (`Prob ≥ 0.58`). Assumptions: `70%` gross margin, `$350` CAC, `$25` outreach cost/account, `12-month` discount horizon, `20%` non-churner discount leakage.

| Scenario | Targeted | Est. Retained | Rev Preserved (12m) | Campaign Cost | Net Benefit (12m) | ROI % | Break-Even Save Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Conservative | 82 | 12.3 | $7,120 | $3,000 | $1,984 | **66.1%** | 10.7% |
| **Balanced** | **132** | **29.0** | **$14,597** | **$6,025** | **$4,193** | **69.6%** | **14.3%** |
| Aggressive | 165 | 47.7 | $21,200 | $9,175 | $5,664 | **61.7%** | 18.6% |

---

## Key Verified Business Findings

1. **Support Call Cliff:** Customers with `0` service calls churn at **8.9%** (`n=4,056`), jumping to **31.3%–36.6%** (`1–2` calls), **87.5%** (`3` calls), **99.7%** (`4` calls), and **100.0%** (`5` calls).
2. **Contract Commitment Gap:** Month-to-Month accounts churn at **46.3%** (`1,579/3,411` — **87.9%** of all churners) vs **11.3%** (One-Year) and **2.8%** (Two-Year).
3. **Competitive Switching:** Competitor category drives **805 exits (44.8%)**, led by better offers (`303`) and better devices (`297`).
4. **International Bill-Shock Upsell Gap:** **2,097** customers place international calls *without* an International Plan.
5. **Geographic & Demographic Hotspots:** California (`CA`) stands out as a major churn hotspot; senior citizens (`65+`) churn at **38.5%** vs ~23–25% for younger age cohorts.

---

## 12 Tableau Dashboards (`1600 × 900` Fixed Canvas)

1. `01 Executive Command Center`  2. `02 Churn Intelligence`  3. `03 Customer Demographics`  4. `04 Geographic Intelligence`  
5. `05 Contract & Subscription`  6. `06 Revenue & Financial`  7. `07 Service Performance`  8. `08 Customer Segmentation`  
9. `09 Predictive Churn ML`  10. `10 Retention Simulator`  11. `11 Strategic Recommendations`  12. `12 Customer 360`

- **57 Calculated Fields** (`FIXED`, `INCLUDE`, `EXCLUDE` LODs, `RANK`, `RANK_PERCENTILE`, Pareto `RUNNING_SUM`, dynamic KPI selector, ROI & break-even formulas)
- **9 Interactive Parameters** (KPI selector, risk threshold, budget, discount %, targeting %, save rate %, CAC, contact cost, gross margin %)
- **10 Portable `.hyper` Extracts** packaged inside [`tableau/ClientMetrics.twbx`](tableau/ClientMetrics.twbx) (`529.1 KB`)

---

## Repository Structure

```text
ClientMetrics/
├── data/
│   ├── raw/Databel_Data.csv
│   ├── processed/              # Clean, predictions, enriched master, data quality log
│   ├── synthetic/              # Scenarios, sensitivity matrix, assumptions, recommendations
│   └── data_dictionary.csv     # 50 documented fields + provenance
├── excel/ClientMetrics_Data.xlsx   # 13 worksheets, live Excel formulas, tables, charts
├── sql/
│   ├── schema.sql              # Star schema DDL
│   ├── analytics_queries.sql   # 35 validated SQL queries (CTEs, windows, NTILE, RANK)
│   └── clientmetrics.db        # Populated SQLite 3 database
├── tableau/
│   ├── ClientMetrics.twb       # Tableau 2026.2 XML workbook
│   ├── ClientMetrics.twbx      # Packaged workbook w/ 10 real .hyper extracts
│   └── Data/Extracts/*.hyper
├── python/                     # Modular, reproducible ETL, ML, SQL, Excel & Tableau builders
├── notebooks/ClientMetrics_Analysis.ipynb  # Executed analytical notebook
├── models/                     # Trained models, metrics JSON, ROC, TreeSHAP, confusion matrix
├── tests/test_clientmetrics.py # 8 automated QA tests (all passing)
├── screenshots/                # Verified dark-navy analytics previews
├── assets/                     # logo.png + 1200x627 linkedin_thumbnail.png
├── reports/                    # executive_summary.pdf, model_evaluation.md, validation_report.md
├── requirements.txt
└── README.md
```

---

## Reproduce End-to-End

```bash
pip install -r requirements.txt
python python/preprocessing.py
python python/train_model.py
python python/evaluate_model.py
python python/segmentation.py
python python/retention_simulator.py
python python/build_sql_db.py
python python/build_excel_workbook.py
python python/build_tableau_hyper.py
python python/build_tableau_workbook.py
python python/generate_charts_and_assets.py
python python/build_executive_pdf.py
python python/build_notebook.py
pytest -v tests/test_clientmetrics.py
```

---

## Attribution, Limitations & Disclosures

- **Dataset Attribution:** Fictional **Databel** telecom dataset from DataCamp's educational case study (*Analyzing Customer Churn in Tableau*), used strictly for educational portfolio demonstration.
- **Snapshot Limitation:** Databel is a single-point-in-time snapshot; no fake historical calendar dates or YoY trends were fabricated.
- **Non-Causal Disclaimer:** Retention campaign ROI figures are simulated using synthetic benchmark assumptions and do not represent validated causal lift.
- **Tableau Desktop GUI & Tableau Public:** The `.twb`/`.twbx` passed full XML schema validation, `.hyper` extract creation, and ZIP integrity testing. Visual click-through inspection in Tableau Desktop GUI and publishing to Tableau Public require interactive user login/session.