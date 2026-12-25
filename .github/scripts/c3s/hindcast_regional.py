#!/usr/bin/env python3
"""C3S seasonal hindcasts (1993-2016) of the water and radiation variables over the Philippines, reduced to the 16
regions of the agricultural channel with the cropland weights of Stage 1 (each 0.25 deg cell takes the nearest
C3S grid point). Precipitation is converted to mm per month.

  python hindcast_regional.py WEIGHTS_CSV NC_DIR CENTRE SYSTEM OUT_CSV
"""
import pathlib
import sys

import pandas as pd
import xarray as xr

wcsv, nc_dir, centre, system, out = sys.argv[1:6]
suffix = sys.argv[6] if len(sys.argv) > 6 else "w"   # file names {centre}_{system}_{suffix}*.nc
cw = pd.read_csv(wcsv)
cw = cw[cw.w_cropland > 0]
rows = []
for f in sorted(pathlib.Path(nc_dir).glob(f"{centre}_{system}_{suffix}*.nc")):
    ds = xr.open_dataset(f)
    lat = "latitude" if "latitude" in ds.dims else "lat"
    lon = "longitude" if "longitude" in ds.dims else "lon"
    pts = ds.sel({lat: xr.DataArray(cw.lat.values, dims="cell"), lon: xr.DataArray(cw.lon.values, dims="cell")},
                 method="nearest")
    for code, g in cw.groupby("code"):
        idx = [list(cw.index).index(i) for i in g.index]
        wts = xr.DataArray((g.w_cropland / g.w_cropland.sum()).values, dims="cell")
        sub = pts.isel(cell=idx)
        d = {v: (sub[v] * wts).sum("cell") for v in sub.data_vars if {"cell"} <= set(sub[v].dims)}
        df = xr.Dataset(d).to_dataframe().reset_index()
        df.insert(0, "code", code)
        rows.append(df)
    print(f.name)
R = pd.concat(rows)
if "tprate" in R:                                   # m/s mean rate -> mm per month (30.4 days)
    R["P_mm_month"] = R.pop("tprate") * 1000 * 86400 * 30.4
R.insert(0, "system", f"{centre}_{system}")
R.to_csv(out, index=False)
print(R.head())
