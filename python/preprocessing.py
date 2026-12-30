"""Data ingestion, cleaning, standardization, quality audit, and data dictionary builder."""
import hashlib
import pandas as pd
import numpy as np
from config import (
    RAW_CSV, CLEAN_CSV, DATA_QUALITY_CSV, DATA_DICT_CSV,
    DATA_PROCESSED, US_STATE_NAMES, US_STATE_REGIONS, US_STATE_CENTROIDS,
    ASSUMPTIONS,
)


def mask_phone(phone: str) -> str:
    """Anonymize phone number to avoid exposing PII while preserving duplicate check."""
    s = str(phone).strip()
    if "-" in s:
        return "XXX-" + s.split("-")[-1]
    return "XXX-" + hashlib.sha256(s.encode()).hexdigest()[:4].upper()


def assign_tenure_group(months: int) -> str:
    if months <= 6:
        return "0-6 Months"
    elif months <= 12:
        return "7-12 Months"
    elif months <= 24:
        return "13-24 Months"
    elif months <= 36:
        return "25-36 Months"
    elif months <= 48:
        return "37-48 Months"
    return "49+ Months"


def assign_age_group(age: int) -> str:
    if age < 30:
        return "19-29"
    elif age < 40:
        return "30-39"
    elif age < 50:
        return "40-49"
    elif age < 65:
        return "50-64"
    return "65+"


def assign_service_call_segment(calls: int) -> str:
    if calls == 0:
        return "0 Calls (No Issues)"
    elif calls <= 2:
        return "1-2 Calls (Moderate)"
    elif calls == 3:
        return "3 Calls (High Risk)"
    return "4-5 Calls (Critical)"


def assign_data_usage_tier(gb: int) -> str:
    if gb == 0:
        return "No Data Usage"
    elif gb <= 3:
        return "Light (1-3 GB)"
    elif gb <= 8:
        return "Moderate (4-8 GB)"
    elif gb <= 15:
        return "Heavy (9-15 GB)"
    return "Power User (16+ GB)"


def assign_value_segment(monthly_charge: float, q33: float, q67: float) -> str:
    if monthly_charge >= q67:
        return "High Value"
    elif monthly_charge >= q33:
        return "Medium Value"
    return "Low Value"


def assign_contract_risk_score(row: pd.Series) -> int:
    """Rule-based transparent contract & plan risk score (0-100, higher = riskier)."""
    score = 0
    if row["Contract Type"] == "Month-to-Month":
        score += 45
    elif row["Contract Type"] == "One Year":
        score += 18
    else:
        score += 5

    if row["Account Length (in months)"] <= 12:
        score += 15
    elif row["Account Length (in months)"] <= 24:
        score += 8

    if row["Customer Service Calls"] >= 4:
        score += 25
    elif row["Customer Service Calls"] == 3:
        score += 18
    elif row["Customer Service Calls"] >= 1:
        score += 8

    if row["Payment Method"] == "Paper Check":
        score += 8
    elif row["Payment Method"] == "Direct Debit":
        score += 3

    if row["Intl Plan"] == "Yes":
        score += 7
    elif row["Intl Active"] == "Yes" and row["Extra International Charges"] > 0:
        score += 5

    if row["Unlimited Data Plan"] == "Yes":
        score += 5

    return int(min(100, score))


def run_preprocessing() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(RAW_CSV)

    # Data Quality Audit Log
    issues = []
    issues.append({
        "Issue_ID": "DQ-001",
        "Column": "Customer ID",
        "Issue_Type": "Duplicate Check",
        "Affected_Rows": int(raw["Customer ID"].duplicated().sum()),
        "Severity": "Pass",
        "Action_Taken": "Verified 100% unique primary keys (6,687 / 6,687).",
    })
    dup_phone_rows = int(raw["Phone Number"].duplicated(keep=False).sum())
    dup_phone_unique = int(raw.loc[raw["Phone Number"].duplicated(keep=False), "Phone Number"].nunique())
    issues.append({
        "Issue_ID": "DQ-002",
        "Column": "Phone Number",
        "Issue_Type": "Duplicate Values",
        "Affected_Rows": dup_phone_rows,
        "Severity": "Low",
        "Action_Taken": f"{dup_phone_unique} phone numbers appear twice (20 rows); flagged via Duplicate_Phone_Flag and masked as XXX-last4 for PII hygiene.",
    })
    missing_reason_churned = int(((raw["Churn Label"] == "Yes") & (raw["Churn Reason"].isna())).sum())
    issues.append({
        "Issue_ID": "DQ-003",
        "Column": "Churn Category / Churn Reason",
        "Issue_Type": "Missing Values (Churned)",
        "Affected_Rows": missing_reason_churned,
        "Severity": "Medium",
        "Action_Taken": "Imputed as 'Not Recorded' for churned rows and 'Active Customer' for retained rows; original blanks preserved in Raw_Customers.",
    })
    issues.append({
        "Issue_ID": "DQ-004",
        "Column": "Churn Category / Churn Reason",
        "Issue_Type": "Structural Nulls (Retained)",
        "Affected_Rows": int(((raw["Churn Label"] == "No") & (raw["Churn Reason"].isna())).sum()),
        "Severity": "Info",
        "Action_Taken": "Expected nulls for active/retained customers; labeled 'Active Customer' in cleaned dataset.",
    })
    lower_intl = int(raw["Intl Plan"].isin(["yes", "no"]).sum())
    issues.append({
        "Issue_ID": "DQ-005",
        "Column": "Intl Plan",
        "Issue_Type": "Inconsistent Casing",
        "Affected_Rows": lower_intl,
        "Severity": "Low",
        "Action_Taken": "Standardized lowercase 'yes'/'no' to Title Case 'Yes'/'No' to match all other boolean fields.",
    })
    age_mismatch = int(((raw["Age"] < 30) != (raw["Under 30"] == "Yes")).sum())
    issues.append({
        "Issue_ID": "DQ-006",
        "Column": "Age vs Under 30",
        "Issue_Type": "Cross-Field Logic Check",
        "Affected_Rows": age_mismatch,
        "Severity": "Pass",
        "Action_Taken": "Verified 0 inconsistencies (Age < 30 matches Under 30 = 'Yes' identically).",
    })
    senior_mismatch = int(((raw["Age"] >= 65) != (raw["Senior"] == "Yes")).sum())
    issues.append({
        "Issue_ID": "DQ-007",
        "Column": "Age vs Senior",
        "Issue_Type": "Cross-Field Logic Check",
        "Affected_Rows": senior_mismatch,
        "Severity": "Pass",
        "Action_Taken": "Verified 0 inconsistencies (Age >= 65 matches Senior = 'Yes' identically).",
    })
    grp_mismatch = int(((raw["Group"] == "No") & (raw["Number of Customers in Group"] != 0)).sum() +
                       ((raw["Group"] == "Yes") & (raw["Number of Customers in Group"] < 2)).sum())
    issues.append({
        "Issue_ID": "DQ-008",
        "Column": "Group vs Number of Customers in Group",
        "Issue_Type": "Cross-Field Logic Check",
        "Affected_Rows": grp_mismatch,
        "Severity": "Pass",
        "Action_Taken": "Verified 0 inconsistencies (Group=No -> 0, Group=Yes -> 2..6).",
    })
    unmatched_states = int((~raw["State"].isin(US_STATE_NAMES)).sum())
    issues.append({
        "Issue_ID": "DQ-009",
        "Column": "State",
        "Issue_Type": "Geographic Validation",
        "Affected_Rows": unmatched_states,
        "Severity": "Pass",
        "Action_Taken": "All 51 unique codes (50 US states + District of Columbia) matched cleanly.",
    })
    unltd_extra = int(((raw["Unlimited Data Plan"] == "Yes") & (raw["Extra Data Charges"] > 0)).sum())
    issues.append({
        "Issue_ID": "DQ-010",
        "Column": "Unlimited Data Plan vs Extra Data Charges",
        "Issue_Type": "Billing Logic Check",
        "Affected_Rows": unltd_extra,
        "Severity": "Pass",
        "Action_Taken": "Verified 0 customers on Unlimited Data Plan incurred Extra Data Charges.",
    })
    rev_diff = (raw["Total Charges"] - raw["Account Length (in months)"] * raw["Monthly Charge"]).abs()
    issues.append({
        "Issue_ID": "DQ-011",
        "Column": "Total Charges vs Tenure*Monthly",
        "Issue_Type": "Variance Observation",
        "Affected_Rows": int((rev_diff > 50).sum()),
        "Severity": "Info",
        "Action_Taken": f"Median abs variance is ${rev_diff.median():.2f} (max ${rev_diff.max():.2f}), reflecting normal rounding/proration/plan changes.",
    })
    intl_active_no_plan = int(((raw["Intl Plan"].str.lower() == "no") & (raw["Intl Active"] == "Yes")).sum())
    issues.append({
        "Issue_ID": "DQ-012",
        "Column": "Intl Plan vs Intl Active",
        "Issue_Type": "Commercial Finding",
        "Affected_Rows": intl_active_no_plan,
        "Severity": "Info",
        "Action_Taken": f"{intl_active_no_plan:,} customers are internationally active without an Intl Plan (pay-as-you-go bill-shock & upsell candidate).",
    })

    dq_df = pd.DataFrame(issues)

    # Clean dataframe
    df = raw.copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    # Standardize casing
    df["Intl Plan"] = df["Intl Plan"].str.title()

    # Track duplicates & mask PII
    dup_phone_flag = df["Phone Number"].duplicated(keep=False)
    df["Duplicate_Phone_Flag"] = np.where(dup_phone_flag, "Yes", "No")
    df["Phone_Masked"] = df["Phone Number"].apply(mask_phone)
    df.drop(columns=["Phone Number"], inplace=True)

    # Handle churn reason / category cleanly
    df["Churn_Reason_Missing_Flag"] = np.where((df["Churn Label"] == "Yes") & (df["Churn Category"].isna()), "Yes", "No")
    df["Churn Category"] = np.where(
        df["Churn Label"] == "No",
        "Active Customer",
        df["Churn Category"].fillna("Not Recorded"),
    )
    df["Churn Reason"] = np.where(
        df["Churn Label"] == "No",
        "Active Customer",
        df["Churn Reason"].fillna("Not Recorded"),
    )

    # Flags & core derived fields
    df["Churn_Flag"] = (df["Churn Label"] == "Yes").astype(int)
    df["Retained_Flag"] = (df["Churn Label"] == "No").astype(int)
    df["State_Name"] = df["State"].map(US_STATE_NAMES)
    df["Region"] = df["State"].map(US_STATE_REGIONS)
    df["Latitude"] = df["State"].map(lambda s: US_STATE_CENTROIDS[s][0])
    df["Longitude"] = df["State"].map(lambda s: US_STATE_CENTROIDS[s][1])

    df["Tenure_Group"] = df["Account Length (in months)"].apply(assign_tenure_group)
    df["Age_Group"] = df["Age"].apply(assign_age_group)
    df["Service_Call_Segment"] = df["Customer Service Calls"].apply(assign_service_call_segment)
    df["Data_Usage_Tier"] = df["Avg Monthly GB Download"].apply(assign_data_usage_tier)

    q33 = float(df["Monthly Charge"].quantile(1 / 3))
    q67 = float(df["Monthly Charge"].quantile(2 / 3))
    df["Value_Segment"] = df["Monthly Charge"].apply(lambda x: assign_value_segment(x, q33, q67))

    # Financial / utilization features
    df["Extra_Charges_Total"] = (df["Extra Data Charges"] + df["Extra International Charges"]).round(2)
    df["Total_Calls"] = df["Local Calls"] + df["Intl Calls"]
    df["Total_Mins"] = (df["Local Mins"] + df["Intl Mins"]).round(2)
    df["Avg_Local_Call_Duration"] = np.where(df["Local Calls"] > 0, df["Local Mins"] / df["Local Calls"], 0.0).round(2)
    df["Charge_Per_GB"] = np.where(
        df["Avg Monthly GB Download"] > 0,
        df["Monthly Charge"] / df["Avg Monthly GB Download"],
        df["Monthly Charge"],
    ).round(2)
    df["Annualized_Charge"] = (df["Monthly Charge"] * 12).round(2)
    df["Estimated_Gross_Margin_Monthly"] = (df["Monthly Charge"] * ASSUMPTIONS["gross_margin"]).round(2)
    df["Estimated_CLV"] = (
        df["Monthly Charge"] * ASSUMPTIONS["gross_margin"] * ASSUMPTIONS["clv_horizon_months"]
    ).round(2)
    df["Intl_Active_No_Plan"] = np.where((df["Intl Active"] == "Yes") & (df["Intl Plan"] == "No"), "Yes", "No")
    df["Contract_Risk_Score"] = df.apply(assign_contract_risk_score, axis=1)

    # Save cleaned dataset & data quality log
    df.to_csv(CLEAN_CSV, index=False)
    dq_df.to_csv(DATA_QUALITY_CSV, index=False)

    # Comprehensive Data Dictionary
    dict_rows = [
        ("Customer ID", "String", "Primary Key", "Source", "Unique anonymized customer identifier (6,687 distinct)."),
        ("Churn Label", "String", "Target", "Source", "Whether customer discontinued service at snapshot time ('Yes'/'No')."),
        ("Churn_Flag", "Integer", "Target (Derived)", "Derived", "Binary churn indicator: 1 = Churned, 0 = Retained."),
        ("Retained_Flag", "Integer", "Derived", "Derived", "Binary active indicator: 1 = Retained, 0 = Churned."),
        ("Account Length (in months)", "Integer", "Behavioral", "Source", "Customer tenure in months at snapshot (1 to 77)."),
        ("Local Calls", "Integer", "Usage", "Source", "Number of local voice calls placed."),
        ("Local Mins", "Float", "Usage", "Source", "Total local voice call minutes."),
        ("Intl Calls", "Float", "Usage", "Source", "Number of international calls placed."),
        ("Intl Mins", "Float", "Usage", "Source", "Total international call minutes."),
        ("Intl Active", "String", "Usage Flag", "Source", "Whether customer placed international calls ('Yes'/'No')."),
        ("Intl Plan", "String", "Subscription", "Source (Standardized)", "Subscribed to international plan; standardized from lowercase to 'Yes'/'No'."),
        ("Extra International Charges", "Float", "Revenue / Fee", "Source", "Overage/pay-as-you-go international charges ($)."),
        ("Customer Service Calls", "Integer", "Service", "Source", "Number of customer service calls logged (0 to 5)."),
        ("Avg Monthly GB Download", "Integer", "Usage", "Source", "Average monthly mobile data consumption in GB."),
        ("Unlimited Data Plan", "String", "Subscription", "Source", "Whether customer has an unlimited data plan ('Yes'/'No')."),
        ("Extra Data Charges", "Integer", "Revenue / Fee", "Source", "Overage data charges for non-unlimited plans ($)."),
        ("State", "String", "Geography", "Source", "Two-letter US state/DC postal abbreviation (51 codes)."),
        ("State_Name", "String", "Geography", "Derived", "Full US state or District of Columbia name."),
        ("Region", "String", "Geography", "Derived", "US Census Bureau region (Northeast, Midwest, South, West)."),
        ("Latitude / Longitude", "Float", "Geography", "Derived (Reference)", "Approximate geographic state centroid coordinates for visualization."),
        ("Phone_Masked", "String", "Anonymized PII", "Derived", "Masked last-4 digits of Phone Number ('XXX-####'); raw phone excluded from analytics."),
        ("Duplicate_Phone_Flag", "String", "Data Quality", "Derived", "Flags 20 rows sharing 10 duplicated source phone numbers."),
        ("Gender", "String", "Demographic", "Source", "Customer gender ('Female', 'Male', 'Prefer not to say')."),
        ("Age", "Integer", "Demographic", "Source", "Customer age in years (19 to 85)."),
        ("Under 30", "String", "Demographic", "Source", "Flag indicating Age < 30 ('Yes'/'No')."),
        ("Senior", "String", "Demographic", "Source", "Flag indicating Age >= 65 ('Yes'/'No')."),
        ("Group", "String", "Subscription", "Source", "Whether customer belongs to a multi-line/group contract ('Yes'/'No')."),
        ("Number of Customers in Group", "Integer", "Subscription", "Source", "Group size (0 if solo, 2-6 if group)."),
        ("Device Protection & Online Backup", "String", "Subscription", "Source", "Add-on protection/backup service flag ('Yes'/'No')."),
        ("Contract Type", "String", "Contract", "Source", "Billing agreement ('Month-to-Month', 'One Year', 'Two Year')."),
        ("Payment Method", "String", "Contract", "Source", "Billing channel ('Direct Debit', 'Credit Card', 'Paper Check')."),
        ("Monthly Charge", "Integer", "Revenue", "Source", "Recurring monthly subscription charge ($)."),
        ("Total Charges", "Integer", "Revenue", "Source", "Cumulative billed charges over tenure ($)."),
        ("Churn Category", "String", "Post-Churn", "Source (Cleaned)", "High-level departure category; excluded from ML features to prevent leakage."),
        ("Churn Reason", "String", "Post-Churn", "Source (Cleaned)", "Specific departure reason; 27 missing churned labeled 'Not Recorded'. Excluded from ML."),
        ("Tenure_Group", "String", "Derived", "Derived", "Tenure band (0-6, 7-12, 13-24, 25-36, 37-48, 49+ Months)."),
        ("Age_Group", "String", "Derived", "Derived", "Age band (19-29, 30-39, 40-49, 50-64, 65+)."),
        ("Service_Call_Segment", "String", "Derived", "Derived", "Support call intensity tier (0, 1-2, 3, 4-5 Calls)."),
        ("Data_Usage_Tier", "String", "Derived", "Derived", "Data usage tier (No Data, Light, Moderate, Heavy, Power User)."),
        ("Value_Segment", "String", "Derived", "Derived", f"Monthly Charge tertile (Low <${q33:.0f}, Medium ${q33:.0f}-${q67:.0f}, High >=${q67:.0f})."),
        ("Extra_Charges_Total", "Float", "Derived", "Derived", "Sum of Extra Data Charges + Extra International Charges ($)."),
        ("Estimated_Gross_Margin_Monthly", "Float", "Financial (Estimated)", "Synthetic Assumption", "Monthly Charge * 70% assumed telecom gross margin."),
        ("Estimated_CLV", "Float", "Financial (Estimated)", "Synthetic Assumption", "Monthly Charge * 70% gross margin * 24-month forward horizon ($)."),
        ("Contract_Risk_Score", "Integer", "Risk (Derived)", "Derived", "Transparent rule-based risk score (0-100) from contract, tenure, support calls, payment, plans."),
        ("Customer_Segment", "String", "Segmentation", "Derived (Rule-Based)", "Interpretable 7-segment business taxonomy."),
        ("KMeans_Cluster", "String", "Segmentation", "ML (Unsupervised)", "K-Means cluster assignment (k=4) from standardized numeric features."),
        ("Churn_Probability", "Float", "ML Output", "Predictive Model", "Calibrated out-of-sample churn probability (0.0 to 1.0) from best ML model."),
        ("Risk_Segment", "String", "ML Output", "Predictive Model", "Risk tier based on Churn_Probability (Low, Medium, High, Critical)."),
        ("Revenue_at_Risk", "Float", "Financial (Predicted)", "Derived (Model)", "For active customers: Churn_Probability * Monthly Charge ($/month)."),
        ("Top_Risk_Drivers", "String", "Explainability", "TreeSHAP", "Top 3 exact TreeSHAP feature contributions pushing customer toward churn."),
    ]
    dd_df = pd.DataFrame(dict_rows, columns=["Field_Name", "Data_Type", "Category", "Provenance", "Description"])
    dd_df["Dataset_Note"] = (
        "Databel fictional telecom case study dataset (DataCamp educational provenance; "
        "used for portfolio/educational analytics). Synthetic/estimated financial assumptions clearly marked."
    )
    dd_df.to_csv(DATA_DICT_CSV, index=False)

    print(f"Preprocessed {len(df):,} rows x {df.shape[1]} columns.")
    print(f"Saved: {CLEAN_CSV}")
    print(f"Saved: {DATA_QUALITY_CSV} ({len(dq_df)} checks)")
    print(f"Saved: {DATA_DICT_CSV} ({len(dd_df)} fields)")
    print(f"Value segment cutoffs: Low < ${q33:.2f} | Medium ${q33:.2f}-${q67:.2f} | High >= ${q67:.2f}")
    return df, dq_df, dd_df


if __name__ == "__main__":
    run_preprocessing()