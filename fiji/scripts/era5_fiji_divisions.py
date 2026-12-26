#!/usr/bin/env python3
"""Average the ERA5 monthly file over Fiji's four divisions (no new download: reads era5_fiji_monthly.nc).

Divisions (land cells; land-sea mask >= 0.5, or >= 0.2 for the small islands of the Eastern Division):
  western   Viti Levu west of 178.15E (Ba, Ra, Nadroga-Navosa)          17.2S-18.4S, 177.0E-178.15E
  central   Viti Levu east of 178.15E (Naitasiri, Rewa, Tailevu, Namosi, Serua)  17.4S-18.4S, 178.15E-178.8E
  northern  Vanua Levu and Taveuni                                        16.0S-17.1S, 178.4E-180.0E
  eastern   Kadavu (18.8S-19.3S, 177.8E-178.8E) and Lomaiviti (17.5S-18.0S, 178.7E-179.5E)

  python era5_fiji_divisions.py ERA5_NC OUT_CSV
Writes month, division, rain_mm, t2m_c, swvl1, swvl2, land_cells.
"""
import sys

import numpy as np
import pandas as pd
import xarray as xr

ds = xr.open_dataset(sys.argv[1])
lsm = ds["lsm"]
lat, lon = ds.latitude, ds.longitude
days = xr.DataArray(pd.DatetimeIndex(ds.time.values).days_in_month, coords={"time": ds.time})
boxes = {"western": [(-18.4, -17.2, 177.0, 178.15)], "central": [(-18.4, -17.4, 178.15, 178.8)],
         "northern": [(-17.1, -16.0, 178.4, 180.0)], "eastern": [(-19.3, -18.8, 177.8, 178.8), (-18.0, -17.5, 178.7, 179.5)]}
rows = []
for name, bx in boxes.items():
    inbox = sum(((lat >= s) & (lat <= n) & (lon >= w) & (lon <= e)).astype(int) for s, n, w, e in bx) > 0
    mask = inbox & (lsm >= (0.2 if name == "eastern" else 0.5))
    wgt = np.cos(np.deg2rad(lat)) * mask
    nc = int(mask.sum())
    if nc == 0:
        print(f"{name}: no land cells")
        continue

    def mean(v):
        return (ds[v] * wgt).sum(["latitude", "longitude"]) / wgt.sum()

    rows.append(pd.DataFrame({"month": pd.DatetimeIndex(ds.time.values).strftime("%Y-%m"), "division": name,
                              "rain_mm": (mean("tp") * 1000 * days).values, "t2m_c": (mean("t2m") - 273.15).values,
                              "swvl1": mean("swvl1").values, "swvl2": mean("swvl2").values, "land_cells": nc}))
res = pd.concat(rows)
res.to_csv(sys.argv[2], index=False, float_format="%.4f")
print(res.groupby("division").agg(first=("month", "min"), last=("month", "max"), cells=("land_cells", "first")))
