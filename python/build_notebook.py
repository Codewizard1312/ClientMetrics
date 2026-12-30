"""Generate and genuinely execute notebooks/ClientMetrics_Analysis.ipynb (nbformat v4.5)."""
import io
import json
import base64
import contextlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import NOTEBOOKS_DIR

CELLS = [
    ("md", "# ClientMetrics — Customer Retention & Telecom Intelligence\n\nEnd-to-end reproducible analytics notebook covering data audit, EDA, segmentation, ML model comparison, exact TreeSHAP explainability, and simulated retention ROI.\n\n*Dataset: Databel fictional telecom case study (educational provenance).*"),
    ("code", """import json, sqlite3
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path('.').resolve()
if not (ROOT / 'data').exists():
    ROOT = ROOT.parent

df = pd.read_csv(ROOT / 'data/processed/customers_enriched.csv')
print(f"Loaded customers_enriched.csv: {df.shape[0]:,} rows x {df.shape[1]} columns")
print(f"Unique Customer IDs: {df['Customer ID'].nunique():,} | Null Churn Label: {df['Churn Label'].isna().sum()}")
print(f"Baseline Churn Rate: {df['Churn_Flag'].mean()*100:.2f}% ({df['Churn_Flag'].sum():,} churned / {df['Retained_Flag'].sum():,} retained)")"""),
    ("md", "## 1. Data Quality Audit & Financial Snapshot"),
    ("code", """dq = pd.read_csv(ROOT / 'data/processed/data_quality_issues.csv')
print(dq[['Issue_ID', 'Column', 'Issue_Type', 'Affected_Rows', 'Severity']].to_string(index=False))
print(f"\\nTotal Monthly Charge (All): ${df['Monthly Charge'].sum():,.2f}")
print(f"Active MRR (Retained):      ${df['Retained_Monthly_Revenue'].sum():,.2f}")
print(f"Churned Monthly Revenue:    ${df['Churned_Monthly_Revenue'].sum():,.2f}")
print(f"Est. Annualized Churn Loss: ${df['Annualized_Churn_Loss'].sum():,.2f}")"""),
    ("md", "## 2. Core Churn Drivers (Contract, Service Calls & Geography)"),
    ("code", """print("--- Contract Type ---")
print(df.groupby('Contract Type').agg(n=('Customer ID','count'), churn_pct=('Churn_Flag', lambda s: round(s.mean()*100,2)), annual_loss=('Annualized_Churn_Loss','sum')).to_string())
print("\\n--- Service Calls ---")
print(df.groupby('Customer Service Calls').agg(n=('Customer ID','count'), churn_pct=('Churn_Flag', lambda s: round(s.mean()*100,2))).to_string())
print("\\n--- Top 5 States by Churn Rate (n >= 50) ---")
st = df.groupby('State').agg(n=('Customer ID','count'), churn_pct=('Churn_Flag', lambda s: round(s.mean()*100,2))).query('n >= 50').sort_values('churn_pct', ascending=False)
print(st.head(5).to_string())"""),
    ("md", "## 3. ML Model Comparison & Exact TreeSHAP Feature Importance"),
    ("code", """comp = pd.read_csv(ROOT / 'models/model_comparison.csv')
print(comp[['Model','CV_ROC_AUC','Test_Accuracy','Test_Precision','Test_Recall','Test_F1','Test_ROC_AUC','Test_PR_AUC','Test_Brier','Is_Selected']].to_string(index=False))
fi = pd.read_csv(ROOT / 'models/feature_importance.csv')
print("\\n--- Top 10 TreeSHAP Features ---")
print(fi.head(10)[['Rank','Feature','Mean_Abs_SHAP','SHAP_Share_Pct']].to_string(index=False))
with open(ROOT / 'models/model_metadata.json') as f:
    meta = json.load(f)
print("\\nAblation (no Customer Service Calls) Test ROC-AUC:", meta['ablation_no_service_calls']['ROC_AUC'])"""),
    ("md", "## 4. Visual Diagnostic Summary"),
    ("code", """fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
ct = df.groupby('Contract Type')['Churn_Flag'].mean().reindex(['Month-to-Month','One Year','Two Year'])*100
axes[0].bar(ct.index, ct.values, color=['#EF4444','#F59E0B','#10B981'])
axes[0].set_title('Churn Rate by Contract Type (%)'); axes[0].set_ylabel('Churn %')
top_fi = fi.head(8).sort_values('Mean_Abs_SHAP')
axes[1].barh(top_fi['Feature'], top_fi['Mean_Abs_SHAP'], color='#38BDF8')
axes[1].set_title('Top 8 Global TreeSHAP Features')
plt.tight_layout(); plt.show()"""),
    ("md", "## 5. Retention Scenario ROI (SIMULATED — Synthetic Assumptions) & SQLite Check"),
    ("code", """scen = pd.read_csv(ROOT / 'data/synthetic/retention_scenarios.csv')
print(scen[['Scenario','Customers_Targeted','Expected_Customers_Retained','Total_Campaign_Expenditure','Net_Retention_Benefit_12m','Campaign_ROI_Pct','Break_Even_Success_Rate']].to_string(index=False))
conn = sqlite3.connect(ROOT / 'sql/clientmetrics.db')
res = conn.execute("SELECT COUNT(*), ROUND(SUM(monthly_charge),2) FROM fact_customer_revenue").fetchone()
conn.close()
print(f"\\nSQLite Reconciliation -> Rows: {res[0]:,}, Total Monthly Charge: ${res[1]:,.2f}")"""),
]


def build_and_execute():
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    ns = {}
    nb_cells = []
    exec_count = 1
    for ctype, src in CELLS:
        if ctype == "md":
            nb_cells.append({
                "cell_type": "markdown", "metadata": {},
                "source": [line + "\n" for line in src.splitlines()],
            })
        else:
            buf = io.StringIO()
            outputs = []
            plt.close("all")
            with contextlib.redirect_stdout(buf):
                exec(compile(src, f"<cell-{exec_count}>", "exec"), ns)
            out_text = buf.getvalue()
            if out_text:
                outputs.append({"name": "stdout", "output_type": "stream", "text": [l + "\n" for l in out_text.splitlines()]})
            for fnum in plt.get_fignums():
                fig = plt.figure(fnum)
                ibuf = io.BytesIO()
                fig.savefig(ibuf, format="png", dpi=110, bbox_inches="tight")
                b64 = base64.b64encode(ibuf.getvalue()).decode("ascii")
                outputs.append({"data": {"image/png": b64, "text/plain": ["<Figure>"]}, "execution_count": exec_count, "metadata": {}, "output_type": "execute_result"})
            plt.close("all")
            nb_cells.append({
                "cell_type": "code", "execution_count": exec_count, "metadata": {},
                "outputs": outputs, "source": [line + "\n" for line in src.splitlines()],
            })
            exec_count += 1

    nb = {
        "cells": nb_cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.14"},
        },
        "nbformat": 4, "nbformat_minor": 5,
    }
    out_nb = NOTEBOOKS_DIR / "ClientMetrics_Analysis.ipynb"
    out_nb.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"Saved executed Jupyter Notebook: {out_nb} ({len(nb_cells)} cells, {exec_count-1} executed code cells)")


if __name__ == "__main__":
    build_and_execute()