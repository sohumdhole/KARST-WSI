"""Step 1c: catchment attributes incl. the karst index.

A 1 km national point lattice is spatially joined to each GSI / EPA / Corine
layer once; catchment (and WFD sub-catchment) attributes are lattice averages.
Karst index (0-1) = mean of three min-max-scaled indicators:
  (a) fraction of catchment on karstified bedrock aquifers (Rk*, Lk),
  (b) mapped karst landform density (landforms per km2, log-scaled),
  (c) fraction of 'X' vulnerability (rock at/near surface) on karstified bedrock,
      from the GSI recharge map.
Tracer connectivity: number of GSI dye traces entering / leaving the catchment.
"""
import glob
import numpy as np, pandas as pd, geopandas as gpd, pyogrio

RAW = "data/raw_local"

def lattice(gdf_union, step=1000):
    minx, miny, maxx, maxy = gdf_union.total_bounds
    xs, ys = np.meshgrid(np.arange(minx, maxx, step), np.arange(miny, maxy, step))
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(xs.ravel(), ys.ravel()), crs=gdf_union.crs)
    return pts[pts.within(gdf_union.union_all())].reset_index(drop=True)

def join_chunked(pts, path, cols, chunk=250_000):
    n = pyogrio.read_info(path)["features"]
    res = pd.DataFrame(index=pts.index, columns=cols, dtype=object)
    crs = pyogrio.read_info(path)["crs"]
    p = pts.to_crs(crs)
    for s in range(0, n, chunk):
        layer = gpd.read_file(path, columns=cols, skip_features=s, max_features=chunk)
        j = gpd.sjoin(p, layer, predicate="within", how="inner")
        j = j[~j.index.duplicated()]
        res.loc[j.index, cols] = j[cols].values
        print(f"   {path.split('/')[-1]}: {min(s+chunk,n)}/{n}")
    return res

def build_lattice(subc):
    pts = lattice(subc)
    print("lattice points", len(pts))
    aq = join_chunked(pts, glob.glob(f"{RAW}/epa_gsi/**/IE_GSI_Bedrock_Aquifers_100K_IE32_ITM.shp", recursive=True)[0], ["AQUIFERCAT"])
    rc = join_chunked(pts, f"{RAW}/rech/IE_GSI_Groundwater_Recharge_40K_IE26_ITM.shp", ["AVRCHMMYR", "RCHCOEFPCT", "VUL_CAT", "RCHMAXCAP"], chunk=200_000)
    import zipfile, os
    if not os.path.exists(f"{RAW}/corine/Corine2024/LAND_CLC24.shp"):
        zipfile.ZipFile(f"{RAW}/Corine2024.zip").extractall(f"{RAW}/corine")
    cinfo = pyogrio.read_info(f"{RAW}/corine/Corine2024/LAND_CLC24.shp")
    print("corine fields", list(cinfo["fields"]))
    code_col = [c for c in cinfo["fields"] if "CODE" in c.upper()][0]
    cl = join_chunked(pts, f"{RAW}/corine/Corine2024/LAND_CLC24.shp", [code_col], chunk=40_000)
    pts["aq"] = aq["AQUIFERCAT"].astype(str)
    pts["karst_aq"] = pts["aq"].str.startswith("Rk") | (pts["aq"] == "Lk")
    pts["rech"] = pd.to_numeric(rc["AVRCHMMYR"], errors="coerce")
    pts["rech_coef"] = pd.to_numeric(rc["RCHCOEFPCT"], errors="coerce")
    pts["vulX"] = rc["VUL_CAT"].astype(str).str.upper().eq("X")
    pts["rech_cap"] = pd.to_numeric(rc["RCHMAXCAP"], errors="coerce").fillna(0) > 0
    clc = pd.to_numeric(cl[code_col], errors="coerce")
    pts["clc"] = clc
    pts["agri"] = clc.between(200, 299)
    pts["pasture"] = clc.eq(231)
    pts["arable"] = clc.between(210, 219)
    pts["forest"] = clc.between(310, 324)
    pts["peat"] = clc.eq(412)
    pts["urban"] = clc.between(100, 199)
    pts.drop(columns="geometry").assign(x=pts.geometry.x, y=pts.geometry.y).to_parquet("data/processed/lattice_1km.parquet")
    return pts

def main():
    subc = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/WFD_Subcatchments.shp", recursive=True)[0]).to_crs("EPSG:2157")
    cat = gpd.read_file("data/processed/catchments.gpkg")
    import os
    cache = "data/processed/lattice_1km.parquet"
    if os.path.exists(cache):
        d = pd.read_parquet(cache)
        pts = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.x, d.y), crs="EPSG:2157")
        print("lattice loaded from cache", len(pts))
    else:
        pts = build_lattice(subc)
    # karst-specific exposure: 'X' vulnerability (rock at/near surface) only where bedrock is karstified
    pts["vulX_karst"] = pts["vulX"] & pts["karst_aq"]

    # --- karst landforms & traces
    kl = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/IE_GSI_Karst_Landforms_40K_IE32_ITM.shp", recursive=True)[0], columns=["KARST_TYPE"]).to_crs("EPSG:2157")
    tr = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/IE_GSI_Traced_Underground_Connections_40K_IE32_ITM.shp", recursive=True)[0]).to_crs("EPSG:2157")
    def summarise(polys, idcol):
        rows = []
        for _, c in polys.iterrows():
            inside = pts.within(c.geometry)
            sub = pts[inside]
            a = c.geometry.area / 1e6
            nk = int(kl.within(c.geometry).sum())
            s_in = tr.geometry.apply(lambda l: c.geometry.contains(gpd.points_from_xy([l.coords[0][0]], [l.coords[0][1]])[0]))
            e_in = tr.geometry.apply(lambda l: c.geometry.contains(gpd.points_from_xy([l.coords[-1][0]], [l.coords[-1][1]])[0]))
            rows.append({idcol: c[idcol], "area_km2": a,
                         "frac_karst_aquifer": sub.karst_aq.mean(), "karst_landforms_per_km2": nk / a,
                         "frac_vuln_X": sub.vulX_karst.mean(), "recharge_mm_yr": sub.rech.mean(),
                         "recharge_coef_pct": sub.rech_coef.mean(), "frac_recharge_capped": sub.rech_cap.mean(),
                         "frac_agri": sub.agri.mean(), "frac_pasture": sub.pasture.mean(), "frac_arable": sub.arable.mean(),
                         "frac_forest": sub.forest.mean(), "frac_peat": sub.peat.mean(), "frac_urban": sub.urban.mean(),
                         "traces_internal": int((s_in & e_in).sum()), "traces_out": int((s_in & ~e_in).sum()),
                         "traces_in": int((~s_in & e_in).sum())})
        df = pd.DataFrame(rows)
        lk = np.log1p(df.karst_landforms_per_km2)
        def mm(s): return (s - s.min()) / (s.max() - s.min() + 1e-12)
        return df, lk, mm
    cdf, lk, mm = summarise(cat, "station")
    # scale karst index on the national sub-catchment distribution so gauges and map share a scale
    sdf, slk, _ = summarise(subc.rename(columns={"Subcatchme": "subcatchment"}), "subcatchment")
    lo_hi = {k: (s.min(), s.max()) for k, s in [("a", sdf.frac_karst_aquifer), ("b", slk), ("c", sdf.frac_vuln_X)]}
    def kidx(df, lkv):
        a = (df.frac_karst_aquifer - lo_hi["a"][0]) / (lo_hi["a"][1] - lo_hi["a"][0])
        b = (lkv - lo_hi["b"][0]) / (lo_hi["b"][1] - lo_hi["b"][0])
        c = (df.frac_vuln_X - lo_hi["c"][0]) / (lo_hi["c"][1] - lo_hi["c"][0])
        return ((a + b + c) / 3).clip(0, 1)
    cdf["karst_index"] = kidx(cdf, lk); sdf["karst_index"] = kidx(sdf, slk)
    meta = pd.read_csv(glob.glob(f"{RAW}/*IHRN_Station_Metadata.txt")[0], sep="\t", encoding="latin-1")
    meta = meta[meta.Stations.notna()]; meta["station"] = meta.Stations.astype(int)
    keep = {"Station Name": "name", "Waterbody": "river", "Catchment": "basin", "SAAR (mm)": "saar", "BFIsoil (index)": "bfisoil",
            "PEAT (Prop)": "peat_fsu", "URBEXT (Prop)": "urbext", "TAYSLO": "slope", "Catchment Elevation Mean (m)": "elev_mean",
            "Latitude": "lat", "Longitude": "lon", "EASTING": "easting", "NORTHING": "northing", "Area (km^2)": "ihrn_area_km2",
            "Q95 Value": "q95_m3s", "Nested Within": "nested_within"}
    cdf = cdf.merge(meta[["station", *keep]].rename(columns=keep), on="station")
    cdf["bfisoil"] = pd.to_numeric(cdf.bfisoil.astype(str).str.replace("*", "", regex=False).str.strip(), errors="coerce")
    cdf.to_csv("data/processed/catchment_attributes.csv", index=False)
    sdf.to_csv("data/processed/subcatchment_attributes.csv", index=False)
    print(cdf[["station", "name", "karst_index", "frac_karst_aquifer", "karst_landforms_per_km2", "frac_vuln_X", "traces_in", "traces_out", "frac_agri"]].sort_values("karst_index").to_string())

if __name__ == "__main__":
    main()
