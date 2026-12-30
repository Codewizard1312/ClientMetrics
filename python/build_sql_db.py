"""Populate clientmetrics.db from processed CSVs and verify all SQL queries in analytics_queries.sql."""
import sqlite3
import pandas as pd
from config import ENRICHED_CSV, DATA_QUALITY_CSV, DATA_SYNTHETIC, MODELS_DIR, SQL_DIR, SQLITE_DB, SCHEMA_SQL, ANALYTICS_SQL

def build_database():
    SQL_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ENRICHED_CSV)
    dq = pd.read_csv(DATA_QUALITY_CSV)
    scen = pd.read_csv(DATA_SYNTHETIC / "retention_scenarios.csv")
    sens = pd.read_csv(DATA_SYNTHETIC / "sensitivity_matrix.csv")
    recs = pd.read_csv(DATA_SYNTHETIC / "strategic_recommendations.csv")
    assump = pd.read_csv(DATA_SYNTHETIC / "assumptions.csv")
    comp = pd.read_csv(MODELS_DIR / "model_comparison.csv")
    roc = pd.read_csv(MODELS_DIR / "roc_curves.csv")
    fi = pd.read_csv(MODELS_DIR / "feature_importance.csv")

    if SQLITE_DB.exists():
        SQLITE_DB.unlink()
    conn = sqlite3.connect(SQLITE_DB)
    conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))

    geo = df[["State","State_Name","Region","Latitude","Longitude"]].drop_duplicates().sort_values("State").reset_index(drop=True)
    geo["geo_key"] = geo.index + 1
    geo_map = dict(zip(geo["State"], geo["geo_key"]))
    geo[["geo_key","State","State_Name","Region","Latitude","Longitude"]].rename(
        columns={"State":"state_code","State_Name":"state_name","Region":"region","Latitude":"latitude","Longitude":"longitude"}
    ).to_sql("dim_geography", conn, if_exists="append", index=False)

    ct = df[["Contract Type","Payment Method","Group"]].drop_duplicates().sort_values(["Contract Type","Payment Method","Group"]).reset_index(drop=True)
    ct["contract_key"] = ct.index + 1
    ct_map = {(r["Contract Type"], r["Payment Method"], r["Group"]): r["contract_key"] for _, r in ct.iterrows()}
    ct[["contract_key","Contract Type","Payment Method","Group"]].rename(
        columns={"Contract Type":"contract_type","Payment Method":"payment_method","Group":"group_flag"}
    ).to_sql("dim_contract", conn, if_exists="append", index=False)

    sv = df[["Intl Plan","Intl Active","Unlimited Data Plan","Device Protection & Online Backup"]].drop_duplicates().reset_index(drop=True)
    sv["service_key"] = sv.index + 1
    sv_map = {(r["Intl Plan"], r["Intl Active"], r["Unlimited Data Plan"], r["Device Protection & Online Backup"]): r["service_key"] for _, r in sv.iterrows()}
    sv[["service_key","Intl Plan","Intl Active","Unlimited Data Plan","Device Protection & Online Backup"]].rename(
        columns={"Intl Plan":"intl_plan","Intl Active":"intl_active","Unlimited Data Plan":"unlimited_data_plan","Device Protection & Online Backup":"device_protection"}
    ).to_sql("dim_service", conn, if_exists="append", index=False)

    seg = df[["Customer_Segment","Recommended_Action"]].drop_duplicates().sort_values("Customer_Segment").reset_index(drop=True)
    seg["segment_key"] = seg.index + 1
    seg_map = dict(zip(seg["Customer_Segment"], seg["segment_key"]))
    seg[["segment_key","Customer_Segment","Recommended_Action"]].rename(
        columns={"Customer_Segment":"customer_segment","Recommended_Action":"recommended_action"}
    ).to_sql("dim_segment", conn, if_exists="append", index=False)

    pd.DataFrame({
        "customer_id": df["Customer ID"], "geo_key": df["State"].map(geo_map),
        "contract_key": [ct_map[(a,b,c)] for a,b,c in zip(df["Contract Type"], df["Payment Method"], df["Group"])],
        "service_key": [sv_map[(a,b,c,d)] for a,b,c,d in zip(df["Intl Plan"], df["Intl Active"], df["Unlimited Data Plan"], df["Device Protection & Online Backup"])],
        "segment_key": df["Customer_Segment"].map(seg_map),
        "phone_masked": df["Phone_Masked"], "duplicate_phone_flag": df["Duplicate_Phone_Flag"],
        "gender": df["Gender"], "age": df["Age"], "age_group": df["Age_Group"],
        "under_30": df["Under 30"], "senior": df["Senior"], "group_size": df["Number of Customers in Group"],
        "account_length_months": df["Account Length (in months)"], "tenure_group": df["Tenure_Group"],
        "value_segment": df["Value_Segment"], "kmeans_cluster": df["KMeans_Cluster"],
        "contract_risk_score": df["Contract_Risk_Score"],
    }).to_sql("dim_customer", conn, if_exists="append", index=False)

    pd.DataFrame({
        "customer_id": df["Customer ID"], "churn_label": df["Churn Label"],
        "churn_flag": df["Churn_Flag"], "retained_flag": df["Retained_Flag"],
        "churn_category": df["Churn Category"], "churn_reason": df["Churn Reason"],
        "churn_reason_missing_flag": df["Churn_Reason_Missing_Flag"],
        "customer_service_calls": df["Customer Service Calls"], "service_call_segment": df["Service_Call_Segment"],
        "local_calls": df["Local Calls"], "local_mins": df["Local Mins"],
        "intl_calls": df["Intl Calls"], "intl_mins": df["Intl Mins"],
        "avg_monthly_gb": df["Avg Monthly GB Download"], "data_usage_tier": df["Data_Usage_Tier"],
        "intl_active_no_plan": df["Intl_Active_No_Plan"],
    }).to_sql("fact_customer_churn", conn, if_exists="append", index=False)

    pd.DataFrame({
        "customer_id": df["Customer ID"], "monthly_charge": df["Monthly Charge"],
        "total_charges": df["Total Charges"], "extra_data_charges": df["Extra Data Charges"],
        "extra_intl_charges": df["Extra International Charges"], "extra_charges_total": df["Extra_Charges_Total"],
        "annualized_charge": df["Annualized_Charge"], "churned_monthly_revenue": df["Churned_Monthly_Revenue"],
        "retained_monthly_revenue": df["Retained_Monthly_Revenue"], "annualized_churn_loss": df["Annualized_Churn_Loss"],
        "est_gross_margin_monthly": df["Estimated_Gross_Margin_Monthly"], "est_clv": df["Estimated_CLV"],
        "charge_per_gb": df["Charge_Per_GB"], "revenue_contribution_pct": df["Revenue_Contribution_Pct"],
    }).to_sql("fact_customer_revenue", conn, if_exists="append", index=False)

    pd.DataFrame({
        "customer_id": df["Customer ID"], "split_set": df["Split_Set"], "actual_churn": df["Churn_Flag"],
        "churn_probability": df["Churn_Probability"], "predicted_churn_opt": df["Predicted_Churn_Opt"],
        "risk_segment": df["Risk_Segment"], "top_risk_drivers": df["Top_Risk_Drivers"],
        "expected_monthly_rev_at_risk": df["Expected_Monthly_Rev_at_Risk"],
        "expected_annual_rev_at_risk": df["Expected_Annual_Rev_at_Risk"],
    }).to_sql("fact_churn_predictions", conn, if_exists="append", index=False)

    scen.rename(columns={
        "Scenario":"scenario","Data_Type":"data_type","Targeting_Pct":"targeting_pct","Discount_Pct":"discount_pct",
        "Assumed_Success_Rate":"assumed_success_rate","Budget_Cap":"budget_cap","CAC_Assumption":"cac_assumption",
        "Contact_Cost_Per_Customer":"contact_cost_per_customer","Gross_Margin_Assumption":"gross_margin_assumption",
        "Eligible_High_Risk_Pool":"eligible_high_risk_pool","Customers_Targeted":"customers_targeted",
        "Avg_Monthly_Charge_Targeted":"avg_monthly_charge_targeted","Avg_Churn_Probability_Targeted":"avg_churn_probability_targeted",
        "Expected_Would_Churn":"expected_would_churn","Expected_Customers_Retained":"expected_customers_retained",
        "Estimated_Revenue_Preserved_12m":"est_revenue_preserved_12m","Outreach_Cost":"outreach_cost",
        "Discount_Cost_12m":"discount_cost_12m","Total_Campaign_Expenditure":"total_campaign_expenditure",
        "Incremental_Gross_Profit_12m":"incremental_gross_profit_12m","Net_Retention_Benefit_12m":"net_retention_benefit_12m",
        "Avoided_CAC_Replacement_Value":"avoided_cac_value","Campaign_ROI_Pct":"campaign_roi_pct",
        "Break_Even_Success_Rate":"break_even_success_rate","Within_Budget":"within_budget",
    }).to_sql("fact_retention_scenarios", conn, if_exists="append", index=False)

    recs.columns = ["rec_id","initiative","department","horizon","analytical_finding","priority","impact_score_10","effort_score_10","action_plan","strategic_outcome"]
    recs.to_sql("fact_strategic_recommendations", conn, if_exists="append", index=False)
    comp.columns = ["model","cv_roc_auc","test_accuracy","test_precision","test_recall","test_f1","test_roc_auc","test_pr_auc","test_brier","best_params","is_selected"]
    comp.to_sql("meta_model_comparison", conn, if_exists="append", index=False)
    roc.columns = ["model","fpr","tpr","roc_auc"]
    roc.to_sql("meta_roc_curves", conn, if_exists="append", index=False)
    fi[["Rank","Feature","Mean_Abs_SHAP","SHAP_Share_Pct","Mean_Signed_SHAP_Churned","Mean_Signed_SHAP_Retained"]].rename(
        columns={"Rank":"rank","Feature":"feature","Mean_Abs_SHAP":"mean_abs_shap","SHAP_Share_Pct":"shap_share_pct",
                 "Mean_Signed_SHAP_Churned":"mean_signed_shap_churned","Mean_Signed_SHAP_Retained":"mean_signed_shap_retained"}
    ).to_sql("meta_feature_importance", conn, if_exists="append", index=False)
    sens.columns = ["discount_pct","success_rate","net_benefit_12m","campaign_roi_pct","total_cost","revenue_preserved_12m"]
    sens.to_sql("meta_sensitivity_matrix", conn, if_exists="append", index=False)
    dq.columns = ["issue_id","column_name","issue_type","affected_rows","severity","action_taken"]
    dq.to_sql("meta_data_quality", conn, if_exists="append", index=False)
    assump.columns = ["parameter","display_value","numeric_value","classification","rationale_and_notes"]
    assump.to_sql("meta_assumptions", conn, if_exists="append", index=False)

    queries_text = ANALYTICS_SQL.read_text(encoding="utf-8")
    blocks = [b.strip() for b in queries_text.split(";") if ("SELECT" in b.upper() or "WITH" in b.upper())]
    print(f"Validating {len(blocks)} SQL queries...")
    for idx, q in enumerate(blocks, 1):
        res = conn.execute(q).fetchall()
        assert len(res) > 0, f"Query Q{idx:02d} returned 0 rows!"
    print(f"ALL {len(blocks)} SQL queries passed with non-empty results.")
    conn.close()
    print(f"Saved: {SQLITE_DB}")

if __name__ == "__main__":
    build_database()