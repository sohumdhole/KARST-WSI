"""Step 8 figures: scenario matrix, trade-offs, robustness, surrogate accuracy."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from karstwsi.plotstyle import plt, save, KARST, BASE, BENCH, OBS, TEXT2, SEQ_CMAP

df = pd.read_csv("results/tables/t17_scenario_runs.csv")
rank = pd.read_csv("results/tables/t19_option_ranking.csv", index_col=0)
order = list(rank.index)

# Fig 18: scenario matrix - share of states meeting all targets, option x climate
m = df.groupby(["option", "climate"]).meets_all.mean().unstack()[["Current", "Moderate 2050", "Drier", "Severe 2080"]].loc[order]
fig, ax = plt.subplots(figsize=(7.5, 5.2))
im = ax.imshow(m.values, cmap=SEQ_CMAP, vmin=0, vmax=0.6, aspect="auto")
ax.set_xticks(range(4)); ax.set_xticklabels(m.columns); ax.set_yticks(range(len(m))); ax.set_yticklabels(m.index, fontsize=7.5)
for i in range(m.shape[0]):
    for j in range(m.shape[1]):
        v = m.values[i, j]
        ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=7, color="white" if v > 0.35 else "#191919")
ax.grid(False)
ax.set_title("Scenario matrix: share of catchment x parameter states meeting all four targets", loc="left")
save(fig, "fig18_scenario_matrix")

# Fig 19: trade-off (parallel coordinates, catchment-averaged per option, current vs severe)
cols = ["flood_amax", "reliability", "nitrate", "farming"]
labs = ["Flood peak\n(mm/day, lower better)", "Supply reliability\n(% , higher better)", "Nitrate\n(mg/l N, lower better)", "Farming index\n(higher better)"]
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, clim in zip(axs, ["Current", "Severe 2080"]):
    g = df[df.climate == clim].groupby("option")[cols].mean()
    allg = df.groupby("option")[cols].mean()
    lo, hi = df.groupby(["climate", "option"])[cols].mean().min(), df.groupby(["climate", "option"])[cols].mean().max()
    norm = (g - lo) / (hi - lo)
    for c in ["flood_amax", "nitrate"]:
        norm[c] = 1 - norm[c]  # up = better on every axis
    for opt, r in norm.iterrows():
        best = opt == order[0]
        ax.plot(range(4), r.values, color=KARST if best else "#c8c8c8", lw=2.2 if best else 0.9, zorder=3 if best else 1)
    ax.set_xticks(range(4)); ax.set_xticklabels(labs, fontsize=7.5)
    ax.set_title(f"{clim} climate", loc="left")
axs[0].set_ylabel("Normalised performance (up = better)")
fig.suptitle(f"Trade-offs across the 12 portfolios (blue = most robust: {order[0]})", x=0.01, ha="left", fontweight="bold", y=1.02)
save(fig, "fig19_tradeoffs_parallel")

# Fig 20: robustness ranking with per-target pass rates
fig, ax = plt.subplots(figsize=(8, 4.6))
y = np.arange(len(rank))
ax.barh(y, rank.robustness, color=KARST, height=0.6, label="All four targets")
for k, (c, col) in enumerate([("meets_flood", BASE), ("meets_supply", BENCH), ("meets_nitrate", "#6a4ce2")]):
    ax.scatter(rank[c], y, color=col, s=18, zorder=3, label={"meets_flood": "Flood target", "meets_supply": "Supply target",
                                                               "meets_nitrate": "Nitrate target"}[c])
ax.set_yticks(y); ax.set_yticklabels(rank.index, fontsize=7.5); ax.invert_yaxis(); ax.set_xlim(0, 1)
ax.set_xlabel("Share of 400 states (10 catchments x 4 climates x 10 parameter sets) meeting the target")
ax.set_title("Robustness ranking of the 12 management portfolios", loc="left"); ax.legend(fontsize=7, loc="lower right")
save(fig, "fig20_robustness_ranking")

# Fig 21: surrogate accuracy on unseen catchments
sp = pd.read_csv("results/tables/t21b_surrogate_predictions.csv"); acc = pd.read_csv("results/tables/t21_surrogate_accuracy.csv", index_col=0)
fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
for ax, (c, lab) in zip(axs, [("flood_rel", "Flood peak (ratio to current)"), ("reliability", "Supply reliability (%)"), ("nitrate", "Nitrate (mg/l N)")]):
    ax.scatter(sp[c], sp[f"pred_{c}"], s=4, color=KARST, alpha=0.4)
    lim = [min(sp[c].min(), sp[f"pred_{c}"].min()), max(sp[c].max(), sp[f"pred_{c}"].max())]
    ax.plot(lim, lim, color="#999999", lw=0.8)
    ax.set_xlabel(f"Full model: {lab}"); ax.set_ylabel("Surrogate")
    ax.set_title(f"R² = {acc.loc[c, 'r2_unseen_catchments']:.2f} on held-out catchments", loc="left")
save(fig, "fig21_surrogate_accuracy")
print("figures 18-21 written")
