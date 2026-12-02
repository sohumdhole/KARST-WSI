"""
fetch_met_eireann.py  -  KARST-WSI Batch 2 helper (run on your own laptop)

Downloads Met Eireann daily station data (CC BY 4.0) for every station that is
still open and has been recording since 1990 or earlier, then zips everything
into met_eireann_daily.zip for upload.

Requirements: Python 3.8+ only (standard library, no installs needed).
Run:          python fetch_met_eireann.py
Output:       met_eireann_daily.zip  (upload this file)

Licence of the data: Creative Commons Attribution 4.0 (Met Eireann).
"""
import csv
import io
import os
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
import zipfile

BASES = ["https://cli.fusio.net/cli/climate_data/webdata/",
         "https://clidata.met.ie/cli/climate_data/webdata/"]
OUT_DIR = "met_eireann_daily"
MAX_OPEN_YEAR = 1990   # station must have opened by this year
MIN_CLOSE_YEAR = 2015  # or, if closed, closed no earlier than this
UA = {"User-Agent": "Mozilla/5.0 (KARST-WSI research download)"}


def get(name, timeout=15):
    """Try each mirror; return bytes or None. Gives up fast on missing files."""
    for base in BASES:
        try:
            req = urllib.request.Request(base + name, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if len(data) > 200:
                return data
        except urllib.error.HTTPError:
            return None          # server answered "not found": no need to try mirror
        except Exception:
            pass
    return None


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Downloading station list ...")
    details = get("StationDetails.csv")
    if details is None:
        print("Could not download StationDetails.csv. Check your internet and try again.")
        return
    with open(os.path.join(OUT_DIR, "StationDetails.csv"), "wb") as f:
        f.write(details)

    text = details.decode("utf-8", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    header = [h.strip().lower() for h in rows[0]]
    print("Columns:", header)

    def col(*keys):
        for i, h in enumerate(header):
            if all(k in h for k in keys):
                return i
        return None

    # Met Eireann's file labels the station NUMBER column "station name"
    i_num = col("number")
    if i_num is None and "station name" in header:
        i_num = header.index("station name")
    if i_num is None:
        i_num = col("station", "no")
    i_open = col("open")
    i_close = col("close")
    if i_num is None or i_open is None or i_close is None:
        print("Unexpected StationDetails format; send me StationDetails.csv instead.")
        return

    targets = []
    for r in rows[1:]:
        if len(r) <= max(i_num, i_open, i_close):
            continue
        num, opened, closed = r[i_num].strip(), r[i_open].strip(), r[i_close].strip()
        try:
            opened_y = int(float(opened))
        except ValueError:
            continue
        still_open = closed.lower() in ("", "0", "(null)", "null", "none")
        if not still_open:
            try:
                still_open = int(float(closed)) >= MIN_CLOSE_YEAR
            except ValueError:
                still_open = False
        if still_open and opened_y <= MAX_OPEN_YEAR and num:
            targets.append(num)

    targets = sorted(set(targets), key=lambda x: int(x) if x.isdigit() else 0)
    print(f"{len(targets)} open long-record stations to fetch")

    ok, failed = 0, []
    todo = []
    for num in targets:
        if os.path.exists(os.path.join(OUT_DIR, f"dly{num}.csv")):
            ok += 1
        else:
            todo.append(num)
    print(f"{ok} already downloaded, {len(todo)} to go (6 at a time)")

    def fetch(num):
        data = get(f"dly{num}.csv")
        if data is not None:
            with open(os.path.join(OUT_DIR, f"dly{num}.csv"), "wb") as f:
                f.write(data)
        return num, data is not None

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(fetch, n) for n in todo]
        for k, fut in enumerate(as_completed(futures), 1):
            num, good = fut.result()
            if good:
                ok += 1
            else:
                failed.append(num)
            if k % 10 == 0 or k == len(todo):
                print(f"  {k}/{len(todo)} checked ({ok} files so far, {len(failed)} not available)")

    with open(os.path.join(OUT_DIR, "download_log.txt"), "w") as f:
        f.write(f"downloaded {ok}\nnot available: {','.join(failed)}\n")

    print("Zipping ...")
    with zipfile.ZipFile("met_eireann_daily.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for fn in os.listdir(OUT_DIR):
            z.write(os.path.join(OUT_DIR, fn), fn)
    size = os.path.getsize("met_eireann_daily.zip") / 1e6
    print(f"Done: {ok} stations, met_eireann_daily.zip = {size:.1f} MB. Upload it.")


if __name__ == "__main__":
    main()
