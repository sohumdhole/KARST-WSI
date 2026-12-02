"""Shared data loading."""
import glob
import numpy as np, pandas as pd

RAW = "data/raw_local"
PET_BIAS = 0.936  # Oudin -> Met Eireann Penman PE ratio (results/tables/t03_pet_check.csv)
WARMUP = ("1981-01-01", "1982-12-31")
CAL = ("1983-01-01", "2002-12-31")
VAL = ("2003-01-01", "2022-12-31")


def load_flows(kind="Observed"):
    f = glob.glob(f"{RAW}/*{kind}_Flows.txt")
    f = [x for x in f if "Quantile" not in x][0] if kind != "q" else f[0]
    df = pd.read_csv(f, sep="\t")
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date"]).set_index("Date")
    df.columns = [int(c.split()[0]) for c in df.columns]
    return df.apply(pd.to_numeric, errors="coerce").loc["1981":"2022"]


def load_quantile(q):
    f = glob.glob(f"{RAW}/*{q}_Quantile_Modelled_Flows.txt")[0]
    df = pd.read_csv(f, sep="\t")
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date"]).set_index("Date")
    df.columns = [int(c.split()[0]) for c in df.columns]
    return df.apply(pd.to_numeric, errors="coerce").loc["1981":"2022"]


def load_forcing():
    f = pd.read_parquet("data/processed/forcing_daily.parquet")
    f.columns = pd.MultiIndex.from_tuples([(int(a), b) for a, b in f.columns])
    return f


def forcing_arrays(f, sid):
    P = f[(sid, "P")].values.astype(float)
    E = f[(sid, "PET")].values.astype(float) * PET_BIAS
    return P, E


def attributes():
    return pd.read_csv("data/processed/catchment_attributes.csv")
