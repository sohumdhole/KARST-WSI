"""Gold tables for the Power BI report (powerbi/data/*.csv)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from karstwsi.data import load_flows, attributes
from karstwsi.models import KARST_NAMES
OUT = "powerbi/data/"

att = attributes(); dl = pd.read_csv("results/tables/t01_delineation_check.csv")
dim = att[["station", "name", "river", "basin", "karst_index", "ihrn_area_km2", "lat", "lon", "frac_karst_aquifer",
           "karst_landforms_per_km2", "frac_agri", "frac_arable", "frac_pasture", "frac_forest", "frac_peat",
           "traces_in", "traces_out", "traces_internal", "saar", "bfisoil"]].merge(dl[["station", "area_error_pct"]], on="station")
dim["name"] = dim["name"].str.title(); dim["river"] = dim["river"].str.split("|").str[0].str.title()
dim["karst_class"] = pd.cut(dim.karst_index, [-0.01, 0.05, 0.2, 1], labels=["Non-karst (<0.05)", "Some karst (0.05-0.2)", "Karst (>0.2)"]).astype(str)
dim.to_csv(OUT + "dim_catchment.csv", index=False)

sc = pd.read_csv("results/tables/t04_calibration_scores.csv")[["station", "model", "kge_cal", "kge_val", "nse_val", "lognse_val"]]
sc["model"] = sc.model.map({"baseline": "Baseline WSIMOD", "karst": "KARST-WSI", "ihrn_benchmark": "IHRN benchmark"})
sc.to_csv(OUT + "fact_scores.csv", index=False)

sg = pd.read_csv("results/tables/t07_signatures_validation.csv")
sg.to_csv(OUT + "fact_signatures.csv", index=False)

obs = load_flows("Observed"); sim = pd.read_parquet("data/processed/sim_calibrated.parquet"); sim.index = obs.index
rows = []
for s in obs.columns:
    m = pd.DataFrame({"obs": obs[s], "baseline": sim[f"{s}_baseline"], "karst": sim[f"{s}_karst"]}).resample("MS").mean()
    m["station"] = s; m["month"] = m.index.strftime("%Y-%m-%d"); rows.append(m)
fl = pd.concat(rows).reset_index(drop=True)
fl["period"] = np.where(fl.month < "1983-01-01", "Warm-up", np.where(fl.month < "2003-01-01", "Calibration", "Validation"))
fl.round(4).to_csv(OUT + "fact_flows_monthly.csv", index=False)

su = pd.read_csv("results/tables/t08_sensitivity_uncertainty.csv")
sens = su.melt(id_vars="station", value_vars=[f"ST_{n}" for n in KARST_NAMES], var_name="parameter", value_name="ST")
sens["parameter"] = sens.parameter.str[3:]
sens["param_group"] = np.where(sens.parameter.isin(["Smax", "beta", "phi", "kq"]), "Soil / quickflow", "Karst-only")
sens["ST"] = sens.ST.clip(lower=0)
sens.to_csv(OUT + "fact_sensitivity.csv", index=False)
su[["station", "n_behavioural", "glue_coverage", "ihrn_coverage", "glue_rel_width", "ihrn_rel_width", "glue_median_kge_val", "karst_share_ST"]].to_csv(OUT + "fact_uncertainty.csv", index=False)

nt = pd.read_csv("results/tables/t14_nitrate_timeseries.csv")
nt = nt[nt.year >= 1990]
nt["period"] = np.where(nt.year <= 2006, "Calibration", "Validation")
nt["catchment"] = nt.catchment.str.title()
nt.to_csv(OUT + "fact_nitrate.csv", index=False)

d = pd.read_csv("results/tables/t17_scenario_runs.csv")
for c in ["meets_flood", "meets_supply", "meets_nitrate", "meets_farm", "meets_all"]:
    d[c] = d[c].astype(int)
agg = d.groupby(["station", "catchment", "climate", "option", "N_reduction", "abstraction", "NFM"]).agg(
    flood_amax=("flood_amax", "mean"), reliability=("reliability", "mean"), nitrate=("nitrate", "mean"),
    farming=("farming", "mean"), meets_flood=("meets_flood", "mean"), meets_supply=("meets_supply", "mean"),
    meets_nitrate=("meets_nitrate", "mean"), meets_farm=("meets_farm", "mean"), meets_all=("meets_all", "mean")).reset_index()
agg["catchment"] = agg.catchment.str.title()
agg.round(4).to_csv(OUT + "fact_scenarios.csv", index=False)

# extra tables for pages 6-9
from karstwsi.models import KARST_BOUNDS
lc = dim.melt(id_vars="station", value_vars=["frac_arable", "frac_pasture", "frac_forest", "frac_peat"], var_name="land_class", value_name="fraction")
lc["land_class"] = lc.land_class.map({"frac_arable": "Arable", "frac_pasture": "Pasture", "frac_forest": "Forest", "frac_peat": "Peat"})
other = dim[["station"]].copy(); other["land_class"] = "Other"
other["fraction"] = (1 - dim[["frac_arable", "frac_pasture", "frac_forest", "frac_peat"]].sum(axis=1)).clip(lower=0)
pd.concat([lc, other]).round(4).to_csv(OUT + "fact_landcover.csv", index=False)

rg = pd.read_csv("results/tables/t11_regionalisation_loo.csv")
ug = rg.melt(id_vars="station", value_vars=["kge_calibrated", "kge_rf_regression", "kge_similarity_donors", "kge_nearest_donor"], var_name="method", value_name="kge")
ug["method"] = ug.method.map({"kge_calibrated": "1 Calibrated (gauged)", "kge_rf_regression": "2 Random forest", "kge_similarity_donors": "3 Similarity donors", "kge_nearest_donor": "4 Nearest donor"})
ug.round(4).to_csv(OUT + "fact_ungauged.csv", index=False)

kp = pd.read_csv("results/tables/t05_karst_parameters.csv")
pr = kp.melt(id_vars="station", var_name="parameter", value_name="value"); pr["parameter"] = pr.parameter.str[2:]
lo = dict(zip(KARST_NAMES, [b[0] for b in KARST_BOUNDS])); hi = dict(zip(KARST_NAMES, [b[1] for b in KARST_BOUNDS]))
pr["value_norm"] = (pr.value - pr.parameter.map(lo)) / (pr.parameter.map(hi) - pr.parameter.map(lo))
pr["param_group"] = np.where(pr.parameter.isin(["Smax", "beta", "phi", "kq"]), "Soil / quickflow", "Karst-only")
pr.round(5).to_csv(OUT + "fact_parameters.csv", index=False)

sc2 = pd.read_csv(OUT + "fact_scenarios.csv")
sc2["nfm_label"] = np.where(sc2.NFM == 1, "NFM on", "NFM off")
sc2["n_label"] = "N-" + (sc2.N_reduction * 100).round().astype(int).astype(str) + "%"
sc2.to_csv(OUT + "fact_scenarios.csv", index=False)
for f in ["dim_catchment", "fact_scores", "fact_signatures", "fact_flows_monthly", "fact_sensitivity", "fact_uncertainty", "fact_nitrate", "fact_scenarios", "fact_landcover", "fact_ungauged", "fact_parameters"]:
    x = pd.read_csv(OUT + f + ".csv"); print(f, x.shape)
