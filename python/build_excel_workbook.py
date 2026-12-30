"""Build enterprise-grade 13-sheet Excel workbook: excel/ClientMetrics_Data.xlsx.

All summary sheets use LIVE Excel formulas (COUNTIFS, SUMIFS, AVERAGEIFS, INDEX/MATCH, IF, RANK)
pointing directly to Cleaned_Customers and Assumptions — never hardcoded outputs.
"""
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, CellIsRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import BarChart, LineChart, Reference

from config import RAW_CSV, ENRICHED_CSV, DATA_QUALITY_CSV, DATA_DICT_CSV, DATA_SYNTHETIC, EXCEL_DIR, EXCEL_FILE

NAVY = "0B1120"
SLATE = "172033"
HEADER_BLUE = "1E3A5F"
CYAN = "38BDF8"
GREEN = "10B981"
RED = "EF4444"
AMBER = "F59E0B"
WHITE = "F8FAFC"
LIGHT_BG = "F1F5F9"
ALT_ROW = "E2E8F0"
BORDER_COLOR = "CBD5E1"

THIN_BORDER = Border(
    left=Side(style="thin", color=BORDER_COLOR), right=Side(style="thin", color=BORDER_COLOR),
    top=Side(style="thin", color=BORDER_COLOR), bottom=Side(style="thin", color=BORDER_COLOR),
)
TITLE_FONT = Font(name="Calibri", size=15, bold=True, color=WHITE)
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="94A3B8")
HDR_FONT = Font(name="Calibri", size=10, bold=True, color=WHITE)
DATA_FONT = Font(name="Calibri", size=10, color="0F172A")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
FILL_NAVY = PatternFill("solid", fgColor=NAVY)
FILL_HDR = PatternFill("solid", fgColor=HEADER_BLUE)
FILL_SLATE = PatternFill("solid", fgColor=SLATE)
FILL_LIGHT = PatternFill("solid", fgColor=LIGHT_BG)
FILL_TOTAL = PatternFill("solid", fgColor="DBEAFE")


def add_banner(ws, title, subtitle, max_col):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c1 = ws.cell(1, 1, title)
    c1.font, c1.fill, c1.alignment = TITLE_FONT, FILL_NAVY, Alignment(horizontal="left", vertical="center")
    c2 = ws.cell(2, 1, subtitle)
    c2.font, c2.fill, c2.alignment = SUBTITLE_FONT, FILL_SLATE, Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 18
    for col in range(1, max_col + 1):
        ws.cell(1, col).fill = FILL_NAVY
        ws.cell(2, col).fill = FILL_SLATE


def style_table_header(ws, row_idx, headers):
    ws.row_dimensions[row_idx].height = 22
    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(row_idx, c_idx, h)
        cell.font = HDR_FONT
        cell.fill = FILL_HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER


def make_excel_table(ws, ref, name):
    tbl = Table(displayName=name, ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
    ws.add_table(tbl)


def auto_width(ws, min_w=10, max_w=38):
    for col_idx in range(1, ws.max_column + 1):
        letter = get_column_letter(col_idx)
        mx = min_w
        for row_idx in range(3, min(ws.max_row + 1, 200)):
            v = ws.cell(row_idx, col_idx).value
            if v is not None and not str(v).startswith("="):
                mx = max(mx, min(max_w, len(str(v)) + 3))
        ws.column_dimensions[letter].width = mx


def write_df_sheet(ws, title, subtitle, df, table_name, freeze="A5"):
    add_banner(ws, title, subtitle, len(df.columns))
    headers = list(df.columns)
    style_table_header(ws, 4, headers)
    for r_i, row in enumerate(df.itertuples(index=False, name=None), 5):
        for c_i, val in enumerate(row, 1):
            v = None if (isinstance(val, float) and np.isnan(val)) else val
            cell = ws.cell(r_i, c_i, v)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
    end_ref = f"{get_column_letter(len(headers))}{len(df)+4}"
    make_excel_table(ws, f"A4:{end_ref}", table_name)
    ws.freeze_panes = freeze
    ws.views.sheetView[0].showGridLines = True
    auto_width(ws)


def build_excel():
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(RAW_CSV)
    clean = pd.read_csv(ENRICHED_CSV)
    dq = pd.read_csv(DATA_QUALITY_CSV)
    dd = pd.read_csv(DATA_DICT_CSV)
    assump = pd.read_csv(DATA_SYNTHETIC / "assumptions.csv")
    scen = pd.read_csv(DATA_SYNTHETIC / "retention_scenarios.csv")

    wb = Workbook()
    wb.remove(wb.active)

    # Order of 13 required sheets
    ws_raw = wb.create_sheet("Raw_Customers")
    ws_clean = wb.create_sheet("Cleaned_Customers")
    ws_demo = wb.create_sheet("Customer_Demographics")
    ws_svc = wb.create_sheet("Service_Usage")
    ws_cont = wb.create_sheet("Contract_Analysis")
    ws_rev = wb.create_sheet("Revenue_Analysis")
    ws_rsn = wb.create_sheet("Churn_Reasons")
    ws_geo = wb.create_sheet("Geographic_Data")
    ws_risk = wb.create_sheet("Customer_Risk")
    ws_scen = wb.create_sheet("Retention_Scenarios")
    ws_dq = wb.create_sheet("Data_Quality")
    ws_dd = wb.create_sheet("Data_Dictionary")
    ws_ass = wb.create_sheet("Assumptions")

    # 1. Raw_Customers
    write_df_sheet(ws_raw, "ClientMetrics — Raw Customer Dataset (Databel)",
                   "Unmodified source snapshot (6,687 rows x 29 columns). Educational portfolio provenance.", raw, "tblRaw")

    # 2. Cleaned_Customers (core analytical columns with clear order)
    clean_cols = [
        "Customer ID", "Churn Label", "Churn_Flag", "Account Length (in months)", "Tenure_Group",
        "Gender", "Age", "Age_Group", "Under 30", "Senior", "State", "State_Name", "Region",
        "Phone_Masked", "Duplicate_Phone_Flag", "Contract Type", "Payment Method", "Group",
        "Number of Customers in Group", "Intl Plan", "Intl Active", "Intl_Active_No_Plan",
        "Unlimited Data Plan", "Device Protection & Online Backup", "Customer Service Calls",
        "Service_Call_Segment", "Local Calls", "Local Mins", "Intl Calls", "Intl Mins",
        "Avg Monthly GB Download", "Data_Usage_Tier", "Monthly Charge", "Total Charges",
        "Extra Data Charges", "Extra International Charges", "Extra_Charges_Total",
        "Churned_Monthly_Revenue", "Retained_Monthly_Revenue", "Annualized_Churn_Loss",
        "Estimated_CLV", "Value_Segment", "Contract_Risk_Score", "Churn Category", "Churn Reason",
        "Churn_Probability", "Risk_Segment", "Expected_Monthly_Rev_at_Risk", "Customer_Segment",
        "KMeans_Cluster", "Recommended_Action"
    ]
    c_df = clean[clean_cols].copy()
    write_df_sheet(ws_clean, "ClientMetrics — Cleaned & Enriched Customer Master",
                   "Standardized casing, masked PII, derived segments, calibrated OOF ML churn probabilities (6,687 rows).", c_df, "tblClean")
    n_rows = len(c_df) + 4
    col_letter = {name: get_column_letter(i + 1) for i, name in enumerate(clean_cols)}

    # Add conditional formatting & Excel lookup/formula check columns via Excel formulas
    def rng(col_name):
        L = col_letter[col_name]
        return f"Cleaned_Customers!${L}$5:${L}${n_rows}"

    # 13. Assumptions (write early so formulas can reference!)
    add_banner(ws_ass, "ClientMetrics — Financial & Modeling Assumptions",
               "All synthetic assumptions are explicitly labeled. Adjust column C numeric values to test sensitivity.", 5)
    style_table_header(ws_ass, 4, ["Parameter", "Display Value", "Numeric Input", "Classification", "Rationale & Notes"])
    for i, r in enumerate(assump.itertuples(index=False), 5):
        ws_ass.cell(i, 1, r.Parameter).border = THIN_BORDER
        ws_ass.cell(i, 2, r.Display_Value).border = THIN_BORDER
        try:
            nv = float(r.Numeric_Value)
        except Exception:
            nv = r.Numeric_Value
        c = ws_ass.cell(i, 3, nv)
        c.border = THIN_BORDER
        if isinstance(nv, float):
            c.fill = PatternFill("solid", fgColor="FEF9C3")
            c.font = Font(name="Calibri", size=10, bold=True, color="0000FF")
        ws_ass.cell(i, 4, r.Classification).border = THIN_BORDER
        ws_ass.cell(i, 5, r.Rationale_and_Notes).border = THIN_BORDER
    auto_width(ws_ass)

    # 3. Customer_Demographics (100% live formulas)
    add_banner(ws_demo, "ClientMetrics — Customer Demographics Analysis",
               "Live COUNTIFS / SUMIFS / AVERAGEIFS summary by Age Group, Gender & Senior status.", 7)
    style_table_header(ws_demo, 4, ["Age Group", "Customers", "Churned", "Retained", "Churn Rate", "Avg Monthly Charge", "Avg Tenure (Mo)"])
    age_groups = ["19-29", "30-39", "40-49", "50-64", "65+"]
    for i, ag in enumerate(age_groups, 5):
        ws_demo.cell(i, 1, ag).border = THIN_BORDER
        ws_demo.cell(i, 2, f'=COUNTIFS({rng("Age_Group")},A{i})').border = THIN_BORDER
        ws_demo.cell(i, 3, f'=COUNTIFS({rng("Age_Group")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        ws_demo.cell(i, 4, f'=B{i}-C{i}').border = THIN_BORDER
        cr = ws_demo.cell(i, 5, f'=IF(B{i}=0,0,C{i}/B{i})'); cr.number_format = "0.0%"; cr.border = THIN_BORDER
        am = ws_demo.cell(i, 6, f'=IF(B{i}=0,0,AVERAGEIFS({rng("Monthly Charge")},{rng("Age_Group")},A{i}))'); am.number_format = "$#,##0.00"; am.border = THIN_BORDER
        at = ws_demo.cell(i, 7, f'=IF(B{i}=0,0,AVERAGEIFS({rng("Account Length (in months)")},{rng("Age_Group")},A{i}))'); at.number_format = "0.0"; at.border = THIN_BORDER
    tr = 10
    ws_demo.cell(tr, 1, "TOTAL / OVERALL").font = BOLD_FONT
    ws_demo.cell(tr, 2, "=SUM(B5:B9)").font = BOLD_FONT
    ws_demo.cell(tr, 3, "=SUM(C5:C9)").font = BOLD_FONT
    ws_demo.cell(tr, 4, "=SUM(D5:D9)").font = BOLD_FONT
    c_t = ws_demo.cell(tr, 5, "=C10/B10"); c_t.number_format = "0.0%"; c_t.font = BOLD_FONT
    a_t = ws_demo.cell(tr, 6, f'=AVERAGE({rng("Monthly Charge")})'); a_t.number_format = "$#,##0.00"; a_t.font = BOLD_FONT
    t_t = ws_demo.cell(tr, 7, f'=AVERAGE({rng("Account Length (in months)")})'); t_t.number_format = "0.0"; t_t.font = BOLD_FONT
    for cc in range(1, 8):
        ws_demo.cell(tr, cc).fill = FILL_TOTAL; ws_demo.cell(tr, cc).border = THIN_BORDER

    style_table_header(ws_demo, 13, ["Gender", "Customers", "Churned", "Retained", "Churn Rate", "Avg Monthly Charge", "Est. Annual Loss"])
    for i, g in enumerate(["Female", "Male", "Prefer not to say"], 14):
        ws_demo.cell(i, 1, g).border = THIN_BORDER
        ws_demo.cell(i, 2, f'=COUNTIFS({rng("Gender")},A{i})').border = THIN_BORDER
        ws_demo.cell(i, 3, f'=COUNTIFS({rng("Gender")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        ws_demo.cell(i, 4, f'=B{i}-C{i}').border = THIN_BORDER
        cr = ws_demo.cell(i, 5, f'=IF(B{i}=0,0,C{i}/B{i})'); cr.number_format = "0.0%"; cr.border = THIN_BORDER
        am = ws_demo.cell(i, 6, f'=IF(B{i}=0,0,AVERAGEIFS({rng("Monthly Charge")},{rng("Gender")},A{i}))'); am.number_format = "$#,##0.00"; am.border = THIN_BORDER
        al = ws_demo.cell(i, 7, f'=SUMIFS({rng("Annualized_Churn_Loss")},{rng("Gender")},A{i})'); al.number_format = "$#,##0"; al.border = THIN_BORDER
    ws_demo.conditional_formatting.add("E5:E9", ColorScaleRule(start_type="num", start_value=0.15, start_color="10B981", mid_type="num", mid_value=0.27, mid_color="F59E0B", end_type="num", end_value=0.45, end_color="EF4444"))
    ch_d = BarChart(); ch_d.title = "Churn Rate by Age Group"; ch_d.y_axis.numFmt = "0%"
    ch_d.add_data(Reference(ws_demo, min_col=5, min_row=4, max_row=9), titles_from_data=True)
    ch_d.set_categories(Reference(ws_demo, min_col=1, min_row=5, max_row=9)); ws_demo.add_chart(ch_d, "A19")
    auto_width(ws_demo)

    # 4. Service_Usage (live formulas)
    add_banner(ws_svc, "ClientMetrics — Service Performance & Usage",
               "Support call cliff, International Plan gap & Data Usage Tier churn breakdown (live formulas).", 7)
    style_table_header(ws_svc, 4, ["Customer Service Calls", "Customers", "Churned", "Still Active", "Churn Rate", "Avg GB Download", "Avg Extra Charges"])
    for i, sc in enumerate([0, 1, 2, 3, 4, 5], 5):
        ws_svc.cell(i, 1, sc).border = THIN_BORDER
        ws_svc.cell(i, 2, f'=COUNTIFS({rng("Customer Service Calls")},A{i})').border = THIN_BORDER
        ws_svc.cell(i, 3, f'=COUNTIFS({rng("Customer Service Calls")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        ws_svc.cell(i, 4, f'=B{i}-C{i}').border = THIN_BORDER
        cr = ws_svc.cell(i, 5, f'=IF(B{i}=0,0,C{i}/B{i})'); cr.number_format = "0.0%"; cr.border = THIN_BORDER
        ag = ws_svc.cell(i, 6, f'=IF(B{i}=0,0,AVERAGEIFS({rng("Avg Monthly GB Download")},{rng("Customer Service Calls")},A{i}))'); ag.number_format = "0.0"; ag.border = THIN_BORDER
        ae = ws_svc.cell(i, 7, f'=IF(B{i}=0,0,AVERAGEIFS({rng("Extra_Charges_Total")},{rng("Customer Service Calls")},A{i}))'); ae.number_format = "$#,##0.00"; ae.border = THIN_BORDER
    style_table_header(ws_svc, 13, ["Data Usage Tier", "Customers", "Churned", "Churn Rate", "Unlimited Plan %", "Avg Extra Data $", "Total Extra Data $"])
    for i, dt in enumerate(["No Data Usage", "Light (1-3 GB)", "Moderate (4-8 GB)", "Heavy (9-15 GB)", "Power User (16+ GB)"], 14):
        ws_svc.cell(i, 1, dt).border = THIN_BORDER
        ws_svc.cell(i, 2, f'=COUNTIFS({rng("Data_Usage_Tier")},A{i})').border = THIN_BORDER
        ws_svc.cell(i, 3, f'=COUNTIFS({rng("Data_Usage_Tier")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        cr = ws_svc.cell(i, 4, f'=IF(B{i}=0,0,C{i}/B{i})'); cr.number_format = "0.0%"; cr.border = THIN_BORDER
        up = ws_svc.cell(i, 5, f'=IF(B{i}=0,0,COUNTIFS({rng("Data_Usage_Tier")},A{i},{rng("Unlimited Data Plan")},"Yes")/B{i})'); up.number_format = "0.0%"; up.border = THIN_BORDER
        ad = ws_svc.cell(i, 6, f'=IF(B{i}=0,0,AVERAGEIFS({rng("Extra Data Charges")},{rng("Data_Usage_Tier")},A{i}))'); ad.number_format = "$#,##0.00"; ad.border = THIN_BORDER
        td = ws_svc.cell(i, 7, f'=SUMIFS({rng("Extra Data Charges")},{rng("Data_Usage_Tier")},A{i})'); td.number_format = "$#,##0"; td.border = THIN_BORDER
    ws_svc.conditional_formatting.add("E5:E10", ColorScaleRule(start_type="num", start_value=0.05, start_color="10B981", mid_type="num", mid_value=0.4, mid_color="F59E0B", end_type="num", end_value=1.0, end_color="EF4444"))
    ch_s = BarChart(); ch_s.title = "Churn Rate by Service Calls"; ch_s.y_axis.numFmt = "0%"
    ch_s.add_data(Reference(ws_svc, min_col=5, min_row=4, max_row=10), titles_from_data=True)
    ch_s.set_categories(Reference(ws_svc, min_col=1, min_row=5, max_row=10)); ws_svc.add_chart(ch_s, "A21")
    auto_width(ws_svc)

    # 5. Contract_Analysis
    add_banner(ws_cont, "ClientMetrics — Contract, Payment & Group Analysis",
               "Live formulas comparing Contract Type, Payment Method & Group Membership.", 7)
    style_table_header(ws_cont, 4, ["Contract Type", "Customers", "Churned", "Churn Rate", "Share of All Churn", "Active MRR", "Est. Annual Loss"])
    for i, ct in enumerate(["Month-to-Month", "One Year", "Two Year"], 5):
        ws_cont.cell(i, 1, ct).border = THIN_BORDER
        ws_cont.cell(i, 2, f'=COUNTIFS({rng("Contract Type")},A{i})').border = THIN_BORDER
        ws_cont.cell(i, 3, f'=COUNTIFS({rng("Contract Type")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        c1 = ws_cont.cell(i, 4, f'=IF(B{i}=0,0,C{i}/B{i})'); c1.number_format = "0.0%"; c1.border = THIN_BORDER
        c2 = ws_cont.cell(i, 5, f'=C{i}/SUM($C$5:$C$7)'); c2.number_format = "0.0%"; c2.border = THIN_BORDER
        c3 = ws_cont.cell(i, 6, f'=SUMIFS({rng("Retained_Monthly_Revenue")},{rng("Contract Type")},A{i})'); c3.number_format = "$#,##0"; c3.border = THIN_BORDER
        c4 = ws_cont.cell(i, 7, f'=SUMIFS({rng("Annualized_Churn_Loss")},{rng("Contract Type")},A{i})'); c4.number_format = "$#,##0"; c4.border = THIN_BORDER
    style_table_header(ws_cont, 10, ["Payment Method", "Customers", "Churned", "Churn Rate", "Avg Monthly Charge", "Active MRR", "Est. Annual Loss"])
    for i, pm in enumerate(["Direct Debit", "Credit Card", "Paper Check"], 11):
        ws_cont.cell(i, 1, pm).border = THIN_BORDER
        ws_cont.cell(i, 2, f'=COUNTIFS({rng("Payment Method")},A{i})').border = THIN_BORDER
        ws_cont.cell(i, 3, f'=COUNTIFS({rng("Payment Method")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        c1 = ws_cont.cell(i, 4, f'=IF(B{i}=0,0,C{i}/B{i})'); c1.number_format = "0.0%"; c1.border = THIN_BORDER
        c2 = ws_cont.cell(i, 5, f'=AVERAGEIFS({rng("Monthly Charge")},{rng("Payment Method")},A{i})'); c2.number_format = "$#,##0.00"; c2.border = THIN_BORDER
        c3 = ws_cont.cell(i, 6, f'=SUMIFS({rng("Retained_Monthly_Revenue")},{rng("Payment Method")},A{i})'); c3.number_format = "$#,##0"; c3.border = THIN_BORDER
        c4 = ws_cont.cell(i, 7, f'=SUMIFS({rng("Annualized_Churn_Loss")},{rng("Payment Method")},A{i})'); c4.number_format = "$#,##0"; c4.border = THIN_BORDER
    ch_c = BarChart(); ch_c.title = "Churn Rate by Contract Type"; ch_c.y_axis.numFmt = "0%"
    ch_c.add_data(Reference(ws_cont, min_col=4, min_row=4, max_row=7), titles_from_data=True)
    ch_c.set_categories(Reference(ws_cont, min_col=1, min_row=5, max_row=7)); ws_cont.add_chart(ch_c, "A16")
    auto_width(ws_cont)

    # 6. Revenue_Analysis
    add_banner(ws_rev, "ClientMetrics — CFO Revenue & Financial Exposure",
               "Reconciled actuals vs estimated annualized loss vs model-predicted Revenue at Risk.", 4)
    style_table_header(ws_rev, 4, ["Financial Metric", "Formula Value", "Classification", "Interpretation"])
    kpis = [
        ("Total Customers", f'=COUNTA({rng("Customer ID")})', "#,##0", "Actual", "Unique Databel snapshot accounts"),
        ("Churned Customers", f'=SUM({rng("Churn_Flag")})', "#,##0", "Actual", "Accounts with Churn Label = Yes"),
        ("Retained Customers", f'=B5-B6', "#,##0", "Actual", "Active recurring accounts"),
        ("Overall Churn Rate", "=B6/B5", "0.00%", "Actual", "Snapshot attrition ratio"),
        ("Total Monthly Charge (All)", f'=SUM({rng("Monthly Charge")})', "$#,##0", "Actual", "Combined MRR of active + churned"),
        ("Active MRR (Retained)", f'=SUM({rng("Retained_Monthly_Revenue")})', "$#,##0", "Actual", "Current recurring monthly revenue"),
        ("Churned Monthly Revenue", f'=SUM({rng("Churned_Monthly_Revenue")})', "$#,##0", "Actual", "Monthly revenue lost with churned accounts"),
        ("Est. Annualized Churn Loss", "=B11*12", "$#,##0", "Estimated", "12-month run-rate loss if unrecovered"),
        ("Active Expected Monthly Rev at Risk", f'=SUM({rng("Expected_Monthly_Rev_at_Risk")})', "$#,##0", "Predicted (ML)", "Sum(Churn_Prob * Monthly Charge) for active"),
        ("Active Expected Annual Rev at Risk", "=B13*12", "$#,##0", "Predicted (ML)", "Annualized forward risk exposure"),
        ("Total Cumulative Charges", f'=SUM({rng("Total Charges")})', "$#,##0", "Actual", "Historical billed charges in snapshot"),
        ("Avg Monthly Charge (ARPU)", f'=AVERAGE({rng("Monthly Charge")})', "$#,##0.00", "Actual", "Average monthly bill across all customers"),
        ("Avg Estimated CLV (24mo GM)", f'=AVERAGE({rng("Estimated_CLV")})', "$#,##0.00", "Synthetic Assumption", "ARPU * Gross Margin (70%) * 24 months"),
        ("Active High/Critical Risk Customers", f'=COUNTIFS({rng("Churn_Flag")},0,{rng("Risk_Segment")},"High")+COUNTIFS({rng("Churn_Flag")},0,{rng("Risk_Segment")},"Critical")', "#,##0", "Predicted (ML)", "Immediate retention outreach pool"),
    ]
    for i, (m, fml, fmt, cls, note) in enumerate(kpis, 5):
        ws_rev.cell(i, 1, m).border = THIN_BORDER
        c = ws_rev.cell(i, 2, fml); c.number_format = fmt; c.font = BOLD_FONT; c.border = THIN_BORDER
        ws_rev.cell(i, 3, cls).border = THIN_BORDER
        ws_rev.cell(i, 4, note).border = THIN_BORDER
    auto_width(ws_rev)

    # 7. Churn_Reasons (live COUNTIFS/SUMIFS + cumulative Pareto)
    add_banner(ws_rsn, "ClientMetrics — Churn Reasons & Pareto Root Causes",
               "Post-churn recorded reasons (distinct from pre-churn ML predictors). 27 missing labeled 'Not Recorded'.", 6)
    style_table_header(ws_rsn, 4, ["Churn Reason", "Category", "Churned Count", "Share of Churn", "Cumulative %", "Est. Annual Loss"])
    rsn_summary = clean[clean["Churn_Flag"] == 1].groupby(["Churn Reason", "Churn Category"]).size().reset_index(name="n").sort_values("n", ascending=False)
    for i, r in enumerate(rsn_summary.itertuples(index=False), 5):
        ws_rsn.cell(i, 1, r[0]).border = THIN_BORDER
        ws_rsn.cell(i, 2, r[1]).border = THIN_BORDER
        ws_rsn.cell(i, 3, f'=COUNTIFS({rng("Churn Reason")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        s = ws_rsn.cell(i, 4, f'=C{i}/SUM($C$5:$C${4+len(rsn_summary)})'); s.number_format = "0.0%"; s.border = THIN_BORDER
        cu = ws_rsn.cell(i, 5, f'=SUM($D$5:D{i})'); cu.number_format = "0.0%"; cu.border = THIN_BORDER
        al = ws_rsn.cell(i, 6, f'=SUMIFS({rng("Annualized_Churn_Loss")},{rng("Churn Reason")},A{i})'); al.number_format = "$#,##0"; al.border = THIN_BORDER
    auto_width(ws_rsn)

    # 8. Geographic_Data (51 states/DC live formulas)
    add_banner(ws_geo, "ClientMetrics — Geographic Performance (50 US States + DC)",
               "All 51 unique postal codes mapped & validated (0 unmatched). Live COUNTIFS/SUMIFS/RANK.", 7)
    style_table_header(ws_geo, 4, ["State", "State Name", "Region", "Customers", "Churned", "Churn Rate", "Churn Rank"])
    states = clean[["State", "State_Name", "Region"]].drop_duplicates().sort_values("State").reset_index(drop=True)
    for i, r in enumerate(states.itertuples(index=False), 5):
        ws_geo.cell(i, 1, r.State).border = THIN_BORDER
        ws_geo.cell(i, 2, r.State_Name).border = THIN_BORDER
        ws_geo.cell(i, 3, r.Region).border = THIN_BORDER
        ws_geo.cell(i, 4, f'=COUNTIFS({rng("State")},A{i})').border = THIN_BORDER
        ws_geo.cell(i, 5, f'=COUNTIFS({rng("State")},A{i},{rng("Churn_Flag")},1)').border = THIN_BORDER
        cr = ws_geo.cell(i, 6, f'=IF(D{i}=0,0,E{i}/D{i})'); cr.number_format = "0.0%"; cr.border = THIN_BORDER
        rk = ws_geo.cell(i, 7, f'=RANK(F{i},$F$5:$F${4+len(states)},0)'); rk.border = THIN_BORDER
    ws_geo.conditional_formatting.add(f"F5:F{4+len(states)}", ColorScaleRule(start_type="percentile", start_value=10, start_color="10B981", mid_type="percentile", mid_value=50, mid_color="F59E0B", end_type="percentile", end_value=90, end_color="EF4444"))
    ws_geo.freeze_panes = "A5"
    auto_width(ws_geo)

    # 9. Customer_Risk (with dynamic INDEX/MATCH customer lookup box!)
    add_banner(ws_risk, "ClientMetrics — Active High-Risk Customer Watchlist & Lookup",
               "Interactive Customer ID lookup (INDEX/MATCH) + Top 250 active High/Critical accounts ranked by Revenue at Risk.", 9)
    ws_risk.cell(4, 1, "Lookup Customer ID:").font = BOLD_FONT
    lookup_id = clean[(clean["Churn_Flag"] == 0) & (clean["Risk_Segment"].isin(["High", "Critical"]))].sort_values("Expected_Annual_Rev_at_Risk", ascending=False).iloc[0]["Customer ID"]
    id_cell = ws_risk.cell(4, 2, lookup_id)
    id_cell.fill = PatternFill("solid", fgColor="FEF9C3"); id_cell.font = Font(bold=True, color="0000FF"); id_cell.border = THIN_BORDER
    dv = DataValidation(type="list", formula1=f"={rng('Customer ID')}", allow_blank=False)
    ws_risk.add_data_validation(dv); dv.add("B4")
    ws_risk.cell(4, 3, "State:").font = BOLD_FONT
    ws_risk.cell(4, 4, f'=INDEX({rng("State")},MATCH(B4,{rng("Customer ID")},0))').border = THIN_BORDER
    ws_risk.cell(4, 5, "Monthly $:").font = BOLD_FONT
    mc_c = ws_risk.cell(4, 6, f'=INDEX({rng("Monthly Charge")},MATCH(B4,{rng("Customer ID")},0))'); mc_c.number_format = "$#,##0.00"; mc_c.border = THIN_BORDER
    ws_risk.cell(4, 7, "Churn Prob:").font = BOLD_FONT
    cp_c = ws_risk.cell(4, 8, f'=INDEX({rng("Churn_Probability")},MATCH(B4,{rng("Customer ID")},0))'); cp_c.number_format = "0.0%"; cp_c.border = THIN_BORDER
    top_risk = clean[(clean["Churn_Flag"] == 0) & (clean["Risk_Segment"].isin(["High", "Critical"]))].sort_values("Expected_Annual_Rev_at_Risk", ascending=False).head(250)[
        ["Customer ID", "State", "Contract Type", "Customer_Segment", "Customer Service Calls", "Monthly Charge", "Churn_Probability", "Risk_Segment", "Expected_Annual_Rev_at_Risk"]
    ]
    style_table_header(ws_risk, 6, list(top_risk.columns))
    for i, row in enumerate(top_risk.itertuples(index=False, name=None), 7):
        for j, v in enumerate(row, 1):
            cell = ws_risk.cell(i, j, v); cell.border = THIN_BORDER
            if j == 6: cell.number_format = "$#,##0.00"
            if j == 7: cell.number_format = "0.0%"
            if j == 9: cell.number_format = "$#,##0"
    ws_risk.conditional_formatting.add(f"G7:G{6+len(top_risk)}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color=RED))
    auto_width(ws_risk)

    # 10. Retention_Scenarios (dynamic Excel formulas referencing Assumptions!)
    add_banner(ws_scen, "ClientMetrics — Retention Campaign ROI Simulator (SIMULATED)",
               "SYNTHETIC WHAT-IF ESTIMATES. Edit yellow input cells to recalculate ROI & break-even dynamically.", 4)
    style_table_header(ws_scen, 4, ["Scenario Metric", "Conservative", "Balanced", "Aggressive"])
    s_map = {r["Scenario"]: r for _, r in scen.iterrows()}
    inputs = [
        ("Eligible High/Critical Pool", s_map["Conservative"]["Eligible_High_Risk_Pool"], s_map["Balanced"]["Eligible_High_Risk_Pool"], s_map["Aggressive"]["Eligible_High_Risk_Pool"], "#,##0", False),
        ("Targeting % (Input)", 0.50, 0.80, 1.00, "0%", True),
        ("Discount % Offer (Input)", 0.10, 0.15, 0.20, "0%", True),
        ("Assumed Success Rate (Input)", 0.20, 0.30, 0.40, "0%", True),
        ("Avg Monthly Charge Targeted", s_map["Conservative"]["Avg_Monthly_Charge_Targeted"], s_map["Balanced"]["Avg_Monthly_Charge_Targeted"], s_map["Aggressive"]["Avg_Monthly_Charge_Targeted"], "$#,##0.00", False),
        ("Avg Churn Prob Targeted", s_map["Conservative"]["Avg_Churn_Probability_Targeted"], s_map["Balanced"]["Avg_Churn_Probability_Targeted"], s_map["Aggressive"]["Avg_Churn_Probability_Targeted"], "0.0%", False),
    ]
    for i, (lbl, c1, c2, c3, fmt, is_inp) in enumerate(inputs, 5):
        ws_scen.cell(i, 1, lbl).border = THIN_BORDER
        for j, v in enumerate([c1, c2, c3], 2):
            c = ws_scen.cell(i, j, v); c.number_format = fmt; c.border = THIN_BORDER
            if is_inp:
                c.fill = PatternFill("solid", fgColor="FEF9C3"); c.font = Font(bold=True, color="0000FF")
    calcs = [
        ("Customers Targeted", "=ROUND({c}5*{c}6,0)", "#,##0"),
        ("Expected Would-Churn", "={c}11*{c}10", "0.0"),
        ("Expected Customers Retained", "={c}12*{c}8", "0.0"),
        ("Est. Revenue Preserved (12 mo)", "={c}13*{c}9*Assumptions!$C$9", "$#,##0"),
        ("Outreach Cost ($25/cust)", "={c}11*Assumptions!$C$8", "$#,##0"),
        ("Discount Cost (incl. 20% non-churn leakage)", "=({c}13+Assumptions!$C$11*({c}11-{c}12))*{c}9*{c}7*Assumptions!$C$9", "$#,##0"),
        ("Total Campaign Expenditure", "={c}15+{c}16", "$#,##0"),
        ("Incremental Gross Profit (12 mo)", "={c}14*Assumptions!$C$5", "$#,##0"),
        ("Net Retention Benefit (12 mo)", "={c}18-{c}17", "$#,##0"),
        ("Avoided CAC Replacement Value", "={c}13*Assumptions!$C$7", "$#,##0"),
        ("Campaign ROI %", "=IF({c}17=0,0,{c}19/{c}17)", "0.0%"),
    ]
    for i, (lbl, tmpl, fmt) in enumerate(calcs, 11):
        ws_scen.cell(i, 1, lbl).font = BOLD_FONT; ws_scen.cell(i, 1).border = THIN_BORDER
        for j, col in enumerate(["B", "C", "D"], 2):
            c = ws_scen.cell(i, j, tmpl.format(c=col)); c.number_format = fmt; c.border = THIN_BORDER
            if lbl in ("Net Retention Benefit (12 mo)", "Campaign ROI %"):
                c.fill = FILL_TOTAL; c.font = BOLD_FONT
    ch_r = BarChart(); ch_r.title = "Net Retention Benefit (12 mo) by Scenario"
    ch_r.add_data(Reference(ws_scen, min_col=2, max_col=4, min_row=19, max_row=19), from_rows=True, titles_from_data=False)
    ch_r.set_categories(Reference(ws_scen, min_col=2, max_col=4, min_row=4, max_row=4)); ws_scen.add_chart(ch_r, "A24")
    auto_width(ws_scen)

    # 11. Data_Quality & 12. Data_Dictionary
    write_df_sheet(ws_dq, "ClientMetrics — Data Quality Audit Log",
                   "12 automated integrity, casing, duplicate, missingness, billing & geographic validation checks.", dq, "tblDQ")
    write_df_sheet(ws_dd, "ClientMetrics — Complete Data Dictionary & Provenance",
                   "50 documented fields covering source Databel columns, derived metrics, ML outputs & synthetic assumptions.", dd, "tblDD")

    # Apply tab colors for executive polish
    tab_colors = {
        "Raw_Customers": "475569", "Cleaned_Customers": "0284C7", "Customer_Demographics": "6366F1",
        "Service_Usage": "F59E0B", "Contract_Analysis": "38BDF8", "Revenue_Analysis": "10B981",
        "Churn_Reasons": "EF4444", "Geographic_Data": "06B6D4", "Customer_Risk": "DC2626",
        "Retention_Scenarios": "8B5CF6", "Data_Quality": "14B8A6", "Data_Dictionary": "64748B", "Assumptions": "F59E0B",
    }
    for name, color in tab_colors.items():
        wb[name].sheet_properties.tabColor = color

    wb.save(EXCEL_FILE)
    print(f"Saved Excel workbook: {EXCEL_FILE} ({len(wb.sheetnames)} worksheets)")


if __name__ == "__main__":
    build_excel()