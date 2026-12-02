"""Step 6: take the karst module to ungauged catchments.

Two regionalisation methods, both tested by leave-one-catchment-out (LOO) on the
51 gauges and scored by validation KGE (2003-2022) of the flows they produce:
  A. Parameter regression: a random forest predicts each of the 12 parameters
     from nationally available attributes (log-scaled where positive).
  B. Attribute-similarity donors: the flows of the 3 most similar gauged
     catchments' calibrated parameter sets are averaged (standardised attribute
     distance).
Only attributes that exist for every WFD sub-catchment are used, so the fitted
method can be applied nationally. The national map shows method A's predicted
key karst parameters for all 583 sub-catchments.
"""
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor
sys.path.insert(0, "src")
from karstwsi.models import run_karst, KARST_NAMES, KARST_BOUNDS
from karstwsi.metrics import kge
from karstwsi.data import load_flows, load_forcing, forcing_arrays, VAL, attributes

X_COLS = ["karst_index", "frac_karst_aquifer", "karst_landforms_per_km2", "frac_vuln_X", "recharge_mm_yr",
          "recharge_coef_pct", "frac_recharge_capped", "frac_agri", "frac_forest", "frac_peat", "frac_urban", "area_km2"]
LOG = {"Smax", "kq", "ke", "kc", "km", "Cth", "kt"}


def tf(name, v):
    return np.log(v) if name in LOG else v


def itf(name, v):
    lo, hi = KARST_BOUNDS[KARST_NAMES.index(name)]
    return float(np.clip(np.exp(v) if name in LOG else v, lo, hi))


def fit_predict(Xtr, Ptr, Xte):
    out = []
    for j, n in enumerate(KARST_NAMES):
        rf = RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=0)
        rf.fit(Xtr, [tf(n, v) for v in Ptr[:, j]])
        out.append([itf(n, v) for v in rf.predict(Xte)])
    return np.array(out).T


def main():
    att = attributes().set_index("station")
    par = pd.read_csv("results/tables/t05_karst_parameters.csv").set_index("station")[[f"p_{n}" for n in KARST_NAMES]]
    sids = list(par.index)
    X = att.loc[sids, X_COLS].fillna(0).values
    Xs = (X - X.mean(0)) / X.std(0)
    Pm = par.loc[sids].values
    F = load_forcing(); OBS = load_flows("Observed")
    val = (OBS.index >= VAL[0]) & (OBS.index <= VAL[1])
    rows, preds = [], []
    for i, s in enumerate(sids):
        tr = [k for k in range(len(sids)) if k != i]
        pa = fit_predict(X[tr], Pm[tr], X[[i]])[0]
        P, E = forcing_arrays(F, s); o = OBS[s].values
        qa = run_karst(P, E, pa)[0]
        d = np.sqrt(((Xs[tr] - Xs[i]) ** 2).sum(1)); donors = [tr[k] for k in np.argsort(d)[:3]]
        qb = np.mean([run_karst(P, E, Pm[k])[0] for k in donors], axis=0)
        # spatial-proximity donor for reference
        xy = att.loc[sids, ["easting", "northing"]].values
        dn = np.hypot(*(xy[tr] - xy[i]).T); near = tr[int(np.argmin(dn))]
        qc = run_karst(P, E, Pm[near])[0]
        rows.append(dict(station=s, kge_calibrated=kge(run_karst(P, E, Pm[i])[0][val], o[val]),
                         kge_rf_regression=kge(qa[val], o[val]), kge_similarity_donors=kge(qb[val], o[val]),
                         kge_nearest_donor=kge(qc[val], o[val]), donors=";".join(str(sids[k]) for k in donors)))
        preds.append(dict(station=s, **{f"pred_{n}": v for n, v in zip(KARST_NAMES, pa)},
                          **{f"cal_{n}": v for n, v in zip(KARST_NAMES, Pm[i])}))
    res = pd.DataFrame(rows).merge(att[["name", "karst_index"]].reset_index(), on="station")
    res.to_csv("results/tables/t11_regionalisation_loo.csv", index=False)
    pd.DataFrame(preds).to_csv("results/tables/t11b_regionalised_parameters_loo.csv", index=False)
    print(res[["kge_calibrated", "kge_rf_regression", "kge_similarity_donors", "kge_nearest_donor"]].median().round(3))
    # national application: all 583 WFD sub-catchments
    sub = pd.read_csv("data/processed/subcatchment_attributes.csv")
    Xn = sub[X_COLS].fillna(0).values
    pn = fit_predict(X, Pm, Xn)
    out = sub[["subcatchment", "karst_index"]].copy()
    for j, n in enumerate(KARST_NAMES):
        out[n] = pn[:, j]
    out.to_csv("results/tables/t15_national_karst_parameters.csv", index=False)
    # skill of parameter prediction (LOO), per parameter
    pr = pd.DataFrame(preds)
    sk = {n: pd.Series(pr[f"pred_{n}"]).corr(pr[f"cal_{n}"], method="spearman") for n in KARST_NAMES}
    pd.Series(sk, name="spearman_pred_vs_cal").to_csv("results/tables/t16_parameter_predictability.csv")
    print(pd.Series(sk).round(2))


if __name__ == "__main__":
    main()
