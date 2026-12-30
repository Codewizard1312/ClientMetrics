-- ClientMetrics — 35 Analytical SQL Queries (SQLite 3)

-- Q01: Executive KPI Summary Snapshot
SELECT COUNT(DISTINCT c.customer_id) AS total_customers, SUM(ch.churn_flag) AS churned_customers,
    SUM(ch.retained_flag) AS retained_customers, ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(100.0 * SUM(ch.retained_flag) / COUNT(*), 2) AS retention_rate_pct,
    ROUND(SUM(r.retained_monthly_revenue), 2) AS active_mrr, ROUND(SUM(r.churned_monthly_revenue), 2) AS churned_mrr,
    ROUND(SUM(r.annualized_churn_loss), 2) AS est_annual_rev_loss,
    ROUND(SUM(p.expected_monthly_rev_at_risk), 2) AS expected_monthly_rev_at_risk,
    SUM(CASE WHEN ch.churn_flag = 0 AND p.risk_segment IN ('High', 'Critical') THEN 1 ELSE 0 END) AS active_high_risk_count
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id JOIN fact_churn_predictions p ON c.customer_id = p.customer_id;

-- Q02: Churn Rate & Revenue Loss by Contract Type (CTE + Window Share)
WITH ca AS (
    SELECT ct.contract_type, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned, SUM(r.churned_monthly_revenue) AS churned_mrr
    FROM dim_customer c JOIN dim_contract ct ON c.contract_key = ct.contract_key
    JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
    GROUP BY ct.contract_type
)
SELECT contract_type, customers, churned, ROUND(100.0 * churned / customers, 2) AS churn_rate_pct,
    ROUND(100.0 * churned / SUM(churned) OVER (), 2) AS share_of_total_churn_pct,
    ROUND(churned_mrr * 12, 2) AS est_annual_rev_loss,
    ROUND(100.0 * churned_mrr / SUM(churned_mrr) OVER (), 2) AS share_of_rev_loss_pct
FROM ca ORDER BY churn_rate_pct DESC;

-- Q03: Churn Category Cumulative Pareto Analysis
WITH cat AS (
    SELECT ch.churn_category, COUNT(*) AS churned_customers, SUM(r.monthly_charge) AS lost_mrr
    FROM fact_customer_churn ch JOIN fact_customer_revenue r ON ch.customer_id = r.customer_id
    WHERE ch.churn_flag = 1 GROUP BY ch.churn_category
)
SELECT churn_category, churned_customers, ROUND(100.0 * churned_customers / SUM(churned_customers) OVER (), 2) AS pct_of_churn,
    ROUND(100.0 * SUM(churned_customers) OVER (ORDER BY churned_customers DESC) / SUM(churned_customers) OVER (), 2) AS cumulative_pct,
    ROUND(lost_mrr * 12, 2) AS est_annual_loss
FROM cat ORDER BY churned_customers DESC;

-- Q04: Top 10 Churn Reasons Ranked
SELECT RANK() OVER (ORDER BY COUNT(*) DESC) AS reason_rank, ch.churn_category, ch.churn_reason, COUNT(*) AS churned_customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct, ROUND(SUM(r.monthly_charge), 2) AS lost_mrr
FROM fact_customer_churn ch JOIN fact_customer_revenue r ON ch.customer_id = r.customer_id
WHERE ch.churn_flag = 1 GROUP BY ch.churn_category, ch.churn_reason ORDER BY churned_customers DESC LIMIT 10;

-- Q05: Churn Category Cross-Tab by Contract Type (Conditional Aggregation)
SELECT ch.churn_category,
    SUM(CASE WHEN ct.contract_type = 'Month-to-Month' THEN 1 ELSE 0 END) AS month_to_month,
    SUM(CASE WHEN ct.contract_type = 'One Year' THEN 1 ELSE 0 END) AS one_year,
    SUM(CASE WHEN ct.contract_type = 'Two Year' THEN 1 ELSE 0 END) AS two_year,
    COUNT(*) AS total_churned
FROM fact_customer_churn ch JOIN dim_customer c ON ch.customer_id = c.customer_id
JOIN dim_contract ct ON c.contract_key = ct.contract_key WHERE ch.churn_flag = 1
GROUP BY ch.churn_category ORDER BY total_churned DESC;

-- Q06: State Churn Ranking & Variance vs Average State (n>=30)
WITH st AS (
    SELECT g.state_code, g.state_name, g.region, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
        ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
        ROUND(SUM(p.expected_annual_rev_at_risk), 2) AS expected_annual_rar
    FROM dim_customer c JOIN dim_geography g ON c.geo_key = g.geo_key
    JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_churn_predictions p ON c.customer_id = p.customer_id
    GROUP BY g.state_code, g.state_name, g.region
)
SELECT RANK() OVER (ORDER BY churn_rate_pct DESC) AS churn_rank, state_code, state_name, region, customers, churned,
    churn_rate_pct, ROUND(churn_rate_pct - AVG(churn_rate_pct) OVER (), 2) AS variance_vs_avg_pct, expected_annual_rar
FROM st WHERE customers >= 30 ORDER BY churn_rate_pct DESC LIMIT 15;

-- Q07: Regional Churn & Revenue Performance
SELECT g.region, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(SUM(r.total_charges), 2) AS cumulative_revenue, ROUND(SUM(r.retained_monthly_revenue), 2) AS active_mrr,
    ROUND(SUM(r.annualized_churn_loss), 2) AS est_annual_loss, ROUND(AVG(r.est_clv), 2) AS avg_est_clv
FROM dim_customer c JOIN dim_geography g ON c.geo_key = g.geo_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
GROUP BY g.region ORDER BY churn_rate_pct DESC;

-- Q08: Customer Service Calls Escalation Cliff
SELECT ch.customer_service_calls, ch.service_call_segment, COUNT(*) AS customers,
    SUM(ch.churn_flag) AS churned, SUM(ch.retained_flag) AS still_active,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(p.churn_probability) * 100, 2) AS avg_pred_prob_pct
FROM fact_customer_churn ch JOIN fact_churn_predictions p ON ch.customer_id = p.customer_id
GROUP BY ch.customer_service_calls, ch.service_call_segment ORDER BY ch.customer_service_calls;

-- Q09: Age Group & Senior Citizen Churn Profile
SELECT c.age_group, c.senior, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(r.monthly_charge), 2) AS avg_mrr, ROUND(AVG(c.account_length_months), 1) AS avg_tenure
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id GROUP BY c.age_group, c.senior ORDER BY c.age_group, c.senior;

-- Q10: Gender-Wise Churn & CLV
SELECT c.gender, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(r.monthly_charge), 2) AS avg_mrr, ROUND(AVG(r.est_clv), 2) AS avg_est_clv
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id GROUP BY c.gender ORDER BY customers DESC;

-- Q11: Tenure Group Retention Curve
SELECT c.tenure_group, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(100.0 * SUM(ch.retained_flag) / COUNT(*), 2) AS retention_rate_pct, ROUND(AVG(r.monthly_charge), 2) AS avg_mrr
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id GROUP BY c.tenure_group ORDER BY MIN(c.account_length_months);

-- Q12: Contract Type x Payment Method Matrix
SELECT ct.contract_type, ct.payment_method, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(SUM(r.churned_monthly_revenue) * 12, 2) AS est_annual_loss
FROM dim_customer c JOIN dim_contract ct ON c.contract_key = ct.contract_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
GROUP BY ct.contract_type, ct.payment_method ORDER BY ct.contract_type, churn_rate_pct DESC;

-- Q13: International Plan vs International Active (Bill-Shock Gap)
SELECT s.intl_plan, s.intl_active, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(r.extra_intl_charges), 2) AS avg_extra_intl, ROUND(SUM(r.extra_intl_charges), 2) AS total_extra_intl
FROM dim_customer c JOIN dim_service s ON c.service_key = s.service_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
GROUP BY s.intl_plan, s.intl_active ORDER BY churn_rate_pct DESC;

-- Q14: Unlimited Data Plan & Usage Tier Performance
SELECT s.unlimited_data_plan, ch.data_usage_tier, COUNT(*) AS customers,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(ch.avg_monthly_gb), 2) AS avg_gb, ROUND(SUM(r.extra_data_charges), 2) AS total_extra_data
FROM dim_customer c JOIN dim_service s ON c.service_key = s.service_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
GROUP BY s.unlimited_data_plan, ch.data_usage_tier ORDER BY s.unlimited_data_plan, avg_gb;

-- Q15: Group Membership / Multi-Line Loyalty Effect
SELECT ct.group_flag, c.group_size, COUNT(*) AS customers, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct, ROUND(AVG(r.monthly_charge), 2) AS avg_mrr
FROM dim_customer c JOIN dim_contract ct ON c.contract_key = ct.contract_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
GROUP BY ct.group_flag, c.group_size ORDER BY c.group_size;

-- Q16: Device Protection Add-On Effect by Contract
SELECT s.device_protection, ct.contract_type, COUNT(*) AS customers,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct, ROUND(AVG(r.monthly_charge), 2) AS avg_mrr
FROM dim_customer c JOIN dim_service s ON c.service_key = s.service_key
JOIN dim_contract ct ON c.contract_key = ct.contract_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
GROUP BY s.device_protection, ct.contract_type ORDER BY ct.contract_type, s.device_protection;

-- Q17: Rule-Based Customer Segment Taxonomy Summary
SELECT seg.customer_segment, COUNT(*) AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_base, SUM(ch.churn_flag) AS churned,
    ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(SUM(r.monthly_charge), 2) AS total_mrr,
    ROUND(100.0 * SUM(r.monthly_charge) / SUM(SUM(r.monthly_charge)) OVER (), 2) AS mrr_share_pct,
    ROUND(SUM(p.expected_annual_rev_at_risk), 2) AS active_annual_rar
FROM dim_customer c JOIN dim_segment seg ON c.segment_key = seg.segment_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
JOIN fact_churn_predictions p ON c.customer_id = p.customer_id GROUP BY seg.customer_segment ORDER BY churn_rate_pct DESC;

-- Q18: K-Means Unsupervised Cluster Profiles
SELECT c.kmeans_cluster, COUNT(*) AS customers, ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(r.monthly_charge), 2) AS avg_mrr, ROUND(AVG(c.account_length_months), 1) AS avg_tenure,
    ROUND(AVG(ch.customer_service_calls), 2) AS avg_svc_calls, ROUND(AVG(ch.avg_monthly_gb), 2) AS avg_gb
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id GROUP BY c.kmeans_cluster ORDER BY churn_rate_pct DESC;

-- Q19: Revenue Concentration Deciles (NTILE 10)
WITH dec AS (
    SELECT r.monthly_charge, ch.churn_flag, NTILE(10) OVER (ORDER BY r.monthly_charge DESC) AS revenue_decile
    FROM fact_customer_revenue r JOIN fact_customer_churn ch ON r.customer_id = ch.customer_id
)
SELECT revenue_decile, COUNT(*) AS customers, MIN(monthly_charge) AS min_charge, MAX(monthly_charge) AS max_charge,
    ROUND(SUM(monthly_charge), 2) AS decile_mrr,
    ROUND(100.0 * SUM(monthly_charge) / SUM(SUM(monthly_charge)) OVER (), 2) AS mrr_share_pct,
    ROUND(100.0 * SUM(churn_flag) / COUNT(*), 2) AS churn_rate_pct
FROM dec GROUP BY revenue_decile ORDER BY revenue_decile;

-- Q20: Active Customer Value x Risk Tier Exposure Matrix
SELECT c.value_segment, p.risk_segment, COUNT(*) AS active_customers, ROUND(SUM(r.monthly_charge), 2) AS active_mrr,
    ROUND(AVG(p.churn_probability) * 100, 2) AS avg_prob_pct,
    ROUND(SUM(p.expected_monthly_rev_at_risk), 2) AS exp_monthly_rar, ROUND(SUM(p.expected_annual_rev_at_risk), 2) AS exp_annual_rar
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id JOIN fact_churn_predictions p ON c.customer_id = p.customer_id
WHERE ch.churn_flag = 0 GROUP BY c.value_segment, p.risk_segment ORDER BY exp_annual_rar DESC;

-- Q21: Top 25 Active High-Risk High-Value Customers
SELECT c.customer_id, g.state_code, ct.contract_type, seg.customer_segment, c.account_length_months AS tenure_mo,
    ch.customer_service_calls AS svc_calls, r.monthly_charge, r.est_clv,
    ROUND(p.churn_probability * 100, 1) AS churn_prob_pct, p.risk_segment,
    ROUND(p.expected_annual_rev_at_risk, 2) AS est_annual_rar, p.top_risk_drivers
FROM dim_customer c JOIN dim_geography g ON c.geo_key = g.geo_key JOIN dim_contract ct ON c.contract_key = ct.contract_key
JOIN dim_segment seg ON c.segment_key = seg.segment_key JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id JOIN fact_churn_predictions p ON c.customer_id = p.customer_id
WHERE ch.churn_flag = 0 AND p.risk_segment IN ('High', 'Critical') ORDER BY p.expected_annual_rev_at_risk DESC LIMIT 25;

-- Q22: Above-Average Revenue & Above-Average Churn Risk (Subqueries)
SELECT c.customer_id, g.state_code, ct.contract_type, r.monthly_charge, ROUND(p.churn_probability * 100, 2) AS churn_prob_pct
FROM dim_customer c JOIN dim_geography g ON c.geo_key = g.geo_key JOIN dim_contract ct ON c.contract_key = ct.contract_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
JOIN fact_churn_predictions p ON c.customer_id = p.customer_id
WHERE ch.churn_flag = 0 AND r.monthly_charge > (SELECT AVG(monthly_charge) FROM fact_customer_revenue)
  AND p.churn_probability > (SELECT AVG(churn_probability) FROM fact_churn_predictions)
ORDER BY r.monthly_charge * p.churn_probability DESC LIMIT 20;

-- Q23: Retention Scenario ROI Comparison (Simulated / Synthetic)
SELECT scenario, customers_targeted, expected_customers_retained, est_revenue_preserved_12m, total_campaign_expenditure,
    incremental_gross_profit_12m, net_retention_benefit_12m, ROUND(campaign_roi_pct * 100, 1) AS roi_pct,
    ROUND(break_even_success_rate * 100, 1) AS breakeven_success_pct, within_budget
FROM fact_retention_scenarios ORDER BY net_retention_benefit_12m DESC;

-- Q24: Sensitivity Analysis Sweet Spot (ROI >= 50%)
SELECT ROUND(discount_pct * 100, 0) AS discount_pct, ROUND(success_rate * 100, 0) AS success_rate_pct,
    net_benefit_12m, ROUND(campaign_roi_pct * 100, 1) AS roi_pct, total_cost
FROM meta_sensitivity_matrix WHERE campaign_roi_pct >= 0.50 ORDER BY net_benefit_12m DESC LIMIT 15;

-- Q25: Rule-Based Contract Risk Score Validation vs Actual Churn
SELECT CASE WHEN c.contract_risk_score >= 70 THEN '70-100 (Critical)' WHEN c.contract_risk_score >= 50 THEN '50-69 (High)'
            WHEN c.contract_risk_score >= 30 THEN '30-49 (Medium)' ELSE '0-29 (Low)' END AS risk_band,
    COUNT(*) AS customers, SUM(ch.churn_flag) AS churned, ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS actual_churn_pct,
    ROUND(AVG(p.churn_probability) * 100, 2) AS avg_ml_prob_pct
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_churn_predictions p ON c.customer_id = p.customer_id GROUP BY risk_band ORDER BY MIN(c.contract_risk_score) DESC;

-- Q26: Estimated CLV Loss & Gross Profit by Contract Type
SELECT ct.contract_type, COUNT(*) AS customers, ROUND(SUM(r.est_clv), 2) AS total_est_clv,
    ROUND(SUM(CASE WHEN ch.churn_flag = 1 THEN r.est_clv ELSE 0 END), 2) AS churned_clv_lost,
    ROUND(SUM(CASE WHEN ch.churn_flag = 0 THEN r.est_clv * p.churn_probability ELSE 0 END), 2) AS active_clv_at_risk,
    ROUND(SUM(r.est_gross_margin_monthly), 2) AS est_monthly_gross_profit
FROM dim_customer c JOIN dim_contract ct ON c.contract_key = ct.contract_key
JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
JOIN fact_churn_predictions p ON c.customer_id = p.customer_id GROUP BY ct.contract_type ORDER BY churned_clv_lost DESC;

-- Q27: Top 3 Highest-Churn States per US Region (PARTITION BY)
WITH sr AS (
    SELECT g.region, g.state_code, g.state_name, COUNT(*) AS customers,
        ROUND(100.0 * SUM(ch.churn_flag) / COUNT(*), 2) AS churn_rate_pct,
        ROW_NUMBER() OVER (PARTITION BY g.region ORDER BY 1.0 * SUM(ch.churn_flag) / COUNT(*) DESC) AS rn
    FROM dim_customer c JOIN dim_geography g ON c.geo_key = g.geo_key JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
    GROUP BY g.region, g.state_code, g.state_name HAVING COUNT(*) >= 40
)
SELECT region, state_code, state_name, customers, churn_rate_pct FROM sr WHERE rn <= 3 ORDER BY region, rn;

-- Q28: Model Probability Calibration Decile Check
WITH pb AS (
    SELECT NTILE(10) OVER (ORDER BY churn_probability) AS prob_decile, actual_churn, churn_probability FROM fact_churn_predictions
)
SELECT prob_decile, COUNT(*) AS customers, ROUND(AVG(churn_probability) * 100, 2) AS avg_pred_pct,
    ROUND(AVG(actual_churn) * 100, 2) AS actual_churn_pct,
    ROUND((AVG(actual_churn) - AVG(churn_probability)) * 100, 2) AS gap_pct
FROM pb GROUP BY prob_decile ORDER BY prob_decile;

-- Q29: ML Model Leaderboard
SELECT model, cv_roc_auc, test_accuracy, test_precision, test_recall, test_f1, test_roc_auc, test_pr_auc, test_brier, is_selected
FROM meta_model_comparison ORDER BY test_roc_auc DESC;

-- Q30: Top 10 Global TreeSHAP Drivers
SELECT rank, feature, mean_abs_shap, ROUND(shap_share_pct * 100, 2) AS shap_share_pct, mean_signed_shap_churned, mean_signed_shap_retained
FROM meta_feature_importance ORDER BY rank LIMIT 10;

-- Q31: Prioritized Strategic Recommendations (Impact/Effort)
SELECT rec_id, initiative, department, horizon, priority, impact_score_10, effort_score_10,
    ROUND(1.0 * impact_score_10 / effort_score_10, 2) AS impact_effort_ratio, strategic_outcome
FROM fact_strategic_recommendations ORDER BY impact_effort_ratio DESC, impact_score_10 DESC;

-- Q32: Data Quality Audit Log
SELECT issue_id, column_name, issue_type, affected_rows, severity, action_taken FROM meta_data_quality ORDER BY issue_id;

-- Q33: Active Customers with International Bill Shock
SELECT c.customer_id, g.state_code, r.monthly_charge, r.extra_intl_charges, ch.intl_mins, ROUND(p.churn_probability * 100, 1) AS churn_prob_pct
FROM dim_customer c JOIN dim_geography g ON c.geo_key = g.geo_key JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
JOIN fact_customer_revenue r ON c.customer_id = r.customer_id JOIN fact_churn_predictions p ON c.customer_id = p.customer_id
WHERE ch.churn_flag = 0 AND ch.intl_active_no_plan = 'Yes' AND r.extra_intl_charges > 0 ORDER BY r.extra_intl_charges DESC LIMIT 20;

-- Q34: Competitor Churn by Value Segment
SELECT c.value_segment, ch.churn_reason, COUNT(*) AS churned_customers, ROUND(SUM(r.monthly_charge) * 12, 2) AS est_annual_loss
FROM dim_customer c JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id JOIN fact_customer_revenue r ON c.customer_id = r.customer_id
WHERE ch.churn_flag = 1 AND ch.churn_category = 'Competitor' GROUP BY c.value_segment, ch.churn_reason ORDER BY est_annual_loss DESC;

-- Q35: Referential Integrity & Revenue Reconciliation Check
SELECT (SELECT COUNT(*) FROM dim_customer) AS dim_customer_cnt, (SELECT COUNT(*) FROM fact_customer_churn) AS fact_churn_cnt,
    (SELECT COUNT(*) FROM fact_customer_revenue) AS fact_revenue_cnt, (SELECT COUNT(*) FROM fact_churn_predictions) AS fact_pred_cnt,
    (SELECT COUNT(*) FROM dim_customer c LEFT JOIN fact_customer_churn ch ON c.customer_id = ch.customer_id
     LEFT JOIN fact_customer_revenue r ON c.customer_id = r.customer_id LEFT JOIN fact_churn_predictions p ON c.customer_id = p.customer_id
     WHERE ch.customer_id IS NULL OR r.customer_id IS NULL OR p.customer_id IS NULL) AS orphan_records,
    (SELECT ROUND(SUM(monthly_charge), 2) FROM fact_customer_revenue) AS reconciled_total_mrr;