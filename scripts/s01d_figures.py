"""Step 1 figures: karst index maps, tracer connections, attribute overview."""
import sys, glob
import numpy as np, pandas as pd, geopandas as gpd
sys.path.insert(0, "src")
from karstwsi.plotstyle import plt, save, SEQ_CMAP, KARST, BASE, TEXT2, OBS

RAW = "data/raw_local"
cat = gpd.read_file("data/processed/catchments.gpkg")
att = pd.read_csv("data/processed/catchment_attributes.csv")
cat = cat.merge(att[["station", "karst_index", "traces_in", "traces_out", "frac_karst_aquifer", "bfisoil"]], on="station")
subc = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/WFD_Subcatchments.shp", recursive=True)[0]).to_crs("EPSG:2157")
satt = pd.read_csv("data/processed/subcatchment_attributes.csv")
subc = subc.merge(satt[["subcatchment", "karst_index"]], left_on="Subcatchme", right_on="subcatchment")
kl = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/IE_GSI_Karst_Landforms_40K_IE32_ITM.shp", recursive=True)[0], columns=["KARST_TYPE"]).to_crs("EPSG:2157")
tr = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/IE_GSI_Traced_Underground_Connections_40K_IE32_ITM.shp", recursive=True)[0]).to_crs("EPSG:2157")
outline = subc.dissolve()
kl = kl[kl.within(outline.geometry.iloc[0])]  # Republic of Ireland only, matching the sub-catchments

# Fig 1: national karst index + gauged catchments
fig, axs = plt.subplots(1, 2, figsize=(10, 6.2))
ax = axs[0]
subc.plot(column="karst_index", cmap=SEQ_CMAP, vmin=0, vmax=0.6, ax=ax, linewidth=0.1, edgecolor="white")
kl.plot(ax=ax, markersize=0.15, color="#191919", alpha=0.35)
ax.set_title("Karst index by WFD sub-catchment (n = 583)\nwith GSI karst landforms (dots)", loc="left")
ax.set_axis_off()
ax = axs[1]
outline.plot(ax=ax, color="#f3f3f3", edgecolor="#bdbdbd", linewidth=0.5)
cs = cat.sort_values("ihrn_area_km2", ascending=False)
cs.plot(column="karst_index", cmap=SEQ_CMAP, vmin=0, vmax=0.6, ax=ax, edgecolor="white", linewidth=0.6)
pts = gpd.GeoDataFrame(att, geometry=gpd.points_from_xy(att.easting, att.northing), crs="EPSG:29902").to_crs("EPSG:2157")
pts.plot(ax=ax, color=OBS, markersize=6)
labels = {27002: ("Fergus at Ballycorey", (-95, -25)), 30002: ("Black (Shrule) at Ower Br.", (-120, -5)),
          26005: ("Suck at Derrycahill", (40, -20)), 26108: ("Boyle at Boyle Abbey Br.", (-30, 45))}
for sid, (lab, off) in labels.items():
    p = pts[pts.station == sid].geometry.iloc[0]
    ax.annotate(lab, (p.x, p.y), xytext=off, textcoords="offset points", fontsize=7, color=TEXT2,
                arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6))
ax.set_title("51 gauged IHRN catchments (dots = gauges)\nlabelled: four of the most karstic", loc="left")
ax.set_axis_off()
sm = plt.cm.ScalarMappable(cmap=SEQ_CMAP, norm=plt.Normalize(0, 0.6))
cb = fig.colorbar(sm, ax=axs, orientation="horizontal", fraction=0.04, pad=0.02, aspect=50)
cb.set_label("Karst index (0 = none, 1 = most karstic in Ireland)")
fig.text(0.01, 0.005, "Contains Irish Public Sector Data (Geological Survey Ireland; EPA) licensed under CC BY 4.0.", fontsize=6, color=TEXT2)
save(fig, "fig01_karst_index_map")

# Fig 2: traced underground connections crossing catchment boundaries
fig, ax = plt.subplots(figsize=(6.2, 7))
outline.plot(ax=ax, color="#f3f3f3", edgecolor="#bdbdbd", linewidth=0.5)
cat.plot(ax=ax, color="#cce3fd", edgecolor="white", linewidth=0.5)
for g in tr.geometry:
    c = list(g.coords)
    ax.annotate("", xy=c[-1][:2], xytext=c[0][:2], arrowprops=dict(arrowstyle="-|>", color=KARST, lw=0.8, mutation_scale=6))
ax.set_title(f"{len(tr)} GSI dye traces (arrows: sink to spring)\nover the 51 gauged catchments", loc="left")
ax.set_axis_off()
fig.text(0.01, 0.01, "Contains Irish Public Sector Data (Geological Survey Ireland) licensed under CC BY 4.0.", fontsize=6, color=TEXT2)
save(fig, "fig02_tracer_connections")

# Fig 3: karst index against catchment attributes
dl = pd.read_csv("results/tables/t01_delineation_check.csv")
a = att.merge(dl[["station", "area_error_pct"]], on="station")
a["abs_area_error_pct"] = a.area_error_pct.abs()
fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
for ax, (col, lab) in zip(axs, [("bfisoil", "BFIsoil (FSU soil baseflow index)"), ("abs_area_error_pct", "|Topographic − IHRN area| (%)"),
                                ("frac_agri", "Agricultural land fraction (CORINE 2024)")]):
    ax.scatter(a.karst_index, a[col], s=18, color=KARST, edgecolor="white", linewidth=0.6)
    ax.set_xlabel("Karst index"); ax.set_ylabel(lab)
    rho = a[["karst_index", col]].corr("spearman").iloc[0, 1]
    ax.set_title(f"Spearman ρ = {rho:.2f}", loc="left")
save(fig, "fig03_karst_index_vs_attributes")
print("figures 1-3 written")
