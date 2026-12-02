# Data and software licence register

Every input used by KARST-WSI is listed here with its source, licence and the
attribution wording the publisher asks for. No data with a non-derivative or
non-commercial licence is used. Raw data are **not** redistributed in this
repository: `scripts/s00_data_manifest.md` explains how to download each file.

| # | Dataset | Publisher | Used for | Licence |
|---|---|---|---|---|
| 1 | Irish Hydrometric Reference Network v2: daily observed, infilled and modelled river flows + station metadata (Zenodo record 13943987) | O'Connor, Murphy & Cahill, ICARUS, Maynooth University (EPA-funded) | Observed flows for 51 gauges; GR4J/ANN benchmark flows; uncertainty quantiles | CC BY 4.0 |
| 2 | Met Éireann daily station data (`dly*.csv`, 272 stations) and `StationDetails.csv` | Met Éireann | Rainfall, max/min temperature, Penman PE (bias check) | CC BY 4.0 |
| 3 | Groundwater Karst Data Ireland (karst landforms, traced underground connections) | Geological Survey Ireland | Karst index; inter-catchment connectivity | CC BY 4.0 |
| 4 | Groundwater Resources Bedrock Aquifers 1:100,000 | Geological Survey Ireland | Karstified aquifer fraction | CC BY 4.0 |
| 5 | Groundwater Recharge 1:40,000 | Geological Survey Ireland | Recharge, vulnerability, recharge caps | CC BY 4.0 |
| 6 | Catchments Data Package (April 2026): river network routes, sub-catchments, river water bodies | Environmental Protection Agency | Catchment delineation, national map units | CC BY 4.0 |
| 7 | WFD River Sub-basins (Cycle 3) | Environmental Protection Agency | Catchment delineation | CC BY 4.0 |
| 8 | WFD Groundwater Bodies (Cycle 3) | Environmental Protection Agency | Context maps | CC BY 4.0 |
| 9 | OSI Geometric River Network | EPA (from Tailte Éireann/OSi) via EPA Geoportal | Maps | CC BY 4.0 (EPA Geoportal terms) |
| 10 | CORINE Land Cover 2024, national (Ireland) | EPA / Copernicus Land Monitoring Service | Agricultural land fractions, land-use scenarios | CC BY 4.0 (EPA Geoportal terms) |
| 11 | Load Reduction Indicator data and results 2025 | Environmental Protection Agency | Annual nitrate (TON) concentrations and loads for 19 catchments | CC BY 4.0 (EPA Geoportal terms) |
| 12 | OSPAR RID data 2025 | Environmental Protection Agency | Cross-check of riverine nitrogen loads | CC BY 4.0 (EPA Geoportal terms) |

| Software | Licence |
|---|---|
| WSIMOD (Imperial College London; Dobson, Liu & Mijic) | BSD-3-Clause |
| numpy, pandas, scipy, numba, geopandas, shapely, pyogrio, SALib, scikit-learn, matplotlib | BSD / MIT-style permissive licences |

**Excluded on licence grounds:** GSI groundwater-flooding products (historic
flooding, SAR seasonal flood maps, flood probability), which are CC BY-NC-ND 4.0
and do not allow derivative works. The Gort lowlands pipe-network karst model
(Morrissey et al.) is not publicly released; only its published concepts are
cited.

## Required attribution statements

- Contains Irish Public Sector Data (Geological Survey Ireland) licensed under a
  Creative Commons Attribution 4.0 International (CC BY 4.0) licence.
- Contains Irish Public Sector Data (Environmental Protection Agency) licensed
  under a Creative Commons Attribution 4.0 International (CC BY 4.0) licence.
- Contains Irish Public Sector Data (Met Éireann) licensed under a Creative
  Commons Attribution 4.0 International (CC BY 4.0) licence. Data have been
  processed (aggregated to catchment means and bias-scaled); Met Éireann does not
  accept any liability for errors or omissions in the data or for any loss or
  damage arising from their use.
- Irish Hydrometric Reference Network v2 data: O'Connor, P., Murphy, C. &
  Cahill, N. (2024) Daily observed, modelled, and infilled river flows for an
  Irish hydrometric reference network of river flow stations, Zenodo,
  record 13943987, CC BY 4.0. Underlying flows from EPA, OPW and local
  authorities.
- CORINE Land Cover: © European Union, Copernicus Land Monitoring Service,
  distributed for Ireland by the EPA.
- WSIMOD: Dobson, B., Liu, L. & Mijic, A. (2024) Modelling water quantity and
  quality for integrated water cycle management with the Water Systems
  Integrated Modelling framework (WSIMOD) software, Geosci. Model Dev., 17,
  4495-4513.

All derived products in this repository are modified from the originals as
described in the README and the methods note.
