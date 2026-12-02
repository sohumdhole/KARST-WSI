"""One visual system for every KARST-WSI figure (palette validated with the dataviz
reference validator: categorical slots 1-3 pass all-pairs CVD checks)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

TEXT = "#191919"; TEXT2 = "#666666"; GRID = "#e6e6e6"; SURFACE = "#ffffff"
KARST = "#257de0"      # slot 1 blue  - KARST-WSI model
BASE = "#f47230"       # slot 2 orange - baseline WSIMOD
BENCH = "#00b894"      # slot 3 aqua  - IHRN GR4J/ANN benchmark
OBS = "#191919"        # observations in text ink
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SEQ_CMAP = LinearSegmentedColormap.from_list("karst_seq", SEQ)
DIV_CMAP = LinearSegmentedColormap.from_list("div", ["#1757ac", "#6aabf1", "#efefef", "#f08a8b", "#c22a2b"])

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 200, "savefig.bbox": "tight",
    "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.labelsize": 9,
    "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TEXT, "text.color": TEXT,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 1.4, "legend.frameon": False, "figure.facecolor": SURFACE,
})


def save(fig, name):
    fig.savefig(f"results/figures/{name}.png")
    plt.close(fig)
