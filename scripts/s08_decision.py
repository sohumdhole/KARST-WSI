"""Step 8: decision layer - stakeholder objectives, scenarios, robustness, surrogate.

Ten catchments with both flow and nitrate models (the Step-7 set, incl. the karstic
Fergus and Moy). States of the world = 4 climate futures x 10 GLUE behavioural
parameter sets (parameter uncertainty). Management options = 12 portfolios:
  N    nitrogen-export reduction on farmland: 0 / 15 / 30 %          (DAFM, EPA)
  ABS  summer (May-Sep) abstraction: 2 % or 6 % of mean flow          (Uisce Eireann)
  NFM  karst natural flood management - turlough/wetland storage
       enhancement: spill threshold Cth x0.5 and drainage kt x2       (OPW)
Objectives (2003-2022 forcing with climate deltas applied):
  OPW   flood    mean annual maximum daily flow (mm/day)             minimise
  UE    supply   reliability: % of summer days on which the abstraction
                 can be taken while leaving the current-climate Q95 in river  maximise
  EPA   nitrate  mean flow-weighted TON (mg/l N)                      minimise
  DAFM  farming  production index = 100 - 50*N_reduction - 2*NFM      maximise
The farming index and the abstraction levels are transparent stated assumptions,
not estimates. Targets (satisficing): flood <= 105 % and supply reliability >= status quo - 5
points (status quo = no N reduction, 2 % abstraction, no NFM, current climate,
same parameter set); nitrate <= 2.6 mg/l N (EPA marine level, 11.5 mg/l NO3);
farming index >= 85. Robustness = share of the 40 states of the world in which an
option meets all four; maximum regret is reported per objective.
A small neural-network surrogate is trained on 3,000 extra runs with continuous
climate/lever values so the explorer can evaluate any setting in the browser.
"""
import sys, json
import numpy as np, pandas as pd
from itertools import product
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import GroupKFold
from sklearn.metrics import r2_score
sys.path.insert(0, "src")
from karstwsi.models import run_karst_nitrate, KARST_NAMES
from karstwsi.data import load_forcing, forcing_arrays, attributes, VAL

MATCH = {"BANDON": 20002, "BARROW": 14019, "BLACKWATER": 18002, "BOYNE": 7005, "DEEL": 24030,
         "FERGUS": 27002, "MOY": 34001, "NORE": 15011, "SLANEY": 12001, "SUIR": 16011}
CLIMATES = {"Current": (0.0, 0.0, 0.0), "Moderate 2050": (0.08, -0.12, 1.0),
            "Severe 2080": (0.15, -0.25, 2.5), "Drier": (-0.05, -0.15, 1.5)}  # winter P, summer P, dT
N_RED = [0.0, 0.15, 0.30]; ABS = [0.02, 0.06]; NFM = [0, 1]
TARGET_NO3 = 2.6     # mg/l N  (= 11.5 mg/l NO3, EPA level for good marine water quality)
REL_TOL = 5.0        # supply reliability no more than 5 points below status quo
TARGET_FARM = 85.0
FLOOD_TOL = 1.05     # flood index <= 105 % of status-quo option under current climate

F = load_forcing(); att = attributes().set_index("station")
ens = pd.read_csv("results/tables/t09_glue_ensembles.csv")
npar = pd.read_csv("results/tables/t12_nitrate_parameters.csv", index_col=0)["value"]
dates = F.index; val = (dates >= VAL[0]) & (dates <= VAL[1]); vd = dates[val]
month = vd.month.values; yidx = vd.year.values - vd.year.min()
winter = np.isin(month, [10, 11, 12, 1, 2, 3]); summer = np.isin(month, [5, 6, 7, 8, 9])
FIX = {}


def base_inputs(sid):
    if sid not in FIX:
        P, E = forcing_arrays(F, sid)
        from karstwsi.models import run_karst
        fa, fp = att.loc[sid, "frac_arable"], att.loc[sid, "frac_pasture"]
        FIX[sid] = (P, E, fa, fp)
    return FIX[sid]


def run_state(sid, p, dPw, dPs, dT, nfm):
    P, E, fa, fp = base_inputs(sid)
    P2 = P.copy(); E2 = E * (1 + 0.035 * dT)
    m = dates.month.values
    P2[np.isin(m, [10, 11, 12, 1, 2, 3])] *= 1 + dPw
    P2[np.isin(m, [5, 6, 7, 8, 9])] *= 1 + dPs
    pp = p.copy()
    if nfm:
        pp[KARST_NAMES.index("Cth")] *= 0.5
        pp[KARST_NAMES.index("kt")] *= 2.0
    from karstwsi.models import run_karst
    ET = run_karst(P, E, p)[5]
    R = (P.sum() - ET.sum()) / (len(P) / 365.25)  # current-climate recharge sets cin (fixed land use)
    cin = 100 * (npar.E_arable * fa + npar.E_pasture * fp + npar.E_background * (1 - fa - fp)) / R
    Q, Lq, Lc, Lm = run_karst_nitrate(P2, E2, pp, cin, npar.fq, npar.fdil, npar.kd)
    return Q[val], (Lq + Lc + Lm)[val]


def objectives(Q, L, n_red, abs_frac, nfm, q95_ref):
    amax = pd.Series(Q).groupby(yidx).max().mean()
    A = abs_frac * Q.mean()
    Qe = Q - np.where(summer, A, 0.0)
    rel = 100 * np.mean(Qe[summer] >= q95_ref)
    no3 = (L.sum() * (1 - n_red)) / Q.sum()
    farm = 100 - 50 * n_red - 2 * nfm
    return amax, rel, no3, farm, A * summer.mean() * 365.25  # supply mm/yr


def main():
    rows = []
    for name, sid in MATCH.items():
        e = ens[ens.station == sid].head(10)
        for k, (_, r) in enumerate(e.iterrows()):
            p = r[KARST_NAMES].values.astype(float)
            q_cur, _ = run_state(sid, p, 0, 0, 0, 0)
            q95_ref = np.percentile(q_cur, 5)
            for cname, (dPw, dPs, dT) in CLIMATES.items():
                for nfm in NFM:
                    Q, L = run_state(sid, p, dPw, dPs, dT, nfm)
                    for n_red, a in product(N_RED, ABS):
                        amax, rel, no3, farm, sup = objectives(Q, L, n_red, a, nfm, q95_ref)
                        rows.append(dict(catchment=name, station=sid, member=k, climate=cname, N_reduction=n_red,
                                         abstraction=a, NFM=nfm, flood_amax=amax, reliability=rel, nitrate=no3,
                                         farming=farm, supply_mm_yr=sup))
    df = pd.DataFrame(rows)
    df["option"] = df.apply(lambda r: f"N-{int(r.N_reduction*100)}% | Abs {int(r.abstraction*100)}% | NFM {'on' if r.NFM else 'off'}", axis=1)
    sq = df[(df.climate == "Current") & (df.N_reduction == 0) & (df.abstraction == 0.02) & (df.NFM == 0)]
    sq = sq.set_index(["station", "member"])[["flood_amax", "reliability"]].rename(columns={"flood_amax": "flood_ref", "reliability": "rel_ref"})
    df = df.join(sq, on=["station", "member"])
    df["meets_flood"] = df.flood_amax <= FLOOD_TOL * df.flood_ref
    df["meets_supply"] = df.reliability >= df.rel_ref - REL_TOL
    df["meets_nitrate"] = df.nitrate <= TARGET_NO3
    df["meets_farm"] = df.farming >= TARGET_FARM
    df["meets_all"] = df[["meets_flood", "meets_supply", "meets_nitrate", "meets_farm"]].all(axis=1)
    df.to_csv("results/tables/t17_scenario_runs.csv", index=False)
    # robustness per catchment x option
    rob = df.groupby(["catchment", "option"]).agg(robustness=("meets_all", "mean"), flood=("flood_amax", "mean"),
                                                   reliability=("reliability", "mean"), nitrate=("nitrate", "mean"),
                                                   farming=("farming", "mean"), supply=("supply_mm_yr", "mean")).reset_index()
    # regret: per state, distance from the best option on each objective (normalised by state range)
    reg = []
    for (c, cl, m), g in df.groupby(["catchment", "climate", "member"]):
        for obj, best in [("flood_amax", "min"), ("reliability", "max"), ("nitrate", "min"), ("farming", "max")]:
            v = g[obj]; rng = (v.max() - v.min()) or 1
            rg = (v - v.min()) / rng if best == "min" else (v.max() - v) / rng
            reg.append(pd.DataFrame({"catchment": c, "option": g.option, "objective": obj, "regret": rg}))
    reg = pd.concat(reg).groupby(["catchment", "option", "objective"]).regret.max().unstack().add_prefix("maxregret_").reset_index()
    rob = rob.merge(reg, on=["catchment", "option"])
    rob.to_csv("results/tables/t18_robustness.csv", index=False)
    nat = rob.groupby("option")[["robustness", "flood", "reliability", "nitrate", "farming"]].mean().sort_values("robustness", ascending=False)
    per = df.groupby("option")[["meets_flood", "meets_supply", "meets_nitrate", "meets_farm"]].mean()
    nat = nat.join(per)
    nat.to_csv("results/tables/t19_option_ranking.csv")
    print(nat.round(3).to_string())

    # ---- surrogate: continuous inputs -> objectives
    rng = np.random.default_rng(11); srows = []
    for name, sid in MATCH.items():
        e = ens[ens.station == sid].head(10)
        for _ in range(300):
            r = e.iloc[rng.integers(len(e))]; p = r[KARST_NAMES].values.astype(float)
            dPw, dPs, dT = rng.uniform(-0.1, 0.2), rng.uniform(-0.3, 0.05), rng.uniform(0, 3)
            nfm = rng.uniform(0, 1); n_red = rng.uniform(0, 0.4); a = rng.uniform(0, 0.08)
            pp = p.copy(); pp[KARST_NAMES.index("Cth")] *= 1 - 0.5 * nfm; pp[KARST_NAMES.index("kt")] *= 1 + 1.0 * nfm
            q_cur, _ = run_state(sid, p, 0, 0, 0, 0); q95 = np.percentile(q_cur, 5)
            Q, L = run_state(sid, pp, dPw, dPs, dT, 0)
            amax, rel, no3, farm, sup = objectives(Q, L, n_red, a, nfm, q95)
            srows.append(dict(station=sid, karst_index=att.loc[sid, "karst_index"], frac_arable=att.loc[sid, "frac_arable"],
                              frac_pasture=att.loc[sid, "frac_pasture"], P_mean=float(base_inputs(sid)[0].mean() * 365.25),
                              dPw=dPw, dPs=dPs, dT=dT, NFM=nfm, N_reduction=n_red, abstraction=a,
                              flood_rel=amax / np.percentile(q_cur, 99.9) if False else amax / pd.Series(q_cur).groupby(yidx).max().mean(),
                              reliability=rel, nitrate=no3))
    S = pd.DataFrame(srows); S.to_csv("results/tables/t20_surrogate_training.csv", index=False)
    Xc = ["karst_index", "frac_arable", "frac_pasture", "P_mean", "dPw", "dPs", "dT", "NFM", "N_reduction", "abstraction"]
    Yc = ["flood_rel", "reliability", "nitrate"]
    X = S[Xc].values; mu, sd = X.mean(0), X.std(0)
    Y = S[Yc].values; ymu, ysd = Y.mean(0), Y.std(0)
    Xs = (X - mu) / sd; Ys = (Y - ymu) / ysd
    pred = np.zeros_like(Ys)
    for tr, te in GroupKFold(n_splits=5).split(Xs, Ys, groups=S.station):  # hold out whole catchments
        m = MLPRegressor(hidden_layer_sizes=(32, 16), max_iter=3000, random_state=0, alpha=1e-3).fit(Xs[tr], Ys[tr])
        pred[te] = m.predict(Xs[te])
    pred_u = pred * ysd + ymu
    acc = {c: dict(r2_unseen_catchments=r2_score(Y[:, j], pred_u[:, j]),
                   mae=float(np.mean(np.abs(Y[:, j] - pred_u[:, j])))) for j, c in enumerate(Yc)}
    pd.DataFrame(acc).T.to_csv("results/tables/t21_surrogate_accuracy.csv")
    pd.DataFrame(np.c_[Y, pred_u], columns=[*Yc, *[f"pred_{c}" for c in Yc]]).assign(station=S.station).to_csv(
        "results/tables/t21b_surrogate_predictions.csv", index=False)
    final = MLPRegressor(hidden_layer_sizes=(32, 16), max_iter=3000, random_state=0, alpha=1e-3).fit(Xs, Ys)
    spec = dict(inputs=Xc, outputs=Yc, x_mean=mu.tolist(), x_std=sd.tolist(), y_mean=ymu.tolist(), y_std=ysd.tolist(),
                weights=[w.tolist() for w in final.coefs_], biases=[b.tolist() for b in final.intercepts_],
                activation="relu", accuracy=acc,
                catchments={name: dict(station=sid, karst_index=float(att.loc[sid, "karst_index"]),
                                       frac_arable=float(att.loc[sid, "frac_arable"]), frac_pasture=float(att.loc[sid, "frac_pasture"]),
                                       P_mean=float(base_inputs(sid)[0].mean() * 365.25)) for name, sid in MATCH.items()})
    json.dump(spec, open("explorer/surrogate.json", "w"))
    print(pd.DataFrame(acc).T.round(3))


if __name__ == "__main__":
    main()
