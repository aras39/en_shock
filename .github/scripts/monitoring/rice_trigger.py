#!/usr/bin/env python3
"""Early-season rainfall check for rice: the April-July rainfall of the Luzon rice regions, against 1991-2020.

Why: in past El Ninos rice lost harvested area in the dry season after the event (1991-92, 1997-98, 2015-16), which
the direct model has in its data. In 2026, a very dry April-July in Luzon cut the harvested area of the second half of
the onset year by about 13% (Q3 actual, Q4 forecast of the Philippine Statistics Authority), which had not happened in
an onset year before. Since 1979 (the satellite era of ERA5), April-July rainfall of the Luzon rice regions fell 30% or
more below 1991-2020 only in 1983, 1998 and 2026, all in El Nino years, and each time the rice area fell (1983 -9%
and 1998 -14% a year by FAOSTAT; 2026 -13% in the second half). The model cannot learn this threshold from so few
cases, so when the index reaches -30% the rice 1998 stress path of the DEFINE-PH workbook becomes the scenario to use.

Index: monthly ERA5 rainfall of the Luzon regions (Ilocos, Cagayan Valley, Central Luzon, Calabarzon, MIMAROPA, Bicol,
Cordillera), each with the cropland weights of the agricultural build, weighted between regions by their harvested
palay area in Q3 and Q4 of 2021-2025; April to July summed; % departure from the 1991-2020 mean of the same sum.
Years to 2025: the monthly table of the agricultural build (data/processed/weather_region_month.csv). Later months:
the hourly ERA5 files of the monitoring (era5_YYYY_MM.nc, summed over the month), or a CSV of regional monthly
rainfall (region_code, month, tp_mm).

  python rice_trigger.py AGRI_REPO HOURLY_DIR_OR_CSV OUT_CSV
Writes one row per year from 1979: months of April-July observed, the index and whether it reaches the threshold.
"""
import pathlib
import sys

import pandas as pd

LUZON = ["R01", "R02", "R03", "CAR", "R04A", "R05", "MIMAROPA"]
THRESHOLD = -30.0
FIRST = 1979


def regional_from_hourly(hdir: pathlib.Path, cells: pd.DataFrame, after: str) -> pd.DataFrame:
    import xarray as xr
    rows = []
    for f in sorted(hdir.glob("era5_20*.nc")):
        y, m = int(f.stem[5:9]), int(f.stem[10:12])
        if f"{y}-{m:02d}" <= after:
            continue
        ds = xr.open_dataset(f)
        lat = "latitude" if "latitude" in ds.dims else "lat"
        lon = "longitude" if "longitude" in ds.dims else "lon"
        tdim = "valid_time" if "valid_time" in ds.dims else "time"
        t = pd.DatetimeIndex(ds[tdim].values) - pd.Timedelta(hours=1)   # accumulation over the hour ending at t
        keep = (t.year == y) & (t.month == m)
        if keep.sum() < 24 * pd.Timestamp(y, m, 1).days_in_month - 1:
            continue                                                       # incomplete month
        tot = ds["tp"].isel({tdim: keep}).sum(tdim) * 1000.0
        v = tot.sel({lat: xr.DataArray(cells.latitude.values, dims="c"), lon: xr.DataArray(cells.longitude.values, dims="c")},
                    method="nearest").values
        d = cells.assign(tp=v)
        for code, g in d.groupby("region_code"):
            rows.append(dict(region_code=code, month=f"{y}-{m:02d}", tp_mm=(g.tp * g.weight).sum() / g.weight.sum()))
    return pd.DataFrame(rows)


def main(agri, src, out):
    agri, src = pathlib.Path(agri), pathlib.Path(src)
    W = pd.read_csv(agri / "data/processed/weather_region_month.csv", usecols=["region_code", "month", "tp_mm"])
    last = W.month.max()
    cells = pd.read_csv(agri / "data/processed/era5_region_cells.csv")
    cells = cells[(cells.weight > 0) & cells.region_code.isin(LUZON)]
    new = pd.read_csv(src) if src.is_file() else regional_from_hourly(src, cells, last)
    if len(new):
        new = new[new.month > last][["region_code", "month", "tp_mm"]]
    R = pd.concat([W, new])
    R = R[R.region_code.isin(LUZON)]
    R["y"], R["m"] = R.month.str[:4].astype(int), R.month.str[5:7].astype(int)
    rq = pd.read_csv(agri / "data/processed/rice_region_quarter.csv")
    t = rq[(rq.ecosystem == "total") & rq.region_code.isin(LUZON) & rq.period.str[:4].astype(int).between(2021, 2025)
           & rq.period.str[-1].isin(["3", "4"])]
    w = t.groupby("region_code").area_ha.sum()
    w = w / w.sum()
    A = R[R.m.between(4, 7)].assign(w=lambda d: d.region_code.map(w))
    per_month = A.groupby(["y", "m"]).apply(lambda g: (g.tp_mm * g.w).sum() / g.w.sum(), include_groups=False)
    clim = per_month.loc[1991:2020].groupby(level="m").mean()
    rows = []
    for y in sorted({y for y, _ in per_month.index if y >= FIRST}):
        pm = per_month.loc[y]
        months = sorted(pm.index)
        idx = 100 * (pm.sum() / clim.loc[months].sum() - 1)
        rows.append(dict(year=y, months_observed=len(months), luzon_apr_jul_rain_pct=round(idx, 1),
                         threshold_pct=THRESHOLD, reached=bool(len(months) == 4 and idx <= THRESHOLD),
                         reached_so_far=bool(len(months) < 4 and idx <= THRESHOLD)))
    D = pd.DataFrame(rows)
    D.to_csv(out, index=False)
    print(D.tail(5).to_string(index=False))
    print("years at or below the threshold:", D[D.reached].year.tolist())


if __name__ == "__main__":
    main(*sys.argv[1:4])
