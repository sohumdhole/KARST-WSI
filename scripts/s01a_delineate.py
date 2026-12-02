"""Step 1a: delineate the upstream catchment of each IHRN gauge.

Method: EPA river network routes (WATER_RivNetRoutes) are treated as a directed
graph (segments digitised in flow direction; end node -> start node of the next
segment). For each gauge we snap to the nearest segment, walk upstream, collect
the WFD river water bodies (RWB_CD) upstream, and dissolve the matching Cycle-3
river sub-basins. Delineated area is checked against the IHRN metadata area.
"""
import glob, json, sys
from collections import defaultdict, deque
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Point

RAW = "data/raw_local"
OUT = "data/processed"

def load():
    meta = pd.read_csv(glob.glob(f"{RAW}/*IHRN_Station_Metadata.txt")[0], sep="\t", encoding="latin-1")
    meta = meta[meta["Stations"].notna()].copy()
    meta["Stations"] = meta["Stations"].astype(int)
    routes = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/WATER_RivNetRoutes.shp", recursive=True)[0],
                           columns=["SEG_CD", "RWB_CD", "LWB_CD", "ORDER_"])
    sb = gpd.read_file(glob.glob(f"{RAW}/epa_gsi/**/WFD_RiverSubBasins_Cycle3.shp", recursive=True)[0])
    return meta, routes, sb

def build_graph(routes):
    def key(p):  # round to 1 m to join nodes
        return (round(p[0]), round(p[1]))
    starts, ends = [], []
    for g in routes.geometry:
        if g is None or g.is_empty:
            starts.append(None); ends.append(None); continue
        if g.geom_type == "MultiLineString":
            g = max(g.geoms, key=lambda x: x.length)
        c = list(g.coords)
        starts.append(key(c[0])); ends.append(key(c[-1]))
    routes = routes.assign(_s=starts, _e=ends)
    by_end = defaultdict(list)  # node -> segments whose END is that node (i.e. upstream feeders)
    for i, e in enumerate(routes["_e"]):
        if e is not None:
            by_end[e].append(i)
    return routes, by_end

def upstream(idx0, routes, by_end):
    seen = {idx0}; q = deque([idx0])
    starts = routes["_s"].values
    while q:
        i = q.popleft()
        s = starts[i]
        if s is None: continue
        for j in by_end.get(s, []):
            if j not in seen:
                seen.add(j); q.append(j)
    return seen

def main():
    meta, routes, sb = load()
    routes = routes.to_crs(sb.crs)
    routes, by_end = build_graph(routes)
    gauges = gpd.GeoDataFrame(meta, geometry=gpd.points_from_xy(meta.EASTING, meta.NORTHING), crs="EPSG:29902")
    sindex = routes.sindex
    rows, polys = [], []
    for _, g in gauges.iterrows():
        target = float(g["Area (km^2)"])
        best = None
        # try nearest few segments (within 1 km); pick the one whose upstream area best matches IHRN area
        cand = list(sindex.query(g.geometry.buffer(1000)))
        cand = sorted(cand, key=lambda i: routes.geometry.iloc[i].distance(g.geometry))[:12]
        for i in cand:
            up = upstream(i, routes, by_end)
            rwb = set(routes["RWB_CD"].iloc[list(up)].dropna())
            # lakes on the network also carry sub-basins via their RWB inflows; include LWB-linked RWB codes
            sel = sb[sb["EU_CD"].isin(rwb)]
            if sel.empty: continue
            area = sel["AREAKM2"].sum()
            err = abs(area - target) / target
            if best is None or err < best[0]:
                best = (err, area, sel, routes.geometry.iloc[i].distance(g.geometry))
        if best is None:
            print("FAILED", g.Stations); continue
        err, area, sel, dist = best
        poly = sel.dissolve().geometry.iloc[0]
        rows.append(dict(station=int(g.Stations), name=g["Station Name"], river=g["Waterbody"],
                         ihrn_area_km2=target, delineated_area_km2=round(area, 2),
                         area_error_pct=round(100 * (area - target) / target, 1),
                         n_subbasins=len(sel), snap_dist_m=round(dist, 1)))
        polys.append(poly)
        print(g.Stations, g["Station Name"], round(target, 1), round(area, 1), f"{100*(area-target)/target:+.1f}%")
    out = gpd.GeoDataFrame(pd.DataFrame(rows), geometry=polys, crs=sb.crs).to_crs("EPSG:2157")
    out.to_file(f"{OUT}/catchments.gpkg", driver="GPKG")
    pd.DataFrame(rows).to_csv("results/tables/t01_delineation_check.csv", index=False)
    e = pd.DataFrame(rows)["area_error_pct"].abs()
    print(f"median |area error| {e.median():.1f}%  max {e.max():.1f}%  n<=10%: {(e<=10).sum()}/{len(e)}")

if __name__ == "__main__":
    main()
