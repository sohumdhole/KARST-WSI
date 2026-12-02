"""Step 2-4 figures: karst node schematic, baseline failure vs karst index,
before/after hydrographs, accuracy-gain map, signatures, benchmark scorecard,
water-balance check."""
import sys
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib.patches as mp
sys.path.insert(0, "src")
from karstwsi.plotstyle import plt, save, KARST, BASE, BENCH, OBS, TEXT2, SEQ_CMAP, DIV_CMAP
from karstwsi.models import run_karst, KARST_NAMES
from karstwsi.data import load_flows, load_forcing, forcing_arrays, VAL, CAL, attributes

sc = pd.read_csv("results/tables/t04_calibration_scores.csv")
att = attributes()
w = sc.pivot(index="station", columns="model", values="kge_val").reset_index().merge(att, on="station")
w["gain"] = w.karst - w.baseline
obs = load_flows("Observed"); sim = pd.read_parquet("data/processed/sim_calibrated.parquet"); sim.index = obs.index
ben = load_flows("Modelled")

# Fig 4: baseline performance vs karst index
fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.6))
ax = axs[0]
ax.scatter(w.karst_index, w.baseline, s=22, color=BASE, edgecolor="white", lw=0.6, label="Baseline WSIMOD")
ax.scatter(w.karst_index, w.karst, s=22, color=KARST, edgecolor="white", lw=0.6, label="KARST-WSI")
for _, r in w.iterrows():
    ax.plot([r.karst_index] * 2, [r.baseline, r.karst], color="#cccccc", lw=0.7, zorder=0)
ax.set_xlabel("Karst index"); ax.set_ylabel("Validation KGE (2003-2022)")
ax.set_title("Validation skill against karst index", loc="left"); ax.legend(loc="lower left")
ax = axs[1]
cols = [KARST if g > 0 else BASE for g in w.sort_values("gain").gain]
ax.barh(range(len(w)), w.sort_values("gain").gain, color=cols, height=0.75)
ax.set_yticks([]); ax.axvline(0, color="#999999", lw=0.8)
ax.set_xlabel("KGE gain, KARST-WSI minus baseline")
n_pos = (w.gain > 0).sum()
ax.set_title(f"Gain per catchment ({n_pos}/{len(w)} improved)", loc="left")
top = w.sort_values("gain").tail(3)
for i, (_, r) in enumerate(top.iterrows()):
    ax.annotate(r["name"].title(), (r.gain, len(w) - 3 + i), xytext=(4, (i - 1) * 7), textcoords="offset points",
                ha="left", va="center", fontsize=7, color=TEXT2)
ax.set_xlim(-0.05, 0.36)
save(fig, "fig04_baseline_vs_karst_by_index")

# Fig 5: water-balance check (KARST-WSI, Fergus)
P, E = forcing_arrays(load_forcing(), 27002)
par = pd.read_csv("results/tables/t05_karst_parameters.csv").set_index("station")
p = par.loc[27002, [f"p_{n}" for n in KARST_NAMES]].values
Q, Qq, Qc, Qm, IGF, ET, St = run_karst(P, E, p)
S0 = np.array([0.5 * p[0], 0, 5, 5, 50, 0]).sum()
resid = np.cumsum(P) - np.cumsum(ET) - np.cumsum(Q) - np.cumsum(IGF) - (St.sum(axis=1) - S0)
fig, ax = plt.subplots(figsize=(7, 2.6))
ax.plot(obs.index, resid, color=KARST, lw=1)
ax.set_ylabel("Cumulative residual (mm)"); ax.set_ylim(-1e-6, 1e-6)
ax.set_title(f"Water balance closes: P − ET − Q − IGF − ΔS over 42 years, max |residual| = {np.abs(resid).max():.1e} mm", loc="left")
save(fig, "fig05_water_balance_check")

# Fig 6: before/after hydrographs, karst catchments (validation winter)
ex = [(27002, "2015-09-01", "2016-08-31"), (26108, "2015-09-01", "2016-08-31")]
fig, axs = plt.subplots(2, 1, figsize=(9, 5.6), sharex=False)
for ax, (sid, a, b) in zip(axs, ex):
    sl = slice(a, b)
    ax.plot(obs.loc[sl].index, obs.loc[sl, sid], color=OBS, lw=1.6, label="Observed")
    ax.plot(sim.loc[sl].index, sim.loc[sl, f"{sid}_baseline"], color=BASE, lw=1.2, label="Baseline WSIMOD")
    ax.plot(sim.loc[sl].index, sim.loc[sl, f"{sid}_karst"], color=KARST, lw=1.2, label="KARST-WSI")
    r = w[w.station == sid].iloc[0]
    ax.set_title(f"{r['name'].title()} ({r.river.split('|')[0].title()}), karst index {r.karst_index:.2f}: validation KGE "
                 f"{r.baseline:.2f} → {r.karst:.2f}", loc="left")
    ax.set_ylabel("Flow (mm/day)")
axs[0].legend(loc="upper right", ncol=3)
fig.tight_layout()
save(fig, "fig06_hydrographs_karst_catchments")

# Fig 7: national map of KGE gain
cat = gpd.read_file("data/processed/catchments.gpkg").merge(w[["station", "gain"]], on="station")
subc_outline = gpd.read_file("data/processed/catchments.gpkg").dissolve()
fig, ax = plt.subplots(figsize=(5.6, 6.6))
import glob
outline = gpd.read_file(glob.glob("data/raw_local/epa_gsi/**/WFD_Catchments.shp", recursive=True)[0]).to_crs("EPSG:2157").dissolve()
outline.plot(ax=ax, color="#f3f3f3", edgecolor="#bdbdbd", lw=0.5)
cat.sort_values("ihrn_area_km2", ascending=False).plot(ax=ax, column="gain", cmap=DIV_CMAP.reversed(), vmin=-0.1, vmax=0.1,
                                                     edgecolor="white", lw=0.5)
sm = plt.cm.ScalarMappable(cmap=DIV_CMAP.reversed(), norm=plt.Normalize(-0.1, 0.1))
cb = fig.colorbar(sm, ax=ax, shrink=0.6); cb.set_label("Validation KGE gain (blue = KARST-WSI better)")
ax.set_axis_off(); ax.set_title("Where the karst module helps", loc="left")
save(fig, "fig07_gain_map")

# Fig 8: signatures (validation) observed vs simulated
sg = pd.read_csv("results/tables/t07_signatures_validation.csv")
piv = sg.pivot_table(index="station", columns="series", values=["BFI", "k_rec", "RB_flash"])
fig, axs = plt.subplots(1, 3, figsize=(11, 3.5))
for ax, (s, lab) in zip(axs, [("BFI", "Baseflow index"), ("k_rec", "Recession constant"), ("RB_flash", "Flashiness (R-B)")]):
    o = piv[(s, "observed")]
    for series, col, name in [("baseline", BASE, "Baseline WSIMOD"), ("karst", KARST, "KARST-WSI")]:
        m = piv[(s, series)]
        err = np.median(np.abs(m - o) / o) * 100
        ax.scatter(o, m, s=16, color=col, edgecolor="white", lw=0.5, label=f"{name} (median error {err:.0f}%)")
    lim = [min(o.min(), piv[(s, 'karst')].min()) * 0.95, max(o.max(), piv[(s, 'karst')].max()) * 1.05]
    ax.plot(lim, lim, color="#999999", lw=0.8); ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel(f"Observed {lab.lower()}"); ax.set_ylabel(f"Simulated"); ax.set_title(lab, loc="left")
    ax.legend(loc="upper left", fontsize=7)
save(fig, "fig08_signatures")

# Fig 9: scorecard vs IHRN benchmark
fig, ax = plt.subplots(figsize=(7.5, 3.4))
data = [w.baseline, w.karst, w.ihrn_benchmark]
names = ["Baseline WSIMOD\n(split-sample)", "KARST-WSI\n(split-sample)", "IHRN GR4J/ANN\n(fitted on full record)"]
bp = ax.boxplot(data, orientation="horizontal", widths=0.5, patch_artist=True, medianprops=dict(color="white", lw=1.5))
for patch, c in zip(bp["boxes"], [BASE, KARST, BENCH]):
    patch.set_facecolor(c); patch.set_edgecolor(c)
ax.set_yticklabels(names); ax.set_xlabel("Validation KGE, 2003-2022 (51 catchments)")
for i, d in enumerate(data):
    ax.text(d.median(), i + 1.32, f"median {d.median():.3f}", ha="center", fontsize=7, color=TEXT2)
ax.set_title("Scorecard against the published IHRN benchmark", loc="left")
save(fig, "fig09_benchmark_scorecard")
print("figures 4-9 written")
