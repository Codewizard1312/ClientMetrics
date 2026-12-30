"""Worksheet & 12-dashboard layout specifications for ClientMetrics Tableau workbook."""

NAV_ITEMS = [
    ("01 Executive Command Center", "01 Executive"), ("02 Churn Intelligence", "02 Churn Drivers"),
    ("03 Customer Demographics", "03 Demographics"), ("04 Geographic Intelligence", "04 Geography"),
    ("05 Contract & Subscription", "05 Contracts"), ("06 Revenue & Financial", "06 Revenue / CFO"),
    ("07 Service Performance", "07 Service"), ("08 Customer Segmentation", "08 Segmentation"),
    ("09 Predictive Churn ML", "09 Predictive ML"), ("10 Retention Simulator", "10 Simulator"),
    ("11 Strategic Recommendations", "11 Strategy"), ("12 Customer 360", "12 Customer 360"),
]

CYAN, INDIGO, GREEN, RED, AMBER = "#38bdf8", "#6366f1", "#10b981", "#ef4444", "#f59e0b"

KPI_SPECS = [
    ("KPI Total Customers", "Total Customers", "ds_customers", "[Calc_Total_Customers]", "#,##0", CYAN, "Unique Databel Accounts"),
    ("KPI Churned Customers", "Churned Customers", "ds_customers", "[Calc_Churned_Customers]", "#,##0", RED, "Snapshot Exits"),
    ("KPI Churn Rate", "Churn Rate", "ds_customers", "[Calc_Churn_Rate]", "0.0%", RED, "Baseline Attrition"),
    ("KPI Retention Rate", "Retention Rate", "ds_customers", "[Calc_Retention_Rate]", "0.0%", GREEN, "Active Customer Share"),
    ("KPI Active MRR", "Active MRR", "ds_customers", "[Calc_Active_MRR]", "$#,##0", GREEN, "Retained Monthly Revenue"),
    ("KPI Annual Loss", "Est. Annual Rev Loss", "ds_customers", "[Calc_Annual_Rev_Loss]", "$#,##0", RED, "Churned MRR x 12"),
    ("KPI High Risk Count", "Active High-Risk", "ds_customers", "[Calc_High_Risk_Count]", "#,##0", AMBER, "Prob >= Threshold"),
    ("KPI Rev at Risk", "Expected Rev at Risk", "ds_customers", "[Calc_Rev_at_Risk_Monthly]", "$#,##0", AMBER, "Monthly ML Exposure"),
    ("KPI Avg CLV", "Avg Estimated CLV", "ds_customers", "[Calc_CLV_Avg]", "$#,##0", INDIGO, "24mo Gross Margin"),
    ("KPI Sim Benefit", "Net Retention Benefit", "ds_customers", "[Calc_Net_Benefit]", "$#,##0", GREEN, "Simulated 12mo Net"),
    ("KPI Sim ROI", "Campaign ROI %", "ds_customers", "[Calc_Campaign_ROI]", "0.0%", CYAN, "Net Benefit / Cost"),
    ("KPI Sim Breakeven", "Break-Even Save Rate", "ds_customers", "[Calc_Breakeven_Rate]", "0.0%", AMBER, "Min Save Rate Needed"),
    ("KPI Sim Retained", "Expected Retained", "ds_customers", "[Calc_Exp_Retained]", "0.0", GREEN, "Projected Saves"),
    ("KPI Sim Cost", "Campaign Cost", "ds_customers", "[Calc_Campaign_Cost]", "$#,##0", RED, "Outreach + Discount"),
]

# (name, title, ds, cols, rows, mark, color_hex, color_field, size_field, label_field)
CHART_SPECS = [
    ("Exec Churn Split", "Churn vs Retained Customers", "ds_customers", "", "[ds_customers].[Calc_Total_Customers]", "Pie", CYAN, "[Churn Label]", "[Calc_Total_Customers]", "[Calc_Total_Customers]"),
    ("Exec Churn by Segment", "Churn Rate by Customer Segment", "ds_customers", "[ds_customers].[Calc_Churn_Rate]", "[ds_customers].[Customer_Segment]", "Bar", RED, "[Calc_Churn_Rate]", "", "[Calc_Churn_Rate]"),
    ("Exec Top Reasons", "Top Churn Reasons (Post-Churn)", "ds_customers", "[ds_customers].[Calc_Churned_Customers]", "[ds_customers].[Churn Reason]", "Bar", AMBER, "", "", "[Calc_Churned_Customers]"),
    ("Exec Contract Churn", "Churn Rate by Contract Type", "ds_customers", "[ds_customers].[Contract Type]", "[ds_customers].[Calc_Churn_Rate]", "Bar", CYAN, "[Contract Type]", "", "[Calc_Churn_Rate]"),
    ("Exec Geo Overview", "Geographic Churn by State", "ds_customers", "[ds_customers].[Longitude]", "[ds_customers].[Latitude]", "Circle", RED, "[Calc_Churn_Rate]", "[Calc_Total_Customers]", ""),
    ("Exec Rev Exposure", "Annualized Loss by Contract Type", "ds_customers", "[ds_customers].[Contract Type]", "[ds_customers].[Calc_Annual_Rev_Loss]", "Bar", RED, "", "", "[Calc_Annual_Rev_Loss]"),
    ("Churn Category Treemap", "Churn Category Share (Post-Churn)", "ds_customers", "", "", "Square", RED, "[Churn Category]", "[Calc_Churned_Customers]", "[Churn Category]"),
    ("Churn Pareto", "Churn Reason Pareto & Count", "ds_customers", "[ds_customers].[Churn Reason]", "[ds_customers].[Calc_Churned_Customers]", "Bar", CYAN, "[Churn Category]", "", "[Calc_Churned_Customers]"),
    ("Churn by Contract Matrix", "Churn Category by Contract Type", "ds_customers", "[ds_customers].[Contract Type]", "[ds_customers].[Churn Category]", "Square", RED, "[Calc_Churned_Customers]", "", "[Calc_Churned_Customers]"),
    ("Complaint Heatmap", "Service Calls vs Churn Rate", "ds_customers", "[ds_customers].[Customer Service Calls]", "[ds_customers].[Contract Type]", "Square", RED, "[Calc_Churn_Rate]", "", "[Calc_Churn_Rate]"),
    ("Demo Age Group Churn", "Churn Rate by Age Group", "ds_customers", "[ds_customers].[Age_Group]", "[ds_customers].[Calc_Churn_Rate]", "Bar", INDIGO, "[Calc_Churn_Rate]", "", "[Calc_Total_Customers]"),
    ("Demo Gender Churn", "Churn Rate by Gender", "ds_customers", "[ds_customers].[Gender]", "[ds_customers].[Calc_Churn_Rate]", "Bar", CYAN, "[Gender]", "", "[Calc_Churn_Rate]"),
    ("Demo Senior Analysis", "Senior vs Non-Senior Churn", "ds_customers", "[ds_customers].[Senior]", "[ds_customers].[Calc_Churn_Rate]", "Bar", AMBER, "[Senior]", "", "[Calc_Total_Customers]"),
    ("Demo Age vs Charge", "Age vs Monthly Charges by Churn", "ds_customers", "[ds_customers].[Age]", "[ds_customers].[Monthly Charge]", "Circle", CYAN, "[Churn Label]", "", ""),
    ("Demo Tenure Dist", "Churn Rate by Tenure Band", "ds_customers", "[ds_customers].[Calc_Tenure_Band_Sort]", "[ds_customers].[Calc_Churn_Rate]", "Bar", GREEN, "[Calc_Churn_Rate]", "", "[Calc_Churn_Rate]"),
    ("Geo US Map", "US State Churn Rate (50 States + DC)", "ds_customers", "[ds_customers].[Longitude]", "[ds_customers].[Latitude]", "Circle", RED, "[Calc_Churn_Rate]", "[Calc_Total_Customers]", ""),
    ("Geo Region Summary", "Regional Revenue at Risk (Annual)", "ds_customers", "[ds_customers].[Region]", "[ds_customers].[Calc_Rev_at_Risk_Annual]", "Bar", AMBER, "[Region]", "", "[Calc_Rev_at_Risk_Annual]"),
    ("Geo Top States", "States Ranked by Churn Rate", "ds_customers", "[ds_customers].[Calc_Churn_Rate]", "[ds_customers].[State_Name]", "Bar", RED, "[Region]", "", "[Calc_Churn_Rate]"),
    ("Cont Payment Method", "Churn Rate by Payment Method", "ds_customers", "[ds_customers].[Payment Method]", "[ds_customers].[Calc_Churn_Rate]", "Bar", CYAN, "[Contract Type]", "", "[Calc_Churn_Rate]"),
    ("Cont Unlimited Data", "Unlimited Data Plan vs Churn", "ds_customers", "[ds_customers].[Unlimited Data Plan]", "[ds_customers].[Calc_Churn_Rate]", "Bar", AMBER, "[Unlimited Data Plan]", "", "[Calc_Churn_Rate]"),
    ("Cont Intl Plan Gap", "Intl Plan vs Intl Active (Upsell Gap)", "ds_customers", "[ds_customers].[Intl Plan]", "[ds_customers].[Intl Active]", "Square", RED, "[Calc_Churn_Rate]", "", "[Calc_Total_Customers]"),
    ("Cont Group Loyalty", "Multi-Line Group Size vs Churn", "ds_customers", "[ds_customers].[Number of Customers in Group]", "[ds_customers].[Calc_Churn_Rate]", "Bar", GREEN, "", "", "[Calc_Churn_Rate]"),
    ("Cont Tenure Heatmap", "Contract x Tenure Churn Heatmap", "ds_customers", "[ds_customers].[Calc_Tenure_Band_Sort]", "[ds_customers].[Contract Type]", "Square", RED, "[Calc_Churn_Rate]", "", "[Calc_Churn_Rate]"),
    ("Rev Loss by Contract", "Annualized Churn Loss by Contract", "ds_customers", "[ds_customers].[Contract Type]", "[ds_customers].[Calc_Annual_Rev_Loss]", "Bar", RED, "", "", "[Calc_Annual_Rev_Loss]"),
    ("Rev Loss by Region", "Annualized Churn Loss by Region", "ds_customers", "[ds_customers].[Region]", "[ds_customers].[Calc_Annual_Rev_Loss]", "Bar", AMBER, "[Region]", "", "[Calc_Annual_Rev_Loss]"),
    ("Rev Value x Risk", "Active Value vs Risk Exposure", "ds_customers", "[ds_customers].[Risk_Segment]", "[ds_customers].[Value_Segment]", "Square", RED, "[Calc_Rev_at_Risk_Annual]", "", "[Calc_Rev_at_Risk_Annual]"),
    ("Rev CLV by Segment", "Avg CLV by Customer Segment", "ds_customers", "[ds_customers].[Calc_CLV_Avg]", "[ds_customers].[Customer_Segment]", "Bar", GREEN, "", "", "[Calc_CLV_Avg]"),
    ("Svc Call Cliff", "Churn Rate by Service Calls", "ds_customers", "[ds_customers].[Customer Service Calls]", "[ds_customers].[Calc_Churn_Rate]", "Bar", RED, "[Calc_Churn_Rate]", "", "[Calc_Churn_Rate]"),
    ("Svc Data Usage", "Churn Rate by Data Usage Tier", "ds_customers", "[ds_customers].[Data_Usage_Tier]", "[ds_customers].[Calc_Churn_Rate]", "Bar", CYAN, "", "", "[Calc_Churn_Rate]"),
    ("Svc Extra Charges", "Extra Intl vs Extra Data Charges", "ds_customers", "[ds_customers].[Extra Data Charges]", "[ds_customers].[Extra International Charges]", "Circle", AMBER, "[Churn Label]", "", ""),
    ("Svc Bill Shock", "Intl Bill Shock Risk Exposure", "ds_customers", "[ds_customers].[Calc_Bill_Shock]", "[ds_customers].[Calc_Total_Customers]", "Bar", RED, "[Calc_Bill_Shock]", "", "[Calc_Total_Customers]"),
    ("Seg Value Risk Matrix", "Segment Avg Charge vs Churn Rate", "ds_customers", "[ds_customers].[Calc_Avg_Monthly_Rev]", "[ds_customers].[Calc_Churn_Rate]", "Circle", CYAN, "[Customer_Segment]", "[Calc_Total_Customers]", "[Customer_Segment]"),
    ("Seg Revenue Share", "MRR by Business Segment", "ds_customers", "[ds_customers].[Calc_Total_MRR_All]", "[ds_customers].[Customer_Segment]", "Bar", INDIGO, "[Customer_Segment]", "", "[Calc_Total_MRR_All]"),
    ("Seg KMeans Profiles", "K-Means Clusters (k=4) Churn Rate", "ds_clusters", "[ds_clusters].[Churn_Rate]", "[ds_clusters].[KMeans_Cluster]", "Bar", AMBER, "[KMeans_Cluster]", "", "[Customers]"),
    ("ML Model Comparison", "Model ROC-AUC Comparison", "ds_model_comp", "[ds_model_comp].[Test_ROC_AUC]", "[ds_model_comp].[Model]", "Bar", CYAN, "[Is_Selected]", "", "[Test_ROC_AUC]"),
    ("ML ROC Curves", "ROC Curves (All 5 Models)", "ds_roc", "[ds_roc].[FPR]", "[ds_roc].[TPR]", "Line", CYAN, "[Model]", "", ""),
    ("ML TreeSHAP Top12", "Feature Importance (Exact TreeSHAP)", "ds_fi", "[ds_fi].[Mean_Abs_SHAP]", "[ds_fi].[Feature]", "Bar", INDIGO, "", "", "[Mean_Abs_SHAP]"),
    ("ML Confusion Matrix", "Hold-Out Confusion Matrix", "ds_cm", "[ds_cm].[Predicted]", "[ds_cm].[Actual]", "Square", CYAN, "[Count]", "", "[Count]"),
    ("ML Prob Dist", "Out-of-Sample Risk Tier Distribution", "ds_customers", "[ds_customers].[Risk_Segment]", "[ds_customers].[Calc_Total_Customers]", "Bar", RED, "[Risk_Segment]", "", "[Calc_Total_Customers]"),
    ("Sim Scenario Net", "Net Benefit (12m Simulated)", "ds_scenarios", "[ds_scenarios].[Scenario]", "[ds_scenarios].[Net_Retention_Benefit_12m]", "Bar", GREEN, "[Scenario]", "", "[Net_Retention_Benefit_12m]"),
    ("Sim Scenario ROI", "Campaign ROI % by Scenario", "ds_scenarios", "[ds_scenarios].[Scenario]", "[ds_scenarios].[Campaign_ROI_Pct]", "Bar", CYAN, "[Scenario]", "", "[Campaign_ROI_Pct]"),
    ("Sim Sensitivity", "Sensitivity: Discount % vs Save Rate", "ds_sensitivity", "[ds_sensitivity].[Success_Rate]", "[ds_sensitivity].[Discount_Pct]", "Square", GREEN, "[Net_Benefit_12m]", "", "[Net_Benefit_12m]"),
    ("Rec Impact Effort", "Impact vs Effort Priority Matrix", "ds_recs", "[ds_recs].[Effort_Score_10]", "[ds_recs].[Impact_Score_10]", "Circle", CYAN, "[Priority]", "", "[Rec_ID]"),
    ("Rec Roadmap Table", "Department-Wise Action Roadmap", "ds_recs", "[ds_recs].[Impact_Score_10]", "[ds_recs].[Initiative]", "Bar", INDIGO, "[Horizon]", "", "[Department]"),
    ("C360 Watchlist", "Active High-Risk Customer Watchlist", "ds_customers", "[ds_customers].[Calc_Rev_at_Risk_Annual]", "[ds_customers].[Customer ID]", "Bar", RED, "[Risk_Segment]", "", "[Customer_Segment]"),
    ("C360 Risk Drivers", "Risk Exposure by Segment & Value", "ds_customers", "[ds_customers].[Customer_Segment]", "[ds_customers].[Calc_High_Risk_Count]", "Bar", AMBER, "[Value_Segment]", "", "[Calc_High_Risk_Count]"),
]

DASHBOARD_SPECS = [
    ("01 Executive Command Center", "Executive KPI overview, churn split, top drivers & revenue exposure", [
        ("KPI Total Customers", 206, 76, 165, 96), ("KPI Churned Customers", 379, 76, 165, 96),
        ("KPI Churn Rate", 552, 76, 165, 96), ("KPI Retention Rate", 725, 76, 165, 96),
        ("KPI Active MRR", 898, 76, 165, 96), ("KPI Annual Loss", 1071, 76, 165, 96),
        ("KPI High Risk Count", 1244, 76, 165, 96), ("KPI Rev at Risk", 1417, 76, 165, 96),
        ("Exec Churn Split", 206, 186, 430, 330), ("Exec Churn by Segment", 650, 186, 460, 330),
        ("Exec Geo Overview", 1124, 186, 458, 330), ("Exec Top Reasons", 206, 530, 460, 350),
        ("Exec Contract Churn", 680, 530, 440, 350), ("Exec Rev Exposure", 1134, 530, 448, 350),
    ]),
    ("02 Churn Intelligence", "Root-cause post-churn analysis distinct from pre-churn ML predictors", [
        ("Churn Category Treemap", 206, 76, 680, 390), ("Churn Pareto", 902, 76, 680, 390),
        ("Churn by Contract Matrix", 206, 482, 680, 398), ("Complaint Heatmap", 902, 482, 680, 398),
    ]),
    ("03 Customer Demographics", "Age, gender, senior citizen & tenure profiles with sample counts", [
        ("Demo Age Group Churn", 206, 76, 450, 390), ("Demo Gender Churn", 672, 76, 450, 390),
        ("Demo Senior Analysis", 1138, 76, 444, 390), ("Demo Age vs Charge", 206, 482, 680, 398),
        ("Demo Tenure Dist", 902, 482, 680, 398),
    ]),
    ("04 Geographic Intelligence", "50 US states + DC mapped cleanly (0 unmatched postal codes)", [
        ("Geo US Map", 206, 76, 860, 500), ("Geo Top States", 1082, 76, 500, 804),
        ("Geo Region Summary", 206, 592, 860, 288),
    ]),
    ("05 Contract & Subscription", "Contract commitment, payment channel, data plans, intl & groups", [
        ("Cont Payment Method", 206, 76, 450, 390), ("Cont Unlimited Data", 672, 76, 450, 390),
        ("Cont Intl Plan Gap", 1138, 76, 444, 390), ("Cont Group Loyalty", 206, 482, 680, 398),
        ("Cont Tenure Heatmap", 902, 482, 680, 398),
    ]),
    ("06 Revenue & Financial", "CFO view: actual MRR, annualized churn loss, CLV & predicted risk", [
        ("KPI Active MRR", 206, 76, 330, 96), ("KPI Annual Loss", 550, 76, 330, 96),
        ("KPI Rev at Risk", 894, 76, 330, 96), ("KPI Avg CLV", 1238, 76, 344, 96),
        ("Rev Loss by Contract", 206, 188, 680, 336), ("Rev Loss by Region", 902, 188, 680, 336),
        ("Rev Value x Risk", 206, 540, 680, 340), ("Rev CLV by Segment", 902, 540, 680, 340),
    ]),
    ("07 Service Performance", "Support call cliff, data usage, overage fees & intl bill shock", [
        ("Svc Call Cliff", 206, 76, 680, 390), ("Svc Data Usage", 902, 76, 680, 390),
        ("Svc Extra Charges", 206, 482, 680, 398), ("Svc Bill Shock", 902, 482, 680, 398),
    ]),
    ("08 Customer Segmentation", "Rule-based 7-segment taxonomy compared with K-Means (k=4)", [
        ("Seg Value Risk Matrix", 206, 76, 720, 440), ("Seg Revenue Share", 942, 76, 640, 440),
        ("Seg KMeans Profiles", 206, 532, 1376, 348),
    ]),
    ("09 Predictive Churn ML", "Leakage-free 5-model benchmark, ROC curves, confusion matrix & TreeSHAP", [
        ("ML Model Comparison", 206, 76, 450, 390), ("ML ROC Curves", 672, 76, 450, 390),
        ("ML Confusion Matrix", 1138, 76, 444, 390), ("ML TreeSHAP Top12", 206, 482, 720, 398),
        ("ML Prob Dist", 942, 482, 640, 398),
    ]),
    ("10 Retention Simulator", "SIMULATED what-if retention scenarios & sensitivity matrix (non-causal)", [
        ("KPI Sim Retained", 206, 76, 260, 96), ("KPI Sim Cost", 482, 76, 260, 96),
        ("KPI Sim Benefit", 758, 76, 260, 96), ("KPI Sim ROI", 1034, 76, 260, 96),
        ("KPI Sim Breakeven", 1310, 76, 272, 96),
        ("Sim Scenario Net", 206, 188, 680, 330), ("Sim Scenario ROI", 902, 188, 680, 330),
        ("Sim Sensitivity", 206, 534, 1376, 346),
    ]),
    ("11 Strategic Recommendations", "Impact vs effort prioritization matrix & department roadmap", [
        ("Rec Impact Effort", 206, 76, 660, 804), ("Rec Roadmap Table", 882, 76, 700, 804),
    ]),
    ("12 Customer 360", "Anonymized high-risk active watchlist with churn probabilities & drivers", [
        ("KPI High Risk Count", 206, 76, 440, 96), ("KPI Rev at Risk", 662, 76, 440, 96),
        ("KPI Avg CLV", 1118, 76, 464, 96),
        ("C360 Watchlist", 206, 188, 760, 692), ("C360 Risk Drivers", 982, 188, 600, 692),
    ]),
]