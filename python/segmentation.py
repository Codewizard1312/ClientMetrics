"""Rule-based 7-segment taxonomy + K-Means clustering comparison + master enriched dataset builder."""
import json
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from config import CLEAN_CSV, PREDICTIONS_CSV, ENRICHED_CSV, MODELS_DIR, RANDOM_SEED


RECOMMENDED_ACTIONS = {
    "Service-Dissatisfied": "Immediate Tier-2 callback + fee waiver + SLA recovery plan",
    "High-Value At-Risk": "12-mo loyalty discount (15%) + annual contract upgrade + advisor",
    "Premium Loyal": "VIP rewards + early device upgrade + referral bonus",
    "New Customers": "Day-30/90 onboarding check-in + plan right-sizing",
    "Low-Engagement": "Re-engagement bundle + lower-tier right-size offer",
    "Price-Sensitive": "Multi-line/group discount + autopay credit incentive",
    "Long-Term Stable": "Annual renewal incentive + device protection cross-sell",
}


def assign_business_segment(row, q_high, q_low):
    if row["Customer Service Calls"] >= 3:
        return "Service-Dissatisfied"
    if row["Monthly Charge"] >= q_high and (row["Churn_Probability"] >= 0.40 or row["Contract Type"] == "Month-to-Month"):
        return "High-Value At-Risk"
    if row["Monthly Charge"] >= q_high and row["Contract Type"] in ("One Year", "Two Year") and row["Account Length (in months)"] >= 24:
        return "Premium Loyal"
    if row["Account Length (in months)"] <= 12:
        return "New Customers"
    if row["Avg Monthly GB Download"] <= 2 and row["Local Mins"] <= 150:
        return "Low-Engagement"
    if row["Monthly Charge"] <= q_low:
        return "Price-Sensitive"
    return "Long-Term Stable"


def run_segmentation():
    df = pd.read_csv(CLEAN_CSV)
    preds = pd.read_csv(PREDICTIONS_CSV)
    merged = df.merge(
        preds[["Customer ID", "Split_Set", "Churn_Probability", "Predicted_Churn_Opt",
               "Risk_Segment", "Top_Risk_Drivers", "Expected_Monthly_Rev_at_Risk", "Expected_Annual_Rev_at_Risk"]],
        on="Customer ID", how="inner", validate="1:1"
    )
    q_low = float(merged["Monthly Charge"].quantile(0.33))
    q_high = float(merged["Monthly Charge"].quantile(0.67))
    merged["Customer_Segment"] = merged.apply(lambda r: assign_business_segment(r, q_high, q_low), axis=1)
    merged["Recommended_Action"] = merged["Customer_Segment"].map(RECOMMENDED_ACTIONS)

    km_cols = ["Account Length (in months)", "Monthly Charge", "Local Mins", "Intl Mins", "Avg Monthly GB Download", "Customer Service Calls", "Age"]
    X_km = StandardScaler().fit_transform(merged[km_cols])
    sil_scores = {}
    for k in [3, 4, 5, 6]:
        labels_tmp = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_SEED).fit_predict(X_km)
        sil_scores[k] = round(float(silhouette_score(X_km, labels_tmp, sample_size=2000, random_state=RANDOM_SEED)), 4)

    merged["KMeans_Cluster_ID"] = KMeans(n_clusters=4, n_init=15, random_state=RANDOM_SEED).fit_predict(X_km)
    profiles = merged.groupby("KMeans_Cluster_ID")[["Monthly Charge", "Account Length (in months)", "Intl Mins", "Customer Service Calls"]].mean()
    labels, used = {}, set()
    c_svc = profiles["Customer Service Calls"].idxmax(); labels[c_svc] = "C1: High-Support Escalators"; used.add(c_svc)
    rem = [i for i in profiles.index if i not in used]
    c_intl = profiles.loc[rem, "Intl Mins"].idxmax(); labels[c_intl] = "C2: Global / High-ARPU Users"; used.add(c_intl)
    rem = [i for i in profiles.index if i not in used]
    c_ten = profiles.loc[rem, "Account Length (in months)"].idxmax(); labels[c_ten] = "C3: Tenured Core Accounts"; used.add(c_ten)
    for i in profiles.index:
        if i not in used: labels[i] = "C4: Emerging / Light Users"
    merged["KMeans_Cluster"] = merged["KMeans_Cluster_ID"].map(labels)

    total_mrr = float(merged["Monthly Charge"].sum())
    merged["Revenue_Contribution_Pct"] = (merged["Monthly Charge"] / total_mrr).round(6)
    merged["Churned_Monthly_Revenue"] = np.where(merged["Churn_Flag"] == 1, merged["Monthly Charge"], 0.0)
    merged["Retained_Monthly_Revenue"] = np.where(merged["Churn_Flag"] == 0, merged["Monthly Charge"], 0.0)
    merged["Annualized_Churn_Loss"] = merged["Churned_Monthly_Revenue"] * 12
    merged.to_csv(ENRICHED_CSV, index=False)

    merged.groupby("KMeans_Cluster").agg(
        Customers=("Customer ID", "count"), Churn_Rate=("Churn_Flag", "mean"),
        Avg_Monthly_Charge=("Monthly Charge", "mean"), Avg_Tenure=("Account Length (in months)", "mean"),
        Avg_Svc_Calls=("Customer Service Calls", "mean"), Avg_Intl_Mins=("Intl Mins", "mean"),
        Avg_GB=("Avg Monthly GB Download", "mean"),
    ).reset_index().to_csv(MODELS_DIR / "kmeans_cluster_summary.csv", index=False)
    with open(MODELS_DIR / "kmeans_silhouette.json", "w", encoding="utf-8") as f:
        json.dump({"silhouette_by_k": sil_scores, "selected_k": 4}, f, indent=2)

    print(f"Saved enriched: {ENRICHED_CSV} ({len(merged):,} x {merged.shape[1]}) | Silhouettes: {sil_scores}")
    print(merged.groupby("Customer_Segment").agg(n=("Customer ID", "count"), churn=("Churn_Flag", "mean"), mrr=("Monthly Charge", "mean")).sort_values("churn", ascending=False).to_string())


if __name__ == "__main__":
    run_segmentation()