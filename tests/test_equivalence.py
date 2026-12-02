"""The numba twins must reproduce the WSIMOD node implementations exactly."""
import sys, pathlib
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from karstwsi.models import run_baseline, run_karst, KARST_NAMES, BASE_NAMES
from karstwsi.wsimod_build import build_and_run

rng = np.random.default_rng(1)
N = 730
dates = pd.date_range("2000-01-01", periods=N)
P = rng.gamma(0.6, 5.0, N) * (rng.random(N) < 0.6)
PET = 1.5 + np.sin(np.arange(N) / 365 * 2 * np.pi - 1.8)

KP = dict(Smax=180, beta=2.2, phi=0.25, kq=2.0, ke=6, fc=0.55, kc=8, km=220, alpha=0.04, Cth=40, kt=25, gamma=0.15)
BP = dict(Smax=180, beta=2.2, phi=0.25, kq=2.0, kg=60)


def test_karst_equivalence():
    q_w = build_and_run(P, PET, dates, KP, kind="karst", area_km2=250)
    q_n = run_karst(P, PET, np.array([KP[k] for k in KARST_NAMES]))[0]
    assert np.max(np.abs(q_w - q_n)) < 1e-9


def test_baseline_equivalence():
    q_w = build_and_run(P, PET, dates, BP, kind="baseline", area_km2=250)
    q_n = run_baseline(P, PET, np.array([BP[k] for k in BASE_NAMES]))[0]
    # WSIMOD's Groundwater node starts its quick tank at zero and gw at 50 mm, as the twin does
    assert np.max(np.abs(q_w - q_n)) < 1e-9
