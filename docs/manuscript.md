---
title: "KARST-WSI: a parsimonious karst groundwater module for integrated water-cycle modelling, tested on 51 Irish catchments"
author: "Sohum Vivek Dhole"
date: "November 2026 (preprint; not peer reviewed)"
geometry: margin=2.2cm
fontsize: 10pt
mainfont: "DejaVu Serif"
---

# Abstract

Karst limestone aquifers shape river flow, flooding and nutrient delivery across
much of Ireland, but no integrated water-systems model represents them. We add a
parsimonious karst groundwater node to the open-source WSIMOD framework: an
epikarst store feeding fast conduit and slow matrix stores that exchange water,
a turlough overflow store, and a bounded inter-catchment groundwater exchange.
The node is verified against a numerical twin (agreement < 10⁻⁹ mm/day) and
conserves water to < 10⁻⁶ mm over 42 years. We calibrate it and the standard
WSIMOD groundwater formulation on 51 Irish Hydrometric Reference Network
catchments (1983-2002) and validate on 2003-2022. The karst node raises median
validation KGE from 0.844 to 0.867, improves 44 of 51 catchments and gives the
largest gain on the most karstic gauge (Fergus, 0.63 → 0.88). Sobol analysis
shows that the share of sensitivity carried by karst parameters rises with a
GSI-based karst index, but only weakly (ρ = 0.27, p = 0.06), and conduit versus
matrix routing is not identifiable from flow alone. Attribute-based
regionalisation predicts ungauged catchments with median KGE 0.79. Coupled to an
export-coefficient nitrate model, the node reproduces the ranking of mean
nitrate across ten EPA catchments (r = 0.85). Finally, a decision layer
evaluates twelve management portfolios against flood, supply, nitrate and
farming objectives over 400 states of the world; a neural-network surrogate
(R² 0.67-0.91 on unseen catchments) powers an in-browser scenario explorer. All
data are open (CC BY 4.0) and all code is public.

# 1. Introduction

Irish water agencies plan for flood risk (OPW), water supply (Uisce Éireann),
water quality (EPA) and agriculture (DAFM) largely in parallel. Integrated water
systems models such as WSIMOD (Dobson et al., 2024) can expose interactions
between these sectors. However, about half of Ireland is underlain by
karstified limestone, which they do not represent. In karst, rivers sink into
swallow holes and re-emerge at springs; turloughs flood seasonally; dye traces
show groundwater crossing topographic divides; and conduit networks deliver
recharge, and nitrate, to rivers within days (Gill et al., 2013; Morrissey et
al., 2020, 2021; Hartmann et al., 2014).

Detailed karst models exist for individual Irish catchments, notably the 1D/2D
pipe-network model of the Gort lowlands (Morrissey et al., 2020). They are too
detailed, and too data-hungry, to run nationally inside an integrated model. This
study asks three questions:

1. Can a parsimonious karst node, written as a WSIMOD component, improve
   simulation of Irish catchments relative to WSIMOD's standard groundwater
   tank?
2. Is any improvement obtained for the right reasons, i.e. do karst
   parameters matter more where karst is more developed?
3. Can the node be scaled to ungauged catchments and used to compare management
   options across agencies under uncertainty?

# 2. Data

**Flows.** Daily flows (mm/day) for the 51 stations of the Irish Hydrometric
Reference Network v2 (O'Connor et al., 2026; Zenodo 13943987), with the
network's published GR4J/ANN modelled flows and 2.5/97.5 % quantiles used as a
benchmark.

**Climate.** 272 Met Éireann daily stations open since 1990 or earlier (rain),
five long-record synoptic stations (temperature) and Met Éireann Penman PE (bias
check).

**Catchment properties.** GSI karst landform database (> 12,000 landforms) and
traced underground connections (568 traces); GSI bedrock aquifer map (1:100,000)
and groundwater recharge map (1:40,000); EPA river network routes, WFD river
sub-basins and sub-catchments; CORINE Land Cover 2024.

**Water quality.** EPA Load Reduction Indicator data (2025): annual
flow-weighted mean total oxidised nitrogen (TON) for 20 catchments, 1990-2024.

All datasets are CC BY 4.0. GSI groundwater-flooding products (CC BY-NC-ND) were
excluded.

# 3. Methods

## 3.1 Catchments and forcing

Each gauge was snapped to the EPA river network. The network was traversed
upstream and the matching Cycle-3 river sub-basins dissolved. The snap was chosen
among candidate segments within 1 km to best match the IHRN catchment area.
Median absolute area error was 1.9 %; 45 of 51 catchments were within 10 %. Four
of the six that were not (Fergus, Black/Shrule, Robe, Dalgan) are western karst
catchments, consistent with groundwater divides that differ from topographic
ones.

Catchment rainfall was computed by inverse-distance-squared weighting of the
nearest eight gauges at a lattice of points inside each catchment, renormalised
daily over reporting gauges. It was then scaled so the 1981-2010 mean matches
the IHRN standard average annual rainfall (median factor 1.01, range 0.80-1.34).
Temperature used a −6.5 °C/km lapse rate to the mean catchment elevation. PET
used Oudin et al. (2005), multiplied by 0.936 to match Met Éireann Penman PE
(daily r = 0.83-0.87 at five synoptic stations).

A karst index (0-1) combines three GSI indicators, min-max scaled over the 583
WFD sub-catchments:

- the fraction on karstified aquifers (Rk, Lk);
- log karst-landform density;
- the fraction of karstified bedrock where rock is at or near the surface.

## 3.2 Models

Both models share a soil store, $R = P (S/S_{max})^\beta$, with ET reduced below
70 % of $S_{max}$. A fraction φ of $R$ goes to a quickflow tank. In the baseline,
the remainder recharges a single linear tank with residence time $k_g$, exactly
WSIMOD's `Groundwater` node.

In KARST-WSI, recharge enters an epikarst store $E$ ($q_e = E/k_e$). A fraction
$f_c$ goes to conduits $C$; the remainder, less an inter-catchment exchange
$\gamma (1-f_c) q_e$, goes to the matrix $M$. Conduit and matrix exchange
$\alpha (M - C)$, which reverses sign in floods. Conduit storage above $C_{th}$
spills to a turlough store $T$, which returns $T/k_t$ to the conduits. River
flow is $q_q + C/k_c + M/k_m$.

An earlier version made exchange proportional to matrix storage. It let storage
grow exponentially when the optimiser chose a net import, and three catchments
failed in validation. The flux-proportional form is bounded, and a regression
test now guards against the earlier failure.

The node is implemented as a WSIMOD `Node` subclass (`KarstGroundwater`) with a
numba twin for speed. Tests confirm agreement to 10⁻⁹ mm/day, and water and
nitrogen mass balance to 10⁻⁶.

## 3.3 Calibration, uncertainty and regionalisation

Parameters were fitted by differential evolution (seed 42; 120 generations ×
12·D population), maximising KGE (Gupta et al., 2009). The calibration period
was 1983-2002 (1981-82 warm-up) and the validation period 2003-2022. This
amounted to 1.18 million model runs.

Sensitivity used Sobol total-order indices (N = 256; 3,584 runs per catchment)
and Morris screening (40 trajectories). The "right for the right reasons" test
(Kirchner, 2006) correlates the karst-parameter share of total sensitivity with
the karst index. GLUE (Beven and Binley, 1992) used 5,000 Latin-hypercube
samples with a behavioural threshold of KGE ≥ best − 0.05.

Regionalisation was tested by leave-one-catchment-out. It compared:

- random-forest prediction of each parameter from twelve nationally available
  attributes;
- a three-donor attribute-similarity ensemble;
- the spatially nearest donor.

## 3.4 Nitrate

Recharge carries a concentration
$c_{in} = 100\,(E_{ar} f_{ar} + E_{ps} f_{ps} + E_{bg} f_{other})/R$ mg/l, from
export coefficients in kg N/ha/yr divided by mean effective rainfall $R$
(mm/yr). Quickflow carries $f_q c_{in}$, and the epikarst receives
$f_{dil} c_{in}$. All stores are fully mixed, and the matrix attenuates at rate
$k_d$. Six global parameters were fitted on ten catchments whose IHRN gauge
covers 49-95 % of the EPA catchment (calibration 1990-2006, validation
2007-2022), with leave-one-catchment-out tests. A first formulation using total
farmland fraction as a concentration over-predicted the wet, extensively grazed
Fergus and Moy by about 190 % and was replaced.

## 3.5 Decision layer

States of the world combine four climate futures with ten behavioural parameter
sets. The climate futures are delta changes to winter rain, summer rain and
temperature: current; moderate 2050 (+8 %, −12 %, +1 °C); severe 2080 (+15 %,
−25 %, +2.5 °C); and drier (−5 %, −15 %, +1.5 °C).

Portfolios combine three levers:

- farm N-export reduction (0, 15 or 30 %);
- summer abstraction (2 or 6 % of mean flow);
- karst flood storage enhancement ($C_{th}$ × 0.5, $k_t$ × 2), standing in for
  turlough and wetland management.

The four objectives are:

- flood: mean annual maximum daily flow;
- supply: percentage of summer days on which the abstraction leaves the
  current-climate Q95 in the river;
- nitrate: mean flow-weighted TON;
- farming: a stated index, $100 - 50 \cdot N_{red} - 2 \cdot NFM$.

The targets are flood ≤ 105 % of status quo; supply ≥ status quo − 5 points;
nitrate ≤ 2.6 mg/l N (the EPA level of 11.5 mg/l NO₃); farming ≥ 85.
Robustness is the share of states in which a portfolio meets all four targets
(Lempert et al., 2006; Herman et al., 2015).

A multilayer perceptron (32-16 units) was trained on 3,000 runs with continuous
inputs. It was validated by grouped five-fold cross-validation that holds out
whole catchments, and exported to JavaScript for the explorer.

# 4. Results

## 4.1 Performance

| | Baseline WSIMOD | KARST-WSI | IHRN GR4J/ANN* |
|---|---|---|---|
| Median KGE, calibration | 0.891 | 0.913 | n/a |
| Median KGE, validation | 0.844 | **0.867** | 0.892 |
| Worst validation KGE | 0.626 | **0.708** | 0.746 |
| Median log-NSE, validation | 0.709 | 0.713 | 0.898 |

*Fitted on the full record with ANN post-processing; not a split-sample result.

KARST-WSI improved 44 of 51 catchments. The largest gains were the Fergus
(+0.26), Bandon (+0.10), Graney at Scarriff (+0.10, a lake-dominated catchment
where the turlough store acts as lake storage) and Boyle (+0.07). Gains were not
monotonic in the karst index (Spearman ρ = −0.19). Signature errors were similar
for the baseflow index (10 vs 12 %) and recession constant (3 vs 3 %). Both
models under-predict flashiness, a consequence of lumped daily simulation.

## 4.2 Sensitivity, uncertainty and identifiability

The quickflow split φ dominates sensitivity everywhere. Among the karst
parameters, conduit residence time $k_c$ matters throughout. Inter-catchment
exchange γ is influential only in the Fergus, the catchment with the most traced
connections (11 internal traces).

The karst share of total sensitivity correlates weakly with the karst index
(ρ = 0.27, p = 0.06). Behavioural distributions of $f_c$, α and γ are broad,
and $k_c$ and $C_{th}$ are better constrained. GLUE bands cover a median of 39 %
of validation days (relative width 0.26), against 15 % for the IHRN quantile
bands. Parameter uncertainty alone under-represents total uncertainty.

## 4.3 Ungauged prediction

Leave-one-out median validation KGE was 0.793 for random-forest parameter
prediction and 0.791 for similarity donors, against 0.739 for the nearest donor
and 0.867 when calibrated. The most predictable parameters were $S_{max}$
(ρ = 0.69), $C_{th}$ (0.43) and $k_c$ (0.38); $f_c$, α and γ were not predictable.
The fitted model was applied to all 583 WFD sub-catchments.

## 4.4 Nitrate

Calibrated export coefficients were 115 kg N/ha/yr for arable land and
28 kg N/ha/yr for pasture. The arable value is high relative to the literature
and likely absorbs unrepresented tillage intensity in the south-east. Simulated
mean TON reproduced the cross-catchment pattern (Pearson 0.85, Spearman 0.75),
including the low values of the karstic Fergus (0.70 vs 0.69 mg/l N) and Moy.
Median absolute bias was 28 % in validation and 38 % for unseen catchments.
Interannual correlation was weak (median r ≈ 0.2), because nitrogen inputs were
held constant in time.

## 4.5 Decisions under uncertainty

Climate dominates. No portfolio meets the flood target in more than 7 % of
2050/2080 states, and supply reliability falls from 84 % to 62 % under the
severe scenario. The most robust portfolio (30 % N reduction, 2 % abstraction)
meets all four targets in 20 % of states. Next is 15 % N reduction with karst
flood storage (17 %). The flood-storage lever reduces mean annual maxima by
about 1 % and raises supply reliability by 0.5-1.8 points. The effect is small
but consistent, because it releases stored winter water during recessions.
Portfolios with 6 % abstraction meet all targets in at most 3 % of states. The
surrogate reached R² 0.85 (flood), 0.67 (supply) and 0.91 (nitrate) on held-out
catchments.

# 5. Discussion and limitations

A single parsimonious node, added to WSIMOD and calibrated with open data,
improves national-scale simulation and makes karst processes available to an
integrated, multi-agency decision analysis. Four limits frame the result.

**Lumped, daily structure.** There is no in-catchment routing or spatially
distributed karst.

**Identifiability.** Conduit versus matrix routing, and γ, are not identified
by flow alone. In non-karst catchments the "conduit" store behaves as generic
fast groundwater, and γ absorbs water-balance and input errors. Spring and
turlough level data (for example GSI turlough monitoring) and hydrochemistry
would constrain them.

**No coupling of existing models.** The Gort pipe-network model is not public.
A next step is to couple it, or emulate it, as a WSIMOD node and use it to
constrain $C_{th}$ and $k_t$.

**Decision layer.** The levers, abstraction levels and farming index are
illustrative assumptions, and the climate scenarios are deltas, not downscaled
projections.

These limits map directly onto a research agenda: a distributed national
WSIMOD model; coupling of Irish karst models; uncertainty that includes input
and structural error; and co-designed objective functions with the agencies.


# Figures

![Figure 1. Workflow.](../results/figures/fig23_pipeline_overview.png){ width=95% }


![Figure 2. The KARST-WSI node.](../results/figures/fig24_karst_node_schematic.png){ width=95% }


![Figure 3. Karst index for 583 WFD sub-catchments and the 51 gauged catchments.](../results/figures/fig01_karst_index_map.png){ width=95% }


![Figure 4. Validation KGE against the karst index, and gain per catchment.](../results/figures/fig04_baseline_vs_karst_by_index.png){ width=95% }


![Figure 5. Validation-year hydrographs for two karst catchments.](../results/figures/fig06_hydrographs_karst_catchments.png){ width=95% }


![Figure 6. Sobol total-order sensitivity of calibration KGE.](../results/figures/fig10_sobol_heatmap.png){ width=95% }


![Figure 7. Karst-parameter share of sensitivity against the karst index.](../results/figures/fig11_right_for_right_reasons.png){ width=95% }


![Figure 8. Behavioural parameter distributions (identifiability).](../results/figures/fig13_posterior_karst_parameters.png){ width=95% }


![Figure 9. Leave-one-out skill in ungauged catchments.](../results/figures/fig14_regionalisation.png){ width=95% }


![Figure 10. Annual flow-weighted nitrate, observed and simulated.](../results/figures/fig16_nitrate_timeseries.png){ width=95% }


![Figure 11. Share of states meeting all targets, by portfolio and climate.](../results/figures/fig18_scenario_matrix.png){ width=95% }


![Figure 12. Robustness of the 12 portfolios.](../results/figures/fig20_robustness_ranking.png){ width=95% }


![Figure 13. Surrogate accuracy on held-out catchments.](../results/figures/fig21_surrogate_accuracy.png){ width=95% }

# Data and code availability

Code (MIT) and all derived tables: https://github.com/sohumdhole/KARST-WSI.
WSIMOD: BSD-3-Clause. Data: IHRN v2 (Zenodo 13943987), Met Éireann, Geological
Survey Ireland and EPA, all CC BY 4.0. Contains Irish Public Sector Data
licensed under a Creative Commons Attribution 4.0 International licence.

# References

Beven, K. and Binley, A. (1992). The future of distributed models: model calibration and uncertainty prediction. *Hydrological Processes*, 6(3), 279-298.

Dobson, B., Liu, L. and Mijic, A. (2024). Modelling water quantity and quality for integrated water cycle management with the Water Systems Integrated Modelling framework (WSIMOD) software. *Geoscientific Model Development*, 17, 4495-4513.

Gill, L. W. et al. (2013). Characterization of hydrogeological connections in a lowland karst network using time series analysis of water levels in ephemeral groundwater-fed lakes (turloughs). *Journal of Hydrology*, 499.

Gupta, H. V., Kling, H., Yilmaz, K. K. and Martinez, G. F. (2009). Decomposition of the mean squared error and NSE performance criteria: implications for improving hydrological modelling. *Journal of Hydrology*, 377, 80-91.

Hartmann, A., Goldscheider, N., Wagener, T., Lange, J. and Weiler, M. (2014). Karst water resources in a changing world: review of hydrological modeling approaches. *Reviews of Geophysics*, 52, 218-242.

Herman, J. D., Reed, P. M., Zeff, H. B. and Characklis, G. W. (2015). How should robustness be defined for water systems planning under change? *Journal of Water Resources Planning and Management*, 141(10), 04015012.

Kirchner, J. W. (2006). Getting the right answers for the right reasons: linking measurements, analyses, and models to advance the science of hydrology. *Water Resources Research*, 42, W03S04.

Lempert, R. J., Groves, D. G., Popper, S. W. and Bankes, S. C. (2006). A general, analytic method for generating robust strategies and narrative scenarios. *Management Science*, 52(4), 514-528.

Morrissey, P. J. et al. (2020). Modelling groundwater flooding in a lowland karst catchment. *Journal of Hydrology*, 580, 124361.

Morrissey, P., Nolan, P., McCormack, T., Johnston, P., Naughton, O. and Gill, L. (2021). Impacts of climate change on groundwater flooding and ecohydrology in lowland karst. *Hydrology and Earth System Sciences*, 25.

O'Connor, P., Murphy, C. and Cahill, N. (2026). The Irish Hydrometric Reference Network, Version 2.0. *Geoscience Data Journal*, 13, e70075.

Oudin, L., Hervieu, F., Michel, C., Perrin, C., Andréassian, V., Anctil, F. and Loumagne, C. (2005). Which potential evapotranspiration input for a lumped rainfall-runoff model? *Journal of Hydrology*, 303, 290-306.

Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M. and Tarantola, S. (2010). Variance based sensitivity analysis of model output. *Computer Physics Communications*, 181, 259-270.

Storn, R. and Price, K. (1997). Differential evolution: a simple and efficient heuristic for global optimization over continuous spaces. *Journal of Global Optimization*, 11, 341-359.
