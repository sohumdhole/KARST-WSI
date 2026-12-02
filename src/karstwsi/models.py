"""Fast (numba) implementations of the two catchment models.

Both models share the same soil-moisture and quickflow structure. They differ
only in the groundwater component:

* ``baseline``  - one linear groundwater tank with a residence time, exactly as
  WSIMOD's ``Groundwater`` node (outflow = storage / residence_time).
* ``karst``     - the KARST-WSI dual-porosity module:

      recharge -> EPIKARST (E) --fc-->  CONDUIT (C)  --C/kc-->  river
                               \\--1-fc-> MATRIX (M) --M/km-->  river
      C <-> M exchange   x = alpha * (M - C)   (sign changes in floods)
      C above Cth spills to TURLOUGH store (T), which drains back to C at T/kt
      a fraction gamma of matrix recharge leaves (+) / enters (-) across the divide

All fluxes are mm/day; storages mm. These functions are the numerical twins of
the WSIMOD nodes in ``wsimod_nodes.py`` (tests/test_equivalence.py checks they
agree to 1e-9 mm/day) and exist so calibration / Sobol / GLUE runs are fast.
"""
import numpy as np
from numba import njit

LP = 0.7  # fraction of Smax above which ET is unconstrained (fixed, HBV convention)

BASE_NAMES = ["Smax", "beta", "phi", "kq", "kg"]
BASE_BOUNDS = [(50, 600), (0.5, 6), (0.0, 0.9), (1.0, 10), (5, 600)]  # residence times >= 1 day keep stores non-negative

KARST_NAMES = ["Smax", "beta", "phi", "kq", "ke", "fc", "kc", "km", "alpha", "Cth", "kt", "gamma"]
KARST_BOUNDS = [(50, 600), (0.5, 6), (0.0, 0.9), (1.0, 10), (1, 30), (0.0, 1.0), (1, 60),
                (30, 1000), (0.0, 0.2), (5, 400), (2, 200), (-0.5, 0.5)]
KARST_ONLY = ["ke", "fc", "kc", "km", "alpha", "Cth", "kt", "gamma"]


@njit(cache=True)
def _soil(P, PET, S, Smax, beta):
    sw = S / Smax
    if sw > 1.0:
        sw = 1.0
    R = P * sw ** beta
    S = S + P - R
    et = PET * min(1.0, S / (LP * Smax))
    if et > S:
        et = S
    S -= et
    if S > Smax:
        R += S - Smax
        S = Smax
    return S, R, et


@njit(cache=True)
def run_baseline(P, PET, p, init=None):
    Smax, beta, phi, kq, kg = p[0], p[1], p[2], p[3], p[4]
    n = P.shape[0]
    Q = np.empty(n); Qq = np.empty(n); Qg = np.empty(n); ET = np.empty(n); St = np.empty((n, 3))
    S, Sq, G = 0.5 * Smax, 0.0, 50.0
    for t in range(n):
        S, R, et = _soil(P[t], PET[t], S, Smax, beta)
        Sq += phi * R
        qq = Sq / kq
        Sq -= qq
        G += (1 - phi) * R
        qg = G / kg
        G -= qg
        Qq[t] = qq; Qg[t] = qg; Q[t] = qq + qg; ET[t] = et
        St[t, 0] = S; St[t, 1] = Sq; St[t, 2] = G
    return Q, Qq, Qg, ET, St


@njit(cache=True)
def run_karst(P, PET, p):
    Smax, beta, phi, kq, ke, fc, kc, km, alpha, Cth, kt, gamma = (
        p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], p[10], p[11])
    n = P.shape[0]
    Q = np.empty(n); Qq = np.empty(n); Qc = np.empty(n); Qm = np.empty(n)
    IGF = np.empty(n); ET = np.empty(n); St = np.empty((n, 6))
    S, Sq, E, C, M, T = 0.5 * Smax, 0.0, 5.0, 5.0, 50.0, 0.0
    for t in range(n):
        S, R, et = _soil(P[t], PET[t], S, Smax, beta)
        # quickflow (overland / drains)
        Sq += phi * R
        qq = Sq / kq
        Sq -= qq
        # epikarst
        E += (1 - phi) * R
        qe = E / ke
        E -= qe
        C += fc * qe
        # inter-catchment groundwater exchange: a fraction gamma of matrix recharge
        # leaves (+) or enters (-) across the topographic divide. Proportional to the
        # recharge flux, so it is bounded and cannot make storage grow without limit.
        mrech = (1 - fc) * qe
        igf = gamma * mrech
        M += mrech - igf
        # turlough drains back to the conduit network (estavelle behaviour)
        qt = T / kt
        T -= qt
        C += qt
        # conduit-matrix exchange
        x = alpha * (M - C)
        if x > 0:
            if x > M:
                x = M
        else:
            if -x > C:
                x = -C
        M -= x
        C += x
        # outflows
        qc = C / kc
        C -= qc
        if C > Cth:
            T += C - Cth
            C = Cth
        qm = M / km
        M -= qm
        Qq[t] = qq; Qc[t] = qc; Qm[t] = qm; IGF[t] = igf; ET[t] = et
        Q[t] = qq + qc + qm
        St[t, 0] = S; St[t, 1] = Sq; St[t, 2] = E; St[t, 3] = C; St[t, 4] = M; St[t, 5] = T
    return Q, Qq, Qc, Qm, IGF, ET, St


@njit(cache=True)
def run_karst_nitrate(P, PET, p, cin, fq, fdil, kd):
    """KARST-WSI with nitrate (as total oxidised N, mg/l) carried through the stores.

    Recharge from agricultural land carries concentration ``cin`` (mg/l). Quickflow
    carries ``fq * cin`` (surface/drain pathway, partly diluted). Epikarst, conduit,
    matrix and turlough stores are fully mixed; the matrix loses N by first-order
    attenuation ``kd`` (1/day, denitrification + uptake). Rain falling directly on
    turloughs dilutes nothing (no direct rainfall term). ``fdil`` scales the
    epikarst input concentration (soil-zone attenuation, 0-1).

    Returns Q and N loads (mg/l * mm/day) for quick, conduit and matrix pathways.
    """
    Smax, beta, phi, kq, ke, fc, kc, km, alpha, Cth, kt, gamma = (
        p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], p[10], p[11])
    n = P.shape[0]
    Q = np.empty(n); Lq = np.empty(n); Lc = np.empty(n); Lm = np.empty(n)
    S, Sq, E, C, M, T = 0.5 * Smax, 0.0, 5.0, 5.0, 50.0, 0.0
    mE, mC, mM, mT = 5.0 * cin * fdil, 5.0 * cin * fdil, 50.0 * cin * fdil, 0.0  # N mass = conc * mm
    for t in range(n):
        S, R, et = _soil(P[t], PET[t], S, Smax, beta)
        Sq += phi * R
        qq = Sq / kq
        Sq -= qq
        E += (1 - phi) * R
        mE += (1 - phi) * R * cin * fdil
        qe = E / ke
        ce = mE / E if E > 1e-12 else 0.0
        E -= qe; mE -= qe * ce
        C += fc * qe; mC += fc * qe * ce
        mrech = (1 - fc) * qe
        igf = gamma * mrech
        M += mrech - igf; mM += (mrech - igf) * ce
        qt = T / kt
        ct = mT / T if T > 1e-12 else 0.0
        T -= qt; mT -= qt * ct
        C += qt; mC += qt * ct
        x = alpha * (M - C)
        if x > 0:
            if x > M:
                x = M
            cm = mM / M if M > 1e-12 else 0.0
            M -= x; mM -= x * cm; C += x; mC += x * cm
        else:
            if -x > C:
                x = -C
            cc = mC / C if C > 1e-12 else 0.0
            M -= x; mM -= x * cc; C += x; mC += x * cc
        mM *= np.exp(-kd)
        qc = C / kc
        cc = mC / C if C > 1e-12 else 0.0
        C -= qc; mC -= qc * cc
        if C > Cth:
            ov = C - Cth
            T += ov; mT += ov * cc
            C = Cth; mC -= ov * cc
        qm = M / km
        cm = mM / M if M > 1e-12 else 0.0
        M -= qm; mM -= qm * cm
        Q[t] = qq + qc + qm
        Lq[t] = qq * fq * cin; Lc[t] = qc * cc; Lm[t] = qm * cm
    return Q, Lq, Lc, Lm
