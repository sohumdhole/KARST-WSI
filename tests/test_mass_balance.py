"""Water must be conserved in both models: P = ET + Q + IGF + dStorage."""
import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from karstwsi.models import run_baseline, run_karst, KARST_BOUNDS, BASE_BOUNDS

rng = np.random.default_rng(7)
N = 3000
P = rng.gamma(0.6, 6.0, N) * (rng.random(N) < 0.6)
PET = np.clip(1.5 + np.sin(np.arange(N) / 365 * 2 * np.pi - 1.8), 0, None)


def _rand(bounds):
    return np.array([lo + (hi - lo) * rng.random() for lo, hi in bounds])


def test_karst_mass_balance_random_params():
    for _ in range(200):
        p = _rand(KARST_BOUNDS)
        Q, Qq, Qc, Qm, IGF, ET, St = run_karst(P, PET, p)
        S0 = np.array([0.5 * p[0], 0, 5, 5, 50, 0]).sum()
        err = P.sum() - ET.sum() - Q.sum() - IGF.sum() - (St[-1].sum() - S0)
        assert abs(err) < 1e-6, err
        assert (St >= -1e-9).all()


def test_baseline_mass_balance_random_params():
    for _ in range(200):
        p = _rand(BASE_BOUNDS)
        Q, Qq, Qg, ET, St = run_baseline(P, PET, p)
        S0 = 0.5 * p[0] + 0 + 50
        err = P.sum() - ET.sum() - Q.sum() - (St[-1].sum() - S0)
        assert abs(err) < 1e-6, err


def test_karst_reduces_to_linear_tank():
    """With fc=0, alpha=0, gamma=0 and fast epikarst the matrix behaves as a single tank."""
    p = np.array([180, 2, 0.2, 2, 1.0, 0.0, 10, 80, 0.0, 400, 50, 0.0])
    Q, Qq, Qc, Qm, IGF, ET, St = run_karst(P, PET, p)
    assert np.allclose(Qc[100:], 0, atol=1e-3)


def test_karst_stable_with_import():
    """Regression test: with maximum groundwater import (gamma = -0.5) and the slowest
    matrix, storage must stay bounded over 40 years (an earlier IGF formulation
    proportional to storage grew exponentially)."""
    P40 = np.tile(P, 5)
    E40 = np.tile(PET, 5)
    p = np.array([50, 6, 0.0, 2, 1.5, 0.0, 2, 1000, 0.0, 300, 50, -0.5])
    St = run_karst(P40, E40, p)[-1]
    assert St[:, 4].max() < 5 * St[: len(P), 4].max() + 2000
    first, last = St[3000:6000, 4].mean(), St[-3000:, 4].mean()
    assert last < 2.0 * first


def test_nitrate_mass_balance():
    """With no attenuation and no exchange, N in = N out + change in stored N."""
    from karstwsi.models import run_karst_nitrate
    p = np.array([180, 2.2, 0.25, 2.0, 6, 0.55, 8, 220, 0.04, 40, 25, 0.0])
    cin = 6.0
    Q, Lq, Lc, Lm = run_karst_nitrate(P, PET, p, cin, 1.0, 1.0, 0.0)
    Qb, Qq, Qc, Qm, IGF, ET, St = run_karst(P, PET, p)
    R_total = (Qb.sum() + (St[-1].sum() - St[-1, 0]) - (0 + 0 + 5 + 5 + 50 + 0))  # recharge = outflow + d(stores below soil)
    n_in = R_total * cin + (5 + 5 + 50) * cin  # initial stores carry cin
    n_out = Lq.sum() + Lc.sum() + Lm.sum() + (St[-1].sum() - St[-1, 0]) * cin
    assert abs(n_in - n_out) / n_in < 1e-6
    # concentrations stay at cin everywhere when there is no attenuation
    assert np.allclose((Lq + Lc + Lm)[500:] / Q[500:], cin, rtol=1e-6)
