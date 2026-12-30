"""Retention campaign financial simulator, sensitivity matrix, assumptions & strategic roadmap (SYNTHETIC)."""
import json
import numpy as np
import pandas as pd
from config import ENRICHED_CSV, DATA_SYNTHETIC, ASSUMPTIONS, MODELS_DIR


def simulate_scenario(active_pool, name, targeting_pct, discount_pct, success_rate, budget_cap,
                      cac=ASSUMPTIONS["cac"], contact_cost=ASSUMPTIONS["retention_contact_cost"],
                      gross_margin=ASSUMPTIONS["gross_margin"], duration_months=ASSUMPTIONS["discount_duration_months"]):
    pool = active_pool.sort_values("Expected_Annual_Rev_at_Risk", ascending=False)
    n_target = max(1, int(round(len(pool) * targeting_pct)))
    targeted = pool.head(n_target)
    avg_m = float(targeted["Monthly Charge"].mean())
    avg_p = float(targeted["Churn_Probability"].mean())
    exp_churn = float(targeted["Churn_Probability"].sum())
    exp_ret = exp_churn * success_rate
    non_churn = max(0.0, n_target - exp_churn)
    disc_cost = (exp_ret + 0.20 * non_churn) * avg_m * discount_pct * duration_months
    outreach_cost = n_target * contact_cost
    total_cost = outreach_cost + disc_cost
    rev_preserved = exp_ret * avg_m * 12
    inc_gp = rev_preserved * gross_margin
    net_benefit = inc_gp - total_cost
    roi = (net_benefit / total_cost) if total_cost > 0 else 0.0
    unit_b = exp_churn * avg_m * duration_months * (gross_margin - discount_pct)
    fixed_c = outreach_cost + 0.20 * non_churn * avg_m * discount_pct * duration_months
    breakeven = (fixed_c / unit_b) if unit_b > 0 else 1.0
    return {
        "Scenario": name, "Data_Type": "SIMULATED (Synthetic Assumptions)",
        "Targeting_Pct": round(targeting_pct, 2), "Discount_Pct": round(discount_pct, 2),
        "Assumed_Success_Rate": round(success_rate, 2), "Budget_Cap": round(budget_cap, 2),
        "CAC_Assumption": round(cac, 2), "Contact_Cost_Per_Customer": round(contact_cost, 2),
        "Gross_Margin_Assumption": round(gross_margin, 2), "Eligible_High_Risk_Pool": int(len(active_pool)),
        "Customers_Targeted": int(n_target), "Avg_Monthly_Charge_Targeted": round(avg_m, 2),
        "Avg_Churn_Probability_Targeted": round(avg_p, 4), "Expected_Would_Churn": round(exp_churn, 1),
        "Expected_Customers_Retained": round(exp_ret, 1), "Estimated_Revenue_Preserved_12m": round(rev_preserved, 2),
        "Outreach_Cost": round(outreach_cost, 2), "Discount_Cost_12m": round(disc_cost, 2),
        "Total_Campaign_Expenditure": round(total_cost, 2), "Incremental_Gross_Profit_12m": round(inc_gp, 2),
        "Net_Retention_Benefit_12m": round(net_benefit, 2), "Avoided_CAC_Replacement_Value": round(exp_ret * cac, 2),
        "Campaign_ROI_Pct": round(roi, 4), "Break_Even_Success_Rate": round(float(np.clip(breakeven, 0, 1)), 4),
        "Within_Budget": "Yes" if total_cost <= budget_cap else "No",
    }


def run_simulator():
    DATA_SYNTHETIC.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ENRICHED_CSV)
    with open(MODELS_DIR / "model_metadata.json", encoding="utf-8") as f:
        meta = json.load(f)

    active_risk = df[(df["Churn_Flag"] == 0) & (df["Risk_Segment"].isin(["High", "Critical"]))].copy()
    if len(active_risk) < 50:
        active_risk = df[df["Churn_Flag"] == 0].sort_values("Churn_Probability", ascending=False).head(300).copy()

    scen_df = pd.DataFrame([
        simulate_scenario(active_risk, "Conservative", 0.50, 0.10, 0.20, 75000.0),
        simulate_scenario(active_risk, "Balanced", 0.80, 0.15, 0.30, 150000.0),
        simulate_scenario(active_risk, "Aggressive", 1.00, 0.20, 0.40, 250000.0),
    ])
    scen_df.to_csv(DATA_SYNTHETIC / "retention_scenarios.csv", index=False)

    sens_rows = []
    for disc in [0.05, 0.10, 0.15, 0.20, 0.25]:
        for sr in [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]:
            r = simulate_scenario(active_risk, f"D{int(disc*100)}_S{int(sr*100)}", 1.0, disc, sr, 300000.0)
            sens_rows.append({"Discount_Pct": disc, "Success_Rate": sr, "Net_Benefit_12m": r["Net_Retention_Benefit_12m"],
                              "Campaign_ROI_Pct": r["Campaign_ROI_Pct"], "Total_Cost": r["Total_Campaign_Expenditure"],
                              "Revenue_Preserved_12m": r["Estimated_Revenue_Preserved_12m"]})
    pd.DataFrame(sens_rows).to_csv(DATA_SYNTHETIC / "sensitivity_matrix.csv", index=False)

    assump_df = pd.DataFrame([
        ("Gross Margin", "70%", "0.70", "Synthetic Assumption", "Industry telecom benchmark (65-75%)."),
        ("Cost to Serve (COGS)", "30%", "0.30", "Synthetic Assumption", "Complement of Gross Margin."),
        ("Customer Acquisition Cost (CAC)", "$350", "350", "Synthetic Assumption", "Estimated blended acquisition cost per telecom subscriber."),
        ("Retention Contact Cost", "$25", "25", "Synthetic Assumption", "Blended outreach cost per targeted account."),
        ("Discount Duration", "12 Months", "12", "Synthetic Assumption", "Duration of loyalty credit in simulation."),
        ("Forward CLV Horizon", "24 Months", "24", "Synthetic Assumption", "Estimated CLV = MRR * 0.70 * 24."),
        ("Non-Churner Discount Leakage", "20%", "0.20", "Synthetic Assumption", "Share of non-churning targeted pool also claiming discount."),
        ("Optimal F1 Threshold", str(meta["optimal_f1_threshold"]), str(meta["optimal_f1_threshold"]), "Model-Derived", "Hold-out F1 optimal probability cutoff."),
        ("Causal Disclaimer", "Non-Causal", "N/A", "Methodology Guardrail", "Campaign save rates require A/B holdout validation before scaling."),
    ], columns=["Parameter", "Display_Value", "Numeric_Value", "Classification", "Rationale_and_Notes"])
    assump_df.to_csv(DATA_SYNTHETIC / "assumptions.csv", index=False)

    mtm = df[df["Contract Type"] == "Month-to-Month"]
    yr1 = df[df["Contract Type"] == "One Year"]
    yr2 = df[df["Contract Type"] == "Two Year"]
    svc3 = df[df["Customer Service Calls"] >= 3]
    active_svc2 = int(((df["Churn_Flag"] == 0) & (df["Customer Service Calls"] >= 2)).sum())
    comp_n = int((df["Churn Category"] == "Competitor").sum())
    comp_pct = comp_n / max(1, int(df["Churn_Flag"].sum()))
    intl_np = df[df["Intl_Active_No_Plan"] == "Yes"]
    unltd_c = df[df["Unlimited Data Plan"] == "Yes"]["Churn_Flag"].mean()
    non_u_c = df[df["Unlimited Data Plan"] == "No"]["Churn_Flag"].mean()
    st_grp = df.groupby("State").agg(n=("Customer ID", "count"), rate=("Churn_Flag", "mean")).query("n >= 50").sort_values("rate", ascending=False)
    top_st = ", ".join(f"{i} ({r['rate']*100:.1f}%)" for i, r in st_grp.head(3).iterrows())
    att_n = int((df["Churn Category"] == "Attitude").sum())

    recs = [
        ("REC-01", "Service Escalation Recovery Desk", "Customer Care", "Short-Term (0-3 mo)",
         f"3+ support calls churn at {svc3['Churn_Flag'].mean()*100:.1f}% (n={len(svc3):,}); {active_svc2:,} active customers have 2+ calls.",
         "High", 9, 4, "Route 2nd-call customers to Tier-2 SLA resolution with fee-waiver authority & 48-hr callback.", "Protects high-risk support accounts"),
        ("REC-02", "Month-to-Month to Annual Migration", "Retention & Pricing", "Short-Term (0-3 mo)",
         f"MTM churn is {mtm['Churn_Flag'].mean()*100:.1f}% ({int(mtm['Churn_Flag'].sum()):,}/{len(mtm):,}) vs {yr1['Churn_Flag'].mean()*100:.1f}% (1-Yr) & {yr2['Churn_Flag'].mean()*100:.1f}% (2-Yr).",
         "High", 10, 5, "Offer 10-15% 12-mo discount + device protection trial for MTM-to-Annual upgrade.", "Largest addressable churn pool"),
        ("REC-03", "Competitive Win-Back & Device Refresh", "Product & Marketing", "Medium-Term (3-6 mo)",
         f"Competitor category explains {comp_pct*100:.1f}% ({comp_n:,}) of churn exits (offers, devices, speeds, data).",
         "High", 8, 7, "Price-match tier + device trade-in refresh for high-ARPU tenured customers.", "Defends core revenue share"),
        ("REC-04", "Intl Plan Bill-Shock Intervention", "Revenue Ops / Product", "Short-Term (0-3 mo)",
         f"{len(intl_np):,} customers make intl calls without Intl Plan (${intl_np['Extra International Charges'].sum():,.0f} extra fees).",
         "Medium", 7, 3, "Automated right-sizing SMS/email moving pay-as-you-go callers onto flat-rate Intl Plan.", "Quick win / upsell + churn cut"),
        ("REC-05", "Unlimited Plan Value & Speed Audit", "Network & Product", "Medium-Term (3-9 mo)",
         f"Unlimited Data churn {unltd_c*100:.1f}% vs {non_u_c*100:.1f}% capped plans.",
         "Medium", 7, 6, "Audit throttling policy, speed SLAs, and plan pricing clarity for Unlimited accounts.", "Addresses hidden dissatisfaction"),
        ("REC-06", "Regional Churn Taskforce", "Regional Operations", "Medium-Term (3-6 mo)",
         f"Top-churn states (n>=50): {top_st}.",
         "Medium", 6, 5, "Review local carrier coverage, dealer quality, and competitor promos in top-10 churn states.", "Targets geographic hotspots"),
        ("REC-07", "Support QA & Self-Service Overhaul", "CX & Digital", "Long-Term (6-12 mo)",
         f"Attitude category drives {att_n:,} exits ({att_n/max(1,int(df['Churn_Flag'].sum()))*100:.1f}% of churn).",
         "High", 8, 8, "Call QA coaching, sentiment alerting, and modernized self-service billing portal.", "Reduces repeat escalations"),
        ("REC-08", "CRM Churn-Propensity Integration", "BI & Data Science", "Short-Term (1-3 mo)",
         f"Calibrated ML flags {meta['active_high_risk_count']:,} active High/Critical accounts (${meta['active_rev_at_risk_annual']:,.0f}/yr at risk).",
         "High", 9, 4, "Push weekly out-of-sample probabilities + top-3 TreeSHAP drivers into CRM with A/B holdouts.", "Enables measurable ROI across REC-01..07"),
    ]
    pd.DataFrame(recs, columns=[
        "Rec_ID", "Initiative", "Department", "Horizon", "Analytical_Finding",
        "Priority", "Impact_Score_10", "Effort_Score_10", "Action_Plan", "Strategic_Outcome"
    ]).to_csv(DATA_SYNTHETIC / "strategic_recommendations.csv", index=False)

    print(scen_df[["Scenario", "Customers_Targeted", "Expected_Customers_Retained", "Estimated_Revenue_Preserved_12m", "Total_Campaign_Expenditure", "Net_Retention_Benefit_12m", "Campaign_ROI_Pct", "Break_Even_Success_Rate"]].to_string(index=False))


if __name__ == "__main__":
    run_simulator()