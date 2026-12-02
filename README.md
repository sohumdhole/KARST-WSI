# KARST-WSI: a karst groundwater module for WSIMOD, tested across Ireland

**KARST-WSI adds a parsimonious karst groundwater node to the open-source
[WSIMOD](https://github.com/ImperialCollegeLondon/wsi) integrated water-cycle
framework.** It is calibrated and validated on 51 Irish catchments, scaled to
583 ungauged sub-catchments, extended to nitrate, and connected to a decision
layer for four water agencies.

Ireland's limestone catchments drain partly underground: rivers sink into
swallow holes, rise again at springs, flood turloughs, and cross the topographic
divides that surface-water models assume. No existing integrated water-systems
model represents this. KARST-WSI is a working prototype of that missing piece.

![pipeline](results/figures/fig23_pipeline_overview.png)

---

## Headline results

| Question | Result |
|---|---|
| Does the karst node improve on standard WSIMOD? | Validation (2003-2022) median KGE **0.867 vs 0.844**; better in **44 of 51** catchments; worst case 0.708 vs 0.626 |
| Biggest gain | **Fergus at Ballycorey** (most karstic gauge): KGE **0.63 → 0.88** |
| Against the published IHRN v2 GR4J/ANN benchmark | Benchmark median 0.892, but it was fitted on the full record; KARST-WSI is strictly split-sample and beats it in 20 of 51 catchments |
| Does karst matter where karst is? (Sobol) | Share of sensitivity carried by karst parameters rises with the karst index, but only weakly: Spearman ρ = 0.27, p = 0.06 |
| Ungauged prediction (leave-one-out) | Median KGE **0.79** from GSI/CORINE attributes, vs 0.74 for copying the nearest gauge |
| Nitrate (10 EPA catchments) | Cross-catchment correlation **0.85** with observed mean TON; median bias 28 % (validation), 38 % on unseen catchments |
| Decision layer (400 states of the world) | Most robust portfolio: **30 % farm N reduction + low abstraction**, which meets all four agency targets in 20 % of futures. Drier summers, not management, cause most failures |
| Surrogate for fast scenario exploration | R² on held-out catchments: flood 0.85, nitrate 0.91, supply 0.67 |
| Water balance | Closes to < 10⁻⁶ mm over 42 years; WSIMOD node and numba twin agree to 10⁻⁹ mm/day |

![karst index](results/figures/fig01_karst_index_map.png)
![hydrographs](results/figures/fig06_hydrographs_karst_catchments.png)

---

## The karst node

![node](results/figures/fig24_karst_node_schematic.png)

Recharge from a soil store enters an **epikarst** store. A fraction *fc* drains
to **conduits** (fast) and the rest to the **matrix** (slow). Conduit and matrix
exchange water at α(M − C), a term that reverses direction in floods. When
conduit storage exceeds *Cth*, water spills into a **turlough** store that drains
back at *T/kt*. A fraction γ of matrix recharge crosses the topographic divide
(+ = export, − = import), the process behind Ireland's tracer-test
connections. Quickflow and the baseline groundwater use WSIMOD's own
`Groundwater` node.

| Code | What it is |
|---|---|
| `src/karstwsi/wsimod_nodes.py` | `ConceptualSoil` and `KarstGroundwater` as WSIMOD `Node` subclasses |
| `src/karstwsi/wsimod_build.py` | builds and runs a one-catchment WSIMOD model (baseline or karst) |
| `src/karstwsi/models.py` | numba twins used for the 1.6 million+ model runs in calibration, Sobol and GLUE; plus nitrate transport |
| `tests/` | WSIMOD ↔ twin equivalence, water and nitrogen mass balance, a stability regression test |

---

## Reproduce

```bash
pip install -r requirements.txt
# 1. download the raw data listed in scripts/s00_data_manifest.md into data/raw_local/
python run_all.py          # all steps, roughly 30-45 minutes on a 2-core laptop
pytest -q                  # 7 tests
```

| Step | Script | Main outputs |
|---|---|---|
| 1 Data | `s01a_delineate.py`, `s01b_forcing.py`, `s01c_attributes.py`, `s01d_figures.py` | catchments, daily forcing, karst index, figs 1-3 |
| 2-4 Baseline, karst node, calibration | `s04_calibrate.py`, `s04b_figures.py` | tables t04-t07, figs 4-9 |
| 5 Uncertainty | `s05_uncertainty.py` | Sobol, Morris, GLUE (t08-t10) |
| 6 Scale up | `s06_regionalise.py` | LOO skill, national parameters (t11, t15, t16) |
| 7 Nitrate | `s07_nitrate.py`, `s07b_figures.py` | t12-t14, figs 10-17 |
| 8 Decisions | `s08_decision.py`, `s08b_figures.py`, `s08c_explorer.py` | t17-t21, figs 18-21, `explorer/index.html` |
| 9 Overview | `s09a_overview.py` | figs 23-25 |

The **interactive scenario explorer** (`explorer/index.html`) is one
self-contained file. It runs the trained surrogate in the browser and needs no
server.

![explorer](results/figures/fig22_explorer_screenshot.png)

---

## Figures

| # | Figure |
|---|---|
| 1 | Karst index: 583 sub-catchments and 51 gauged catchments |
| 2 | GSI dye-trace connections across catchment divides |
| 3 | Karst index against BFIsoil, delineation error and farmland |
| 4 | Validation skill vs karst index; gain per catchment |
| 5 | Water-balance closure over 42 years |
| 6 | Before/after hydrographs, Fergus and Boyle |
| 7 | National map of where the karst module helps |
| 8 | Flow signatures: baseflow index, recession, flashiness |
| 9 | Scorecard against the IHRN benchmark |
| 10 | Sobol total-order sensitivity heatmap |
| 11 | "Right for the right reasons" test |
| 12 | GLUE prediction bands vs IHRN bands |
| 13 | Behavioural parameter distributions (identifiability) |
| 14 | Regionalisation skill |
| 15 | National maps of predicted karst parameters |
| 16 | Nitrate: observed vs simulated, 10 catchments |
| 17 | Nitrate load by pathway (with identifiability caveat) |
| 18 | Scenario matrix |
| 19 | Trade-offs across agencies' objectives |
| 20 | Robustness ranking of 12 portfolios |
| 21 | Surrogate accuracy on unseen catchments |
| 22 | Scenario explorer |
| 23-25 | Pipeline, node schematic, one-page summary |

---

## Power BI dashboards

Nine pages in [`powerbi/`](powerbi/) (`KARST-WSI.pbip`, 86 visuals, 64 DAX measures, 11 gold tables). The full export is
[`powerbi/KARST-WSI_dashboards.pdf`](powerbi/KARST-WSI_dashboards.pdf).

| | |
|---|---|
| ![National overview](powerbi/screenshots/1_national_overview.png) | ![Model performance](powerbi/screenshots/2_model_performance.png) |
| ![Uncertainty](powerbi/screenshots/3_uncertainty.png) | ![Water quality](powerbi/screenshots/4_water_quality.png) |
| ![Decision explorer](powerbi/screenshots/5_decision_explorer.png) | ![Catchment atlas](powerbi/screenshots/6_catchment_atlas.png) |
| ![Ungauged prediction](powerbi/screenshots/7_ungauged_prediction.png) | ![Karst parameters](powerbi/screenshots/8_karst_parameters.png) |
| ![Climate stress test](powerbi/screenshots/9_climate_stress_test.png) | |

## Limitations (read before citing any number)

1. **Lumped daily model.** Each gauged catchment is one unit with no river
   routing, which is why simulated flashiness is too low (fig 8).
2. **Karst improvement does not scale cleanly with the karst index.** The
   turlough store also helps lake-dominated catchments such as Scarriff, and
   extra parameters add generic flexibility. The Sobol test is suggestive
   (ρ = 0.27, p = 0.06), not conclusive.
3. **Conduit vs matrix routing is not identifiable** from flow alone (fig 13).
   In non-karst catchments the "conduit" store behaves as generic fast
   groundwater, and γ partly absorbs water-balance and input errors. Pathway
   shares (fig 17) are model-structural.
4. **Existing Irish karst models are not coupled.** The Gort lowlands
   pipe-network model is not public; KARST-WSI implements its published concepts
   (conduit, turlough storage, estavelles) in a parsimonious form instead.
5. **Uncertainty is under-dispersed.** GLUE parameter bands cover 39 % of
   observed validation days (IHRN bands 15 %); input and structural errors are
   not represented.
6. **Forcing.** Rainfall comes from 272 gauges by IDW, scaled to IHRN SAAR.
   Temperature comes from 5 long-record synoptic stations with a lapse-rate
   correction. Oudin PET is bias-corrected (×0.936) to Met Éireann Penman PE.
7. **Nitrate.** Annual data with no year-by-year fertiliser input, so
   interannual correlation is weak (r ≈ 0.2). Export coefficients (arable 115,
   pasture 28 kg N/ha/yr) are calibrated values; the arable value is above
   typical literature ranges. EPA stations sit downstream of the gauges (gauge
   covers 49-95 % of the EPA catchment).
8. **Decision layer.** Abstraction levels, the farming index and the strength
   of the flood-storage lever are stated assumptions, not economic or
   engineering estimates. Climate scenarios are simple delta changes, not
   downscaled projections.
9. **Delineation.** 45 of 51 catchments match IHRN areas within 10 %. The six
   that do not are mostly western karst catchments, where groundwater divides
   differ from topographic ones.

---

## Data and licences

All inputs are open data under CC BY 4.0 (IHRN v2 / Zenodo 13943987; Met
Éireann; Geological Survey Ireland; EPA). See
[`docs/DATA_LICENCES.md`](docs/DATA_LICENCES.md) for every source, the required
attribution statements, and the datasets excluded on licence grounds. Raw data
are not redistributed here.

Contains Irish Public Sector Data (Geological Survey Ireland; Environmental
Protection Agency; Met Éireann) licensed under a Creative Commons Attribution
4.0 International (CC BY 4.0) licence.

## Citation

See `CITATION.cff`. WSIMOD: Dobson, Liu & Mijic (2024), *Geosci. Model Dev.*
17, 4495-4513.

## Author

Sohum Vivek Dhole · [github.com/sohumdhole](https://github.com/sohumdhole) ·
MIT licence (this repository's code). WSIMOD itself is BSD-3-Clause.
