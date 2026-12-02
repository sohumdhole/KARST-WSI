"""Step 4: split-sample calibration of the baseline (standard WSIMOD) and the
KARST-WSI model for all 51 IHRN catchments, plus benchmark comparison.

Objective: KGE on daily flow (mm/day) over the calibration period 1983-2002
(1981-82 warm-up). Validation 2003-2022. Optimiser: scipy differential evolution
(fixed seed). Benchmark: the published IHRN v2 GR4J/ANN modelled flows
(O'Connor et al., 2026) scored on the same validation days.
"""
import sys, json, time
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.optimize import differential_evolution
sys.path.insert(0, "src")
from karstwsi.models import run_baseline, run_karst, BASE_BOUNDS, KARST_BOUNDS, BASE_NAMES, KARST_NAMES
from karstwsi.metrics import kge, nse, log_nse, signatures
from karstwsi.data import load_flows, load_forcing, forcing_arrays, CAL, VAL

F = load_forcing(); OBS = load_flows("Observed"); BEN = load_flows("Modelled")
IDX = OBS.index
cal = (IDX >= CAL[0]) & (IDX <= CAL[1]); val = (IDX >= VAL[0]) & (IDX <= VAL[1])


def sim(kind, P, E, p):
    return run_karst(P, E, p)[0] if kind == "karst" else run_baseline(P, E, p)[0]


def calibrate(args):
    sid, kind = args
    P, E = forcing_arrays(F, sid)
    obs = OBS[sid].values
    bounds = KARST_BOUNDS if kind == "karst" else BASE_BOUNDS
    def obj(p):
        k = kge(sim(kind, P, E, p)[cal], obs[cal])
        return 1.0 - (k if np.isfinite(k) else -10)
    t = time.time()
    r = differential_evolution(obj, bounds, seed=42, maxiter=120, popsize=12, tol=1e-6, polish=False)
    q = sim(kind, P, E, r.x)
    out = dict(station=sid, model=kind, kge_cal=kge(q[cal], obs[cal]), kge_val=kge(q[val], obs[val]),
               nse_val=nse(q[val], obs[val]), lognse_val=log_nse(q[val], obs[val]), nfev=r.nfev,
               secs=round(time.time() - t, 1))
    names = KARST_NAMES if kind == "karst" else BASE_NAMES
    out.update({f"p_{n}": v for n, v in zip(names, r.x)})
    return out, q


def main():
    sids = list(OBS.columns)
    jobs = [(s, k) for s in sids for k in ("baseline", "karst")]
    with Pool(2) as pool:
        res = pool.map(calibrate, jobs)
    rows = [r for r, _ in res]
    simq = pd.DataFrame({(r["station"], r["model"]): q for r, q in res}, index=IDX)
    simq.columns = [f"{a}_{b}" for a, b in simq.columns]
    simq.to_parquet("data/processed/sim_calibrated.parquet")
    df = pd.DataFrame(rows)
    # benchmark on the same validation days
    bench = [dict(station=s, model="ihrn_benchmark", kge_val=kge(BEN[s].values[val], OBS[s].values[val]),
                  nse_val=nse(BEN[s].values[val], OBS[s].values[val]), lognse_val=log_nse(BEN[s].values[val], OBS[s].values[val]))
             for s in sids]
    df = pd.concat([df, pd.DataFrame(bench)], ignore_index=True)
    df.to_csv("results/tables/t04_calibration_scores.csv", index=False)
    pars = df[df.model == "karst"][["station"] + [c for c in df if c.startswith("p_")]].dropna(axis=1, how="all")
    pars.to_csv("results/tables/t05_karst_parameters.csv", index=False)
    df[df.model == "baseline"][["station"] + [f"p_{n}" for n in BASE_NAMES]].to_csv("results/tables/t06_baseline_parameters.csv", index=False)
    # signatures (validation period)
    sig = []
    for s in sids:
        o = OBS[s].values[val]
        for name, q in [("observed", o), ("baseline", simq[f"{s}_baseline"].values[val]),
                        ("karst", simq[f"{s}_karst"].values[val]), ("ihrn_benchmark", BEN[s].values[val])]:
            qq = np.where(np.isfinite(o), q, np.nan)  # same days as observed
            sig.append(dict(station=s, series=name, **signatures(qq)))
    pd.DataFrame(sig).to_csv("results/tables/t07_signatures_validation.csv", index=False)
    print(df.groupby("model")[["kge_cal", "kge_val", "nse_val", "lognse_val"]].median().round(3))


if __name__ == "__main__":
    main()
