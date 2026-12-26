#!/usr/bin/env python3
"""Download ERA5-Land monthly means over central and northern Luzon (1950 to the latest month) and write
monthly averages over the catchments of the four main irrigation reservoirs.

Request: reanalysis-era5-land-monthly-means, monthly_averaged_reanalysis, area 17.4N-14.7N, 120.4E-121.9E,
variables: runoff, surface runoff, sub-surface runoff, total precipitation, total evaporation.
Sent in 10-year parts (Copernicus refuses requests above its cost limit).

Catchment boxes (approximate rectangles upstream of each dam; the full NetCDF file is kept on Azure so the
areas can be refined later without a new download):
  angat        Angat dam (Bulacan; Metro Manila water and the AMRIS irrigation system): 14.85N-15.15N, 121.10E-121.45E
  pantabangan  Pantabangan dam (Nueva Ecija; UPRIIS):                                 15.75N-16.10N, 120.95E-121.40E
  magat        Magat dam (Isabela-Ifugao; MARIIS):                                    16.25N-16.95N, 120.95E-121.45E
  san_roque    San Roque dam (Pangasinan-Benguet; upper Agno):                        16.15N-16.75N, 120.55E-120.90E

ERA5-Land monthly means give accumulated fields as daily means in metres; they are converted to mm per month.

  python era5land_reservoir_catchments.py OUT_DIR
Writes OUT_DIR/era5land_luzon_reservoirs_monthly.nc and OUT_DIR/era5land_reservoir_catchments_monthly.csv
(month, catchment, runoff_mm, surface_runoff_mm, subsurface_runoff_mm, precip_mm, evaporation_mm).
The key is read from the environment and never printed.
"""
import datetime as dt
import pathlib
import sys
import zipfile

import pandas as pd
import xarray as xr
from ecmwf.datastores import Client

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
today = dt.date.today()
VARS = ["runoff", "surface_runoff", "sub_surface_runoff", "total_precipitation", "total_evaporation"]
BOXES = {"angat": (14.85, 15.15, 121.10, 121.45), "pantabangan": (15.75, 16.10, 120.95, 121.40),
         "magat": (16.25, 16.95, 120.95, 121.45), "san_roque": (16.15, 16.75, 120.55, 120.90)}
client = Client(progress=False, maximum_tries=10)
files = []


def fetch(years, tag):
    req = {"product_type": ["monthly_averaged_reanalysis"], "variable": VARS,
           "year": [str(y) for y in years], "month": [f"{m:02d}" for m in range(1, 13)], "time": ["00:00"],
           "area": [17.4, 120.4, 14.7, 121.9], "data_format": "netcdf", "download_format": "unarchived"}
    raw = out / f"{tag}.download"
    client.retrieve("reanalysis-era5-land-monthly-means", req, str(raw))
    if zipfile.is_zipfile(raw):
        with zipfile.ZipFile(raw) as z:
            for i, n in enumerate(x for x in z.namelist() if x.endswith(".nc")):
                p = out / f"{tag}_{i}.nc"
                p.write_bytes(z.read(n))
                files.append(p)
        raw.unlink()
    else:
        p = out / f"{tag}.nc"
        raw.rename(p)
        files.append(p)
    print(f"{tag}: downloaded", flush=True)


for y0 in range(1950, today.year + 1, 10):
    fetch(range(y0, min(y0 + 10, today.year + 1)), f"y{y0}")


def norm(d):
    t = "valid_time" if "valid_time" in d.dims else "time"
    d = d.rename({t: "time"})
    d = d.assign_coords(time=pd.DatetimeIndex(d.time.values).to_period("M").to_timestamp())
    return d.drop_vars([v for v in ("number", "expver") if v in d.variables])


parts = {}
for f in files:
    parts.setdefault(f.name.split("_")[0], []).append(norm(xr.open_dataset(f)))
ds = xr.concat([xr.merge(v, compat="override") for _, v in sorted(parts.items())], dim="time").sortby("time")
ds.to_netcdf(out / "era5land_luzon_reservoirs_monthly.nc")
for f in files:
    f.unlink()

lat = "latitude" if "latitude" in ds.coords else "lat"
lon = "longitude" if "longitude" in ds.coords else "lon"
names = {"ro": "runoff_mm", "sro": "surface_runoff_mm", "ssro": "subsurface_runoff_mm",
         "tp": "precip_mm", "e": "evaporation_mm"}
days = pd.DatetimeIndex(ds.time.values).days_in_month.values
rows = []
for c, (s, n, w, e) in BOXES.items():
    sub = ds.where((ds[lat] >= s) & (ds[lat] <= n) & (ds[lon] >= w) & (ds[lon] <= e))
    df = pd.DataFrame({"month": pd.DatetimeIndex(ds.time.values).strftime("%Y-%m"), "catchment": c})
    for v, col in names.items():
        if v in sub:
            df[col] = sub[v].mean(dim=[lat, lon], skipna=True).values * 1000 * days
    df["n_cells"] = int(sub[list(names)[0]].isel(time=0).notnull().sum())
    rows.append(df)
pd.concat(rows).round(3).to_csv(out / "era5land_reservoir_catchments_monthly.csv", index=False)
print("done", flush=True)
