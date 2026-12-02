"""Overview diagram (pipeline + karst node schematic) and one-page figure summary."""
import sys
import numpy as np, pandas as pd
import matplotlib.patches as mp
from matplotlib.image import imread
sys.path.insert(0, "src")
from karstwsi.plotstyle import plt, save, KARST, BASE, BENCH, TEXT2

# Fig 23: pipeline overview
fig, ax = plt.subplots(figsize=(12, 3.6)); ax.set_axis_off(); ax.set_xlim(0, 12); ax.set_ylim(0, 3.6)
steps = [("1 Data", "IHRN flows,\n51 gauges\nMet Éireann,\n272 stations\nGSI karst,\naquifers,\nrecharge\nEPA, CORINE"),
         ("2 Baseline", "Standard\nWSIMOD:\nsoil +\nresidence-\ntime tank"),
         ("3 Karst node", "Epikarst,\nconduit,\nmatrix,\nturlough,\ninter-\ncatchment\nexchange"),
         ("4 Calibrate", "Split-sample\n1983-2002 /\n2003-2022\nvs IHRN\nbenchmark"),
         ("5 Uncertainty", "Sobol,\nMorris,\nGLUE;\n'right for\nthe right\nreasons'"),
         ("6 Scale up", "Ungauged\nprediction,\n583 sub-\ncatchments"),
         ("7 Nitrate", "Karst\npathways vs\nEPA\nindicators"),
         ("8 Decisions", "OPW, UE,\nEPA, DAFM\nrobustness,\nsurrogate,\nlive\nexplorer")]
w = 1.35
for i, (t, d) in enumerate(steps):
    x = 0.1 + i * 1.48
    col = KARST if i == 2 else ("#e9f2fd" if i % 2 == 0 else "#f3f3f3")
    ax.add_patch(mp.FancyBboxPatch((x, 0.4), w, 2.7, boxstyle="round,pad=0.02,rounding_size=0.08", fc=col, ec="none"))
    ax.text(x + 0.08, 2.95, t, fontsize=8.5, fontweight="bold", color="white" if i == 2 else "#191919", va="top")
    ax.text(x + 0.08, 2.55, d, fontsize=7.4, color="white" if i == 2 else TEXT2, va="top", linespacing=1.35)
    if i < len(steps) - 1:
        ax.annotate("", xy=(x + w + 0.12, 1.75), xytext=(x + w + 0.0, 1.75), arrowprops=dict(arrowstyle="-|>", color="#999999", lw=1))
ax.text(0.1, 0.12, "All inputs open data (CC BY 4.0); model code BSD-3 (WSIMOD) + MIT (this repository).", fontsize=7, color=TEXT2)
save(fig, "fig23_pipeline_overview")

# Fig 24: karst node schematic
fig, ax = plt.subplots(figsize=(7.2, 5.2)); ax.set_axis_off(); ax.set_xlim(0, 10); ax.set_ylim(0, 8)
def box(x, y, w, h, t, c="#e9f2fd", tc="#191919"):
    ax.add_patch(mp.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=c, ec="none"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8.5, color=tc, linespacing=1.3)
def arr(a, b, t="", c="#666666", off=(0, 0)):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=c, lw=1.2))
    if t: ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], t, fontsize=7.3, color=TEXT2)
box(3.5, 6.8, 3, 0.9, "Soil store (Smax, β)\nrain − ET", "#f3f3f3")
box(0.3, 4.9, 2.6, 0.9, "Quickflow tank\n(WSIMOD Groundwater, kq)", "#fde6da")
box(3.6, 4.9, 2.8, 0.9, "Epikarst E (ke)", KARST, "white")
box(1.3, 2.6, 2.7, 1.0, "Conduits C (kc)\nfast", KARST, "white")
box(6.0, 2.6, 2.7, 1.0, "Matrix M (km)\nslow", KARST, "white")
box(1.3, 0.5, 2.7, 0.9, "Turlough T (Cth, kt)\nflood storage", "#d7f3ec")
box(7.2, 5.0, 2.5, 0.8, "Neighbouring\ncatchment", "#f3f3f3")
box(4.4, 0.4, 1.4, 0.8, "River", "#191919", "white")
arr((4.4, 6.8), (1.6, 5.8), "φ R", off=(-0.6, 0.05)); arr((5.0, 6.8), (5.0, 5.8), "(1−φ) R", off=(0.1, 0))
arr((4.4, 4.9), (2.9, 3.6), "fc", off=(-0.5, 0)); arr((5.6, 4.9), (7.0, 3.6), "1 − fc", off=(0.2, 0))
ax.annotate("", xy=(6.0, 3.25), xytext=(4.0, 3.25), arrowprops=dict(arrowstyle="<|-|>", color="#666666", lw=1.2))
ax.text(4.35, 3.4, "α (M − C)", fontsize=7.3, color=TEXT2)
arr((2.3, 2.6), (2.3, 1.4), "spill > Cth", off=(-1.1, 0)); arr((3.0, 1.4), (3.0, 2.6), "T / kt", off=(0.1, 0))
arr((7.6, 3.6), (8.2, 5.0), "γ", off=(0.15, 0))
arr((3.4, 2.6), (4.6, 1.2)); arr((6.5, 2.6), (5.6, 1.2))
ax.plot([0.6, 0.6, 5.1], [4.9, 0.05, 0.05], color="#f0a07a", lw=1.2)
ax.annotate("", xy=(5.1, 0.4), xytext=(5.1, 0.05), arrowprops=dict(arrowstyle="-|>", color="#f0a07a", lw=1.2))
ax.set_ylim(-0.2, 8)
ax.set_title("KARST-WSI node: the karst groundwater module added to WSIMOD", loc="left")
save(fig, "fig24_karst_node_schematic")

# Fig 25: one-page summary of headline figures
picks = ["fig01_karst_index_map", "fig06_hydrographs_karst_catchments", "fig17_nitrate_pathways", "fig20_robustness_ranking"]
fig, axs = plt.subplots(2, 2, figsize=(14, 9.5))
for ax, p in zip(axs.ravel(), picks):
    ax.imshow(imread(f"results/figures/{p}.png")); ax.set_axis_off()
fig.suptitle("KARST-WSI in four figures: where karst is, what the module fixes, where nitrate travels, which policies are robust",
             x=0.01, ha="left", fontsize=12, fontweight="bold")
fig.tight_layout()
save(fig, "fig25_one_page_summary")
print("figures 23-25 written")
