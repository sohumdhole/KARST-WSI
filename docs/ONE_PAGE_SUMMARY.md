# KARST-WSI in one page

**What:** a karst groundwater node for WSIMOD (epikarst, conduit, matrix, turlough storage, inter-catchment exchange), built and tested on open Irish data.

**Why:** karst limestone shapes Irish catchments, but no integrated water-systems model represents it.

**What was done, end to end**

1. Delineated 51 IHRN v2 gauge catchments from the EPA river network (median area error 1.9 %); built daily rainfall, temperature and PET from 272 Met Éireann stations; built a GSI-based karst index for all 583 WFD sub-catchments.
2. Implemented the node as a WSIMOD `Node` subclass with a verified numba twin (agreement 1e-9 mm/day; water balance 1e-6 mm).
3. Split-sample calibration (1983-2002) and validation (2003-2022) against standard WSIMOD: **median KGE 0.844 → 0.867, 44/51 improved, Fergus 0.63 → 0.88**.
4. Sobol, Morris and GLUE: karst parameters matter somewhat more where karst is (ρ = 0.27, p = 0.06); conduit/matrix routing not identifiable from flow alone, which is stated as a finding.
5. Ungauged prediction from GSI/CORINE attributes: **median KGE 0.79** (nearest-donor 0.74), applied to 583 sub-catchments.
6. Nitrate through karst pathways vs EPA indicators for 10 catchments: cross-catchment **r = 0.85**.
7. Decision layer for OPW, Uisce Éireann, EPA and DAFM: 12 portfolios × 400 states of the world; most robust = 30 % farm N reduction + low abstraction; neural-network surrogate (R² 0.67-0.91 on unseen catchments) runs a live in-browser explorer.

**Honest limits:** lumped daily model; conduit vs matrix not identifiable; the Gort pipe-network model is not public, so its concepts were re-implemented rather than the model coupled; parameter-only uncertainty; illustrative decision levers.

Key figures: fig01 (karst index map), fig06 (hydrographs), fig20 (robustness), fig22 (explorer).
