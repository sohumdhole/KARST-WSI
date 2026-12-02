# Raw data manifest

Raw data are not redistributed in this repository. Download each item below and
place it in `data/raw_local/` with the layout shown. Every item is CC BY 4.0; see
`docs/DATA_LICENCES.md`. Scripts find files by pattern, so a file-name prefix
added by your browser does not matter.

| # | What | Where to get it | Put it at |
|---|---|---|---|
| 1 | IHRN v2 flows: `Observed_Flows.txt`, `Infilled_Flows.txt`, `Modelled_Flows.txt`, `2.5_Quantile_Modelled_Flows.txt`, `97.5_Quantile_Modelled_Flows.txt`, `IHRN_Station_Metadata.txt` | https://zenodo.org/record/13943987 | `data/raw_local/*.txt` |
| 2 | Met Éireann daily station files `dly<station>.csv` + `StationDetails.csv` | run `python tools/fetch_met_eireann.py` on a machine with internet (it downloads all open stations with records since 1990 or earlier) | `data/raw_local/met/` |
| 3 | GSI karst datasets (landforms + traced connections) | https://gsi.geodata.gov.ie/downloads/Groundwater/Data/IE_GSI_Karst_Datasets_40K_IE32_ITM.zip | unzip into `data/raw_local/epa_gsi/` |
| 4 | GSI bedrock aquifers 1:100,000 (all aquifer datasets zip) | https://data.gov.ie/dataset/groundwater-resources-bedrock-aquifers-1100000-ireland-roi-itm | unzip into `data/raw_local/epa_gsi/` |
| 5 | GSI groundwater recharge 1:40,000 | https://data.gov.ie/en_GB/dataset/gsi-groundwater-recharge | unzip into `data/raw_local/rech/` |
| 6 | EPA Catchments Data Package (April 2026) | https://gis.epa.ie/GetData/Download → Water / WFD → (C) General information | unzip into `data/raw_local/epa_gsi/` |
| 7 | EPA WFD Cycle 3 RWB sub-basins | same page → (A) Cycle 3 waterbodies | unzip into `data/raw_local/epa_gsi/` |
| 8 | EPA WFD groundwater bodies, Cycle 3 | same page → (A) | unzip into `data/raw_local/epa_gsi/` |
| 9 | CORINE Land Cover 2024, national | same site → Corine Landcover → "Corine Landcover 2024 - National (ING)" | `data/raw_local/Corine2024.zip` |
| 10 | EPA Load Reduction Indicator data and results 2025 (Excel) | Water / WFD → (D) Published water quality data | `data/raw_local/epa_wq/` |
| 11 | EPA OSPAR RID data 2025 | same section | `data/raw_local/epa_wq/` |

**Tip for the EPA Geoportal:** the emailed download links expire quickly. Open
each link in Chrome on a desktop as soon as it arrives. If Chrome silently
blocks it, change `http://` to `https://` (for example
`https://gis.epa.ie/data/Corine2024.zip`).

**Excluded:** GSI groundwater-flooding products (CC BY-NC-ND 4.0).
