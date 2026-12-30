"""Build & validate genuine Tableau 2026.2 workbook (ClientMetrics.twb & ClientMetrics.twbx)."""
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd

from config import TABLEAU_DIR, TWB_FILE, TWBX_FILE, ENRICHED_CSV, MODELS_DIR, DATA_SYNTHETIC
from tableau_calcs import q, CUSTOMERS_CALCS, build_calc_xml, build_parameters_ds
from tableau_views import NAV_ITEMS, KPI_SPECS, CHART_SPECS, DASHBOARD_SPECS

BG_PRIMARY, BG_SECONDARY, BG_CARD, BORDER = "#0b1120", "#111827", "#172033", "#263248"
CYAN, TEXT_PRIMARY, TEXT_SECONDARY = "#38bdf8", "#f8fafc", "#94a3b8"


def col_dt(dtype):
    if pd.api.types.is_integer_dtype(dtype): return "integer", "quantitative"
    if pd.api.types.is_float_dtype(dtype): return "real", "quantitative"
    if pd.api.types.is_bool_dtype(dtype): return "boolean", "nominal"
    return "string", "nominal"


def build_hyper_ds(ds_name, caption, hyper_file, df, extra_calcs=""):
    cols = []
    for c in df.columns:
        dt, rt = col_dt(df[c].dtype)
        role = "measure" if rt == "quantitative" else "dimension"
        sr = " semantic-role='[State].[Name]'" if c == "State" else (
             " semantic-role='[Geographical].[Latitude]'" if c == "Latitude" else (
             " semantic-role='[Geographical].[Longitude]'" if c == "Longitude" else ""))
        cols.append(f"      <column caption='{q(c)}' datatype='{dt}' name='[{q(c)}]' role='{role}' type='{rt}'{sr} />")
    return f"""    <datasource caption='{q(caption)}' inline='true' name='{ds_name}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='{q(hyper_file)}' name='hyper_0'>
            <connection class='hyper' dbname='Data/Extracts/{hyper_file}' schema='Extract' tablename='Extract' username='tableau_internal_user' />
          </named-connection>
        </named-connections>
        <relation connection='hyper_0' name='Extract' table='[Extract].[Extract]' type='table' />
      </connection>
      <aliases enabled='yes' />
{chr(10).join(cols)}
{extra_calcs}
      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />
    </datasource>"""


def make_kpi_ws(name, title, ds, mref, num_fmt, accent, sub):
    bare = mref.strip("[]")
    return f"""    <worksheet name='{q(name)}'>
      <layout-options><title><formatted-text><run bold='true' fontcolor='{TEXT_SECONDARY}' fontsize='8'>{q(title.upper())}</run></formatted-text></title></layout-options>
      <table>
        <view>
          <datasources><datasource caption='{q(ds)}' name='{ds}' /></datasources>
          <datasource-dependencies datasource='{ds}'>
            <column-instance column='{mref}' derivation='User' name='[usr:{bare}:qk]' pivot='key' type='quantitative' />
          </datasource-dependencies>
          <aggregation value='true' />
        </view>
        <style>
          <style-rule element='worksheet'><format attr='background-color' value='{BG_CARD}' /></style-rule>
          <style-rule element='table'><format attr='background-color' value='{BG_CARD}' /></style-rule>
          <style-rule element='title'><format attr='text-align' value='center' /></style-rule>
          <style-rule element='cell'><format attr='text-format' field='[{ds}].[usr:{bare}:qk]' value='{num_fmt}' /></style-rule>
        </style>
        <panes><pane selection-relaxation-option='selection-relaxation-allow'>
          <view><breakdown value='auto' /></view><mark class='Text' />
          <encodings><text column='[{ds}].[usr:{bare}:qk]' /></encodings>
          <customized-label><formatted-text>
            <run bold='true' fontcolor='{accent}' fontsize='20'>&lt;[{ds}].[usr:{bare}:qk]&gt;</run><run>&#10;</run>
            <run fontcolor='{TEXT_SECONDARY}' fontsize='7'>{q(sub)}</run>
          </formatted-text></customized-label>
        </pane></panes>
        <rows /><cols />
      </table>
    </worksheet>"""


def make_chart_ws(name, title, ds, cols_s, rows_s, mark, color_hex, cfield, sfield, lfield):
    enc = []
    if cfield: enc.append(f"              <color column='[{ds}].{cfield}' />")
    if sfield: enc.append(f"              <size column='[{ds}].{sfield}' />")
    if lfield: enc.append(f"              <text column='[{ds}].{lfield}' />")
    mc = f"<format attr='mark-color' value='{color_hex}' />" if not cfield else ""
    return f"""    <worksheet name='{q(name)}'>
      <layout-options><title><formatted-text><run bold='true' fontcolor='{TEXT_PRIMARY}' fontsize='10'>{q(title)}</run></formatted-text></title></layout-options>
      <table>
        <view><datasources><datasource caption='{q(ds)}' name='{ds}' /></datasources><aggregation value='true' /></view>
        <style>
          <style-rule element='worksheet'><format attr='background-color' value='{BG_CARD}' /><format attr='color' value='{TEXT_PRIMARY}' /></style-rule>
          <style-rule element='table'><format attr='background-color' value='{BG_CARD}' /><format attr='band-color' scope='rows' value='{BG_CARD}' /></style-rule>
          <style-rule element='header'><format attr='color' value='{TEXT_SECONDARY}' /><format attr='font-size' value='8' /></style-rule>
          <style-rule element='axis'><format attr='stroke-color' value='{BORDER}' /><format attr='color' value='{TEXT_SECONDARY}' /><format attr='font-size' value='8' /></style-rule>
          <style-rule element='gridline'><format attr='stroke-color' value='#1f2c42' /></style-rule>
          <style-rule element='title'><format attr='color' value='{TEXT_PRIMARY}' /><format attr='font-size' value='10' /><format attr='font-weight' value='bold' /></style-rule>
        </style>
        <panes><pane selection-relaxation-option='selection-relaxation-allow'>
          <view><breakdown value='auto' /></view><mark class='{mark}' />
          <encodings>
{chr(10).join(enc)}
          </encodings>
          <style><style-rule element='mark'>{mc}<format attr='mark-labels-show' value='{"true" if lfield else "false"}' /><format attr='mark-labels-cull' value='true' /></style-rule></style>
        </pane></panes>
        <rows>{q(rows_s)}</rows><cols>{q(cols_s)}</cols>
      </table>
    </worksheet>"""


def zstyle(bg, border_c="", bw="0"):
    bc = f"<format attr='border-color' value='{border_c}' /><format attr='border-style' value='solid' /><format attr='border-width' value='{bw}' />" if border_c else ""
    return f"          <zone-style><format attr='background-color' value='{bg}' /><format attr='margin' value='2' />{bc}</zone-style>"


def zone(zid, x, y, w, h, name="", ztype="", inner=""):
    nx, ny = int(round(x / 1600 * 100000)), int(round(y / 900 * 100000))
    nw, nh = int(round(w / 1600 * 100000)), int(round(h / 900 * 100000))
    ta = f" type-v2='{ztype}'" if ztype else ""
    na = f" name='{q(name)}'" if name else ""
    if inner:
        return f"        <zone h='{nh}' id='{zid}'{na}{ta} w='{nw}' x='{nx}' y='{ny}'>\n{inner}\n        </zone>"
    return f"        <zone h='{nh}' id='{zid}'{na}{ta} w='{nw}' x='{nx}' y='{ny}' />"


def build_workbook():
    TABLEAU_DIR.mkdir(parents=True, exist_ok=True)
    ds_blocks = [
        build_parameters_ds(),
        build_hyper_ds("ds_customers", "ClientMetrics Customers", "ClientMetrics_Customers.hyper", pd.read_csv(ENRICHED_CSV), build_calc_xml()),
        build_hyper_ds("ds_model_comp", "Model Comparison", "ClientMetrics_Model_Comparison.hyper", pd.read_csv(MODELS_DIR / "model_comparison.csv")),
        build_hyper_ds("ds_roc", "ROC Curves", "ClientMetrics_ROC_Curves.hyper", pd.read_csv(MODELS_DIR / "roc_curves.csv")),
        build_hyper_ds("ds_fi", "TreeSHAP Importance", "ClientMetrics_Feature_Importance.hyper", pd.read_csv(MODELS_DIR / "feature_importance.csv")),
        build_hyper_ds("ds_cm", "Confusion Matrix", "ClientMetrics_Confusion_Matrix.hyper", pd.read_csv(MODELS_DIR / "confusion_matrix.csv")),
        build_hyper_ds("ds_cal", "Calibration Curve", "ClientMetrics_Calibration.hyper", pd.read_csv(MODELS_DIR / "calibration_curve.csv")),
        build_hyper_ds("ds_scenarios", "Retention Scenarios", "ClientMetrics_Scenarios.hyper", pd.read_csv(DATA_SYNTHETIC / "retention_scenarios.csv")),
        build_hyper_ds("ds_sensitivity", "Sensitivity Matrix", "ClientMetrics_Sensitivity.hyper", pd.read_csv(DATA_SYNTHETIC / "sensitivity_matrix.csv")),
        build_hyper_ds("ds_recs", "Strategic Recommendations", "ClientMetrics_Recommendations.hyper", pd.read_csv(DATA_SYNTHETIC / "strategic_recommendations.csv")),
        build_hyper_ds("ds_clusters", "KMeans Clusters", "ClientMetrics_Clusters.hyper", pd.read_csv(MODELS_DIR / "kmeans_cluster_summary.csv")),
    ]
    ws_xml = [make_kpi_ws(*s) for s in KPI_SPECS] + [make_chart_ws(*s) for s in CHART_SPECS]

    db_xml = []
    for dname, sub, c_zones in DASHBOARD_SPECS:
        zs, zid = [], 1
        hdr = (f"          <formatted-text><run bold='true' fontcolor='{CYAN}' fontsize='16'>CLIENTMETRICS</run>"
               f"<run fontcolor='{TEXT_SECONDARY}' fontsize='11'>  |  {q(dname)}</run><run>&#10;</run>"
               f"<run fontcolor='{TEXT_SECONDARY}' fontsize='8'>{q(sub)}  |  Databel Case Study  |  1600x900</run></formatted-text>\n"
               + zstyle(BG_SECONDARY, BORDER, "1"))
        zs.append(zone(zid, 0, 0, 1600, 62, ztype="text", inner=hdr)); zid += 1
        for i, (tgt, lbl) in enumerate(NAV_ITEMS):
            cur = (tgt == dname)
            bg, tc = ("#1e3a5f", CYAN) if cur else (BG_CARD, TEXT_SECONDARY)
            btn = (f"          <button action='tabdoc:goto-sheet window-id=\"{{{q(tgt)}}}\"'>\n"
                   f"            <button-visual-state><caption>{q(lbl)}</caption>"
                   f"<format attr='background-color' value='{bg}' /><format attr='color' value='{tc}' /><format attr='font-size' value='9' /></button-visual-state>\n"
                   f"          </button>\n" + zstyle(bg, CYAN if cur else BORDER, "1"))
            zs.append(zone(zid, 10, 76 + i * 64, 180, 52, ztype="dashboard-object", inner=btn)); zid += 1
        for wname, x, y, w, h in c_zones:
            zs.append(zone(zid, x, y, w, h, name=wname, inner=zstyle(BG_CARD, BORDER, "1"))); zid += 1
        db_xml.append(f"""    <dashboard name='{q(dname)}'>
      <style><style-rule element='table'><format attr='background-color' value='{BG_PRIMARY}' /></style-rule></style>
      <size maxheight='900' maxwidth='1600' minheight='900' minwidth='1600' sizing-mode='fixed' />
      <zones>
{chr(10).join(zs)}
      </zones>
    </dashboard>""")

    actions = """  <actions>
    <action caption='Filter by Segment' name='[Action_Filter_Segment]'>
      <activation auto-clear='true' type='on-select' />
      <source dashboard='01 Executive Command Center' type='sheet' worksheet='Exec Churn by Segment' />
      <command command='tsc:tsl-filter'><param name='target' value='01 Executive Command Center' /></command>
    </action>
    <action caption='Filter by Contract' name='[Action_Filter_Contract]'>
      <activation auto-clear='true' type='on-select' />
      <source dashboard='01 Executive Command Center' type='sheet' worksheet='Exec Contract Churn' />
      <command command='tsc:tsl-filter'><param name='target' value='01 Executive Command Center' /></command>
    </action>
    <action caption='Highlight State' name='[Action_Highlight_State]'>
      <activation type='on-hover' />
      <source dashboard='04 Geographic Intelligence' type='sheet' worksheet='Geo US Map' />
      <command command='tsc:brush'><param name='target' value='04 Geographic Intelligence' /></command>
    </action>
  </actions>"""

    wins = "\n".join(f"    <window class='dashboard' maximized='true' name='{q(dn)}'><viewpoints /><active id='-1' /></window>" for dn, _ in NAV_ITEMS)
    xml = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2026.2.0 (20262.26.0603.1643)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>
    <AccessibleZoneTabOrder /><AnimationOnByDefault /><MarkAnimation />
    <ObjectModelEncapsulateLegacy /><ObjectModelExtractV2 /><SetMembershipControl />
  </document-format-change-manifest>
  <preferences><preference name='ui.encoding.shelf.height' value='24' /><preference name='ui.shelf.height' value='26' /></preferences>
  <datasources>
{chr(10).join(ds_blocks)}
  </datasources>
{actions}
  <worksheets>
{chr(10).join(ws_xml)}
  </worksheets>
  <dashboards>
{chr(10).join(db_xml)}
  </dashboards>
  <windows saved-dpi-scale-factor='1.0' source-height='30'>
{wins}
  </windows>
</workbook>
"""
    TWB_FILE.write_text(xml, encoding="utf-8")
    root = ET.parse(TWB_FILE).getroot()
    print(f"XML VALID: {TWB_FILE}")
    print(f"  Datasources: {len(root.findall('./datasources/datasource'))} | Worksheets: {len(root.findall('./worksheets/worksheet'))} | Dashboards: {len(root.findall('./dashboards/dashboard'))} | Calcs: {len(CUSTOMERS_CALCS)} | Params: 9")

    hypers = sorted((TABLEAU_DIR / "Data" / "Extracts").glob("*.hyper"))
    assert len(hypers) == 10, f"Expected 10 hyper extracts, got {len(hypers)}"
    with zipfile.ZipFile(TWBX_FILE, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(TWB_FILE, arcname="ClientMetrics.twb")
        for hf in hypers:
            zf.write(hf, arcname=f"Data/Extracts/{hf.name}")
    print(f"Packaged TWBX: {TWBX_FILE} ({TWBX_FILE.stat().st_size/1024:,.1f} KB, {len(hypers)} .hyper extracts)")


if __name__ == "__main__":
    build_workbook()