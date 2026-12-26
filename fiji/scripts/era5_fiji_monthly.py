#!/usr/bin/env python3
"""Download ERA5 monthly means over Fiji's two main islands (1950 to the latest month) and write cane-belt averages.

Request: reanalysis-era5-single-levels-monthly-means, monthly_averaged_reanalysis, area 15.5S-19.5S, 176.5E-180E
(Viti Levu and Vanua Levu; the cane belt lies west of the 180th meridian, so one box is enough), variables:
total precipitation, 2 m temperature, 2 m dew point, soil water layers 1-2 (0-7 and 7-28 cm), land-sea mask.

Regions (land cells, land-sea mask >= 0.5):
  west_viti_levu  Nadi-Lautoka-Ba-Rakiraki cane belt (Lautoka and Rarawai mills): 17.2S-18.0S, 177.2E-178.3E
  labasa          Labasa mill area, Vanua Levu: 16.2S-16.7S, 179.0E-179.7E
  fiji_land       every land cell in the box

  python era5_fiji_monthly.py OUT_DIR
Writes OUT_DIR/era5_fiji_monthly.nc (as downloaded, unpacked) and OUT_DIR/era5_fiji_cane_belt_monthly.csv
(month, region, rain_mm, t2m_c, d2m_c, swvl1, swvl2). The key is read from the environment and never printed.
"""
import datetime as dt
import pathlib
import sys
import zipfile

import numpy as np
import pandas as pd
import xarray as xr
from ecmwf.datastores import Client

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
today = dt.date.today()
years = [str(y) for y in range(1950, today.year + 1)]
req = {"product_type": ["monthly_averaged_reanalysis"],
       "variable": ["total_precipitation", "2m_temperature", "2m_dewpoint_temperature",
                    "volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2", "land_sea_mask"],
       "year": years, "month": [f"{m:02d}" for m in range(1, 13)], "time": ["00:00"],
       "area": [-15.5, 176.5, -19.5, 180.0], "data_format": "netcdf", "download_format": "unarchived"}
raw = out / "era5_raw.download"
Client(progress=False, maximum_tries=10).retrieve("reanalysis-era5-single-levels-monthly-means", req, str(raw))

files = []
if zipfile.is_zipfile(raw):
    with zipfile.ZipFile(raw) as z:
        for i, n in enumerate(x for x in z.namelist() if x.endswith(".nc")):
            p = out / f"part_{i}.nc"
            p.write_bytes(z.read(n))
            files.append(p)
    raw.unlink()
else:
    p = out / "part_0.nc"
    raw.rename(p)
    files.append(p)
ds = xr.merge([xr.open_dataset(f) for f in files], compat="override")
tname = "valid_time" if "valid_time" in ds.dims else "time"
ds = ds.rename({tname: "time"})
ds.to_netcdf(out / "era5_fiji_monthly.nc")
for f in files:
    f.unlink()

lsm = ds["lsm"].isel(time=0) if "time" in ds["lsm"].dims else ds["lsm"]
land = lsm >= 0.5
lat, lon = ds.latitude, ds.longitude
boxes = {"west_viti_levu": (-18.0, -17.2, 177.2, 178.3), "labasa": (-16.7, -16.2, 179.0, 179.7),
         "fiji_land": (-19.5, -15.5, 176.5, 180.0)}
days = xr.DataArray(pd.DatetimeIndex(ds.time.values).days_in_month, coords={"time": ds.time})
rows = []
for name, (s, n, w, e) in boxes.items():
    mask = land & (lat >= s) & (lat <= n) & (lon >= w) & (lon <= e)
    wgt = np.cos(np.deg2rad(lat)) * mask
    if float(mask.sum()) == 0:
        print(f"{name}: no land cells")
        continue

    def mean(v):
        return (ds[v] * wgt).sum(["latitude", "longitude"]) / wgt.sum()

    df = pd.DataFrame({"month": pd.DatetimeIndex(ds.time.values).strftime("%Y-%m"), "region": name,
                       "rain_mm": (mean("tp") * 1000 * days).values, "t2m_c": (mean("t2m") - 273.15).values,
                       "d2m_c": (mean("d2m") - 273.15).values, "swvl1": mean("swvl1").values,
                       "swvl2": mean("swvl2").values, "land_cells": int(mask.sum())})
    rows.append(df)
res = pd.concat(rows)
res.to_csv(out / "era5_fiji_cane_belt_monthly.csv", index=False, float_format="%.4f")
print(res.groupby("region").agg(first=("month", "min"), last=("month", "max"), cells=("land_cells", "first")))
