"""Tableau calculated fields (57 fields) and interactive parameters (9 params) for ClientMetrics."""
from xml.sax.saxutils import escape

def q(s: str) -> str:
    return escape(str(s), {'"': "&quot;", "'": "&apos;"})

CUSTOMERS_CALCS = [
    ("Calc_Churn_Flag", "Churn Flag", "integer", "measure", "quantitative", 'IF [Churn Label] = "Yes" THEN 1 ELSE 0 END', "0"),
    ("Calc_Retained_Flag", "Retained Flag", "integer", "measure", "quantitative", 'IF [Churn Label] = "No" THEN 1 ELSE 0 END', "0"),
    ("Calc_Total_Customers", "Total Customers", "integer", "measure", "quantitative", "COUNTD([Customer ID])", "#,##0"),
    ("Calc_Churned_Customers", "Churned Customers", "integer", "measure", "quantitative", "COUNTD(IF [Churn_Flag] = 1 THEN [Customer ID] END)", "#,##0"),
    ("Calc_Retained_Customers", "Retained Customers", "integer", "measure", "quantitative", "COUNTD(IF [Churn_Flag] = 0 THEN [Customer ID] END)", "#,##0"),
    ("Calc_Churn_Rate", "Churn Rate", "real", "measure", "quantitative", "[Calc_Churned_Customers] / [Calc_Total_Customers]", "0.0%"),
    ("Calc_Retention_Rate", "Retention Rate", "real", "measure", "quantitative", "1 - [Calc_Churn_Rate]", "0.0%"),
    ("Calc_Total_Revenue", "Total Revenue", "real", "measure", "quantitative", "SUM([Total Charges])", "$#,##0"),
    ("Calc_Total_MRR_All", "Total Monthly Charge (All)", "real", "measure", "quantitative", "SUM([Monthly Charge])", "$#,##0"),
    ("Calc_Active_MRR", "Monthly Recurring Revenue", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 0 THEN [Monthly Charge] ELSE 0 END)", "$#,##0"),
    ("Calc_Churned_MRR", "Churned Customer Monthly Revenue", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 1 THEN [Monthly Charge] ELSE 0 END)", "$#,##0"),
    ("Calc_Avg_Monthly_Rev", "Average Monthly Revenue", "real", "measure", "quantitative", "AVG([Monthly Charge])", "$#,##0.00"),
    ("Calc_Annual_Rev_Loss", "Estimated Annualized Revenue Loss", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 1 THEN [Monthly Charge] ELSE 0 END) * 12", "$#,##0"),
    ("Calc_Rev_at_Risk_Monthly", "Revenue at Risk (Monthly)", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 0 THEN [Churn_Probability] * [Monthly Charge] ELSE 0 END)", "$#,##0"),
    ("Calc_Rev_at_Risk_Annual", "Expected Revenue at Risk (Annual)", "real", "measure", "quantitative", "[Calc_Rev_at_Risk_Monthly] * 12", "$#,##0"),
    ("Calc_CLV_Total", "Total Estimated CLV", "real", "measure", "quantitative", "SUM([Monthly Charge] * [Parameters].[P_Gross_Margin] * 24)", "$#,##0"),
    ("Calc_CLV_Avg", "Customer Lifetime Value Estimate", "real", "measure", "quantitative", "AVG([Monthly Charge] * [Parameters].[P_Gross_Margin] * 24)", "$#,##0"),
    ("Calc_CLV_Lost", "Churned CLV Lost", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 1 THEN [Monthly Charge] * [Parameters].[P_Gross_Margin] * 24 ELSE 0 END)", "$#,##0"),
    ("Calc_Active_CLV_Risk", "Active CLV at Risk", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 0 THEN [Churn_Probability] * [Monthly Charge] * [Parameters].[P_Gross_Margin] * 24 ELSE 0 END)", "$#,##0"),
    ("Calc_Monthly_GP", "Est Monthly Gross Profit", "real", "measure", "quantitative", "SUM(IF [Churn_Flag] = 0 THEN [Monthly Charge] ELSE 0 END) * [Parameters].[P_Gross_Margin]", "$#,##0"),
    ("Calc_Avg_Tenure", "Average Customer Tenure", "real", "measure", "quantitative", "AVG([Account Length (in months)])", "0.0"),
    ("Calc_Avg_Age", "Average Customer Age", "real", "measure", "quantitative", "AVG([Age])", "0.0"),
    ("Calc_Avg_Svc_Calls", "Average Service Calls", "real", "measure", "quantitative", "AVG([Customer Service Calls])", "0.00"),
    ("Calc_Total_Extra_Charges", "Total Extra Charges", "real", "measure", "quantitative", "SUM([Extra Data Charges] + [Extra International Charges])", "$#,##0"),
    ("Calc_Avg_Churn_Prob", "Average Churn Probability", "real", "measure", "quantitative", "AVG([Churn_Probability])", "0.0%"),
    ("Calc_Avg_Churn_Prob_Active", "Avg Churn Prob (Active)", "real", "measure", "quantitative", "AVG(IF [Churn_Flag] = 0 THEN [Churn_Probability] END)", "0.0%"),
    ("Calc_Dynamic_Risk_Flag", "Active High-Risk Flag", "integer", "measure", "quantitative", "IF [Churn_Flag] = 0 AND [Churn_Probability] >= [Parameters].[P_Risk_Threshold] THEN 1 ELSE 0 END", "0"),
    ("Calc_High_Risk_Count", "High-Risk Customer Count", "integer", "measure", "quantitative", "COUNTD(IF [Churn_Flag] = 0 AND [Churn_Probability] >= [Parameters].[P_Risk_Threshold] THEN [Customer ID] END)", "#,##0"),
    ("Calc_Targeted_Customers", "Simulated Customers Targeted", "real", "measure", "quantitative", "ROUND([Calc_High_Risk_Count] * [Parameters].[P_Targeting_Pct], 0)", "#,##0"),
    ("Calc_Avg_Charge_HR", "Avg Charge (High-Risk Active)", "real", "measure", "quantitative", "AVG(IF [Churn_Flag] = 0 AND [Churn_Probability] >= [Parameters].[P_Risk_Threshold] THEN [Monthly Charge] END)", "$#,##0.00"),
    ("Calc_Avg_Prob_HR", "Avg Prob (High-Risk Active)", "real", "measure", "quantitative", "AVG(IF [Churn_Flag] = 0 AND [Churn_Probability] >= [Parameters].[P_Risk_Threshold] THEN [Churn_Probability] END)", "0.0%"),
    ("Calc_Exp_Would_Churn", "Expected Would-Churn (Pool)", "real", "measure", "quantitative", "[Calc_Targeted_Customers] * [Calc_Avg_Prob_HR]", "0.0"),
    ("Calc_Exp_Retained", "Expected Customers Retained", "real", "measure", "quantitative", "[Calc_Exp_Would_Churn] * [Parameters].[P_Success_Rate]", "0.0"),
    ("Calc_Rev_Preserved", "Estimated Revenue Preserved (12m)", "real", "measure", "quantitative", "[Calc_Exp_Retained] * [Calc_Avg_Charge_HR] * 12", "$#,##0"),
    ("Calc_Expected_Ret_Benefit", "Expected Retention Benefit", "real", "measure", "quantitative", "[Calc_Rev_Preserved] * [Parameters].[P_Gross_Margin]", "$#,##0"),
    ("Calc_Campaign_Cost", "Retention Campaign Cost", "real", "measure", "quantitative", "([Calc_Targeted_Customers] * [Parameters].[P_Contact_Cost]) + (([Calc_Exp_Retained] + 0.20 * MAX(0, [Calc_Targeted_Customers] - [Calc_Exp_Would_Churn])) * [Calc_Avg_Charge_HR] * 12 * [Parameters].[P_Discount_Pct])", "$#,##0"),
    ("Calc_Net_Benefit", "Net Retention Benefit", "real", "measure", "quantitative", "[Calc_Expected_Ret_Benefit] - [Calc_Campaign_Cost]", "$#,##0"),
    ("Calc_Campaign_ROI", "Retention Campaign ROI", "real", "measure", "quantitative", "IF [Calc_Campaign_Cost] > 0 THEN [Calc_Net_Benefit] / [Calc_Campaign_Cost] ELSE 0 END", "0.0%"),
    ("Calc_Avoided_CAC", "Avoided CAC Value", "real", "measure", "quantitative", "[Calc_Exp_Retained] * [Parameters].[P_CAC]", "$#,##0"),
    ("Calc_Breakeven_Rate", "Break-even Retention Rate", "real", "measure", "quantitative", "IF [Calc_Avg_Prob_HR] * [Calc_Avg_Charge_HR] * 12 * ([Parameters].[P_Gross_Margin] - [Parameters].[P_Discount_Pct]) > 0 THEN [Parameters].[P_Contact_Cost] / ([Calc_Avg_Prob_HR] * [Calc_Avg_Charge_HR] * 12 * ([Parameters].[P_Gross_Margin] - [Parameters].[P_Discount_Pct])) ELSE 1 END", "0.0%"),
    ("Calc_FIXED_Overall_Churn", "Overall Churn Rate (FIXED)", "real", "measure", "quantitative", "{ FIXED : SUM([Churn_Flag]) / COUNTD([Customer ID]) }", "0.0%"),
    ("Calc_FIXED_State_Churn", "State Churn Rate (FIXED)", "real", "measure", "quantitative", "{ FIXED [State] : SUM([Churn_Flag]) / COUNTD([Customer ID]) }", "0.0%"),
    ("Calc_FIXED_Region_Churn", "Region Churn Rate (FIXED)", "real", "measure", "quantitative", "{ FIXED [Region] : SUM([Churn_Flag]) / COUNTD([Customer ID]) }", "0.0%"),
    ("Calc_FIXED_Contract_ARPU", "Contract Avg Charge (FIXED)", "real", "measure", "quantitative", "{ FIXED [Contract Type] : AVG([Monthly Charge]) }", "$#,##0.00"),
    ("Calc_Charge_vs_Contract", "Charge Variance vs Contract", "real", "measure", "quantitative", "[Monthly Charge] - [Calc_FIXED_Contract_ARPU]", "$#,##0.00"),
    ("Calc_Churn_Variance", "Churn Rate Variance", "real", "measure", "quantitative", "[Calc_Churn_Rate] - AVG([Calc_FIXED_Overall_Churn])", "+0.0%;-0.0%;0.0%"),
    ("Calc_INCLUDE_Prob", "Customer Avg Prob (INCLUDE)", "real", "measure", "quantitative", "AVG({ INCLUDE [Customer ID] : MAX([Churn_Probability]) })", "0.0%"),
    ("Calc_EXCLUDE_Rev_Share", "Revenue Share (EXCLUDE)", "real", "measure", "quantitative", "SUM([Monthly Charge]) / SUM({ EXCLUDE [State], [Contract Type], [Customer_Segment] : SUM([Monthly Charge]) })", "0.0%"),
    ("Calc_Geo_Rank", "Geographic Churn Rank", "integer", "measure", "quantitative", "RANK([Calc_Churn_Rate], 'desc')", "#,##0"),
    ("Calc_Churn_Contrib", "Churn Contribution Percentage", "real", "measure", "quantitative", "[Calc_Churned_Customers] / TOTAL([Calc_Churned_Customers])", "0.0%"),
    ("Calc_Rev_Contrib", "Revenue Contribution Percentage", "real", "measure", "quantitative", "SUM([Monthly Charge]) / TOTAL(SUM([Monthly Charge]))", "0.0%"),
    ("Calc_Running_Churn_Pct", "Cumulative Churn Share (Pareto)", "real", "measure", "quantitative", "RUNNING_SUM([Calc_Churned_Customers]) / TOTAL([Calc_Churned_Customers])", "0.0%"),
    ("Calc_Churn_Percentile", "Churn Rate Percentile", "real", "measure", "quantitative", "RANK_PERCENTILE([Calc_Churn_Rate])", "0%"),
    ("Calc_Dynamic_KPI", "Dynamic KPI Selection", "real", "measure", "quantitative", "CASE [Parameters].[P_KPI_Select] WHEN 'Churn Rate' THEN [Calc_Churn_Rate] WHEN 'Retention Rate' THEN [Calc_Retention_Rate] WHEN 'Active MRR' THEN [Calc_Active_MRR] WHEN 'Revenue at Risk' THEN [Calc_Rev_at_Risk_Monthly] WHEN 'Avg CLV' THEN [Calc_CLV_Avg] ELSE [Calc_Churn_Rate] END", "#,##0.00"),
    ("Calc_Sample_Guardrail", "Sample Size Guardrail", "string", "measure", "nominal", "IF [Calc_Total_Customers] < 30 THEN 'Low Sample (<30)' ELSE 'Sufficient' END", ""),
    ("Calc_Bill_Shock", "Intl Bill Shock Flag", "string", "dimension", "nominal", "IF [Intl_Active_No_Plan] = 'Yes' AND [Extra International Charges] > 0 THEN 'Bill Shock Risk' ELSE 'Standard' END", ""),
    ("Calc_Tenure_Band_Sort", "Tenure Band Label", "string", "dimension", "nominal", "IF [Account Length (in months)] <= 6 THEN '01: 0-6 Mo' ELSEIF [Account Length (in months)] <= 12 THEN '02: 7-12 Mo' ELSEIF [Account Length (in months)] <= 24 THEN '03: 13-24 Mo' ELSEIF [Account Length (in months)] <= 36 THEN '04: 25-36 Mo' ELSEIF [Account Length (in months)] <= 48 THEN '05: 37-48 Mo' ELSE '06: 49+ Mo' END", ""),
]

def build_calc_xml() -> str:
    return "\n".join(
        f"      <column caption='{q(cap)}' datatype='{dt}' name='[{name}]' role='{role}' type='{mt}'"
        + (f" default-format='{fmt}'" if fmt else "")
        + f">\n        <calculation class='tableau' formula='{q(fml)}' />\n      </column>"
        for name, cap, dt, role, mt, fml, fmt in CUSTOMERS_CALCS
    )

def build_parameters_ds() -> str:
    return """    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>
      <aliases enabled='yes' />
      <column caption='Dynamic KPI Selector' datatype='string' name='[P_KPI_Select]' param-domain-type='list' role='measure' type='nominal' value='&quot;Churn Rate&quot;'>
        <calculation class='tableau' formula='&quot;Churn Rate&quot;' />
        <members>
          <member value='&quot;Churn Rate&quot;' /><member value='&quot;Retention Rate&quot;' />
          <member value='&quot;Active MRR&quot;' /><member value='&quot;Revenue at Risk&quot;' />
          <member value='&quot;Avg CLV&quot;' />
        </members>
      </column>
      <column caption='Risk Probability Threshold' datatype='real' default-format='0%' name='[P_Risk_Threshold]' param-domain-type='range' role='measure' type='quantitative' value='0.58'>
        <calculation class='tableau' formula='0.58' /><range granularity='0.02' max='0.85' min='0.20' />
      </column>
      <column caption='Retention Campaign Budget ($)' datatype='real' default-format='$#,##0' name='[P_Campaign_Budget]' param-domain-type='range' role='measure' type='quantitative' value='150000'>
        <calculation class='tableau' formula='150000' /><range granularity='10000' max='500000' min='25000' />
      </column>
      <column caption='Discount Offer %' datatype='real' default-format='0%' name='[P_Discount_Pct]' param-domain-type='range' role='measure' type='quantitative' value='0.15'>
        <calculation class='tableau' formula='0.15' /><range granularity='0.05' max='0.35' min='0.00' />
      </column>
      <column caption='Customer Targeting %' datatype='real' default-format='0%' name='[P_Targeting_Pct]' param-domain-type='range' role='measure' type='quantitative' value='0.80'>
        <calculation class='tableau' formula='0.80' /><range granularity='0.10' max='1.00' min='0.10' />
      </column>
      <column caption='Expected Save Rate %' datatype='real' default-format='0%' name='[P_Success_Rate]' param-domain-type='range' role='measure' type='quantitative' value='0.30'>
        <calculation class='tableau' formula='0.30' /><range granularity='0.05' max='0.60' min='0.05' />
      </column>
      <column caption='Customer Acquisition Cost ($)' datatype='real' default-format='$#,##0' name='[P_CAC]' param-domain-type='range' role='measure' type='quantitative' value='350'>
        <calculation class='tableau' formula='350' /><range granularity='25' max='800' min='100' />
      </column>
      <column caption='Retention Contact Cost ($)' datatype='real' default-format='$#,##0' name='[P_Contact_Cost]' param-domain-type='range' role='measure' type='quantitative' value='25'>
        <calculation class='tableau' formula='25' /><range granularity='5' max='100' min='5' />
      </column>
      <column caption='Gross Margin Assumption %' datatype='real' default-format='0%' name='[P_Gross_Margin]' param-domain-type='range' role='measure' type='quantitative' value='0.70'>
        <calculation class='tableau' formula='0.70' /><range granularity='0.05' max='0.85' min='0.40' />
      </column>
    </datasource>"""