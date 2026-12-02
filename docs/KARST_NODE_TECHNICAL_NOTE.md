# KARST-WSI node: technical note

## Equations (daily step, mm and days)

Soil (shared with the baseline):

    R  = P (S/Smax)^β            S ← S + P − R
    ET = min(S, PET · min(1, S/(0.7 Smax)))    S ← S − ET
    overflow above Smax joins R
    quick:  Sq ← Sq + φR,  qq = Sq/kq          (WSIMOD Groundwater node)

Karst node, in the order executed:

    E ← E + (1−φ)R ;  qe = E/ke ;  E ← E − qe
    C ← C + fc·qe
    m = (1−fc)·qe ;  igf = γ·m ;  M ← M + m − igf     (γ>0 export, γ<0 import)
    qt = T/kt ;  T ← T − qt ;  C ← C + qt             (turlough returns via estavelles)
    x = α(M − C), clipped to available storage ;  M ← M − x ;  C ← C + x
    qc = C/kc ;  C ← C − qc
    if C > Cth:  T ← T + (C − Cth) ;  C ← Cth          (spill to turlough)
    qm = M/km ;  M ← M − qm
    Q = qq + qc + qm

## Design choices

| Choice | Why |
|---|---|
| Linear stores with residence times | Same idea as WSIMOD's `Groundwater` node, so a hydrologist reading WSIMOD recognises it; parsimonious enough to run nationally |
| Epikarst before the split | Delays and smooths recharge, as in most lumped karst models (Hartmann et al., 2014) |
| Two-way exchange α(M − C) | Conduits drain the matrix at low flow and recharge it in floods (back-flooding), a known karst behaviour |
| Threshold spill to a turlough store | Represents surface flooding of turloughs/estavelles in Irish lowland karst (Morrissey et al., 2020) without a pipe network |
| Inter-catchment exchange as a fraction of recharge | Groundwater crosses topographic divides (568 GSI dye traces). The first version used a fraction of storage, which was unstable under import (exponential growth); the flux form is bounded |
| Residence times ≥ 1 day | With an explicit daily step, a residence time below 1 day can drain a store negative (found by the random-parameter mass-balance test) |

## Verification

- `tests/test_equivalence.py`: WSIMOD node and numba twin agree to 1e-9 mm/day for both models.
- `tests/test_mass_balance.py`: water closes to 1e-6 mm for 200 random parameter sets per model; stores stay non-negative; nitrogen mass balance closes; a 40-year stability test with maximum import.
- `results/figures/fig05_water_balance_check.png`: cumulative residual over 1981-2022 for the Fergus.

## Parameters and bounds

| Parameter | Meaning | Bounds |
|---|---|---|
| Smax | soil storage capacity (mm) | 50-600 |
| β | soil non-linearity | 0.5-6 |
| φ | quickflow fraction of recharge | 0-0.9 |
| kq | quickflow residence (d) | 1-10 |
| ke | epikarst residence (d) | 1-30 |
| fc | fraction to conduits | 0-1 |
| kc | conduit residence (d) | 1-60 |
| km | matrix residence (d) | 30-1000 |
| α | conduit-matrix exchange (1/d) | 0-0.2 |
| Cth | conduit storage at which turloughs fill (mm) | 5-400 |
| kt | turlough drainage residence (d) | 2-200 |
| γ | inter-catchment fraction of matrix recharge | −0.5 to 0.5 |
