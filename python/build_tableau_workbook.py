"""Build & validate genuine Tableau 2026.2 workbook (ClientMetrics.twb & ClientMetrics.twbx).

Fully aligned with Tableau 2026.2 internal DTD & VisualDoc requirements:
- Exact <connection class='hyper'> attributes matching World Indicators.twbx
- Required dim-percentage / measure-percentage on <layout>
- Valid <zone type-v2='text'> sidebar cards (zero invalid <button> elements)
- Complete <datasource-dependencies> + <column-instance> on every worksheet
- Complete <viewpoints> + <window class='worksheet'> entries for every sheet (fixes 2805CF18)
"""
import re
import uuid
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd

from config import TABLEAU_DIR, TWB_FILE, TWBX_FILE, ENRICHED_CSV, MODELS_DIR, DATA_SYNTHETIC
from tableau_calcs import q, CUSTOMERS_CALCS, build_calc_xml, build_parameters_ds
from tableau_views import NAV_ITEMS, KPI_SPECS, CHART_SPECS, DASHBOARD_SPECS

BG_PRIMARY, BG_SECONDARY, BG_CARD, BORDER = "#0b1120", "#111827", "#172033", "#263248"
CYAN, TEXT_PRIMARY, TEXT_SECONDARY = "#38bdf8", "#f8fafc", "#94a3b8"

CALC_META = {name: (dt, role, mt, fml) for name, cap, dt, role, mt, fml, fmt in CUSTOMERS_CALCS}
NONE_NUMERIC_COLS = {
    "Latitude", "Longitude", "Age", "Customer Service Calls",
    "Number of Customers in Group", "FPR", "TPR", "Success_Rate", "Discount_Pct",
}


def make_uuid(seed: str) -> str:
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, "clientmetrics." + seed)).upper() + "}"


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
            <connection authentication='auth-none' author-locale='en_US' class='hyper' dbname='Data/Extracts/{hyper_file}' default-settings='yes' port='' sslmode='' username='tableau_internal_user' />
          </named-connection>
        </named-connections>
        <relation connection='hyper_0' name='Extract' table='[Extract].[Extract]' type='table' />
      </connection>
      <aliases enabled='yes' />
{chr(10).join(cols)}
{extra_calcs}
      <layout dim-ordering='alphabetic' dim-percentage='0.5' measure-ordering='alphabetic' measure-percentage='0.4' show-structure='true' />
    </datasource>"""


def resolve_field(ds_name, raw_ref, ds_dfs):
    """Return (instance_ref, col_def_xml, col_inst_xml) for a raw '[Field]' or '[ds].[Field]'."""
    s = raw_ref.strip()
    if not s:
        return "", "", ""
    if s.startswith(f"[{ds_name}]."):
        col_bracket = s[len(f"[{ds_name}]."):]
    else:
        col_bracket = s
    bare = col_bracket.strip("[]")
    if bare in CALC_META:
        dt, role, mt, fml = CALC_META[bare]
        is_row_dim = (role == "dimension")
        if is_row_dim:
            inst_name = f"[none:{bare}:nk]"
            deriv = "None"
        else:
            suffix = "qk" if mt == "quantitative" else "nk"
            inst_name = f"[usr:{bare}:{suffix}]"
            deriv = "User"
        cdef = f"            <column datatype='{dt}' name='[{q(bare)}]' role='{role}' type='{mt}'><calculation class='tableau' formula='{q(fml)}' /></column>"
        cinst = f"            <column-instance column='[{q(bare)}]' derivation='{deriv}' name='{q(inst_name)}' pivot='key' type='{mt}' />"
        return f"[{ds_name}].{inst_name}", cdef, cinst

    df = ds_dfs[ds_name]
    if bare not in df.columns:
        return "", "", ""
    dt, mt = col_dt(df[bare].dtype)
    if mt == "nominal":
        inst_name = f"[none:{bare}:nk]"
        cdef = f"            <column datatype='{dt}' name='[{q(bare)}]' role='dimension' type='nominal' />"
        cinst = f"            <column-instance column='[{q(bare)}]' derivation='None' name='{q(inst_name)}' pivot='key' type='nominal' />"
        return f"[{ds_name}].{inst_name}", cdef, cinst
    if bare in NONE_NUMERIC_COLS:
        inst_name = f"[none:{bare}:qk]"
        cdef = f"            <column datatype='{dt}' name='[{q(bare)}]' role='measure' type='quantitative' />"
        cinst = f"            <column-instance column='[{q(bare)}]' derivation='None' name='{q(inst_name)}' pivot='key' type='quantitative' />"
        return f"[{ds_name}].{inst_name}", cdef, cinst
    inst_name = f"[sum:{bare}:qk]"
    cdef = f"            <column datatype='{dt}' name='[{q(bare)}]' role='measure' type='quantitative' />"
    cinst = f"            <column-instance column='[{q(bare)}]' derivation='Sum' name='{q(inst_name)}' pivot='key' type='quantitative' />"
    return f"[{ds_name}].{inst_name}", cdef, cinst


def collect_calc_deps(bare, found=None):
    if found is None: found = {}
    if bare not in CALC_META or bare in found: return found
    dt, role, mt, fml = CALC_META[bare]
    found[bare] = (dt, role, mt, fml)
    for ref in re.findall(r"\[([^\]]+)\]", fml):
        if ref in CALC_META:
            collect_calc_deps(ref, found)
    return found


def params_dep_block(formulas):
    needed = set()
    for fml in formulas:
        for m in re.findall(r"\[Parameters\]\.\[([^\]]+)\]", fml):
            needed.add(m)
    if not needed:
        return "", ""
    p_defs = {
        "P_KPI_Select": ("string", "nominal", '"Churn Rate"'),
        "P_Risk_Threshold": ("real", "quantitative", "0.58"),
        "P_Campaign_Budget": ("real", "quantitative", "150000"),
        "P_Discount_Pct": ("real", "quantitative", "0.15"),
        "P_Targeting_Pct": ("real", "quantitative", "0.80"),
        "P_Success_Rate": ("real", "quantitative", "0.30"),
        "P_CAC": ("real", "quantitative", "350"),
        "P_Contact_Cost": ("real", "quantitative", "25"),
        "P_Gross_Margin": ("real", "quantitative", "0.70"),
    }
    cols = []
    for pn in sorted(needed):
        if pn in p_defs:
            dt, mt, val = p_defs[pn]
            cols.append(f"            <column datatype='{dt}' name='[{pn}]' param-domain-type='range' role='measure' type='{mt}' value='{q(val)}'><calculation class='tableau' formula='{q(val)}' /></column>")
    if not cols:
        return "", ""
    return (
        "\n            <datasource name='Parameters' />",
        "\n          <datasource-dependencies datasource='Parameters'>\n" + "\n".join(cols) + "\n          </datasource-dependencies>",
    )


def make_kpi_ws(name, title, ds, mref, num_fmt, accent, sub):
    bare = mref.strip("[]")
    chain = collect_calc_deps(bare)
    cdefs = "\n".join(
        f"            <column datatype='{dt}' name='[{q(cn)}]' role='{role}' type='{mt}'><calculation class='tableau' formula='{q(fml)}' /></column>"
        for cn, (dt, role, mt, fml) in chain.items()
    )
    p_ds, p_dep = params_dep_block([fml for _, _, _, fml in chain.values()])
    return f"""    <worksheet name='{q(name)}'>
      <layout-options><title><formatted-text><run bold='true' fontcolor='{TEXT_SECONDARY}' fontsize='8'>{q(title.upper())}</run></formatted-text></title></layout-options>
      <table>
        <view>
          <datasources><datasource caption='{q(ds)}' name='{ds}' />{p_ds}</datasources>
          <datasource-dependencies datasource='{ds}'>
{cdefs}
            <column-instance column='{mref}' derivation='User' name='[usr:{bare}:qk]' pivot='key' type='quantitative' />
          </datasource-dependencies>{p_dep}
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
      <simple-id uuid='{make_uuid("ws." + name)}' />
    </worksheet>"""


def make_chart_ws(name, title, ds, cols_s, rows_s, mark, color_hex, cfield, sfield, lfield, ds_dfs):
    deps = {}
    insts = {}
    def reg(ref):
        iref, cdef, cinst = resolve_field(ds, ref, ds_dfs)
        if cdef and cinst:
            deps[cdef] = True
            insts[cinst] = True
        return iref

    col_ref = reg(cols_s) if cols_s else ""
    row_ref = reg(rows_s) if rows_s else ""
    c_ref = reg(cfield) if cfield else ""
    s_ref = reg(sfield) if sfield else ""
    l_ref = reg(lfield) if lfield else ""

    enc = []
    if c_ref: enc.append(f"              <color column='{q(c_ref)}' />")
    if s_ref: enc.append(f"              <size column='{q(s_ref)}' />")
    if l_ref: enc.append(f"              <text column='{q(l_ref)}' />")
    mc = f"<format attr='mark-color' value='{color_hex}' />" if not c_ref else ""

    # Include transitive calc deps & referenced Parameters + raw columns used inside calc formulas!
    all_fmls = []
    for raw_r in [cols_s, rows_s, cfield, sfield, lfield]:
        if raw_r:
            b = raw_r.strip().replace(f"[{ds}].", "").strip("[]")
            if b in CALC_META:
                ch = collect_calc_deps(b)
                for cn, (dt, role, mt, fml) in ch.items():
                    all_fmls.append(fml)
                    deps[f"            <column datatype='{dt}' name='[{q(cn)}]' role='{role}' type='{mt}'><calculation class='tableau' formula='{q(fml)}' /></column>"] = True
                    # Also ensure referenced raw columns in ds_dfs are declared!
                    for rf in re.findall(r"\[([^\]]+)\]", fml):
                        if rf in ds_dfs[ds].columns:
                            rdt, rmt = col_dt(ds_dfs[ds][rf].dtype)
                            rrole = "measure" if rmt == "quantitative" else "dimension"
                            deps[f"            <column datatype='{rdt}' name='[{q(rf)}]' role='{rrole}' type='{rmt}' />"] = True
    p_ds, p_dep = params_dep_block(all_fmls)
    dep_xml = ""
    if deps or insts:
        dep_xml = (f"\n          <datasource-dependencies datasource='{ds}'>\n"
                   + "\n".join(list(deps.keys()) + list(insts.keys()))
                   + "\n          </datasource-dependencies>") + p_dep

    return f"""    <worksheet name='{q(name)}'>
      <layout-options><title><formatted-text><run bold='true' fontcolor='{TEXT_PRIMARY}' fontsize='10'>{q(title)}</run></formatted-text></title></layout-options>
      <table>
        <view>
          <datasources><datasource caption='{q(ds)}' name='{ds}' />{p_ds}</datasources>{dep_xml}
          <aggregation value='true' />
        </view>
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
          <style><style-rule element='mark'>{mc}<format attr='mark-labels-show' value='{"true" if l_ref else "false"}' /><format attr='mark-labels-cull' value='true' /></style-rule></style>
        </pane></panes>
        <rows>{q(row_ref)}</rows><cols>{q(col_ref)}</cols>
      </table>
      <simple-id uuid='{make_uuid("ws." + name)}' />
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
    ds_dfs = {
        "ds_customers": pd.read_csv(ENRICHED_CSV),
        "ds_model_comp": pd.read_csv(MODELS_DIR / "model_comparison.csv"),
        "ds_roc": pd.read_csv(MODELS_DIR / "roc_curves.csv"),
        "ds_fi": pd.read_csv(MODELS_DIR / "feature_importance.csv"),
        "ds_cm": pd.read_csv(MODELS_DIR / "confusion_matrix.csv"),
        "ds_cal": pd.read_csv(MODELS_DIR / "calibration_curve.csv"),
        "ds_scenarios": pd.read_csv(DATA_SYNTHETIC / "retention_scenarios.csv"),
        "ds_sensitivity": pd.read_csv(DATA_SYNTHETIC / "sensitivity_matrix.csv"),
        "ds_recs": pd.read_csv(DATA_SYNTHETIC / "strategic_recommendations.csv"),
        "ds_clusters": pd.read_csv(MODELS_DIR / "kmeans_cluster_summary.csv"),
    }

    ds_blocks = [
        build_parameters_ds(),
        build_hyper_ds("ds_customers", "ClientMetrics Customers", "ClientMetrics_Customers.hyper", ds_dfs["ds_customers"], build_calc_xml()),
        build_hyper_ds("ds_model_comp", "Model Comparison", "ClientMetrics_Model_Comparison.hyper", ds_dfs["ds_model_comp"]),
        build_hyper_ds("ds_roc", "ROC Curves", "ClientMetrics_ROC_Curves.hyper", ds_dfs["ds_roc"]),
        build_hyper_ds("ds_fi", "TreeSHAP Importance", "ClientMetrics_Feature_Importance.hyper", ds_dfs["ds_fi"]),
        build_hyper_ds("ds_cm", "Confusion Matrix", "ClientMetrics_Confusion_Matrix.hyper", ds_dfs["ds_cm"]),
        build_hyper_ds("ds_cal", "Calibration Curve", "ClientMetrics_Calibration.hyper", ds_dfs["ds_cal"]),
        build_hyper_ds("ds_scenarios", "Retention Scenarios", "ClientMetrics_Scenarios.hyper", ds_dfs["ds_scenarios"]),
        build_hyper_ds("ds_sensitivity", "Sensitivity Matrix", "ClientMetrics_Sensitivity.hyper", ds_dfs["ds_sensitivity"]),
        build_hyper_ds("ds_recs", "Strategic Recommendations", "ClientMetrics_Recommendations.hyper", ds_dfs["ds_recs"]),
        build_hyper_ds("ds_clusters", "KMeans Clusters", "ClientMetrics_Clusters.hyper", ds_dfs["ds_clusters"]),
    ]

    ws_xml = [make_kpi_ws(*s) for s in KPI_SPECS] + [make_chart_ws(*s, ds_dfs=ds_dfs) for s in CHART_SPECS]
    all_ws_names = [s[0] for s in KPI_SPECS] + [s[0] for s in CHART_SPECS]

    db_xml = []
    db_ws_map = {}
    for dname, sub, c_zones in DASHBOARD_SPECS:
        zs, zid = [], 1
        db_ws_map[dname] = [wname for wname, *_ in c_zones]
        hdr = (f"          <formatted-text><run bold='true' fontalignment='0' fontcolor='{CYAN}' fontsize='16'>CLIENTMETRICS</run>"
               f"<run fontalignment='0' fontcolor='{TEXT_SECONDARY}' fontsize='11'>  |  {q(dname)}</run><run>&#10;</run>"
               f"<run fontalignment='0' fontcolor='{TEXT_SECONDARY}' fontsize='8'>{q(sub)}  |  Databel Case Study  |  1600x900</run></formatted-text>\n"
               + zstyle(BG_SECONDARY, BORDER, "1"))
        zs.append(zone(zid, 0, 0, 1600, 62, ztype="text", inner=hdr)); zid += 1
        for i, (tgt, lbl) in enumerate(NAV_ITEMS):
            cur = (tgt == dname)
            bg, tc = ("#1e3a5f", CYAN) if cur else (BG_CARD, TEXT_SECONDARY)
            nav_txt = (f"          <formatted-text><run bold='{'true' if cur else 'false'}' fontalignment='0' "
                       f"fontcolor='{tc}' fontsize='9'>{q(('▸ ' if cur else '') + lbl)}</run></formatted-text>\n"
                       + zstyle(bg, CYAN if cur else BORDER, "1"))
            zs.append(zone(zid, 10, 76 + i * 64, 180, 52, ztype="text", inner=nav_txt)); zid += 1
        for wname, x, y, w, h in c_zones:
            zs.append(zone(zid, x, y, w, h, name=wname, inner=zstyle(BG_CARD, BORDER, "1"))); zid += 1
        db_xml.append(f"""    <dashboard name='{q(dname)}'>
      <style><style-rule element='table'><format attr='background-color' value='{BG_PRIMARY}' /></style-rule></style>
      <size maxheight='900' maxwidth='1600' minheight='900' minwidth='1600' sizing-mode='fixed' />
      <zones>
{chr(10).join(zs)}
      </zones>
      <simple-id uuid='{make_uuid("db." + dname)}' />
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

    # CRITICAL FIX for 2805CF18 (HasVisualDoc assert):
    # 1. Every worksheet MUST have its own <window class='worksheet' name='...' /> entry!
    # 2. Every dashboard <window class='dashboard'> MUST declare <viewpoint name='...' /> for each sheet it embeds!
    # 3. ONLY the first dashboard (01 Executive Command Center) should have maximized='true'!
    win_entries = []
    for wname in all_ws_names:
        win_entries.append(
            f"    <window class='worksheet' name='{q(wname)}'>\n"
            f"      <cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>"
            f"<edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip></edge></cards>\n"
            f"      <simple-id uuid='{make_uuid('win.ws.' + wname)}' />\n"
            f"    </window>"
        )
    for idx_d, (dn, _) in enumerate(NAV_ITEMS):
        max_attr = " maximized='true'" if idx_d == 0 else ""
        vps = "\n".join(
            f"        <viewpoint name='{q(wn)}'><zoom type='entire-view' /></viewpoint>"
            for wn in dict.fromkeys(db_ws_map[dn])
        )
        win_entries.append(
            f"    <window class='dashboard'{max_attr} name='{q(dn)}'>\n"
            f"      <viewpoints>\n{vps}\n      </viewpoints>\n"
            f"      <active id='-1' />\n"
            f"      <simple-id uuid='{make_uuid('win.db.' + dn)}' />\n"
            f"    </window>"
        )

    xml = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2026.2.0 (20262.26.0603.1643)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <document-format-change-manifest>
    <AccessibleZoneTabOrder /><AnimationOnByDefault /><MarkAnimation />
    <ObjectModelEncapsulateLegacy /><ObjectModelExtractV2 /><SetMembershipControl />
    <SheetIdentifierTracking /><WindowsPersistSimpleIdentifiers /><ZoneFriendlyName />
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
{chr(10).join(win_entries)}
  </windows>
</workbook>
"""
    TWB_FILE.write_text(xml, encoding="utf-8")
    root = ET.parse(TWB_FILE).getroot()
    print(f"XML VALID: {TWB_FILE}")
    print(f"  Datasources: {len(root.findall('./datasources/datasource'))} | Worksheets: {len(root.findall('./worksheets/worksheet'))} | Dashboards: {len(root.findall('./dashboards/dashboard'))} | Windows: {len(root.findall('./windows/window'))} | Calcs: {len(CUSTOMERS_CALCS)} | Params: 9")

    hypers = sorted((TABLEAU_DIR / "Data" / "Extracts").glob("*.hyper"))
    assert len(hypers) == 10, f"Expected 10 hyper extracts, got {len(hypers)}"
    with zipfile.ZipFile(TWBX_FILE, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(TWB_FILE, arcname="ClientMetrics.twb")
        for hf in hypers:
            zf.write(hf, arcname=f"Data/Extracts/{hf.name}")
    print(f"Packaged TWBX: {TWBX_FILE} ({TWBX_FILE.stat().st_size/1024:,.1f} KB, {len(hypers)} .hyper extracts)")


if __name__ == "__main__":
    build_workbook()