# ClientMetrics — Predictive Churn Model Evaluation Report

## 1. Modeling Overview & Leakage Controls

- **Selected Production Model:** `Gradient Boosting`
- **Calibration:** None (raw better Brier) (Raw Brier: `0.0672`, Calibrated Brier: `0.0676`)
- **Split:** Stratified 80/20 (`5,349` train / `1,338` hold-out test)
- **Class Balance:** Train `26.86%`, Test `26.83%`
- **Optimal F1 Risk Threshold:** `0.58` (configurable in Tableau & Simulator)
- **Explainability:** Exact TreeSHAP via XGBoost native pred_contribs=True (standalone shap package not installed offline on Python 3.14)

### Excluded Leakage Fields
`Churn Category`, `Churn Label`, `Churn Reason`, `Churn_Flag`, `Churn_Reason_Missing_Flag`, `Customer ID`, `Phone Number`, `Phone_Masked`, `Retained_Flag`

## 2. 5-Model Cross-Validation & Hold-Out Comparison

| Model | CV_ROC_AUC | Test_Accuracy | Test_Precision | Test_Recall | Test_F1 | Test_ROC_AUC | Test_PR_AUC | Test_Brier | Is_Selected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gradient Boosting | 0.9487 | 0.9088 | 0.8537 | 0.7967 | 0.8242 | 0.9554 | 0.9164 | 0.0672 | Yes |
| XGBoost | 0.9486 | 0.8901 | 0.7512 | 0.883 | 0.8118 | 0.954 | 0.9142 | 0.0831 | No |
| Random Forest | 0.9428 | 0.8797 | 0.7403 | 0.8496 | 0.7912 | 0.9444 | 0.8854 | 0.09 | No |
| Logistic Regression | 0.9367 | 0.8685 | 0.7038 | 0.8802 | 0.7822 | 0.9421 | 0.8859 | 0.0986 | No |
| Decision Tree | 0.9227 | 0.8535 | 0.684 | 0.844 | 0.7556 | 0.9253 | 0.8652 | 0.1062 | No |

## 3. Final Selected Model Hold-Out Metrics

| Metric | At Threshold 0.50 | At Optimal (0.58) |
| --- | --- | --- |
| Accuracy | 0.9088 | 0.9141 |
| Precision | 0.8537 | 0.8885 |
| Recall | 0.7967 | 0.7772 |
| F1_Score | 0.8242 | 0.8291 |
| ROC_AUC | 0.9554 | 0.9554 |
| PR_AUC | 0.9164 | 0.9164 |
| Brier_Score | 0.0672 | 0.0672 |

## 4. Confusion Matrix (Hold-Out Test Set)

| Threshold_Label | Actual | Predicted | Outcome | Count |
| --- | --- | --- | --- | --- |
| Default (0.50) | Retained (0) | Retained (0) | True Negative | 930 |
| Default (0.50) | Retained (0) | Churned (1) | False Positive | 49 |
| Default (0.50) | Churned (1) | Retained (0) | False Negative | 73 |
| Default (0.50) | Churned (1) | Churned (1) | True Positive | 286 |
| Optimal F1 (0.58) | Retained (0) | Retained (0) | True Negative | 944 |
| Optimal F1 (0.58) | Retained (0) | Churned (1) | False Positive | 35 |
| Optimal F1 (0.58) | Churned (1) | Retained (0) | False Negative | 80 |
| Optimal F1 (0.58) | Churned (1) | Churned (1) | True Positive | 279 |

## 5. Sensitivity Ablation (Without Customer Service Calls)

Because `Customer Service Calls` has a sharp churn cliff (87.5% at 3, 99.7% at 4, 100% at 5), an ablation XGBoost model without it verifies structural predictive signal:

- **Test ROC-AUC (no support calls):** `0.9005`
- **Test PR-AUC (no support calls):** `0.7894`
- **Test F1-Score (no support calls):** `0.7107`
- **Test Accuracy (no support calls):** `0.8169`

## 6. Top 12 Global Feature Importance (Exact TreeSHAP)

| Rank | Feature | Mean_Abs_SHAP | SHAP_Share_Pct | Mean_Signed_SHAP_Churned | Mean_Signed_SHAP_Retained |
| --- | --- | --- | --- | --- | --- |
| 1 | Customer Service Calls | 1.31609 | 0.24076 | 1.83556 | -0.83752 |
| 2 | Contract Type | 0.92865 | 0.16988 | 0.3872 | -0.57221 |
| 3 | Extra International Charges | 0.60747 | 0.11113 | 0.11655 | -0.29397 |
| 4 | Number of Customers in Group | 0.39562 | 0.07237 | 0.09843 | -0.20876 |
| 5 | Monthly Charge | 0.33508 | 0.0613 | 0.08626 | -0.12105 |
| 6 | Payment Method | 0.2931 | 0.05362 | 0.06477 | -0.09913 |
| 7 | Account Length (in months) | 0.22332 | 0.04085 | 0.0815 | -0.15505 |
| 8 | Intl Calls | 0.19933 | 0.03646 | 0.07906 | 0.01601 |
| 9 | Avg Monthly GB Download | 0.18545 | 0.03393 | 0.04715 | -0.09958 |
| 10 | Local Calls | 0.15836 | 0.02897 | 0.04779 | -0.08273 |
| 11 | Region | 0.15775 | 0.02886 | -0.00332 | -0.0161 |
| 12 | Age | 0.14853 | 0.02717 | 0.05138 | -0.0358 |

## 7. Out-of-Sample Scoring Summary (Active Customers)

- **Active High / Critical Risk Customers:** `165`
- **Expected Monthly Revenue at Risk:** `$17,022.75`
- **Expected Annualized Revenue at Risk:** `$204,273.00`

> Training-set scores exported to BI are strictly out-of-fold (5-fold CV) to prevent overfitting bias. Correlation/feature importance does not prove causation.
