#!/usr/bin/env python3
"""C3S real-time seasonal forecasts for the 2023-24 El Nino (start months January 2023 to December 2024, leads 1-6,
2 m temperature and dew point, Philippines), for the January 2027 labour review: is the direct C3S route (WBGT from
the forecast temperature and humidity) better than the RONI-based model in 2023-24?

  python forecast_2023.py OUT_DIR [HOURS]
Submits one request per system and year, polls until all have finished or failed (at most HOURS, default 5),
downloads finished ones as {centre}_{system}_f{year}.nc and prints which systems have no forecast for that year
(a system version that was not yet operational). The key is read from the environment and never printed.
"""
import pathlib, shutil, sys, time, zipfile
from ecmwf.datastores import Client

DATASET = "seasonal-monthly-single-levels"
SYSTEMS = [("ecmwf", "51"), ("ukmo", "610"), ("meteo_france", "9"), ("dwd", "22"), ("cmcc", "4"), ("ncep", "2"),
           ("jma", "4"), ("eccc", "4"), ("eccc", "5")]
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
hours = float(sys.argv[2]) if len(sys.argv) > 2 else 5
client = Client(progress=False, maximum_tries=5)
jobs = {}
for c, s in SYSTEMS:
    for y in (2023, 2024):
        req = {"originating_centre": c, "system": s, "variable": ["2m_temperature", "2m_dewpoint_temperature"],
               "product_type": ["monthly_mean"], "year": [str(y)], "month": [f"{m:02d}" for m in range(1, 13)],
               "leadtime_month": [str(i) for i in range(1, 7)], "area": [21, 116, 4, 127],
               "data_format": "netcdf", "download_format": "unarchived"}
        try:
            jobs[(c, s, y)] = client.submit(DATASET, req)
            print(f"submitted {c}_{s} {y}")
        except Exception as e:
            print(f"{c}_{s} {y}: not accepted ({type(e).__name__}: {str(e)[:200]})")
end = time.time() + hours * 3600
pending = dict(jobs)
while pending and time.time() < end:
    for k, r in list(pending.items()):
        st = r.status
        if st == "successful":
            tmp = out / f"tmp_{k[0]}_{k[1]}_{k[2]}"
            r.download(str(tmp))
            stem = f"{k[0]}_{k[1]}_f{k[2]}"
            if zipfile.is_zipfile(tmp):
                with zipfile.ZipFile(tmp) as z:
                    for i, n in enumerate(x for x in z.namelist() if x.endswith(".nc")):
                        with z.open(n) as a, open(out / f"{stem}_{chr(97 + i)}.nc", "wb") as b:
                            shutil.copyfileobj(a, b)
                tmp.unlink()
            else:
                tmp.rename(out / f"{stem}.nc")
            print(f"downloaded {stem}"); del pending[k]
        elif st in ("failed", "rejected", "dismissed", "deleted"):
            try:
                msg = str(r.results)[:200]
            except Exception as e:
                msg = f"{type(e).__name__}: {str(e)[:200]}"
            print(f"{k[0]}_{k[1]} {k[2]}: {st} ({msg})"); del pending[k]
    if pending:
        time.sleep(300)
print("still open:", sorted(f"{c}_{s} {y}" for c, s, y in pending))
