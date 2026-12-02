"""Step 7: nitrate (total oxidised nitrogen, TON) through the karst pathways.

Observations: EPA Load Reduction Indicator (2025) annual flow-weighted mean TON
concentrations, 1990-2024, for river monitoring stations near the mouths of 20
catchments. Ten have an IHRN gauge covering >= 49 % of the EPA catchment; for
those the calibrated KARST-WSI flow model at the gauge is reused unchanged and
only the nitrate parameters are fitted.

Nitrogen input uses export coefficients (kg N/ha/yr) for arable land, pasture
and all other land (CORINE 2024 fractions). The leached mass is diluted by the
catchment's own effective rainfall R (mm/yr, P - ET from the calibrated model):
    cin (mg/l) = 100 * (E_ar*f_arable + E_ps*f_pasture + E_bg*f_other) / R
Global parameters shared by all ten catchments: E_ar, E_ps, E_bg, fq (quickflow
concentration factor), fdil (soil-zone attenuation) and kd (matrix attenuation,
1/day). An earlier version that used total agricultural fraction as a
concentration over-predicted the wet, extensively grazed western catchments
(Fergus, Moy) by ~190 % and was replaced. Calibration 1990-2006, validation 2007-2022, plus leave-one-catchment-out.
"""
import sys
import numpy as np, pandas as pd
from scipy.optimize import differential_evolution
sys.path.insert(0, "src")
from karstwsi.models import run_karst_nitrate, KARST_NAMES
from karstwsi.data import load_forcing, forcing_arrays, attributes

MATCH = {"BANDON": 20002, "BARROW": 14019, "BLACKWATER": 18002, "BOYNE": 7005, "DEEL": 24030,
         "FERGUS": 27002, "MOY": 34001, "NORE": 15011, "SLANEY": 12001, "SUIR": 16011}
LRI = "data/raw_local/epa_wq/LoadReductionIndicator_DataAndResults_2025.xlsx"
F = load_forcing(); att = attributes().set_index("station")
par = pd.read_csv("results/tables/t05_karst_parameters.csv").set_index("station")
dates = F.index
years = dates.year.values
fw = pd.read_excel(LRI, sheet_name="TON_Table1_FWMC").set_index("Catchment")
obs = {sid: pd.Series({int(c[1:]): fw.loc[name, c] for c in fw.columns if c.startswith("Y")}).loc[1990:2022]
       for name, sid in MATCH.items()}
BOUNDS = [(0.0, 120.0), (0.0, 60.0), (0.0, 15.0), (0.0, 1.5), (0.1, 1.0), (0.0, 0.01)]
NAMES = ["E_arable", "E_pasture", "E_background", "fq", "fdil", "kd"]


YR0 = years.min()
YIDX = years - YR0
NY = YIDX.max() + 1
CACHE = {}


def _inputs(sid):
    if sid not in CACHE:
        P, E = forcing_arrays(F, sid)
        p = par.loc[sid, [f"p_{n}" for n in KARST_NAMES]].values.astype(float)
        from karstwsi.models import run_karst
        ET = run_karst(P, E, p)[5]
        R = (P.sum() - ET.sum()) / (len(P) / 365.25)
        fa, fp = float(att.loc[sid, "frac_arable"]), float(att.loc[sid, "frac_pasture"])
        CACHE[sid] = (P, E, p, (fa, fp, max(1 - fa - fp, 0.0), R))
    return CACHE[sid]


def annual(sid, th):
    e_ar, e_ps, e_bg, fq, fdil, kd = th
    P, E, p, (fa, fp, fo, R) = _inputs(sid)
    cin = 100.0 * (e_ar * fa + e_ps * fp + e_bg * fo) / R
    Q, Lq, Lc, Lm = run_karst_nitrate(P, E, p, cin, fq, fdil, kd)
    q = np.bincount(YIDX, Q, NY); lq = np.bincount(YIDX, Lq, NY); lc = np.bincount(YIDX, Lc, NY); lm = np.bincount(YIDX, Lm, NY)
    return q, lq, lc, lm


def simulate(sid, th):
    q, lq, lc, lm = annual(sid, th)
    df = pd.DataFrame({"Q": q, "Lq": lq, "Lc": lc, "Lm": lm}, index=np.arange(YR0, YR0 + NY))
    df["fwmc"] = (df.Lq + df.Lc + df.Lm) / df.Q
    return df


OBS_ARR = {}


def loss(th, sids, y0, y1):
    err = []
    for s in sids:
        key = (s, y0, y1)
        if key not in OBS_ARR:
            o = obs[s].loc[y0:y1].dropna()
            OBS_ARR[key] = (o.index.values - YR0, np.log(o.values + 0.1))
        yi, lo = OBS_ARR[key]
        q, lq, lc, lm = annual(s, th)
        f = (lq + lc + lm) / q
        err.append(np.log(f[yi] + 0.1) - lo)
    e = np.concatenate(err)
    return float(np.mean(e ** 2))


def main():
    sids = list(MATCH.values())
    r = differential_evolution(loss, BOUNDS, args=(sids, 1990, 2006), seed=5, maxiter=60, popsize=12, polish=True)
    th = r.x
    rows, ts = [], []
    for name, s in MATCH.items():
        sim = simulate(s, th)
        o = obs[s]
        for per, (a, b) in {"cal": (1990, 2006), "val": (2007, 2022)}.items():
            oo = o.loc[a:b]; ss = sim.fwmc.loc[oo.index]
            rows.append(dict(catchment=name, station=s, period=per, r=np.corrcoef(ss, oo)[0, 1],
                             bias_pct=100 * (ss.mean() - oo.mean()) / oo.mean(),
                             mae=np.mean(np.abs(ss - oo)), obs_mean=oo.mean(), sim_mean=ss.mean()))
        tot = sim[["Lq", "Lc", "Lm"]].sum()
        ts.append(pd.DataFrame({"catchment": name, "station": s, "year": sim.index, "sim_fwmc": sim.fwmc.values,
                                "obs_fwmc": o.reindex(sim.index).values,
                                "share_quick": sim.Lq / (sim.Lq + sim.Lc + sim.Lm),
                                "share_conduit": sim.Lc / (sim.Lq + sim.Lc + sim.Lm),
                                "share_matrix": sim.Lm / (sim.Lq + sim.Lc + sim.Lm)}))
    perf = pd.DataFrame(rows)
    # leave-one-catchment-out: refit on 9, predict the 10th over all years
    loo = []
    for name, s in MATCH.items():
        others = [x for x in sids if x != s]
        rr = differential_evolution(loss, BOUNDS, args=(others, 1990, 2006), seed=5, maxiter=30, popsize=12, polish=False)
        sim = simulate(s, rr.x).fwmc; o = obs[s]
        loo.append(dict(catchment=name, station=s, loo_bias_pct=100 * (sim.loc[o.index].mean() - o.mean()) / o.mean(),
                        loo_r=np.corrcoef(sim.loc[o.index], o)[0, 1]))
    perf = perf.merge(pd.DataFrame(loo), on=["catchment", "station"])
    perf.to_csv("results/tables/t13_nitrate_performance.csv", index=False)
    pd.concat(ts).to_csv("results/tables/t14_nitrate_timeseries.csv", index=False)
    pd.Series(dict(zip(NAMES, th)), name="value").to_csv("results/tables/t12_nitrate_parameters.csv")
    print(pd.Series(dict(zip(NAMES, th))).round(4))
    print(perf.groupby("period")[["r", "bias_pct", "mae"]].median().round(3))
    print(perf[perf.period == "val"][["catchment", "r", "bias_pct", "loo_bias_pct"]].round(2).to_string())


if __name__ == "__main__":
    main()
