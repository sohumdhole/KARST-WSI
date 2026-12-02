"""Step 1b: catchment-average daily rainfall, temperature and PET (1981-2022).

Rain: inverse-distance-squared weighting of Met Eireann daily gauges (nearest 8
stations to each of a ~2 km grid of points inside the catchment), renormalised
each day over stations that reported, then scaled so the 1981-2010 mean matches
the IHRN catchment SAAR (corrects orographic under-catch of valley gauges).
Temperature: IDW of the nearest 4 temperature stations, lapse-rate corrected
(-6.5 C/km) to mean catchment elevation. PET: Oudin et al. (2005) from Tmean and
extraterrestrial radiation; checked against Met Eireann Penman PET ('pe').
"""
import glob, io, re
import numpy as np, pandas as pd, geopandas as gpd

RAW = "data/raw_local"
T0, T1 = "1981-01-01", "2022-12-31"
DATES = pd.date_range(T0, T1, freq="D")

def read_dly(path):
    txt = open(path, encoding="latin-1").read().splitlines()
    head = next(i for i, l in enumerate(txt) if l.lower().startswith("date,"))
    meta = "\n".join(txt[:head])
    df = pd.read_csv(io.StringIO("\n".join(txt[head:])), low_memory=False)
    df.columns = [c.strip().lower() for c in df.columns]
    df["date"] = pd.to_datetime(df["date"], format="%d-%b-%Y", errors="coerce")
    df = df.dropna(subset=["date"]).drop_duplicates("date").set_index("date")
    out = {}
    for v in ["rain", "maxtp", "mintp", "pe"]:
        if v in df:
            s = pd.to_numeric(df[v].astype(str).str.strip(), errors="coerce")
            out[v] = s
    return pd.DataFrame(out)

def read_station_details(path):
    """StationDetails.csv has unquoted commas inside some names, so parse from both ends."""
    recs = []
    for line in open(path, encoding="latin-1").read().splitlines()[1:]:
        p = line.split(",")
        if len(p) < 10: continue
        recs.append(dict(county=p[0], num=int(p[1]), name=",".join(p[2:-7]), **{"height(m)": p[-7]},
                         easting=p[-6], northing=p[-5], latitude=p[-4], longitude=p[-3],
                         open_year=p[-2], close_year=p[-1]))
    st = pd.DataFrame(recs).drop_duplicates("num").set_index("num")
    for c in ["height(m)", "easting", "northing", "latitude", "longitude"]:
        st[c] = pd.to_numeric(st[c], errors="coerce")
    return st

def main():
    st = read_station_details(f"{RAW}/met/StationDetails.csv")
    series = {v: {} for v in ["rain", "maxtp", "mintp", "pe"]}
    for f in sorted(glob.glob(f"{RAW}/met/dly*.csv")):
        num = int(re.findall(r"dly(\d+)", f)[0])
        if num not in st.index: continue
        d = read_dly(f).reindex(DATES)
        for v in d.columns:
            if d[v].notna().sum() > 3650:  # >=10 years of data in window
                series[v][num] = d[v]
    mats = {v: pd.DataFrame(s) for v, s in series.items()}
    for v, m in mats.items():
        print(v, m.shape, f"{m.notna().mean().mean():.0%} complete")
    gauges = gpd.read_file("data/processed/catchments.gpkg").to_crs("EPSG:29902")
    meta = pd.read_csv(glob.glob(f"{RAW}/*IHRN_Station_Metadata.txt")[0], sep="\t", encoding="latin-1")
    meta = meta[meta.Stations.notna()].set_index(meta.Stations.dropna().astype(int))
    stxy = st[["easting", "northing", "height(m)"]].astype(float)

    def idw(mat, pts, k, power=2):
        cols = mat.columns.values
        xy = stxy.loc[cols, ["easting", "northing"]].values
        W = np.zeros(len(cols))
        for p in pts:
            d = np.hypot(xy[:, 0] - p[0], xy[:, 1] - p[1])
            nn = np.argsort(d)[:k]
            w = 1 / np.maximum(d[nn], 500) ** power
            W[nn] += w / w.sum()
        W /= len(pts)
        use = W > 1e-4
        M = mat.values[:, use]; Wu = W[use]
        avail = ~np.isnan(M)
        num = np.nansum(np.where(avail, M, 0) * Wu, axis=1)
        den = (avail * Wu).sum(axis=1)
        out = np.where(den > 0.3, num / np.where(den > 0, den, 1), np.nan)  # need >=30% of weight
        return pd.Series(out, index=mat.index), cols[use], Wu

    lat_rad = None
    rows, forcing = [], {}
    for _, g in gauges.iterrows():
        sid = int(g.station); poly = g.geometry
        minx, miny, maxx, maxy = poly.bounds
        step = max(2000, np.sqrt(poly.area / 60))
        xs, ys = np.meshgrid(np.arange(minx, maxx, step), np.arange(miny, maxy, step))
        from shapely import contains_xy
        inside = contains_xy(poly, xs.ravel(), ys.ravel())
        pts = np.c_[xs.ravel()[inside], ys.ravel()[inside]]
        if len(pts) < 3:
            c = poly.representative_point(); pts = np.array([[c.x, c.y]])
        rain, rcols, _ = idw(mats["rain"], pts, k=8)
        rain = rain.interpolate(limit=3).fillna(rain.groupby(rain.index.dayofyear).transform("mean"))
        saar = float(meta.loc[sid, "SAAR (mm)"])
        base = rain.loc["1981":"2010"].mean() * 365.25
        f = float(np.clip(saar / base, 0.8, 1.35))
        rain = rain * f
        elev = float(meta.loc[sid, "Catchment Elevation Mean (m)"])
        tm = {}
        for v in ["maxtp", "mintp"]:
            mat = mats[v]
            # lapse-rate adjust each station to catchment elevation before IDW
            adj = mat + (-0.0065) * (elev - stxy.loc[mat.columns, "height(m)"].values)
            tm[v], _, _ = idw(adj, pts, k=4)
        tmean = ((tm["maxtp"] + tm["mintp"]) / 2).interpolate(limit=5)
        tmean = tmean.fillna(tmean.groupby(tmean.index.dayofyear).transform("mean"))
        # Oudin PET
        lat = float(meta.loc[sid, "Latitude"]); phi = np.deg2rad(lat)
        J = DATES.dayofyear.values
        dr = 1 + 0.033 * np.cos(2 * np.pi * J / 365); delta = 0.409 * np.sin(2 * np.pi * J / 365 - 1.39)
        ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1, 1))
        Ra = 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws))  # MJ/m2/d
        pet = np.where(tmean.values + 5 > 0, Ra / (2.45 * 1000) * (tmean.values + 5) / 100 * 1000, 0)
        forcing[sid] = pd.DataFrame({"P": rain.values, "T": tmean.values, "PET": pet}, index=DATES)
        rows.append(dict(station=sid, rain_scale_factor=round(f, 3), n_rain_stations=len(rcols),
                         P_mm_yr=round(rain.mean() * 365.25), PET_mm_yr=round(pet.mean() * 365.25),
                         T_mean=round(tmean.mean(), 2), saar=saar))
    fdf = pd.concat(forcing, axis=1)
    fdf.to_parquet("data/processed/forcing_daily.parquet")
    s = pd.DataFrame(rows); s.to_csv("results/tables/t02_forcing_summary.csv", index=False)
    print(s.describe().round(2).to_string())
    # PET check vs Met Eireann Penman PE at synoptic stations
    pe = mats["pe"]; chk = []
    for num in pe.columns:
        tx = (mats["maxtp"].get(num) + mats["mintp"].get(num)) / 2 if num in mats["maxtp"] else None
        if tx is None: continue
        lat = float(st.loc[num, "latitude"]); phi = np.deg2rad(lat); J = DATES.dayofyear.values
        dr = 1 + 0.033 * np.cos(2 * np.pi * J / 365); delta = 0.409 * np.sin(2 * np.pi * J / 365 - 1.39)
        ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1, 1))
        Ra = 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws))
        ou = pd.Series(np.where(tx + 5 > 0, Ra / 2.45 * (tx + 5) / 100, 0), index=DATES)
        both = pd.concat([ou, pe[num]], axis=1).dropna()
        if len(both) > 3650:
            chk.append(dict(station=num, oudin_mm_yr=both.iloc[:, 0].mean() * 365.25, penman_mm_yr=both.iloc[:, 1].mean() * 365.25,
                            r_daily=both.corr().iloc[0, 1]))
    c = pd.DataFrame(chk); c.to_csv("results/tables/t03_pet_check.csv", index=False)
    print("PET check:\n", c.describe().round(2).to_string())

if __name__ == "__main__":
    main()
