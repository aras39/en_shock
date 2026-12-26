#!/usr/bin/env python3
"""Monthly rainfall by region (16 regions, cropland weights of the agricultural build) from the hourly ERA5 files
of the monitoring, 2025-01 to the latest month, so that 2026 can be set against the 1950-2025 monthly table.
  python rain_2026.py HOURLY_DIR CELLS_CSV OUT_CSV
"""
import pathlib
import sys

import pandas as pd
import xarray as xr

hdir, cells, out = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
w = pd.read_csv(cells)
w = w[w.weight > 0]
rows = []
for f in sorted(hdir.glob("era5_20*.nc")):
    y, m = int(f.stem[5:9]), int(f.stem[10:12])
    if y < 2025:
        continue
    ds = xr.open_dataset(f)
    lat = "latitude" if "latitude" in ds.dims else "lat"
    lon = "longitude" if "longitude" in ds.dims else "lon"
    tdim = "valid_time" if "valid_time" in ds.dims else "time"
    tp = ds["tp"]
    # accumulations: the hour ending at 00 UTC of day 1 belongs to the month before; keep the hours of this month
    t = pd.DatetimeIndex(ds[tdim].values) - pd.Timedelta(hours=1)
    keep = (t.year == y) & (t.month == m)
    tot = tp.isel({tdim: keep}).sum(tdim) * 1000.0
    pts = tot.sel({lat: xr.DataArray(w.latitude.values, dims="c"), lon: xr.DataArray(w.longitude.values, dims="c")},
                  method="nearest").values
    d = w.assign(tp=pts, wt=w.weight)
    for code, g in d.groupby("region_code"):
        rows.append(dict(region_code=code, month=f"{y}-{m:02d}", tp_mm=(g.tp * g.wt).sum() / g.wt.sum(),
                         hours=int(keep.sum())))
    print(f.name, int(keep.sum()), "hours")
pd.DataFrame(rows).to_csv(out, index=False)
