"""Performance metrics and hydrological signatures."""
import numpy as np


def _clean(sim, obs):
    m = np.isfinite(obs) & np.isfinite(sim)
    return sim[m], obs[m]


def kge(sim, obs):
    s, o = _clean(np.asarray(sim, float), np.asarray(obs, float))
    if len(o) < 365 or o.std() == 0:
        return np.nan
    r = np.corrcoef(s, o)[0, 1]
    return 1 - np.sqrt((r - 1) ** 2 + (s.std() / o.std() - 1) ** 2 + (s.mean() / o.mean() - 1) ** 2)


def nse(sim, obs):
    s, o = _clean(np.asarray(sim, float), np.asarray(obs, float))
    return 1 - ((s - o) ** 2).sum() / ((o - o.mean()) ** 2).sum()


def log_nse(sim, obs):
    s, o = _clean(np.asarray(sim, float), np.asarray(obs, float))
    e = 0.01 * o.mean()
    return nse(np.log(s + e), np.log(o + e))


def baseflow_index(q, alpha=0.925):
    """Lyne-Hollick one-parameter digital filter (3 passes), returns BFI."""
    q = np.asarray(q, float)
    q = q[np.isfinite(q)]
    if len(q) < 365:
        return np.nan
    b = q.copy()
    for direction in (1, -1, 1):
        x = b[::direction]
        f = np.zeros_like(x)
        for i in range(1, len(x)):
            f[i] = alpha * f[i - 1] + (1 + alpha) / 2 * (x[i] - x[i - 1])
            f[i] = min(max(f[i], 0), x[i])
        b = (x - f)[::direction]
    return b.sum() / q.sum()


def recession_constant(q):
    """Median daily recession constant k = Q_t+1 / Q_t over strictly falling days."""
    q = np.asarray(q, float)
    a, b = q[:-1], q[1:]
    m = np.isfinite(a) & np.isfinite(b) & (b < a) & (a > 0)
    return float(np.median(b[m] / a[m])) if m.sum() > 50 else np.nan


def flashiness(q):
    """Richards-Baker flashiness index."""
    q = np.asarray(q, float)
    d = np.abs(np.diff(q))
    m = np.isfinite(d) & np.isfinite(q[1:])
    return float(d[m].sum() / q[1:][m].sum())


def signatures(q):
    q = np.asarray(q, float)
    qq = q[np.isfinite(q)]
    return dict(BFI=baseflow_index(q), k_rec=recession_constant(q), RB_flash=flashiness(q),
                Q95=np.percentile(qq, 5), Q5=np.percentile(qq, 95), Qmean=qq.mean())
