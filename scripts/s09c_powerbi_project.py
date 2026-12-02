"""Generate the Power BI project (powerbi/KARST-WSI.pbip): TMDL semantic model +
report with 9 pages. Open KARST-WSI.pbip in Power BI Desktop, set the DataFolder
parameter to your powerbi/data folder, then Refresh."""
import json, uuid, os
import pandas as pd

ROOT = "powerbi"; NAME = "KARST-WSI"
SM = f"{ROOT}/{NAME}.SemanticModel"; RP = f"{ROOT}/{NAME}.Report"
os.makedirs(f"{SM}/definition/tables", exist_ok=True); os.makedirs(RP, exist_ok=True)
g = lambda: str(uuid.uuid4())

TABLES = ["dim_catchment", "fact_scores", "fact_signatures", "fact_flows_monthly", "fact_sensitivity",
          "fact_uncertainty", "fact_nitrate", "fact_scenarios", "fact_landcover", "fact_ungauged", "fact_parameters"]
TEXT = {"name", "river", "basin", "karst_class", "model", "series", "parameter", "param_group", "catchment", "period",
        "climate", "option", "land_class", "method", "nfm_label", "n_label"}
DATE = {"month"}
INT = {"station", "year", "traces_in", "traces_out", "traces_internal", "n_behavioural", "NFM"}

KC = 'fact_scores[model] = "KARST-WSI"'; BC = 'fact_scores[model] = "Baseline WSIMOD"'; IC = 'fact_scores[model] = "IHRN benchmark"'
def UGM(m): return f'CALCULATE(MEDIAN(fact_ungauged[kge]), fact_ungauged[method] = "{m}")'
def UGA(m): return f'CALCULATE(AVERAGE(fact_ungauged[kge]), fact_ungauged[method] = "{m}")'
def PAR(p): return f'CALCULATE(AVERAGE(fact_parameters[value]), fact_parameters[parameter] = "{p}")'
def CL(m, c): return f'CALCULATE({m}, fact_scenarios[climate] = "{c}")'
MEASURES = {
    "dim_catchment": [("Catchments", "COUNTROWS(dim_catchment)", "0"),
                      ("Mean karst index", "AVERAGE(dim_catchment[karst_index])", "0.00"),
                      ("Karst catchments", 'CALCULATE(COUNTROWS(dim_catchment), dim_catchment[karst_class] = "Karst (>0.2)")', "0"),
                      ("Latitude", "AVERAGE(dim_catchment[lat])", "0.00"),
                      ("Longitude", "AVERAGE(dim_catchment[lon])", "0.00"),
                      ("Area km2", "SUM(dim_catchment[ihrn_area_km2])", "#,0"),
                      ("Mean SAAR", "AVERAGE(dim_catchment[saar])", "#,0"),
                      ("Median area error", "MEDIAN(dim_catchment[area_error_pct])", "0.0"),
                      ("Area error", "AVERAGE(dim_catchment[area_error_pct])", "0.0"),
                      ("Karst landforms per 100 km2", "AVERAGE(dim_catchment[karst_landforms_per_km2]) * 100", "0.0")],
    "fact_scores": [("KGE karst", f"CALCULATE(AVERAGE(fact_scores[kge_val]), {KC})", "0.000"),
                    ("KGE baseline", f"CALCULATE(AVERAGE(fact_scores[kge_val]), {BC})", "0.000"),
                    ("KGE benchmark", f"CALCULATE(AVERAGE(fact_scores[kge_val]), {IC})", "0.000"),
                    ("KGE gain", "[KGE karst] - [KGE baseline]", "+0.000;-0.000;0.000"),
                    ("Median KGE karst", f"CALCULATE(MEDIAN(fact_scores[kge_val]), {KC})", "0.000"),
                    ("Median KGE baseline", f"CALCULATE(MEDIAN(fact_scores[kge_val]), {BC})", "0.000"),
                    ("Median KGE benchmark", f"CALCULATE(MEDIAN(fact_scores[kge_val]), {IC})", "0.000"),
                    ("Median log-NSE karst", f"CALCULATE(MEDIAN(fact_scores[lognse_val]), {KC})", "0.000"),
                    ("Median KGE gain", "MEDIANX(VALUES(dim_catchment[station]), [KGE gain])", "+0.000;-0.000;0.000"),
                    ("Catchments improved", "COUNTROWS(FILTER(VALUES(dim_catchment[station]), [KGE karst] > [KGE baseline]))", "0"),
                    ("Validation KGE", "AVERAGE(fact_scores[kge_val])", "0.000"),
                    ("Median validation KGE", "MEDIAN(fact_scores[kge_val])", "0.000")],
    "fact_flows_monthly": [("Observed flow", "AVERAGE(fact_flows_monthly[obs])", "0.00"),
                           ("Baseline flow", "AVERAGE(fact_flows_monthly[baseline])", "0.00"),
                           ("KARST-WSI flow", "AVERAGE(fact_flows_monthly[karst])", "0.00")],
    "fact_signatures": [("Baseflow index", "AVERAGE(fact_signatures[BFI])", "0.00"),
                        ("Recession constant", "AVERAGE(fact_signatures[k_rec])", "0.000"),
                        ("Flashiness", "AVERAGE(fact_signatures[RB_flash])", "0.00")],
    "fact_sensitivity": [("Total-order S_T", "AVERAGE(fact_sensitivity[ST])", "0.00")],
    "fact_uncertainty": [("GLUE coverage", "MEDIAN(fact_uncertainty[glue_coverage])", "0%"),
                         ("IHRN band coverage", "MEDIAN(fact_uncertainty[ihrn_coverage])", "0%"),
                         ("Karst share of sensitivity", "MEDIAN(fact_uncertainty[karst_share_ST])", "0%")],
    "fact_nitrate": [("Observed TON", "AVERAGE(fact_nitrate[obs_fwmc])", "0.00"),
                     ("Simulated TON", "AVERAGE(fact_nitrate[sim_fwmc])", "0.00"),
                     ("TON bias", "DIVIDE([Simulated TON] - [Observed TON], [Observed TON])", "+0%;-0%;0%"),
                     ("Quickflow share", "AVERAGE(fact_nitrate[share_quick])", "0%"),
                     ("Conduit share", "AVERAGE(fact_nitrate[share_conduit])", "0%"),
                     ("Matrix share", "AVERAGE(fact_nitrate[share_matrix])", "0%")],
    "fact_scenarios": [("Robustness (all targets)", "AVERAGE(fact_scenarios[meets_all])", "0%"),
                       ("Meets flood", "AVERAGE(fact_scenarios[meets_flood])", "0%"),
                       ("Meets supply", "AVERAGE(fact_scenarios[meets_supply])", "0%"),
                       ("Meets nitrate", "AVERAGE(fact_scenarios[meets_nitrate])", "0%"),
                       ("Mean flood peak", "AVERAGE(fact_scenarios[flood_amax])", "0.00"),
                       ("Mean supply reliability", "AVERAGE(fact_scenarios[reliability])", "0.0"),
                       ("Mean nitrate", "AVERAGE(fact_scenarios[nitrate])", "0.00"),
                       ("Farming index", "AVERAGE(fact_scenarios[farming])", "0"),
                       ("Best robustness", "MAXX(VALUES(fact_scenarios[option]), [Robustness (all targets)])", "0%"),
                       ("Supply, current climate", CL("[Mean supply reliability]", "Current"), "0.0"),
                       ("Supply, severe 2080", CL("[Mean supply reliability]", "Severe 2080"), "0.0"),
                       ("Flood change, severe vs current", f'DIVIDE({CL("[Mean flood peak]", "Severe 2080")}, {CL("[Mean flood peak]", "Current")}) - 1', "+0.0%;-0.0%;0.0%")],
    "fact_landcover": [("Land share", "SUM(fact_landcover[fraction])", "0%")],
    "fact_ungauged": [("Median KGE (ungauged test)", "MEDIAN(fact_ungauged[kge])", "0.000"),
                      ("Median KGE calibrated", UGM("1 Calibrated (gauged)"), "0.000"),
                      ("Median KGE random forest", UGM("2 Random forest"), "0.000"),
                      ("Median KGE similarity donors", UGM("3 Similarity donors"), "0.000"),
                      ("Median KGE nearest donor", UGM("4 Nearest donor"), "0.000"),
                      ("KGE calibrated", UGA("1 Calibrated (gauged)"), "0.000"),
                      ("KGE random forest", UGA("2 Random forest"), "0.000"),
                      ("KGE lost when ungauged", "AVERAGEX(VALUES(dim_catchment[station]), [KGE calibrated] - [KGE random forest])", "0.000")],
    "fact_parameters": [("Median normalised value", "MEDIAN(fact_parameters[value_norm])", "0.00"),
                        ("Conduit fraction fc", PAR("fc"), "0.00"),
                        ("Exchange gamma", PAR("gamma"), "+0.00;-0.00;0.00"),
                        ("Matrix residence km", PAR("km"), "0"),
                        ("Turlough threshold Cth", PAR("Cth"), "0")],
}

def coltype(c):
    if c in TEXT: return "string", "Text.Type"
    if c in DATE: return "dateTime", "type date"
    if c in INT: return "int64", "Int64.Type"
    return "double", "type number"

# ---------- semantic model
open(f"{SM}/definition.pbism", "w").write(json.dumps({"version": "4.0", "settings": {}}, indent=2))
open(f"{SM}/definition/database.tmdl", "w").write("database\n\tcompatibilityLevel: 1567\n\n")
model = "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-IE\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
model += "".join(f"ref table {t}\n" for t in TABLES) + "\nref expression DataFolder\n\n"
open(f"{SM}/definition/model.tmdl", "w").write(model)
open(f"{SM}/definition/expressions.tmdl", "w").write(
    'expression DataFolder = "C:\\Users\\Sohum\\OneDrive\\Documents\\KARST-WSI\\powerbi\\data\\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
    f"\tlineageTag: {g()}\n\n\tannotation PBI_ResultType = Text\n\n")
for t in TABLES:
    df = pd.read_csv(f"{ROOT}/data/{t}.csv", nrows=50)
    lines = [f"table {t}", f"\tlineageTag: {g()}", ""]
    for name, expr, fmt in MEASURES.get(t, []):
        lines += [f"\tmeasure '{name}' = {expr}", f"\t\tformatString: {fmt}", f"\t\tlineageTag: {g()}", ""]
    types = []
    for c in df.columns:
        dt, mt = coltype(c)
        lines += [f"\tcolumn {c}", f"\t\tdataType: {dt}"]
        if dt == "dateTime": lines += ["\t\tformatString: yyyy-mm-dd"]
        lines += [f"\t\tlineageTag: {g()}", f"\t\tsummarizeBy: {'none' if dt in ('string','dateTime') or c in ('station','year') else 'sum'}",
                  f"\t\tsourceColumn: {c}", "", "\t\tannotation SummarizationSetBy = Automatic", ""]
        types.append(f'{{"{c}", {mt}}}')
    m = [ "let",
          f'    Source = Csv.Document(File.Contents(DataFolder & "{t}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
          "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
          f'    Typed = Table.TransformColumnTypes(Promoted, {{{", ".join(types)}}}, "en-US")',
          "in", "    Typed"]
    lines += [f"\tpartition {t} = m", "\t\tmode: import", "\t\tsource ="] + [f"\t\t\t\t{l}" for l in m] + ["", "\tannotation PBI_ResultType = Table", ""]
    open(f"{SM}/definition/tables/{t}.tmdl", "w").write("\n".join(lines) + "\n")
rels = []
for t in TABLES[1:]:
    if t == "fact_nitrate" or t == "fact_scenarios" or "station" in pd.read_csv(f"{ROOT}/data/{t}.csv", nrows=2).columns:
        rels += [f"relationship {g()}", f"\tfromColumn: {t}.station", "\ttoColumn: dim_catchment.station", ""]
open(f"{SM}/definition/relationships.tmdl", "w").write("\n".join(rels) + "\n")

# ---------- report (legacy report.json layout)
def ref(kind, table, prop):
    return dict(kind=kind, table=table, prop=prop, alias=f"t{TABLES.index(table)}", qref=f"{table}.{prop}")
C = lambda t, p: ref("Column", t, p); M = lambda t, p: ref("Measure", t, p)

L = lambda v: {"expr": {"Literal": {"Value": v}}}
S = lambda v: L(f"'{v}'")
COL = lambda h: {"solid": {"color": S(h)}}
BG, CARD_BORDER, INK, MUTED = "#F4F6FA", "#E3E8EF", "#1F2937", "#5B6576"

def fill_measure(qref, h): return {"properties": {"fill": COL(h)}, "selector": {"metadata": qref}}
def fill_value(table, col, val, h):
    return {"properties": {"fill": COL(h)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
            "Left": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}, "Right": {"Literal": {"Value": f"'{val}'"}}}}}]}}
def fill_all(h): return {"properties": {"fill": COL(h)}}

def visual(vtype, x, y, w, h, roles, title, objects=None, sort=None, card=False):
    froms, seen, selects, proj = [], set(), [], {}
    for role, items in roles.items():
        proj[role] = []
        for it in items:
            if it["table"] not in seen:
                seen.add(it["table"]); froms.append({"Name": it["alias"], "Entity": it["table"], "Type": 0})
            sel = {it["kind"]: {"Expression": {"SourceRef": {"Source": it["alias"]}}, "Property": it["prop"]}, "Name": it["qref"]}
            if sel not in selects: selects.append(sel)
            proj[role].append({"queryRef": it["qref"]} | ({"active": True} if role in ("Category", "Rows") else {}))
    vc = {"title": [{"properties": {"show": L("false" if vtype == "textbox" else "true"), "text": S(title),
                                    "fontColor": COL(INK), "fontSize": L("11D"), "bold": L("true")}}],
          "background": [{"properties": {"show": L("true"), "color": COL("#FFFFFF"), "transparency": L("0D")}}],
          "border": [{"properties": {"show": L("true"), "color": COL(CARD_BORDER), "radius": L("10D")}}],
          "dropShadow": [{"properties": {"show": L("true"), "preset": S("BottomRight")}}],
          "padding": [{"properties": {"top": L("6D"), "bottom": L("6D"), "left": L("8D"), "right": L("8D")}}]}
    sv = {"visualType": vtype, "drillFilterOtherVisuals": True, "vcObjects": vc}
    if roles:
        sv["projections"] = proj
        q = {"Version": 2, "From": froms, "Select": selects}
        if sort:
            it, d = sort
            q["OrderBy"] = [{"Direction": d, "Expression": {it["kind"]: {"Expression": {"SourceRef": {"Source": it["alias"]}}, "Property": it["prop"]}}}]
        sv["prototypeQuery"] = q
    objs = dict(objects or {})
    if card:
        objs.setdefault("labels", [{"properties": {"color": COL(card), "fontSize": L("26D")}}])
        objs.setdefault("categoryLabels", [{"properties": {"show": L("false")}}])
    if vtype == "slicer":
        objs.setdefault("data", [{"properties": {"mode": S("Dropdown")}}])
        objs.setdefault("header", [{"properties": {"show": L("false")}}])
    if objs: sv["objects"] = objs
    cfg = {"name": g().replace("-", "")[:20], "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
           "singleVisual": sv}
    return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}

def header(title, sub, accent):
    paras = [{"textRuns": [{"value": title, "textStyle": {"fontWeight": "bold", "fontSize": "20pt", "color": "#FFFFFF"}}]},
             {"textRuns": [{"value": sub, "textStyle": {"fontSize": "10pt", "color": "#E8EEF6"}}]}]
    v = visual("textbox", 0, 0, 1280, 62, {}, title, objects={"general": [{"properties": {"paragraphs": paras}}]})
    cfg = json.loads(v["config"]); vc = cfg["singleVisual"]["vcObjects"]
    vc["background"] = [{"properties": {"show": L("true"), "color": COL(accent), "transparency": L("0D")}}]
    vc["border"] = [{"properties": {"show": L("false")}}]; vc["dropShadow"] = [{"properties": {"show": L("false")}}]
    v["config"] = json.dumps(cfg); return v

pages = []
def page(name, title, sub, accent, vs):
    cfg = {"objects": {"background": [{"properties": {"color": COL(BG), "transparency": L("0D")}}],
                       "outspace": [{"properties": {"color": COL(BG)}}]}}
    pages.append({"name": g().replace("-", "")[:20], "displayName": name, "displayOption": 1, "width": 1280, "height": 720,
                  "filters": "[]", "config": json.dumps(cfg), "visualContainers": [header(title, sub, accent)] + vs})

def labels_on(color=MUTED): return [{"properties": {"show": L("true"), "color": COL(color)}}]
ATTR = "Data: OPW/EPA Hydronet, EPA, GSI, Met Éireann, CORINE (CC BY 4.0). Model: WSIMOD + KARST-WSI karst node."
KCLS = {"Karst (>0.2)": "#0B6E99", "Some karst (0.05-0.2)": "#D98E04", "Non-karst (<0.05)": "#A3ADBA"}
kcls_fill = lambda: [fill_value("dim_catchment", "karst_class", k, v) for k, v in KCLS.items()]

# 1 National overview: navy
A = "#1F3B73"
page("1 National overview", "KARST-WSI: national overview", f"51 OPW/EPA gauged catchments, validated 2003-2022.  {ATTR}", A, [
    visual("card", 20, 74, 240, 92, {"Values": [M("dim_catchment", "Catchments")]}, "Gauged catchments", card=A),
    visual("card", 270, 74, 240, 92, {"Values": [M("fact_scores", "Median KGE karst")]}, "Median KGE, KARST-WSI", card="#0B6E99"),
    visual("card", 520, 74, 240, 92, {"Values": [M("fact_scores", "Median KGE baseline")]}, "Median KGE, baseline WSIMOD", card=MUTED),
    visual("card", 770, 74, 240, 92, {"Values": [M("fact_scores", "Catchments improved")]}, "Catchments improved (of 51)", card="#2A9D8F"),
    visual("card", 1020, 74, 240, 92, {"Values": [M("dim_catchment", "Karst catchments")]}, "Strongly karstic catchments", card="#D98E04"),
    visual("scatterChart", 20, 178, 400, 528, {"Category": [C("dim_catchment", "name")], "Series": [C("dim_catchment", "karst_class")],
           "X": [M("dim_catchment", "Longitude")], "Y": [M("dim_catchment", "Latitude")], "Size": [M("dim_catchment", "Area km2")]},
           "Where the catchments are (dot size = area)", objects={"dataPoint": kcls_fill(), "legend": [{"properties": {"show": L("true"), "position": S("Bottom")}}]}),
    visual("donutChart", 430, 178, 330, 260, {"Category": [C("dim_catchment", "karst_class")], "Y": [M("dim_catchment", "Catchments")]},
           "Catchments by karst class", objects={"dataPoint": kcls_fill(), "labels": [{"properties": {"show": L("true"), "labelStyle": S("Data value, percent of total")}}]}),
    visual("clusteredColumnChart", 430, 446, 330, 260, {"Category": [C("dim_catchment", "karst_class")], "Y": [M("fact_scores", "Median KGE gain")]},
           "Median KGE gain from the karst node, by karst class", objects={"dataPoint": kcls_fill(), "labels": labels_on()}),
    visual("tableEx", 770, 178, 490, 528, {"Values": [C("dim_catchment", "name"), C("dim_catchment", "river"), M("dim_catchment", "Mean karst index"),
           M("fact_scores", "KGE baseline"), M("fact_scores", "KGE karst"), M("fact_scores", "KGE gain")]}, "Validation skill by catchment (sorted by gain)",
           sort=(M("fact_scores", "KGE gain"), 2)),
])

# 2 Model performance: ocean blue
A = "#2E86AB"; OBS, BASE, KAR, BEN = "#1B1F24", "#E4572E", "#2E86AB", "#76B041"
MOD = {"Baseline WSIMOD": BASE, "KARST-WSI": KAR, "IHRN benchmark": BEN}
page("2 Model performance", "Model performance: observed vs baseline WSIMOD vs KARST-WSI",
     "Pick a catchment and period. Calibration 1983-2002, validation 2003-2022 (split-sample).", A, [
    visual("slicer", 20, 74, 300, 80, {"Values": [C("dim_catchment", "name")]}, "Catchment"),
    visual("slicer", 330, 74, 200, 80, {"Values": [C("fact_flows_monthly", "period")]}, "Period"),
    visual("card", 540, 74, 235, 80, {"Values": [M("fact_scores", "Median KGE karst")]}, "Median KGE, KARST-WSI", card=KAR),
    visual("card", 785, 74, 235, 80, {"Values": [M("fact_scores", "Median KGE benchmark")]}, "Median KGE, IHRN benchmark", card=BEN),
    visual("card", 1030, 74, 230, 80, {"Values": [M("fact_scores", "Median log-NSE karst")]}, "Median log-NSE (low flows)", card="#6C4AB6"),
    visual("lineChart", 20, 164, 1240, 290, {"Category": [C("fact_flows_monthly", "month")],
           "Y": [M("fact_flows_monthly", "Observed flow"), M("fact_flows_monthly", "Baseline flow"), M("fact_flows_monthly", "KARST-WSI flow")]},
           "Monthly mean flow (mm/day)", objects={"dataPoint": [fill_measure("fact_flows_monthly.Observed flow", OBS),
           fill_measure("fact_flows_monthly.Baseline flow", BASE), fill_measure("fact_flows_monthly.KARST-WSI flow", KAR)],
           "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("clusteredColumnChart", 20, 464, 380, 242, {"Category": [C("fact_scores", "model")], "Y": [M("fact_scores", "Median validation KGE")]},
           "Median validation KGE by model", objects={"dataPoint": [fill_value("fact_scores", "model", k, v) for k, v in MOD.items()], "labels": labels_on()}),
    visual("scatterChart", 410, 464, 440, 242, {"Category": [C("dim_catchment", "name")], "Series": [C("dim_catchment", "karst_class")],
           "X": [M("fact_scores", "KGE baseline")], "Y": [M("fact_scores", "KGE karst")]},
           "Each catchment: baseline KGE (x) vs KARST-WSI KGE (y)", objects={"dataPoint": kcls_fill()}),
    visual("tableEx", 860, 464, 400, 242, {"Values": [C("fact_signatures", "series"), M("fact_signatures", "Baseflow index"),
           M("fact_signatures", "Recession constant"), M("fact_signatures", "Flashiness")]}, "Flow signatures, validation period"),
])

# 3 Uncertainty: violet
A = "#5B3FA6"; GRP = {"Karst-only": "#7B5CD6", "Soil / quickflow": "#F49D37"}
page("3 Uncertainty", "Sensitivity and uncertainty", "Sobol total-order sensitivity (12 parameters) and GLUE behavioural bands, 51 catchments.", A, [
    visual("slicer", 20, 74, 300, 80, {"Values": [C("dim_catchment", "name")]}, "Catchment"),
    visual("card", 330, 74, 303, 80, {"Values": [M("fact_uncertainty", "GLUE coverage")]}, "Median GLUE band coverage (validation)", card=A),
    visual("card", 643, 74, 303, 80, {"Values": [M("fact_uncertainty", "IHRN band coverage")]}, "Median IHRN band coverage", card=MUTED),
    visual("card", 956, 74, 304, 80, {"Values": [M("fact_uncertainty", "Karst share of sensitivity")]}, "Median karst share of sensitivity", card="#F49D37"),
    visual("clusteredBarChart", 20, 164, 520, 542, {"Category": [C("fact_sensitivity", "parameter")], "Series": [C("fact_sensitivity", "param_group")],
           "Y": [M("fact_sensitivity", "Total-order S_T")]}, "Sobol total-order sensitivity by parameter",
           objects={"dataPoint": [fill_value("fact_sensitivity", "param_group", k, v) for k, v in GRP.items()],
                    "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}, sort=(M("fact_sensitivity", "Total-order S_T"), 2)),
    visual("treemap", 550, 164, 330, 262, {"Group": [C("fact_sensitivity", "param_group")], "Details": [C("fact_sensitivity", "parameter")],
           "Values": [M("fact_sensitivity", "Total-order S_T")]}, "Where the sensitivity sits",
           objects={"dataPoint": [fill_value("fact_sensitivity", "param_group", k, v) for k, v in GRP.items()]}),
    visual("scatterChart", 890, 164, 370, 262, {"Category": [C("dim_catchment", "name")], "Series": [C("dim_catchment", "karst_class")],
           "X": [M("dim_catchment", "Mean karst index")], "Y": [M("fact_uncertainty", "Karst share of sensitivity")]},
           "Right for the right reasons: karst share vs karst index", objects={"dataPoint": kcls_fill()}),
    visual("clusteredColumnChart", 550, 436, 710, 270, {"Category": [C("dim_catchment", "karst_class")],
           "Y": [M("fact_uncertainty", "GLUE coverage"), M("fact_uncertainty", "IHRN band coverage")]},
           "Share of observed days inside the band: GLUE vs IHRN, by karst class",
           objects={"dataPoint": [fill_measure("fact_uncertainty.GLUE coverage", A), fill_measure("fact_uncertainty.IHRN band coverage", "#B8C0CC")],
                    "labels": labels_on(), "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
])

# 4 Water quality: green / teal
A = "#1F7A6B"; PATH = {"Quickflow share": "#7CB518", "Conduit share": "#1D5C96", "Matrix share": "#E07A2E"}
page("4 Water quality", "Nitrate (TON) through karst pathways", "10 EPA river catchments, annual flow-weighted TON. Calibration 1990-2006, validation 2007-2022.", A, [
    visual("slicer", 20, 74, 300, 80, {"Values": [C("fact_nitrate", "catchment")]}, "Catchment"),
    visual("slicer", 330, 74, 200, 80, {"Values": [C("fact_nitrate", "period")]}, "Period"),
    visual("card", 540, 74, 235, 80, {"Values": [M("fact_nitrate", "Observed TON")]}, "Observed TON (mg/l N)", card="#2A9D8F"),
    visual("card", 785, 74, 235, 80, {"Values": [M("fact_nitrate", "Simulated TON")]}, "Simulated TON (mg/l N)", card="#E76F51"),
    visual("card", 1030, 74, 230, 80, {"Values": [M("fact_nitrate", "TON bias")]}, "Pooled bias (all years)", card=INK),
    visual("areaChart", 20, 164, 1240, 230, {"Category": [C("fact_nitrate", "year")], "Y": [M("fact_nitrate", "Observed TON"), M("fact_nitrate", "Simulated TON")]},
           "Annual flow-weighted TON (mg/l N)", objects={"dataPoint": [fill_measure("fact_nitrate.Observed TON", "#2A9D8F"), fill_measure("fact_nitrate.Simulated TON", "#E76F51")],
           "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("hundredPercentStackedBarChart", 20, 404, 620, 302, {"Category": [C("fact_nitrate", "catchment")],
           "Y": [M("fact_nitrate", k) for k in PATH]}, "Which pathway carries the nitrate load",
           objects={"dataPoint": [fill_measure(f"fact_nitrate.{k}", v) for k, v in PATH.items()], "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("scatterChart", 650, 404, 610, 302, {"Category": [C("fact_nitrate", "catchment")], "X": [M("fact_nitrate", "Observed TON")], "Y": [M("fact_nitrate", "Simulated TON")]},
           "Observed (x) vs simulated (y) mean TON by catchment", objects={"dataPoint": [fill_all("#1F7A6B")], "categoryLabels": [{"properties": {"show": L("true")}}]}),
])

# 5 Decision explorer: teal / coral
A = "#0E7490"
page("5 Decision explorer", "Decision explorer: which portfolio holds up?", "12 portfolios (nitrate cut, abstraction, natural flood management) x 4 climates x 10 catchments.", A, [
    visual("slicer", 20, 74, 220, 80, {"Values": [C("fact_scenarios", "climate")]}, "Climate future"),
    visual("slicer", 250, 74, 220, 80, {"Values": [C("fact_scenarios", "catchment")]}, "Catchment"),
    visual("card", 480, 74, 190, 80, {"Values": [M("fact_scenarios", "Mean nitrate")]}, "Nitrate (mg/l N)", card="#EF476F"),
    visual("card", 680, 74, 190, 80, {"Values": [M("fact_scenarios", "Mean supply reliability")]}, "Supply reliability (%)", card="#118AB2"),
    visual("card", 880, 74, 190, 80, {"Values": [M("fact_scenarios", "Mean flood peak")]}, "Flood peak (mm/day)", card="#073B4C"),
    visual("card", 1080, 74, 180, 80, {"Values": [M("fact_scenarios", "Farming index")]}, "Farming index", card="#D4A017"),
    visual("clusteredBarChart", 20, 164, 560, 542, {"Category": [C("fact_scenarios", "option")], "Y": [M("fact_scenarios", "Robustness (all targets)")]},
           "Robustness: share of climate x catchment states meeting all targets", objects={"dataPoint": [fill_all("#06A77D")], "labels": labels_on()},
           sort=(M("fact_scenarios", "Robustness (all targets)"), 2)),
    visual("scatterChart", 590, 164, 670, 262, {"Category": [C("fact_scenarios", "option")], "X": [M("fact_scenarios", "Mean nitrate")],
           "Y": [M("fact_scenarios", "Mean supply reliability")]},
           "Trade-off: nitrate (x) vs supply reliability (y), one dot per portfolio", objects={"dataPoint": [fill_all("#EF476F")]}),
    visual("pivotTable", 590, 436, 670, 270, {"Rows": [C("fact_scenarios", "option")], "Values": [M("fact_scenarios", "Meets flood"),
           M("fact_scenarios", "Meets supply"), M("fact_scenarios", "Meets nitrate"), M("fact_scenarios", "Robustness (all targets)")]},
           "Target pass rates by portfolio"),
])

# 6 Catchment atlas: earth tones
A = "#7A5230"; LAND = {"Arable": "#E07A2E", "Forest": "#1A85A8", "Other": "#C9CED6", "Pasture": "#7CB518", "Peat": "#8E5BD6"}
page("6 Catchment atlas", "Catchment atlas: land, rain and karst", "Delineated from the EPA river network; land cover CORINE 2018; karst from GSI aquifer and karst-feature layers.", A, [
    visual("slicer", 20, 74, 300, 80, {"Values": [C("dim_catchment", "karst_class")]}, "Karst class"),
    visual("card", 330, 74, 225, 80, {"Values": [M("dim_catchment", "Area km2")]}, "Total area (km2)", card=A),
    visual("card", 565, 74, 225, 80, {"Values": [M("dim_catchment", "Mean SAAR")]}, "Mean annual rainfall (mm)", card="#2E86AB"),
    visual("card", 800, 74, 225, 80, {"Values": [M("dim_catchment", "Median area error")]}, "Median area error (%)", card="#2A9D8F"),
    visual("card", 1035, 74, 225, 80, {"Values": [M("dim_catchment", "Karst landforms per 100 km2")]}, "Karst landforms per 100 km2", card="#D98E04"),
    visual("hundredPercentStackedBarChart", 20, 164, 560, 542, {"Category": [C("dim_catchment", "name")], "Series": [C("fact_landcover", "land_class")],
           "Y": [M("fact_landcover", "Land share")]}, "Land cover by catchment",
           objects={"dataPoint": [fill_value("fact_landcover", "land_class", k, v) for k, v in LAND.items()], "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("treemap", 590, 164, 670, 262, {"Group": [C("dim_catchment", "basin")], "Values": [M("dim_catchment", "Area km2")]}, "Gauged area by river basin (km2)"),
    visual("scatterChart", 590, 436, 330, 270, {"Category": [C("dim_catchment", "name")], "Series": [C("dim_catchment", "karst_class")],
           "X": [M("dim_catchment", "Mean SAAR")], "Y": [M("dim_catchment", "Mean karst index")], "Size": [M("dim_catchment", "Area km2")]},
           "Rainfall (x) vs karst index (y)", objects={"dataPoint": kcls_fill()}),
    visual("clusteredColumnChart", 930, 436, 330, 270, {"Category": [C("dim_catchment", "name")], "Y": [M("dim_catchment", "Area error")]},
           "Delineation area error vs OPW (%)", objects={"dataPoint": [fill_all(A)]}, sort=(M("dim_catchment", "Area error"), 2)),
])

# 7 Ungauged prediction: magenta / purple
A = "#7B2CBF"; METH = {"1 Calibrated (gauged)": "#3A86FF", "2 Random forest": "#8338EC", "3 Similarity donors": "#FF006E", "4 Nearest donor": "#FB8500"}
page("7 Ungauged prediction", "Predicting ungauged catchments", "Leave-one-out test: each catchment is hidden in turn and its parameters predicted from the other 50.", A, [
    visual("card", 20, 74, 302, 80, {"Values": [M("fact_ungauged", "Median KGE calibrated")]}, "Median KGE, calibrated (gauged)", card=METH["1 Calibrated (gauged)"]),
    visual("card", 332, 74, 302, 80, {"Values": [M("fact_ungauged", "Median KGE random forest")]}, "Median KGE, random forest", card=METH["2 Random forest"]),
    visual("card", 644, 74, 302, 80, {"Values": [M("fact_ungauged", "Median KGE similarity donors")]}, "Median KGE, similarity donors", card=METH["3 Similarity donors"]),
    visual("card", 956, 74, 304, 80, {"Values": [M("fact_ungauged", "Median KGE nearest donor")]}, "Median KGE, nearest donor", card=METH["4 Nearest donor"]),
    visual("clusteredColumnChart", 20, 164, 400, 262, {"Category": [C("fact_ungauged", "method")], "Y": [M("fact_ungauged", "Median KGE (ungauged test)")]},
           "Median KGE by method", objects={"dataPoint": [fill_value("fact_ungauged", "method", k, v) for k, v in METH.items()], "labels": labels_on()}),
    visual("scatterChart", 430, 164, 420, 262, {"Category": [C("dim_catchment", "name")], "Series": [C("dim_catchment", "karst_class")],
           "X": [M("fact_ungauged", "KGE calibrated")], "Y": [M("fact_ungauged", "KGE random forest")]},
           "Calibrated (x) vs predicted-as-ungauged (y) KGE", objects={"dataPoint": kcls_fill()}),
    visual("clusteredBarChart", 860, 164, 400, 262, {"Category": [C("dim_catchment", "karst_class")], "Y": [M("fact_ungauged", "KGE lost when ungauged")]},
           "KGE lost when ungauged (random forest), by karst class", objects={"dataPoint": kcls_fill(), "labels": labels_on()}),
    visual("pivotTable", 20, 436, 1240, 270, {"Rows": [C("dim_catchment", "name")], "Columns": [C("fact_ungauged", "method")],
           "Values": [M("fact_ungauged", "Median KGE (ungauged test)")]}, "KGE by catchment and method"),
])

# 8 Karst parameters: deep teal
A = "#00606B"; PG = {"Karst-only": "#0E8BA0", "Soil / quickflow": "#D1495B"}
page("8 Karst parameters", "What the karst node learned", "Calibrated KARST-WSI parameters, scaled 0-1 within their search bounds.", A, [
    visual("slicer", 20, 74, 300, 80, {"Values": [C("dim_catchment", "karst_class")]}, "Karst class"),
    visual("card", 330, 74, 225, 80, {"Values": [M("fact_parameters", "Conduit fraction fc")]}, "Conduit fraction fc", card="#00798C"),
    visual("card", 565, 74, 225, 80, {"Values": [M("fact_parameters", "Exchange gamma")]}, "Exchange gamma", card="#D1495B"),
    visual("card", 800, 74, 225, 80, {"Values": [M("fact_parameters", "Matrix residence km")]}, "Matrix residence km (days)", card="#EDAE49"),
    visual("card", 1035, 74, 225, 80, {"Values": [M("fact_parameters", "Turlough threshold Cth")]}, "Turlough threshold Cth (mm)", card="#30638E"),
    visual("clusteredBarChart", 20, 164, 520, 542, {"Category": [C("fact_parameters", "parameter")], "Series": [C("fact_parameters", "param_group")],
           "Y": [M("fact_parameters", "Median normalised value")]}, "Median parameter value (0 = lower bound, 1 = upper)",
           objects={"dataPoint": [fill_value("fact_parameters", "param_group", k, v) for k, v in PG.items()], "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("scatterChart", 550, 164, 710, 262, {"Category": [C("dim_catchment", "name")], "Series": [C("dim_catchment", "karst_class")],
           "X": [M("dim_catchment", "Mean karst index")], "Y": [M("fact_parameters", "Conduit fraction fc")]},
           "Conduit fraction (y) vs mapped karst index (x)", objects={"dataPoint": kcls_fill()}),
    visual("clusteredColumnChart", 550, 436, 710, 270, {"Category": [C("dim_catchment", "name")], "Y": [M("fact_parameters", "Exchange gamma")]},
           "Inter-catchment groundwater exchange gamma (+ gains, - losses)", objects={"dataPoint": [fill_all("#D1495B")]}, sort=(M("fact_parameters", "Exchange gamma"), 2)),
])

# 9 Climate stress test: warm sequential
A = "#9D0208"; CLIM = {"Current": "#2F80ED", "Drier": "#F4A259", "Moderate 2050": "#E4572E", "Severe 2080": "#A4161A"}
NL = {"N-0%": "#ADB5BD", "N-15%": "#52B788", "N-30%": "#1B4332"}
page("9 Climate stress test", "Climate stress test", "The same portfolios run under four climate futures. Pick a catchment to zoom in.", A, [
    visual("slicer", 20, 74, 300, 80, {"Values": [C("fact_scenarios", "catchment")]}, "Catchment"),
    visual("card", 330, 74, 300, 80, {"Values": [M("fact_scenarios", "Supply, current climate")]}, "Supply reliability, current (%)", card="#118AB2"),
    visual("card", 640, 74, 300, 80, {"Values": [M("fact_scenarios", "Supply, severe 2080")]}, "Supply reliability, severe 2080 (%)", card="#D62828"),
    visual("card", 950, 74, 310, 80, {"Values": [M("fact_scenarios", "Flood change, severe vs current")]}, "Flood peak change, 2080 vs now", card="#9D0208"),
    visual("clusteredColumnChart", 20, 164, 400, 262, {"Category": [C("fact_scenarios", "climate")], "Y": [M("fact_scenarios", "Mean supply reliability")]},
           "Supply reliability by climate (%)", objects={"dataPoint": [fill_value("fact_scenarios", "climate", k, v) for k, v in CLIM.items()], "labels": labels_on()}),
    visual("lineChart", 430, 164, 420, 262, {"Category": [C("fact_scenarios", "climate")], "Series": [C("fact_scenarios", "nfm_label")], "Y": [M("fact_scenarios", "Mean flood peak")]},
           "Flood peak by climate: natural flood management on vs off", objects={"dataPoint": [fill_value("fact_scenarios", "nfm_label", "NFM on", "#2A9D8F"),
           fill_value("fact_scenarios", "nfm_label", "NFM off", "#9D0208")], "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("gauge", 860, 164, 400, 262, {"Y": [M("fact_scenarios", "Best robustness")]}, "Best portfolio robustness (all targets met)",
           objects={"axis": [{"properties": {"min": L("0D"), "max": L("1D")}}], "dataPoint": [{"properties": {"fill": COL("#06A77D")}}]}),
    visual("clusteredColumnChart", 20, 436, 620, 270, {"Category": [C("fact_scenarios", "climate")], "Series": [C("fact_scenarios", "n_label")], "Y": [M("fact_scenarios", "Meets nitrate")]},
           "Nitrate target met, by climate and nitrate cut", objects={"dataPoint": [fill_value("fact_scenarios", "n_label", k, v) for k, v in NL.items()],
           "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
    visual("clusteredColumnChart", 650, 436, 610, 270, {"Category": [C("fact_scenarios", "climate")],
           "Y": [M("fact_scenarios", "Meets flood"), M("fact_scenarios", "Meets supply"), M("fact_scenarios", "Meets nitrate")]},
           "Share of states meeting each target, by climate", objects={"dataPoint": [fill_measure("fact_scenarios.Meets flood", "#5A3FC0"),
           fill_measure("fact_scenarios.Meets supply", "#118AB2"), fill_measure("fact_scenarios.Meets nitrate", "#EF476F")],
           "legend": [{"properties": {"show": L("true"), "position": S("Top")}}]}),
])

report = {"config": json.dumps({"version": "5.43", "themeCollection": {}, "activeSectionIndex": 0,
                                "linguisticSchemaSyncVersion": 0, "objects": {}}),
          "layoutOptimization": 0, "resourcePackages": [], "sections": pages, "publicCustomVisuals": []}
open(f"{RP}/report.json", "w").write(json.dumps(report, indent=1))
open(f"{RP}/definition.pbir", "w").write(json.dumps({"version": "1.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}, "byConnection": None}}, indent=2))
open(f"{ROOT}/{NAME}.pbip", "w").write(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2))
theme = {"name": "KARST-WSI", "dataColors": ["#2E86AB", "#E4572E", "#76B041", "#D98E04", "#7B5CD6", "#2A9D8F", "#D1495B", "#0B6E99"],
         "background": "#FFFFFF", "foreground": "#1F2937", "tableAccent": "#1F3B73"}
open(f"{ROOT}/KARST-WSI_theme.json", "w").write(json.dumps(theme, indent=2))
nm = sum(len(v) for v in MEASURES.values())
print("pbip written:", sum(len(p["visualContainers"]) for p in pages), "visuals on", len(pages), "pages,", nm, "measures")
