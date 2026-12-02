# Power BI report (KARST-WSI.pbip)

Nine pages: **1 National overview · 2 Model performance · 3 Uncertainty · 4 Water quality · 5 Decision explorer ·
6 Catchment atlas · 7 Ungauged prediction · 8 Karst parameters · 9 Climate stress test** (86 visuals, 64 measures).
Visual types: cards, dropdown slicers, scatter (including a lat/lon catchment map), donut, treemap, gauge, ribbon,
area, line, clustered and 100% stacked bars and columns, tables and matrices. Each page has its own colour scheme,
checked for colour-blind separation. Data: `powerbi/data/*.csv` (11 gold tables built by `scripts/s09b_powerbi_data.py`).

## Open it

1. Update Power BI Desktop to the latest version.
2. If prompted, enable *File → Options and settings → Options → Preview features → Power BI Project (.pbip) save option* (and TMDL), then restart.
3. Double-click `KARST-WSI.pbip`.
4. *Home → Transform data → Edit parameters* → set **DataFolder** to the full path of `powerbi\data\` **ending with a backslash**
   (default: `C:\Users\Sohum\OneDrive\Documents\KARST-WSI\powerbi\data\`).
5. *Home → Refresh*.
6. Optional: *View → Themes → Browse for themes* → `KARST-WSI_theme.json` (same palette as the figures).
7. Save as `.pbix` (*File → Save as*) for sharing, and *File → Export → Export to PDF* for the PDF of all pages.

The project files were generated as code and could not be opened in Power BI Desktop when they were created. If a visual shows an error,
delete it and rebuild it from the same fields (listed in each visual's title); the semantic model and measures are the important part.

## Measures

64 DAX measures, including: validation KGE (mean and median) per model, KGE gain, catchments improved, monthly flows,
flow signatures, Sobol total-order sensitivity, GLUE and IHRN band coverage (median), observed/simulated TON and bias,
nitrate pathway shares, portfolio robustness and target pass rates, climate-specific supply and flood change,
land-cover shares, leave-one-out KGE per regionalisation method, and calibrated karst parameters.
