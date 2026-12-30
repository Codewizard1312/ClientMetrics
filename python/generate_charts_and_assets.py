"""Generate dark-navy enterprise analytical dashboard visuals, logo & 1200x627 LinkedIn thumbnail."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image, ImageDraw, ImageFont

from config import (
    ENRICHED_CSV, MODELS_DIR, DATA_SYNTHETIC, SCREENSHOTS_DIR, ASSETS_DIR,
    PALETTE, US_STATE_CENTROIDS,
)

BG = PALETTE["bg_primary"]
BG2 = PALETTE["bg_secondary"]
CARD = PALETTE["bg_card"]
BORDER = PALETTE["border"]
CYAN = PALETTE["accent_primary"]
INDIGO = PALETTE["accent_secondary"]
GREEN = PALETTE["positive"]
RED = PALETTE["risk"]
AMBER = PALETTE["warning"]
TXT = PALETTE["text_primary"]
SUB = PALETTE["text_secondary"]

plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": CARD, "axes.edgecolor": BORDER,
    "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB,
    "text.color": TXT, "grid.color": "#1f2c42", "grid.linewidth": 0.6,
    "font.family": "DejaVu Sans",
})


def make_logo():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (512, 512), (11, 17, 32, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 24, 488, 488], radius=76, fill=(23, 32, 51, 255), outline=(56, 189, 248, 255), width=8)
    # Retention bars + lens arc
    bars = [(120, 340, 175, 250, (99, 102, 241, 255)),
            (205, 340, 260, 195, (56, 189, 248, 255)),
            (290, 340, 345, 130, (16, 185, 129, 255))]
    for x1, y1, x2, y2, col in bars:
        d.rounded_rectangle([x1, y2, x2, y1], radius=10, fill=col)
    d.ellipse([96, 96, 416, 416], outline=(56, 189, 248, 120), width=6)
    d.text((256, 410), "CM", fill=(248, 250, 252, 255), anchor="mm",
           font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 54) if False else ImageFont.load_default(size=56))
    img.save(ASSETS_DIR / "logo.png")
    print("Saved assets/logo.png")


def save_fig(fig, name):
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    out = SCREENSHOTS_DIR / name
    fig.savefig(out, dpi=140, facecolor=BG, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved screenshots/{name}")


def generate_all():
    df = pd.read_csv(ENRICHED_CSV)
    comp = pd.read_csv(MODELS_DIR / "model_comparison.csv")
    roc = pd.read_csv(MODELS_DIR / "roc_curves.csv")
    fi = pd.read_csv(MODELS_DIR / "feature_importance.csv")
    cm = pd.read_csv(MODELS_DIR / "confusion_matrix.csv")
    scen = pd.read_csv(DATA_SYNTHETIC / "retention_scenarios.csv")
    sens = pd.read_csv(DATA_SYNTHETIC / "sensitivity_matrix.csv")
    recs = pd.read_csv(DATA_SYNTHETIC / "strategic_recommendations.csv")
    clusters = pd.read_csv(MODELS_DIR / "kmeans_cluster_summary.csv")
    with open(MODELS_DIR / "model_metadata.json", encoding="utf-8") as f:
        meta = json.load(f)

    make_logo()

    # 1. Executive Command Center Summary Visual
    fig = plt.figure(figsize=(16, 9), facecolor=BG)
    fig.suptitle("CLIENTMETRICS  |  01 Executive Command Center  (Databel Verified Analytics)",
                 x=0.03, y=0.965, ha="left", fontsize=17, fontweight="bold", color=CYAN)
    kpis = [
        ("TOTAL CUSTOMERS", f"{len(df):,}", CYAN),
        ("CHURNED", f"{int(df['Churn_Flag'].sum()):,}", RED),
        ("CHURN RATE", f"{df['Churn_Flag'].mean()*100:.2f}%", RED),
        ("RETENTION RATE", f"{(1-df['Churn_Flag'].mean())*100:.2f}%", GREEN),
        ("ACTIVE MRR", f"${df['Retained_Monthly_Revenue'].sum():,.0f}", GREEN),
        ("ANNUAL LOSS (EST.)", f"${df['Annualized_Churn_Loss'].sum():,.0f}", RED),
        ("HIGH-RISK ACTIVE", f"{meta['active_high_risk_count']:,}", AMBER),
        ("MONTHLY REV AT RISK", f"${meta['active_rev_at_risk_monthly']:,.0f}", AMBER),
    ]
    for i, (lbl, val, col) in enumerate(kpis):
        ax = fig.add_axes([0.03 + i * 0.118, 0.81, 0.108, 0.11])
        ax.set_facecolor(CARD); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color(col); sp.set_linewidth(1.5)
        ax.text(0.5, 0.72, lbl, ha="center", va="center", fontsize=6.5, color=SUB, fontweight="bold")
        ax.text(0.5, 0.34, val, ha="center", va="center", fontsize=13.5, color=col, fontweight="bold")

    # Donut
    ax1 = fig.add_axes([0.03, 0.44, 0.22, 0.32]); ax1.set_facecolor(BG)
    vals = [int(df["Retained_Flag"].sum()), int(df["Churn_Flag"].sum())]
    ax1.pie(vals, colors=[GREEN, RED], startangle=90, wedgeprops={"width": 0.42, "edgecolor": BG})
    ax1.text(0, 0, f"{df['Churn_Flag'].mean()*100:.1f}%\nChurn", ha="center", va="center", fontsize=12, fontweight="bold", color=TXT)
    ax1.set_title("Churn vs Retained", fontsize=10, fontweight="bold", color=TXT)

    # Churn by Segment
    ax2 = fig.add_axes([0.30, 0.44, 0.31, 0.32])
    seg = df.groupby("Customer_Segment")["Churn_Flag"].mean().sort_values()
    bars = ax2.barh(seg.index, seg.values * 100, color=[RED if v > 0.35 else (AMBER if v > 0.18 else GREEN) for v in seg.values])
    ax2.set_title("Churn Rate by Customer Segment (%)", fontsize=10, fontweight="bold")
    ax2.grid(axis="x", alpha=0.5)
    for b, v in zip(bars, seg.values): ax2.text(v * 100 + 1, b.get_y() + b.get_height()/2, f"{v*100:.1f}%", va="center", fontsize=8)

    # Contract Churn
    ax3 = fig.add_axes([0.67, 0.44, 0.30, 0.32])
    ct = df.groupby("Contract Type")["Churn_Flag"].mean().reindex(["Month-to-Month", "One Year", "Two Year"])
    bc = ax3.bar(ct.index, ct.values * 100, color=[RED, AMBER, GREEN], width=0.55)
    ax3.set_title("Churn Rate by Contract Type (%)", fontsize=10, fontweight="bold")
    ax3.grid(axis="y", alpha=0.5)
    for b, v in zip(bc, ct.values): ax3.text(b.get_x()+b.get_width()/2, v*100+1.2, f"{v*100:.1f}%", ha="center", fontsize=9, fontweight="bold")

    # Top Churn Reasons
    ax4 = fig.add_axes([0.08, 0.08, 0.38, 0.29])
    rs = df[df["Churn_Flag"]==1]["Churn Reason"].value_counts().head(8).sort_values()
    ax4.barh(rs.index, rs.values, color=CYAN)
    ax4.set_title("Top 8 Recorded Churn Reasons (Post-Churn)", fontsize=10, fontweight="bold")
    ax4.grid(axis="x", alpha=0.5)

    # Service Call Cliff
    ax5 = fig.add_axes([0.52, 0.08, 0.45, 0.29])
    sc = df.groupby("Customer Service Calls").agg(rate=("Churn_Flag","mean"), n=("Customer ID","count"))
    bs = ax5.bar(sc.index.astype(str), sc["rate"]*100, color=[GREEN, AMBER, AMBER, RED, RED, RED], width=0.55)
    ax5.set_title("Churn Rate by Customer Service Calls (%)", fontsize=10, fontweight="bold")
    ax5.set_xlabel("Service Calls Logged"); ax5.grid(axis="y", alpha=0.5); ax5.set_ylim(0, 118)
    for b, (_, r) in zip(bs, sc.iterrows()):
        ax5.text(b.get_x()+b.get_width()/2, r["rate"]*100+2, f"{r['rate']*100:.1f}%\n(n={int(r['n'])})", ha="center", fontsize=7.5)
    save_fig(fig, "01_executive_command_center.png")

    # 2. Predictive ML Intelligence (Model Comp, ROC, TreeSHAP, Confusion Matrix)
    fig, axes = plt.subplots(2, 2, figsize=(15, 9), facecolor=BG)
    fig.suptitle("CLIENTMETRICS  |  09 Predictive Churn Intelligence (Leakage-Free Hold-Out)", fontsize=15, fontweight="bold", color=CYAN, x=0.03, ha="left")
    ax = axes[0, 0]
    cs = comp.sort_values("Test_ROC_AUC")
    cols_m = [CYAN if s=="Yes" else INDIGO for s in cs["Is_Selected"]]
    ax.barh(cs["Model"], cs["Test_ROC_AUC"], color=cols_m)
    ax.set_xlim(0.88, 0.975); ax.set_title("Model Comparison — Test ROC-AUC", fontweight="bold"); ax.grid(axis="x", alpha=0.5)
    for i, (_, r) in enumerate(cs.iterrows()): ax.text(r["Test_ROC_AUC"]+0.001, i, f"{r['Test_ROC_AUC']:.4f}", va="center", fontsize=8.5)

    ax = axes[0, 1]
    palette_roc = [CYAN, GREEN, AMBER, INDIGO, RED]
    for (m, grp), col in zip(roc.groupby("Model"), palette_roc):
        auc = grp["ROC_AUC"].iloc[0]
        ax.plot(grp["FPR"], grp["TPR"], label=f"{m} ({auc:.4f})", color=col, lw=2)
    ax.plot([0, 1], [0, 1], "--", color=SUB, lw=1)
    ax.set_title("ROC Curves (Hold-Out Test Set)", fontweight="bold"); ax.set_xlabel("False Positive Rate"); ax.set_ylabel("True Positive Rate")
    ax.legend(facecolor=BG2, edgecolor=BORDER, fontsize=8); ax.grid(alpha=0.4)

    ax = axes[1, 0]
    top_fi = fi.head(10).sort_values("Mean_Abs_SHAP")
    ax.barh(top_fi["Feature"], top_fi["Mean_Abs_SHAP"], color=INDIGO)
    ax.set_title("Top 10 Global Feature Importance (Exact TreeSHAP)", fontweight="bold"); ax.grid(axis="x", alpha=0.5)

    ax = axes[1, 1]
    cm_opt = cm[cm["Threshold_Label"].str.contains("Optimal")]
    tn = int(cm_opt[cm_opt["Outcome"]=="True Negative"]["Count"].iloc[0])
    fp = int(cm_opt[cm_opt["Outcome"]=="False Positive"]["Count"].iloc[0])
    fn = int(cm_opt[cm_opt["Outcome"]=="False Negative"]["Count"].iloc[0])
    tp = int(cm_opt[cm_opt["Outcome"]=="True Positive"]["Count"].iloc[0])
    mat = np.array([[tn, fp], [fn, tp]])
    ax.imshow(mat, cmap="Blues")
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Pred Retained", "Pred Churned"])
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Actual Retained", "Actual Churned"])
    ax.set_title(f"Confusion Matrix (Optimal Thr={meta['optimal_f1_threshold']})", fontweight="bold")
    for r_i in range(2):
        for c_i in range(2):
            ax.text(c_i, r_i, f"{mat[r_i,c_i]:,}", ha="center", va="center", fontsize=14, fontweight="bold",
                    color=TXT if mat[r_i,c_i] > 450 else BG)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    save_fig(fig, "09_predictive_churn_ml.png")

    # 3. Geographic + Demographics + Contracts + Service Overview
    fig, axes = plt.subplots(2, 2, figsize=(15, 9), facecolor=BG)
    fig.suptitle("CLIENTMETRICS  |  Churn Drivers: Geography, Pareto, Demographics & Contracts", fontsize=15, fontweight="bold", color=CYAN, x=0.03, ha="left")
    ax = axes[0, 0]
    sg = df.groupby("State").agg(rate=("Churn_Flag","mean"), n=("Customer ID","count"), lat=("Latitude","first"), lon=("Longitude","first"))
    sg_cont = sg[~sg.index.isin(["AK", "HI"])]
    sc_plot = ax.scatter(sg_cont["lon"], sg_cont["lat"], s=sg_cont["n"]*2.8, c=sg_cont["rate"]*100, cmap="RdYlGn_r", edgecolors=BG, alpha=0.92, vmin=15, vmax=45)
    for st_c, r in sg_cont.iterrows():
        ax.text(r["lon"], r["lat"], st_c, ha="center", va="center", fontsize=6, color=BG, fontweight="bold")
    cbar = plt.colorbar(sc_plot, ax=ax); cbar.set_label("Churn Rate %")
    ax.set_title("Contiguous US State Churn Rate (bubble = customers)", fontweight="bold"); ax.set_xticks([]); ax.set_yticks([])

    ax = axes[0, 1]
    cats = df[df["Churn_Flag"]==1]["Churn Category"].value_counts()
    cum = cats.cumsum() / cats.sum() * 100
    ax.bar(cats.index, cats.values, color=CYAN, width=0.55)
    ax_t = ax.twinx(); ax_t.plot(cats.index, cum.values, color=AMBER, marker="o", lw=2)
    ax_t.set_ylim(0, 110); ax_t.tick_params(colors=AMBER)
    ax.set_title("Churn Category Pareto Analysis (Post-Churn)", fontweight="bold"); ax.grid(axis="y", alpha=0.4)

    ax = axes[1, 0]
    ag = df.groupby("Age_Group").agg(rate=("Churn_Flag","mean"), n=("Customer ID","count")).reindex(["19-29","30-39","40-49","50-64","65+"])
    b_ag = ax.bar(ag.index, ag["rate"]*100, color=INDIGO, width=0.55)
    ax.set_title("Churn Rate by Age Group (with sample size)", fontweight="bold"); ax.grid(axis="y", alpha=0.4); ax.set_ylim(0, 50)
    for b, (_, r) in zip(b_ag, ag.iterrows()):
        ax.text(b.get_x()+b.get_width()/2, r["rate"]*100+1, f"{r['rate']*100:.1f}%\n(n={int(r['n'])})", ha="center", fontsize=7.5)

    ax = axes[1, 1]
    pm = df.pivot_table(values="Churn_Flag", index="Contract Type", columns="Payment Method", aggfunc="mean") * 100
    im = ax.imshow(pm.values, cmap="RdYlGn_r", vmin=0, vmax=60)
    ax.set_xticks(range(len(pm.columns))); ax.set_xticklabels(pm.columns, fontsize=8.5)
    ax.set_yticks(range(len(pm.index))); ax.set_yticklabels(pm.index, fontsize=8.5)
    ax.set_title("Contract Type x Payment Method Churn Heatmap (%)", fontweight="bold")
    for r_i in range(len(pm.index)):
        for c_i in range(len(pm.columns)):
            ax.text(c_i, r_i, f"{pm.values[r_i,c_i]:.1f}%", ha="center", va="center", fontsize=10, fontweight="bold", color=BG)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    save_fig(fig, "02_04_drivers_geography_contracts.png")

    # 4. Segmentation, Retention Scenarios & Sensitivity Matrix + Strategic Impact/Effort
    fig, axes = plt.subplots(2, 2, figsize=(15, 9), facecolor=BG)
    fig.suptitle("CLIENTMETRICS  |  08-11 Segmentation, Retention Simulator (SIMULATED) & Strategy", fontsize=15, fontweight="bold", color=CYAN, x=0.03, ha="left")
    ax = axes[0, 0]
    sg_df = df.groupby("Customer_Segment").agg(n=("Customer ID","count"), rate=("Churn_Flag","mean"), mrr=("Monthly Charge","mean")).reset_index()
    ax.scatter(sg_df["mrr"], sg_df["rate"]*100, s=sg_df["n"]*0.7, color=CYAN, edgecolors=TXT, alpha=0.85)
    seg_offsets = {"Service-Dissatisfied": (-6.0, -7.5), "Premium Loyal": (-6.8, 5.5), "High-Value At-Risk": (-7.5, 5.5), "Price-Sensitive": (0.9, 2.2), "Long-Term Stable": (1.2, 1.5)}
    for _, r in sg_df.iterrows():
        dx, dy = seg_offsets.get(r["Customer_Segment"], (1.0, 2.0))
        ax.text(r["mrr"]+dx, r["rate"]*100+dy, r["Customer_Segment"], fontsize=7.5, color=TXT)
    ax.set_xlim(9, 57); ax.set_ylim(-5, 108)
    ax.set_xlabel("Avg Monthly Charge ($)"); ax.set_ylabel("Churn Rate (%)"); ax.set_title("Customer Value vs Churn Rate Matrix", fontweight="bold"); ax.grid(alpha=0.4)

    ax = axes[0, 1]
    x_pos = np.arange(len(scen))
    ax.bar(x_pos - 0.18, scen["Estimated_Revenue_Preserved_12m"], width=0.35, label="Rev Preserved (12m)", color=CYAN)
    ax.bar(x_pos + 0.18, scen["Net_Retention_Benefit_12m"], width=0.35, label="Net Benefit (12m)", color=GREEN)
    ax.set_xticks(x_pos); ax.set_xticklabels(scen["Scenario"])
    ax.set_title("Simulated Retention Scenario Impact ($)", fontweight="bold"); ax.legend(facecolor=BG2, edgecolor=BORDER, fontsize=8); ax.grid(axis="y", alpha=0.4)

    ax = axes[1, 0]
    piv = sens.pivot(index="Discount_Pct", columns="Success_Rate", values="Net_Benefit_12m")
    ax.imshow(piv.values, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels([f"{c*100:.0f}%" for c in piv.columns], fontsize=8)
    ax.set_yticks(range(len(piv.index))); ax.set_yticklabels([f"{r*100:.0f}%" for r in piv.index], fontsize=8)
    ax.set_xlabel("Assumed Save Rate"); ax.set_ylabel("Discount Offer")
    ax.set_title("Sensitivity Matrix: Net Benefit 12m ($, SIMULATED)", fontweight="bold")
    for r_i in range(len(piv.index)):
        for c_i in range(len(piv.columns)):
            ax.text(c_i, r_i, f"${piv.values[r_i,c_i]/1000:.1f}k", ha="center", va="center", fontsize=6.5, color=BG, fontweight="bold")

    ax = axes[1, 1]
    colors_p = [RED if p=="High" else AMBER for p in recs["Priority"]]
    ax.scatter(recs["Effort_Score_10"], recs["Impact_Score_10"], s=190, c=colors_p, edgecolors=TXT)
    offsets = {"REC-01": (0.16, 0.22), "REC-08": (0.16, -0.34)}
    for _, r in recs.iterrows():
        dx, dy = offsets.get(r["Rec_ID"], (0.16, 0.14))
        ax.text(r["Effort_Score_10"]+dx, r["Impact_Score_10"]+dy, r["Rec_ID"], fontsize=8, fontweight="bold", color=TXT)
    ax.axvline(5.5, ls="--", color=SUB, lw=0.8); ax.axhline(7.5, ls="--", color=SUB, lw=0.8)
    ax.set_xlim(2, 9.5); ax.set_ylim(5, 11)
    ax.set_xlabel("Implementation Effort (1-10)"); ax.set_ylabel("Business Impact (1-10)")
    ax.set_title("Strategic Recommendations — Impact vs Effort Matrix", fontweight="bold"); ax.grid(alpha=0.4)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    save_fig(fig, "08_10_11_segments_simulator_strategy.png")

    # 5. LinkedIn Thumbnail (EXACT 1200 x 627 px) with real chart preview inset!
    W, H = 1200, 627
    thumb = Image.new("RGB", (W, H), (11, 17, 32))
    d = ImageDraw.Draw(thumb)
    # Subtle accent bar & glow panel
    d.rectangle([0, 0, 10, H], fill=(56, 189, 248))
    d.rounded_rectangle([620, 48, 1164, 579], radius=16, fill=(23, 32, 51), outline=(56, 189, 248), width=2)
    preview = Image.open(SCREENSHOTS_DIR / "01_executive_command_center.png").convert("RGB")
    preview = preview.resize((524, 295), Image.Resampling.LANCZOS)
    thumb.paste(preview, (630, 60))
    preview2 = Image.open(SCREENSHOTS_DIR / "09_predictive_churn_ml.png").convert("RGB")
    preview2 = preview2.resize((524, 200), Image.Resampling.LANCZOS)
    thumb.paste(preview2, (630, 366))

    try:
        f_title = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 58)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
        f_stack = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 21)
        f_kpi = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22)
        f_kl = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13)
    except Exception:
        f_title = ImageFont.load_default(size=54)
        f_sub = ImageFont.load_default(size=24)
        f_stack = ImageFont.load_default(size=20)
        f_kpi = ImageFont.load_default(size=20)
        f_kl = ImageFont.load_default(size=12)

    d.text((52, 76), "ENTERPRISE BI PORTFOLIO", fill=(56, 189, 248), font=f_stack)
    d.text((52, 122), "CLIENTMETRICS", fill=(248, 250, 252), font=f_title)
    d.text((52, 202), "Customer Retention &\nTelecom Intelligence", fill=(148, 163, 184), font=f_sub)
    d.rounded_rectangle([52, 300, 560, 348], radius=10, fill=(23, 32, 51), outline=(99, 102, 241), width=2)
    d.text((306, 324), "Tableau  |  Excel  |  SQL  |  Python", fill=(56, 189, 248), anchor="mm", font=f_stack)

    stats = [
        ("6,687", "CUSTOMERS", (56, 189, 248)),
        ("0.9554", "TEST ROC-AUC", (16, 185, 129)),
        ("12", "DASHBOARDS", (99, 102, 241)),
    ]
    for i, (sv, sl, sc) in enumerate(stats):
        bx = 52 + i * 174
        d.rounded_rectangle([bx, 405, bx + 158, 495], radius=12, fill=(23, 32, 51), outline=sc, width=2)
        d.text((bx + 79, 440), sv, fill=sc, anchor="mm", font=f_kpi)
        d.text((bx + 79, 472), sl, fill=(148, 163, 184), anchor="mm", font=f_kl)

    d.text((52, 540), "57 Calculated Fields  •  35 SQL Queries  •  13 Excel Sheets", fill=(148, 163, 184), font=f_kl)
    d.text((52, 564), "Databel Telecom Case Study  •  Python + XGBoost TreeSHAP", fill=(100, 116, 139), font=f_kl)
    thumb.save(ASSETS_DIR / "linkedin_thumbnail.png", optimize=True)
    print(f"Saved assets/linkedin_thumbnail.png ({thumb.size[0]}x{thumb.size[1]})")


if __name__ == "__main__":
    generate_all()