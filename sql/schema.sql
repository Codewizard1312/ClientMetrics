-- ClientMetrics Enterprise Customer Retention & Telecom Intelligence
-- Star Schema Relational Database (SQLite 3)
-- Note: Databel is a single-point-in-time snapshot; no calendar dim_date is fabricated.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_churn_predictions;
DROP TABLE IF EXISTS fact_customer_revenue;
DROP TABLE IF EXISTS fact_customer_churn;
DROP TABLE IF EXISTS fact_retention_scenarios;
DROP TABLE IF EXISTS fact_strategic_recommendations;
DROP TABLE IF EXISTS meta_model_comparison;
DROP TABLE IF EXISTS meta_roc_curves;
DROP TABLE IF EXISTS meta_feature_importance;
DROP TABLE IF EXISTS meta_sensitivity_matrix;
DROP TABLE IF EXISTS meta_data_quality;
DROP TABLE IF EXISTS meta_assumptions;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_geography;
DROP TABLE IF EXISTS dim_contract;
DROP TABLE IF EXISTS dim_service;
DROP TABLE IF EXISTS dim_segment;

CREATE TABLE dim_geography (
    geo_key INTEGER PRIMARY KEY, state_code TEXT NOT NULL UNIQUE, state_name TEXT NOT NULL,
    region TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL
);
CREATE TABLE dim_contract (
    contract_key INTEGER PRIMARY KEY, contract_type TEXT NOT NULL, payment_method TEXT NOT NULL,
    group_flag TEXT NOT NULL, UNIQUE(contract_type, payment_method, group_flag)
);
CREATE TABLE dim_service (
    service_key INTEGER PRIMARY KEY, intl_plan TEXT NOT NULL, intl_active TEXT NOT NULL,
    unlimited_data_plan TEXT NOT NULL, device_protection TEXT NOT NULL,
    UNIQUE(intl_plan, intl_active, unlimited_data_plan, device_protection)
);
CREATE TABLE dim_segment (
    segment_key INTEGER PRIMARY KEY, customer_segment TEXT NOT NULL UNIQUE, recommended_action TEXT NOT NULL
);
CREATE TABLE dim_customer (
    customer_id TEXT PRIMARY KEY, geo_key INTEGER NOT NULL, contract_key INTEGER NOT NULL,
    service_key INTEGER NOT NULL, segment_key INTEGER NOT NULL, phone_masked TEXT NOT NULL,
    duplicate_phone_flag TEXT NOT NULL, gender TEXT NOT NULL, age INTEGER NOT NULL,
    age_group TEXT NOT NULL, under_30 TEXT NOT NULL, senior TEXT NOT NULL, group_size INTEGER NOT NULL,
    account_length_months INTEGER NOT NULL, tenure_group TEXT NOT NULL, value_segment TEXT NOT NULL,
    kmeans_cluster TEXT NOT NULL, contract_risk_score INTEGER NOT NULL,
    FOREIGN KEY (geo_key) REFERENCES dim_geography(geo_key),
    FOREIGN KEY (contract_key) REFERENCES dim_contract(contract_key),
    FOREIGN KEY (service_key) REFERENCES dim_service(service_key),
    FOREIGN KEY (segment_key) REFERENCES dim_segment(segment_key)
);
CREATE TABLE fact_customer_churn (
    customer_id TEXT PRIMARY KEY, churn_label TEXT NOT NULL,
    churn_flag INTEGER NOT NULL CHECK (churn_flag IN (0, 1)),
    retained_flag INTEGER NOT NULL CHECK (retained_flag IN (0, 1)),
    churn_category TEXT NOT NULL, churn_reason TEXT NOT NULL, churn_reason_missing_flag TEXT NOT NULL,
    customer_service_calls INTEGER NOT NULL, service_call_segment TEXT NOT NULL,
    local_calls INTEGER NOT NULL, local_mins REAL NOT NULL, intl_calls REAL NOT NULL, intl_mins REAL NOT NULL,
    avg_monthly_gb INTEGER NOT NULL, data_usage_tier TEXT NOT NULL, intl_active_no_plan TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id)
);
CREATE TABLE fact_customer_revenue (
    customer_id TEXT PRIMARY KEY, monthly_charge REAL NOT NULL, total_charges REAL NOT NULL,
    extra_data_charges REAL NOT NULL, extra_intl_charges REAL NOT NULL, extra_charges_total REAL NOT NULL,
    annualized_charge REAL NOT NULL, churned_monthly_revenue REAL NOT NULL, retained_monthly_revenue REAL NOT NULL,
    annualized_churn_loss REAL NOT NULL, est_gross_margin_monthly REAL NOT NULL, est_clv REAL NOT NULL,
    charge_per_gb REAL NOT NULL, revenue_contribution_pct REAL NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id)
);
CREATE TABLE fact_churn_predictions (
    customer_id TEXT PRIMARY KEY, split_set TEXT NOT NULL, actual_churn INTEGER NOT NULL,
    churn_probability REAL NOT NULL CHECK (churn_probability >= 0.0 AND churn_probability <= 1.0),
    predicted_churn_opt INTEGER NOT NULL CHECK (predicted_churn_opt IN (0, 1)),
    risk_segment TEXT NOT NULL, top_risk_drivers TEXT NOT NULL,
    expected_monthly_rev_at_risk REAL NOT NULL, expected_annual_rev_at_risk REAL NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id)
);
CREATE TABLE fact_retention_scenarios (
    scenario TEXT PRIMARY KEY, data_type TEXT NOT NULL, targeting_pct REAL NOT NULL, discount_pct REAL NOT NULL,
    assumed_success_rate REAL NOT NULL, budget_cap REAL NOT NULL, cac_assumption REAL NOT NULL,
    contact_cost_per_customer REAL NOT NULL, gross_margin_assumption REAL NOT NULL,
    eligible_high_risk_pool INTEGER NOT NULL, customers_targeted INTEGER NOT NULL,
    avg_monthly_charge_targeted REAL NOT NULL, avg_churn_probability_targeted REAL NOT NULL,
    expected_would_churn REAL NOT NULL, expected_customers_retained REAL NOT NULL,
    est_revenue_preserved_12m REAL NOT NULL, outreach_cost REAL NOT NULL, discount_cost_12m REAL NOT NULL,
    total_campaign_expenditure REAL NOT NULL, incremental_gross_profit_12m REAL NOT NULL,
    net_retention_benefit_12m REAL NOT NULL, avoided_cac_value REAL NOT NULL,
    campaign_roi_pct REAL NOT NULL, break_even_success_rate REAL NOT NULL, within_budget TEXT NOT NULL
);
CREATE TABLE fact_strategic_recommendations (
    rec_id TEXT PRIMARY KEY, initiative TEXT NOT NULL, department TEXT NOT NULL, horizon TEXT NOT NULL,
    analytical_finding TEXT NOT NULL, priority TEXT NOT NULL, impact_score_10 INTEGER NOT NULL,
    effort_score_10 INTEGER NOT NULL, action_plan TEXT NOT NULL, strategic_outcome TEXT NOT NULL
);
CREATE TABLE meta_model_comparison (
    model TEXT PRIMARY KEY, cv_roc_auc REAL, test_accuracy REAL, test_precision REAL, test_recall REAL,
    test_f1 REAL, test_roc_auc REAL, test_pr_auc REAL, test_brier REAL, best_params TEXT, is_selected TEXT
);
CREATE TABLE meta_roc_curves (model TEXT, fpr REAL, tpr REAL, roc_auc REAL);
CREATE TABLE meta_feature_importance (
    rank INTEGER PRIMARY KEY, feature TEXT NOT NULL, mean_abs_shap REAL, shap_share_pct REAL,
    mean_signed_shap_churned REAL, mean_signed_shap_retained REAL
);
CREATE TABLE meta_sensitivity_matrix (
    discount_pct REAL, success_rate REAL, net_benefit_12m REAL, campaign_roi_pct REAL, total_cost REAL, revenue_preserved_12m REAL
);
CREATE TABLE meta_data_quality (
    issue_id TEXT PRIMARY KEY, column_name TEXT, issue_type TEXT, affected_rows INTEGER, severity TEXT, action_taken TEXT
);
CREATE TABLE meta_assumptions (
    parameter TEXT PRIMARY KEY, display_value TEXT, numeric_value TEXT, classification TEXT, rationale_and_notes TEXT
);
CREATE INDEX idx_cust_geo ON dim_customer(geo_key);
CREATE INDEX idx_cust_contract ON dim_customer(contract_key);
CREATE INDEX idx_cust_service ON dim_customer(service_key);
CREATE INDEX idx_cust_segment ON dim_customer(segment_key);
CREATE INDEX idx_churn_cat ON fact_customer_churn(churn_category);
CREATE INDEX idx_pred_risk ON fact_churn_predictions(risk_segment);