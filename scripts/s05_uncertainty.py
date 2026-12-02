"""Step 5: sensitivity (Sobol, Morris) and uncertainty (GLUE) of the KARST-WSI model.

* Sobol total-order indices (Saltelli sampling, N=256 -> 6,656 runs/catchment) of
  calibration-period KGE to the 12 parameters.
* Morris elementary effects (r=40 trajectories) as an independent screening.
* "Right for the right reasons" test: the share of total-order sensitivity
  carried by the 8 karst-only parameters should rise with the karst index.
* GLUE: 5,000 Latin-hypercube samples; behavioural if KGE_cal >= best - 0.05;
  likelihood-weighted 5-95 % prediction bands on the validation period;
  coverage and width compared with the IHRN 2.5-97.5 % quantile flows.
"""
import sys
from multiprocessing import Pool
import numpy as np, pandas as pd
from scipy.stats import qmc, spearmanr
from SALib.sample import sobol as sobol_sample, morris as morris_sample
from SALib.analyze import sobol, morris as morris_analyze
sys.path.insert(0, "src")
from karstwsi.models import run_karst, KARST_BOUNDS, KARST_NAMES, KARST_ONLY
from karstwsi.metrics import kge
from karstwsi.data import load_flows, load_forcing, forcing_arrays, load_quantile, CAL, VAL, attributes

F = load_forcing(); OBS = load_flows("Observed")
LO, HI = load_quantile("2.5"), load_quantile("97.5")
IDX = OBS.index
cal = (IDX >= CAL[0]) & (IDX <= CAL[1]); val = (IDX >= VAL[0]) & (IDX <= VAL[1])
PROB = {"num_vars": len(KARST_NAMES), "names": KARST_NAMES, "bounds": [list(b) for b in KARST_BOUNDS]}


def kge_cal(P, E, p, obs):
    k = kge(run_karst(P, E, p)[0][cal], obs[cal])
    return k if np.isfinite(k) else -10.0


def wquant(x, w, q):
    o = np.argsort(x); x, w = x[o], w[o]
    c = np.cumsum(w); c /= c[-1]
    return np.interp(q, c, x)


def analyse(sid):
    P, E = forcing_arrays(F, sid); obs = OBS[sid].values
    # --- Sobol
    X = sobol_sample.sample(PROB, 256, calc_second_order=False, seed=1)
    Y = np.array([kge_cal(P, E, x, obs) for x in X])
    Y = np.maximum(Y, -1.0)  # cap pathological runs so variance reflects the plausible range
    S = sobol.analyze(PROB, Y, calc_second_order=False, seed=1)
    # --- Morris
    Xm = morris_sample.sample(PROB, 40, seed=2)
    Ym = np.maximum(np.array([kge_cal(P, E, x, obs) for x in Xm]), -1.0)
    M = morris_analyze.analyze(PROB, Xm, Ym, seed=2)
    # --- GLUE
    lh = qmc.LatinHypercube(d=len(KARST_NAMES), seed=3).random(5000)
    lo_b = np.array([b[0] for b in KARST_BOUNDS]); hi_b = np.array([b[1] for b in KARST_BOUNDS])
    G = lo_b + lh * (hi_b - lo_b)
    # add the calibrated optimum so the behavioural threshold is anchored to it
    best_p = pd.read_csv("results/tables/t05_karst_parameters.csv").set_index("station").loc[sid, [f"p_{n}" for n in KARST_NAMES]].values
    G = np.vstack([best_p, G])
    sims, ks = [], []
    for g in G:
        q = run_karst(P, E, g)[0]
        k = kge(q[cal], obs[cal]); k = k if np.isfinite(k) else -10
        ks.append(k); sims.append(q)
    ks = np.array(ks); kbest = ks.max()
    beh = ks >= kbest - 0.05
    w = (ks[beh] - (kbest - 0.05)) + 1e-6
    Qb = np.array(sims)[beh]
    qv = Qb[:, val]
    lo = np.array([wquant(qv[:, i], w, 0.05) for i in range(qv.shape[1])])
    hi = np.array([wquant(qv[:, i], w, 0.95) for i in range(qv.shape[1])])
    med = np.array([wquant(qv[:, i], w, 0.50) for i in range(qv.shape[1])])
    o = obs[val]; m = np.isfinite(o)
    cov = np.mean((o[m] >= lo[m]) & (o[m] <= hi[m])); width = np.mean((hi - lo)[m]) / np.mean(o[m])
    lo_i, hi_i = LO[sid].values[val], HI[sid].values[val]
    mi = m & np.isfinite(lo_i) & np.isfinite(hi_i)
    cov_i = np.mean((o[mi] >= lo_i[mi]) & (o[mi] <= hi_i[mi])); width_i = np.mean((hi_i - lo_i)[mi]) / np.mean(o[mi])
    order = np.argsort(-ks[beh])[:50]
    ens = pd.DataFrame(G[beh][order], columns=KARST_NAMES).assign(station=sid, kge_cal=ks[beh][order], weight=w[order])
    res = dict(station=sid, n_behavioural=int(beh.sum()), kge_best=kbest, glue_coverage=cov, glue_rel_width=width,
               ihrn_coverage=cov_i, ihrn_rel_width=width_i, glue_median_kge_val=kge(med, o))
    for i, n in enumerate(KARST_NAMES):
        res[f"ST_{n}"] = S["ST"][i]; res[f"S1_{n}"] = S["S1"][i]; res[f"mustar_{n}"] = M["mu_star"][i]
    band = pd.DataFrame({"lo": lo, "med": med, "hi": hi}, index=IDX[val])
    return res, ens, (sid, band)


def main():
    sids = list(OBS.columns)
    with Pool(2) as pool:
        out = pool.map(analyse, sids)
    res = pd.DataFrame([o[0] for o in out])
    att = attributes()[["station", "name", "karst_index"]]
    res = res.merge(att, on="station")
    st = res[[f"ST_{n}" for n in KARST_NAMES]].clip(lower=0)
    res["karst_share_ST"] = st[[f"ST_{n}" for n in KARST_ONLY]].sum(axis=1) / st.sum(axis=1)
    res.to_csv("results/tables/t08_sensitivity_uncertainty.csv", index=False)
    pd.concat([o[1] for o in out]).to_csv("results/tables/t09_glue_ensembles.csv", index=False)
    bands = pd.concat({sid: b for sid, b in (o[2] for o in out)}, axis=1)
    bands.columns = [f"{a}_{b}" for a, b in bands.columns]
    bands.to_parquet("data/processed/glue_bands_validation.parquet")
    rho, pval = spearmanr(res.karst_index, res.karst_share_ST)
    summary = dict(spearman_rho_karstshare_vs_index=rho, p_value=pval,
                   median_glue_coverage=res.glue_coverage.median(), median_ihrn_coverage=res.ihrn_coverage.median(),
                   median_glue_width=res.glue_rel_width.median(), median_ihrn_width=res.ihrn_rel_width.median())
    pd.Series(summary).to_csv("results/tables/t10_right_reasons_summary.csv")
    print(pd.Series(summary).round(3))


if __name__ == "__main__":
    main()
