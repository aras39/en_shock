#!/usr/bin/env python3
"""C3S seasonal hindcasts (1993-2016) of 2 m temperature and dew point over the Philippines, reduced to national
monthly means with the labour weights (ERA5 0.25 deg cells of Van's labour grid, population weights within regions,
agricultural employment 2023 between regions; each cell takes the nearest 1-deg C3S grid point).

  python hindcast_national.py VAN_REPO NC_DIR CENTRE SYSTEM OUT_CSV
Writes one row per start year, start month, lead month and member: T and D in degC.
"""
import pathlib
import sys

import numpy as np
import pandas as pd
import xarray as xr

van, nc_dir, centre, system, out = sys.argv[1:6]
suffix = sys.argv[6] if len(sys.argv) > 6 else "m"   # file names {centre}_{system}_{suffix}*.nc
sys.path.insert(0, str(pathlib.Path(van) / "src"))
from stage1 import labour as L  # noqa: E402

cw = pd.read_csv(pathlib.Path(van) / "outputs/labour/cell_weights_17regions.csv")
emp, _ = L.read_regional_employment(pathlib.Path(van) / "data/labour/2025_T11_8.xlsx", "latest")
ag = emp["agriculture"].astype(float)
ag = ag / ag.reindex(cw.code.unique()).sum()
cw["w"] = cw.w_population_in_region * cw.code.map(ag)
cw = cw[cw.w > 0]
cw["w"] = cw.w / cw.w.sum()

rows = []
for f in sorted(pathlib.Path(nc_dir).glob(f"{centre}_{system}_{suffix}*.nc")):
    ds = xr.open_dataset(f)
    lat = "latitude" if "latitude" in ds.dims else "lat"
    lon = "longitude" if "longitude" in ds.dims else "lon"
    pts = ds.sel({lat: xr.DataArray(cw.lat.values, dims="cell"), lon: xr.DataArray(cw.lon.values, dims="cell")},
                 method="nearest")
    wts = xr.DataArray(cw.w.values, dims="cell")
    tname = next(v for v in ds.data_vars if v in ("t2m", "2t", "var167"))
    dname = next(v for v in ds.data_vars if v in ("d2m", "2d", "var168"))
    t = (pts[tname] * wts).sum("cell") - 273.15
    d = (pts[dname] * wts).sum("cell") - 273.15
    df = xr.Dataset({"T": t, "D": d}).to_dataframe().reset_index()
    rows.append(df)
    print(f.name, len(df))
T = pd.concat(rows)
T.insert(0, "system", f"{centre}_{system}")
T.to_csv(out, index=False)
print(T.head())
