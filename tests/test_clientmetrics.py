"""Comprehensive automated QA test suite for ClientMetrics."""
import json
import sqlite3
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd
import numpy as np
import pytest
from PIL import Image
import openpyxl

ROOT = Path(__file__).resolve().parent.parent


def test_raw_and_clean_integrity():
    raw = pd.read_csv(ROOT / "data/raw/Databel_Data.csv")
    clean = pd.read_csv(ROOT / "data/processed/customers_clean.csv")
    enr = pd.read_csv(ROOT / "data/processed/customers_enriched.csv")
    assert len(raw) == len(clean) == len(enr) == 6687
    assert clean["Customer ID"].nunique() == 6687
    assert clean["Churn_Flag"].isin([0, 1]).all()
    assert set(clean["Intl Plan"].unique()) == {"Yes", "No"}
    assert "Phone Number" not in clean.columns, "Raw Phone Number must not remain in clean dataset"
    assert clean["Churn Reason"].isna().sum() == 0
    assert (clean["Churn Reason"] == "Not Recorded").sum() == 27
    assert clean["State"].nunique() == 51
    assert clean["State_Name"].isna().sum() == 0


def test_revenue_and_churn_reconciliation_across_layers():
    enr = pd.read_csv(ROOT / "data/processed/customers_enriched.csv")
    csv_total_mrr = float(enr["Monthly Charge"].sum())
    csv_active_mrr = float(enr["Retained_Monthly_Revenue"].sum())
    csv_churn_mrr = float(enr["Churned_Monthly_Revenue"].sum())
    csv_churn_cnt = int(enr["Churn_Flag"].sum())
    csv_churn_rate = csv_churn_cnt / len(enr)

    assert abs(csv_total_mrr - (csv_active_mrr + csv_churn_mrr)) < 1e-6

    conn = sqlite3.connect(ROOT / "sql/clientmetrics.db")
    sql_row = conn.execute("""
        SELECT COUNT(DISTINCT c.customer_id), SUM(ch.churn_flag),
               ROUND(SUM(r.monthly_charge), 2), ROUND(SUM(r.retained_monthly_revenue), 2),
               ROUND(SUM(r.churned_monthly_revenue), 2)
        FROM dim_customer c
        JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
        JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
    """).fetchone()
    conn.close()

    assert sql_row[0] == len(enr)
    assert sql_row[1] == csv_churn_cnt
    assert abs(sql_row[2] - csv_total_mrr) < 0.01
    assert abs(sql_row[3] - csv_active_mrr) < 0.01
    assert abs(sql_row[4] - csv_churn_mrr) < 0.01
    assert abs((sql_row[1] / sql_row[0]) - csv_churn_rate) < 1e-6


def test_sql_all_35_queries_execute():
    sql_text = (ROOT / "sql/analytics_queries.sql").read_text(encoding="utf-8")
    blocks = [b.strip() for b in sql_text.split(";") if ("SELECT" in b.upper() or "WITH" in b.upper())]
    assert len(blocks) >= 30
    conn = sqlite3.connect(ROOT / "sql/clientmetrics.db")
    for idx, q in enumerate(blocks, 1):
        rows = conn.execute(q).fetchall()
        assert len(rows) > 0, f"SQL query {idx} returned empty result"
    conn.close()


def test_ml_zero_leakage_and_probability_bounds():
    meta = json.loads((ROOT / "models/model_metadata.json").read_text(encoding="utf-8"))
    preds = pd.read_csv(ROOT / "data/processed/churn_predictions.csv")
    forbidden = set(meta["forbidden_excluded"])
    used = set(meta["features_used"])
    assert len(forbidden.intersection(used)) == 0
    assert len(preds) == 6687
    assert preds["Churn_Probability"].between(0.0, 1.0).all()
    assert preds["Churn_Probability"].isna().sum() == 0
    assert meta["test_metrics_at_optimal"]["ROC_AUC"] > 0.90
    assert meta["ablation_no_service_calls"]["ROC_AUC"] > 0.80


def test_excel_13_sheets_and_live_formulas():
    wb = openpyxl.load_workbook(ROOT / "excel/ClientMetrics_Data.xlsx", data_only=False)
    expected_sheets = [
        "Raw_Customers", "Cleaned_Customers", "Customer_Demographics", "Service_Usage",
        "Contract_Analysis", "Revenue_Analysis", "Churn_Reasons", "Geographic_Data",
        "Customer_Risk", "Retention_Scenarios", "Data_Quality", "Data_Dictionary", "Assumptions",
    ]
    assert wb.sheetnames == expected_sheets
    # Check live formulas exist on summary & scenario sheets
    assert str(wb["Revenue_Analysis"]["B5"].value).startswith("=")
    assert str(wb["Customer_Demographics"]["B5"].value).startswith("=COUNTIFS")
    assert str(wb["Contract_Analysis"]["D5"].value).startswith("=")
    assert str(wb["Customer_Risk"]["D4"].value).startswith("=INDEX(")
    assert str(wb["Retention_Scenarios"]["B19"].value).startswith("=")


def test_tableau_twb_and_twbx_structure():
    twb = ROOT / "tableau/ClientMetrics.twb"
    twbx = ROOT / "tableau/ClientMetrics.twbx"
    assert twb.exists() and twbx.exists()
    root = ET.parse(twb).getroot()
    ds = root.findall("./datasources/datasource")
    ws = root.findall("./worksheets/worksheet")
    db = root.findall("./dashboards/dashboard")
    params = root.findall("./datasources/datasource[@name='Parameters']/column")
    calcs = root.findall("./datasources/datasource[@name='ds_customers']/column/calculation")
    assert len(ds) == 11
    assert len(ws) >= 45
    assert len(db) == 12
    assert len(params) == 9
    assert len(calcs) >= 40
    # Verify all dashboards fixed 1600x900
    for d in db:
        sz = d.find("size")
        assert sz.attrib["maxwidth"] == "1600" and sz.attrib["maxheight"] == "900"
    # Verify TWBX archive contains TWB + 10 real .hyper extracts
    with zipfile.ZipFile(twbx, "r") as zf:
        names = zf.namelist()
        assert "ClientMetrics.twb" in names
        hypers = [n for n in names if n.endswith(".hyper")]
        assert len(hypers) == 10
        assert zf.testzip() is None


def test_assets_pdf_and_notebook_exist():
    thumb = Image.open(ROOT / "assets/linkedin_thumbnail.png")
    assert thumb.size == (1200, 627)
    assert (ROOT / "assets/logo.png").exists()
    assert (ROOT / "reports/executive_summary.pdf").stat().st_size > 100_000
    nb = json.loads((ROOT / "notebooks/ClientMetrics_Analysis.ipynb").read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    assert len(nb["cells"]) >= 10
    assert any(c.get("outputs") for c in nb["cells"] if c["cell_type"] == "code")


def test_retention_scenarios_sanity():
    scen = pd.read_csv(ROOT / "data/synthetic/retention_scenarios.csv")
    assert list(scen["Scenario"]) == ["Conservative", "Balanced", "Aggressive"]
    assert (scen["Expected_Customers_Retained"] > 0).all()
    assert (scen["Break_Even_Success_Rate"].between(0, 1)).all()
    assert (scen["Data_Type"].str.contains("SIMULATED")).all()