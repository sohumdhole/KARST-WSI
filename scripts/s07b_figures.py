"""Figures for Steps 5-7: sensitivity, uncertainty, regionalisation, nitrate."""
import sys, glob
import numpy as np, pandas as pd, geopandas as gpd
sys.path.insert(0, "src")
from karstwsi.plotstyle import plt, save, KARST, BASE, BENCH, OBS, TEXT2, SEQ_CMAP
from karstwsi.models import KARST_NAMES, KARST_ONLY, KARST_BOUNDS
from karstwsi.data import load_flows, load_quantile, VAL, attributes

att = attributes()
su = pd.read_csv("results/tables/t08_sensitivity_uncertainty.csv").sort_values("karst_index")
LABEL = {"Smax": "Smax soil", "beta": "β soil", "phi": "φ quick split", "kq": "kq quick", "ke": "ke epikarst",
         "fc": "fc conduit frac.", "kc": "kc conduit", "km": "km matrix", "alpha": "α exchange",
         "Cth": "Cth turlough thr.", "kt": "kt turlough", "gamma": "γ inter-catchment"}

# Fig 10: Sobol total-order heatmap
st = su[[f"ST_{n}" for n in KARST_NAMES]].clip(0, 1).values
fig, ax = plt.subplots(figsize=(8, 9))
im = ax.imshow(st, aspect="auto", cmap=SEQ_CMAP, vmin=0, vmax=0.8)
ax.set_xticks(range(len(KARST_NAMES))); ax.set_xticklabels([LABEL[n] for n in KARST_NAMES], rotation=50, ha="right")
ax.set_yticks(range(len(su))); ax.set_yticklabels([f"{n.title()}  ({k:.2f})" for n, k in zip(su.name, su.karst_index)], fontsize=6.5)
ax.axvline(3.5, color="white", lw=2)
ax.grid(False)
ax.set_title("Sobol total-order sensitivity of calibration KGE\nrows sorted by karst index (bottom = most karstic); right of the white line = karst-only parameters", loc="left")
cb = fig.colorbar(im, ax=ax, shrink=0.5); cb.set_label("Total-order index S_T")
save(fig, "fig10_sobol_heatmap")

# Fig 11: right for the right reasons
from scipy.stats import spearmanr
rho, p = spearmanr(su.karst_index, su.karst_share_ST)
fig, ax = plt.subplots(figsize=(5.6, 3.8))
ax.scatter(su.karst_index, su.karst_share_ST, s=22, color=KARST, edgecolor="white", lw=0.6)
z = np.polyfit(su.karst_index, su.karst_share_ST, 1); xs = np.linspace(0, su.karst_index.max(), 10)
ax.plot(xs, np.polyval(z, xs), color="#999999", lw=1, ls="--")
ax.set_xlabel("Karst index"); ax.set_ylabel("Share of total sensitivity\ncarried by karst-only parameters")
ax.set_title(f"Do karst parameters matter where karst is? Spearman ρ = {rho:.2f} (p = {p:.2f})", loc="left")
save(fig, "fig11_right_for_right_reasons")

# Fig 12: GLUE prediction bands vs IHRN bands (Fergus, one validation year)
bands = pd.read_parquet("data/processed/glue_bands_validation.parquet")
obs = load_flows("Observed"); lo = load_quantile("2.5"); hi = load_quantile("97.5")
sid = 27002; sl = slice("2015-09-01", "2016-08-31")
fig, ax = plt.subplots(figsize=(9, 3.4))
b = bands.loc[sl]
ax.fill_between(b.index, b[f"{sid}_lo"], b[f"{sid}_hi"], color=KARST, alpha=0.25, lw=0, label="KARST-WSI GLUE 5-95 %")
ax.plot(b.index, b[f"{sid}_med"], color=KARST, lw=1.1, label="KARST-WSI GLUE median")
ax.plot(lo.loc[sl].index, lo.loc[sl, sid], color=BENCH, lw=0.8, ls="--", label="IHRN 2.5 / 97.5 % quantiles")
ax.plot(hi.loc[sl].index, hi.loc[sl, sid], color=BENCH, lw=0.8, ls="--")
ax.plot(obs.loc[sl].index, obs.loc[sl, sid], color=OBS, lw=1.3, label="Observed")
r = su[su.station == sid].iloc[0]
ax.set_title(f"Fergus at Ballycorey: GLUE band covers {r.glue_coverage:.0%} of validation days "
             f"(IHRN band {r.ihrn_coverage:.0%})", loc="left")
ax.set_ylabel("Flow (mm/day)"); ax.legend(ncol=2, fontsize=7, loc="upper right")
save(fig, "fig12_prediction_bands")

# Fig 13: posterior (behavioural) distributions of karst parameters, Fergus vs non-karst Slaney
ens = pd.read_csv("results/tables/t09_glue_ensembles.csv")
fig, axs = plt.subplots(2, 4, figsize=(11, 4.6))
for ax, n in zip(axs.ravel(), KARST_ONLY):
    lo_b, hi_b = KARST_BOUNDS[KARST_NAMES.index(n)]
    bins = np.linspace(lo_b, hi_b, 16)
    for s, col, lab in [(27002, KARST, "Fergus (karst 0.48)"), (12001, BASE, "Slaney (karst 0.00)")]:
        e = ens[ens.station == s]
        ax.hist(e[n], bins=bins, weights=e.weight / e.weight.sum(), color=col, alpha=0.55, label=lab)
    ax.set_title(LABEL[n], loc="left", fontsize=9); ax.set_yticks([])
axs[0, 0].legend(fontsize=7)
fig.suptitle("Behavioural (GLUE) parameter distributions; flat = not identifiable from flow alone", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
save(fig, "fig13_posterior_karst_parameters")

# Fig 14: regionalisation skill
rg = pd.read_csv("results/tables/t11_regionalisation_loo.csv")
fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
ax = axs[0]
cols = [("kge_calibrated", "Calibrated (gauged)", KARST), ("kge_rf_regression", "Parameter regression (ungauged)", BENCH),
        ("kge_similarity_donors", "Similarity donors (ungauged)", BASE), ("kge_nearest_donor", "Nearest donor (ungauged)", "#999999")]
bp = ax.boxplot([rg[c].clip(lower=0) for c, _, _ in cols], orientation="horizontal", widths=0.5, patch_artist=True,
                medianprops=dict(color="white", lw=1.5))
for patch, (_, _, c) in zip(bp["boxes"], cols):
    patch.set_facecolor(c); patch.set_edgecolor(c)
ax.set_yticklabels([l for _, l, _ in cols]); ax.set_xlabel("Validation KGE, leave-one-catchment-out")
ax.set_title("Skill in catchments the model has not seen", loc="left")
pr = pd.read_csv("results/tables/t11b_regionalised_parameters_loo.csv")
ax = axs[1]
for n, col in [("Smax", KARST), ("Cth", BASE), ("kc", BENCH)]:
    ax.scatter(np.log10(pr[f"cal_{n}"]), np.log10(pr[f"pred_{n}"]), s=16, color=col, edgecolor="white", lw=0.5,
               label=f"{LABEL[n]} (ρ = {pr[f'cal_{n}'].corr(pr[f'pred_{n}'], method='spearman'):.2f})")
lim = ax.get_xlim(); ax.plot(lim, lim, color="#999999", lw=0.8)
ax.set_xlabel("log10 calibrated value"); ax.set_ylabel("log10 predicted from GSI/CORINE attributes")
ax.set_title("Predictable parameters (leave-one-out)", loc="left"); ax.legend(fontsize=7)
save(fig, "fig14_regionalisation")

# Fig 15: national maps of predicted karst parameters
subc = gpd.read_file(glob.glob("data/raw_local/epa_gsi/**/WFD_Subcatchments.shp", recursive=True)[0]).to_crs("EPSG:2157")
nat = pd.read_csv("results/tables/t15_national_karst_parameters.csv")
subc = subc.merge(nat, left_on="Subcatchme", right_on="subcatchment")
fig, axs = plt.subplots(1, 2, figsize=(10, 6))
for ax, (n, lab) in zip(axs, [("Cth", "Turlough spill threshold Cth (mm)\nlower = floods into storage sooner"),
                              ("kc", "Conduit residence time kc (days)\nlower = faster karst conduit flow")]):
    subc.plot(column=n, cmap=SEQ_CMAP.reversed(), ax=ax, linewidth=0.05, edgecolor="white", legend=True,
              legend_kwds={"shrink": 0.55})
    ax.set_title(lab, loc="left"); ax.set_axis_off()
fig.text(0.01, 0.02, "Predicted for all 583 WFD sub-catchments from GSI karst/aquifer/recharge and CORINE attributes (random forest, n = 51 gauges).\n"
         "Contains Irish Public Sector Data (GSI; EPA) licensed under CC BY 4.0.", fontsize=6.5, color=TEXT2)
save(fig, "fig15_national_parameter_maps")

# Fig 16: nitrate observed vs simulated
ts = pd.read_csv("results/tables/t14_nitrate_timeseries.csv")
fig, axs = plt.subplots(2, 5, figsize=(12, 4.8), sharex=True)
for ax, (c, d) in zip(axs.ravel(), ts.groupby("catchment")):
    ax.plot(d.year, d.obs_fwmc, color=OBS, marker="o", ms=2.5, lw=1, label="Observed (EPA)")
    ax.plot(d.year, d.sim_fwmc, color=KARST, lw=1.4, label="KARST-WSI")
    ax.axvspan(2006.5, 2022.5, color="#f3f3f3", zorder=0)
    ax.set_title(c.title(), loc="left", fontsize=9); ax.set_ylim(0, max(d.obs_fwmc.max(), d.sim_fwmc.max()) * 1.15)
axs[0, 0].legend(fontsize=6.5, loc="lower left")
for ax in axs[:, 0]: ax.set_ylabel("TON (mg/l N)")
fig.suptitle("Annual flow-weighted nitrate (TON): calibration 1990-2006, validation shaded", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
save(fig, "fig16_nitrate_timeseries")

# Fig 17: load by pathway
sh = ts.groupby("catchment")[["share_quick", "share_conduit", "share_matrix"]].mean()
sh = sh.join(att.set_index("station").karst_index.rename("k"), how="left") if False else sh
order = sh.sort_values("share_conduit").index
fig, ax = plt.subplots(figsize=(7.5, 3.8))
left = np.zeros(len(order))
for col, c, lab in [("share_quick", BASE, "Quickflow (surface / drains)"), ("share_conduit", KARST, "Karst conduits (fast)"),
                    ("share_matrix", BENCH, "Matrix groundwater (slow)")]:
    v = sh.loc[order, col].values
    ax.barh(range(len(order)), v, left=left, color=c, height=0.7, edgecolor="white", lw=1, label=lab)
    left += v
ax.set_yticks(range(len(order))); ax.set_yticklabels([o.title() for o in order]); ax.set_xlim(0, 1)
ax.set_xlabel("Share of simulated nitrate load, 1990-2022"); ax.legend(ncol=3, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 1.17))
fig.text(0.01, -0.06, "Caveat: pathways are model stores, not observations. In non-karst catchments the 'conduit' store behaves as generic fast groundwater;\n"
         "conduit vs matrix routing is not identifiable from flow and annual nitrate alone (see GLUE posteriors, fig 13).", fontsize=7, color=TEXT2)
save(fig, "fig17_nitrate_pathways")
print("figures 10-17 written")
