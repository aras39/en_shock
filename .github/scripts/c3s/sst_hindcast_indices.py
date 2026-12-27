#!/usr/bin/env python3
"""Nino-3.4 and tropical-mean SST of each C3S hindcast member, from the files of sst_hindcast_queue.py.

  python sst_hindcast_indices.py NC_DIR CENTRE SYSTEM OUT_CSV
Writes one row per start (year, month), lead month and member: valid month, Nino-3.4 mean (5S-5N, 170W-120W) and
tropical mean (20S-20N), both area-weighted (cos latitude) over ocean cells, in degrees C. The relative index (RONI)
and the anomalies are computed afterwards against the hindcast climatology of each system, start month and lead.
"""
import glob
import sys

import numpy as np
import pandas as pd
import xarray as xr

nc_dir, centre, system, out = sys.argv[1:5]
files = sorted(glob.glob(f"{nc_dir}/{centre}_{system}_c*.nc"))
if not files:
    raise SystemExit(f"no files for {centre} {system}")
rows = []
for f in files:
    ds = xr.open_dataset(f)
    v = [k for k in ds.data_vars if k.lower() in ("sst", "sea_surface_temperature")][0]
    da = ds[v]
    lat = "latitude" if "latitude" in da.dims else "lat"
    lon = "longitude" if "longitude" in da.dims else "lon"
    lo = da[lon] % 360
    w = np.cos(np.deg2rad(da[lat]))
    trop = da.weighted(w.fillna(0)).mean([lat, lon], skipna=True)
    box = da.where((da[lat] >= -5) & (da[lat] <= 5) & (lo >= 190) & (lo <= 240))
    nino = box.weighted(w.fillna(0)).mean([lat, lon], skipna=True)
    t = xr.Dataset({"nino34": nino, "tropics": trop}).to_dataframe().reset_index()
    rows.append(t)
d = pd.concat(rows, ignore_index=True)
for c in ("nino34", "tropics"):
    if d[c].mean() > 100:
        d[c] -= 273.15
# lagged-start systems (UK Met Office, NCEP, JMA, BoM) carry the nominal start as indexing_time
init = [c for c in d.columns if "forecast_reference_time" in c or "indexing_time" in c or c == "time"]
if not init:
    raise SystemExit(f"no start-time column among {list(d.columns)}")
init = init[0]
d["start"] = pd.to_datetime(d[init])
lead = [c for c in d.columns if "forecastMonth" in c or "leadtime" in c.lower() or c == "forecast_period"]
if lead:
    d["lead"] = pd.to_numeric(d[lead[0]], errors="coerce")
    if d["lead"].max() > 12:   # hours or days
        d["lead"] = (d["lead"] / d["lead"][d["lead"] > 0].min()).round()
mem = [c for c in d.columns if c in ("number", "realization", "member")][0]
d = d.rename(columns={mem: "member"})
d["valid"] = (d["start"].dt.to_period("M") + d["lead"].astype(int) - 1).astype(str)
d["centre"], d["system"] = centre, system
d = d.dropna(subset=["nino34"])
d[["centre", "system", "start", "lead", "valid", "member", "nino34", "tropics"]].round({"nino34": 4, "tropics": 4}).to_csv(out, index=False)
print(f"{centre} {system}: {len(d)} rows, starts {d.start.min():%Y-%m} to {d.start.max():%Y-%m}, "
      f"{d.member.nunique()} members, leads {sorted(d['lead'].unique())}")
