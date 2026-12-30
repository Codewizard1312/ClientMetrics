"""Generate model evaluation Markdown report directly from verified artifacts."""
import json
import pandas as pd
from config import MODELS_DIR, REPORTS_DIR


def df_to_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |",
             "| " + " | ".join("---" for _ in cols) + " |"]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(row[c]) for c in cols) + " |")
    return "\n".join(lines)


def generate_model_evaluation_report():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODELS_DIR / "model_metadata.json", encoding="utf-8") as f:
        meta = json.load(f)
    comp = pd.read_csv(MODELS_DIR / "model_comparison.csv")
    fi = pd.read_csv(MODELS_DIR / "feature_importance.csv")
    cm = pd.read_csv(MODELS_DIR / "confusion_matrix.csv")

    md = [
        "# ClientMetrics — Predictive Churn Model Evaluation Report\n",
        "## 1. Modeling Overview & Leakage Controls\n",
        f"- **Selected Production Model:** `{meta['selected_model']}`",
        f"- **Calibration:** {meta['calibration_applied']} (Raw Brier: `{meta['raw_test_brier']}`, Calibrated Brier: `{meta['calibrated_test_brier']}`)",
        f"- **Split:** Stratified 80/20 (`{meta['train_rows']:,}` train / `{meta['test_rows']:,}` hold-out test)",
        f"- **Class Balance:** Train `{meta['positive_class_rate_train']*100:.2f}%`, Test `{meta['positive_class_rate_test']*100:.2f}%`",
        f"- **Optimal F1 Risk Threshold:** `{meta['optimal_f1_threshold']}` (configurable in Tableau & Simulator)",
        f"- **Explainability:** {meta['shap_method']}\n",
        "### Excluded Leakage Fields",
        ", ".join(f"`{c}`" for c in meta["forbidden_excluded"]) + "\n",
        "## 2. 5-Model Cross-Validation & Hold-Out Comparison\n",
        df_to_md(comp[["Model", "CV_ROC_AUC", "Test_Accuracy", "Test_Precision", "Test_Recall", "Test_F1", "Test_ROC_AUC", "Test_PR_AUC", "Test_Brier", "Is_Selected"]]) + "\n",
        "## 3. Final Selected Model Hold-Out Metrics\n",
        df_to_md(pd.DataFrame([
            {"Metric": k, "At Threshold 0.50": meta["test_metrics_at_0_50"][k], f"At Optimal ({meta['optimal_f1_threshold']})": meta["test_metrics_at_optimal"][k]}
            for k in meta["test_metrics_at_0_50"]
        ])) + "\n",
        "## 4. Confusion Matrix (Hold-Out Test Set)\n",
        df_to_md(cm) + "\n",
        "## 5. Sensitivity Ablation (Without Customer Service Calls)\n",
        "Because `Customer Service Calls` has a sharp churn cliff (87.5% at 3, 99.7% at 4, 100% at 5), an ablation XGBoost model without it verifies structural predictive signal:\n",
        f"- **Test ROC-AUC (no support calls):** `{meta['ablation_no_service_calls']['ROC_AUC']}`",
        f"- **Test PR-AUC (no support calls):** `{meta['ablation_no_service_calls']['PR_AUC']}`",
        f"- **Test F1-Score (no support calls):** `{meta['ablation_no_service_calls']['F1_Score']}`",
        f"- **Test Accuracy (no support calls):** `{meta['ablation_no_service_calls']['Accuracy']}`\n",
        "## 6. Top 12 Global Feature Importance (Exact TreeSHAP)\n",
        df_to_md(fi.head(12)[["Rank", "Feature", "Mean_Abs_SHAP", "SHAP_Share_Pct", "Mean_Signed_SHAP_Churned", "Mean_Signed_SHAP_Retained"]]) + "\n",
        "## 7. Out-of-Sample Scoring Summary (Active Customers)\n",
        f"- **Active High / Critical Risk Customers:** `{meta['active_high_risk_count']:,}`",
        f"- **Expected Monthly Revenue at Risk:** `${meta['active_rev_at_risk_monthly']:,.2f}`",
        f"- **Expected Annualized Revenue at Risk:** `${meta['active_rev_at_risk_annual']:,.2f}`\n",
        "> Training-set scores exported to BI are strictly out-of-fold (5-fold CV) to prevent overfitting bias. Correlation/feature importance does not prove causation.\n",
    ]
    out_path = REPORTS_DIR / "model_evaluation.md"
    out_path.write_text("\n".join(md), encoding="utf-8")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    generate_model_evaluation_report()