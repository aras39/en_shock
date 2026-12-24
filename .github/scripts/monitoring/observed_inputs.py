"""Observed weather for the monitoring of the current El Nino (forecast against what happened).

Months: from the month before START (the first working hours of a month and the first hours of its daily metrics
are in the UTC month before it) to the latest month whose ERA5 / ERA5T data are out (about five days after the end
of the month). The latest three months are always downloaded again: ERA5T is replaced by the final ERA5 within
about three months.

  hourly    one file per month, era5_YYYY_MM.nc, in HOURLY_DIR (Van's downloader scripts/helpers/download_era5_hourly.py:
            t2m, d2m, sp, u10, v10, ssrd, tp over the Philippine box). Used for the hourly WBGT (labour) and for
            the daily heat and dry-spell metrics of the food model (stage-1 month_metrics, copied unchanged).
  metrics   OUT/hourly_metrics/metrics_YYYY_MM.npz (metrics x lat x lon) for START to the last month.
  monthly   OUT/monthly/era5_mean_<variable>_obs.csv.gz: ERA5 monthly means, START to the last month, for the
            variables of the food model (same dataset and area as the agricultural build).

Usage: python observed_inputs.py VAN_REPO HOURLY_DIR OUT START(YYYY-MM)
Prints the months it covers; exits with an error if no month could be prepared.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

van, hourly_dir, out = map(Path, sys.argv[1:4])
start = pd.Timestamp(sys.argv[4] + "-01")
H = {"t_star": 35.0, "t_star_extra": [30.0, 32.0], "dry_mm": 1.0, "heavy_mm": 50.0, "utc_offset_hours": 8.0}
MONTHLY = {"2m_temperature": "t2m", "2m_dewpoint_temperature": "d2m", "total_precipitation": "tp",
           "volumetric_soil_water_layer_1": "swvl1", "volumetric_soil_water_layer_2": "swvl2",
           "volumetric_soil_water_layer_3": "swvl3", "volumetric_soil_water_layer_4": "swvl4",
           "potential_evaporation": "pev", "evaporation": "e",
           "surface_solar_radiation_downwards": "ssrd", "runoff": "ro"}
REFRESH = 3
# names on the Climate Data Store (CDS) where they differ from the file names (the CDS renamed "evaporation" to
# "total_evaporation" in December 2026; the data are unchanged)
API_NAME = {"evaporation": "total_evaporation"}


def sat_vapour_pressure_kpa(t_c):
    return 0.6108 * np.exp(17.27 * t_c / (t_c + 237.3))


def month_metrics(cur, prev, year, month, H):
    """Stage-1 monthly hourly metrics (src/stage1/hourly.py, month_metrics), unchanged; complete months only."""
    off = pd.Timedelta(hours=H["utc_offset_hours"])
    keep = 10

    def joined(var):
        if prev is None:
            return cur["time"], cur[var]
        return prev["time"][-keep:].append(cur["time"]), np.concatenate([prev[var][-keep:], cur[var]])
    t_inst, T = joined("t2m")
    _, Td = joined("d2m")
    t_acc, P = joined("tp")
    day_inst = (t_inst + off).floor("D")
    day_acc = (t_acc + off - pd.Timedelta(hours=1)).floor("D")
    days = pd.date_range(pd.Timestamp(year, month, 1), periods=pd.Timestamp(year, month, 1).days_in_month, freq="D")
    ok_days = [d for d in days if (day_inst == d).sum() == 24 and (day_acc == d).sum() == 24]
    if len(ok_days) < len(days):
        return None, len(ok_days)
    sel_i = np.concatenate([np.where(day_inst == d)[0] for d in ok_days])
    sel_a = np.concatenate([np.where(day_acc == d)[0] for d in ok_days])
    nd = len(ok_days)
    shp = T.shape[1:]
    Tc = (T[sel_i] - 273.15).reshape(nd, 24, *shp)
    Tdc = (Td[sel_i] - 273.15).reshape(nd, 24, *shp)
    Pd = (np.clip(P[sel_a], 0, None) * 1000.0).reshape(nd, 24, *shp).sum(1)
    vpd = np.clip(sat_vapour_pressure_kpa(Tc) - sat_vapour_pressure_kpa(Tdc), 0, None)
    tmax, tmin = Tc.max(1), Tc.min(1)
    tstar = H["t_star"]
    dry = Pd < H["dry_mm"]
    run = np.zeros(shp, np.int16)
    longest = np.zeros(shp, np.int16)
    for d in range(nd):
        run = (run + 1) * dry[d]
        longest = np.maximum(longest, run)
    scale = len(days) / nd
    m = {"TMAX": tmax.mean(0), "TMIN": tmin.mean(0), "EDD": np.clip(Tc - tstar, 0, None).sum((0, 1)) / 24.0 * scale,
         "NHOT": (tmax > tstar).sum(0) * scale, "NDRY": dry.sum(0) * scale, "LDRY": longest.astype(float),
         "N50": (Pd >= H["heavy_mm"]).sum(0) * scale, "VPDMAX": vpd.max(1).mean(0), "VPD": vpd.mean((0, 1))}
    for t in H.get("t_star_extra", []):
        m[f"EDD{t:g}"] = np.clip(Tc - t, 0, None).sum((0, 1)) / 24.0 * scale
        m[f"NHOT{t:g}"] = (tmax > t).sum(0) * scale
    return m, nd


def read(f):
    with xr.open_dataset(f) as ds:
        tn = "valid_time" if "valid_time" in ds.dims else "time"
        o = {v: ds[v].transpose(tn, "latitude", "longitude").values.astype(np.float32) for v in ("t2m", "d2m", "tp")}
        o["time"] = pd.DatetimeIndex(ds[tn].values)
        o["lat"], o["lon"] = ds.latitude.values, ds.longitude.values
    return o


def hourly_file(t):
    return hourly_dir / f"era5_{t.year}_{t.month:02d}.nc"


def download_hourly(t):
    f = hourly_file(t)
    for attempt in range(2):
        r = subprocess.run([sys.executable, str(van / "scripts/helpers/download_era5_hourly.py"), "--start", str(t.year),
                            "--end", str(t.year), "--months", str(t.month), "--outdir", str(hourly_dir)])
        if r.returncode == 0 and f.exists() and f.stat().st_size > 0:
            return True
        f.unlink(missing_ok=True)
        time.sleep(20)
    return False


def main():
    hourly_dir.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.utcnow().tz_localize(None)
    last = (now - pd.Timedelta(days=6)).to_period("M").to_timestamp() - pd.DateOffset(months=1)
    months = pd.date_range(start - pd.DateOffset(months=1), last, freq="MS")
    for t in months[-REFRESH:]:
        hourly_file(t).unlink(missing_ok=True)          # ERA5T: always the latest version
    have = []
    for t in months:
        if hourly_file(t).exists() or download_hourly(t):
            have.append(t)
        else:
            print(f"{t:%Y-%m}: hourly ERA5 not available")
    if not have:
        sys.exit("no hourly month could be downloaded")

    mdir = out / "hourly_metrics"
    mdir.mkdir(parents=True, exist_ok=True)
    prev, done = None, []
    for t in months:
        if t not in have:
            prev = None
            continue
        cur = read(hourly_file(t))
        if t >= start and prev is not None:
            m, nd = month_metrics(cur, prev, t.year, t.month, H)
            if m is not None:
                names = list(m)
                np.savez_compressed(mdir / f"metrics_{t.year}_{t.month:02d}.npz",
                                    values=np.stack([m[k] for k in names]).astype(np.float32), metrics=np.array(names),
                                    lat=cur["lat"], lon=cur["lon"], days=np.int32(nd),
                                    settings=np.array(json.dumps(H, sort_keys=True)))
                done.append(t)
            else:
                print(f"{t:%Y-%m}: incomplete month ({nd} complete days)")
        prev = cur
    if not done:
        sys.exit("no complete month of hourly metrics")
    last_ok = done[-1]

    import cdsapi
    mo = out / "monthly"
    mo.mkdir(parents=True, exist_ok=True)
    mm = pd.date_range(start, last_ok, freq="MS")
    c = cdsapi.Client()
    for var, short in MONTHLY.items():
        parts = []
        for year in sorted({t.year for t in mm}):
            req = {"product_type": ["monthly_averaged_reanalysis"], "variable": [API_NAME.get(var, var)], "year": [str(year)],
                   "month": [f"{t.month:02d}" for t in mm if t.year == year], "time": ["00:00"],
                   "data_format": "netcdf", "download_format": "unarchived", "area": [22, 116, 4, 127.5]}
            nc = Path(f"/tmp/obs_{short}_{year}.nc")
            for attempt in range(3):
                try:
                    c.retrieve("reanalysis-era5-single-levels-monthly-means", req, str(nc))
                    break
                except Exception as e:  # noqa: BLE001
                    print(var, year, "attempt", attempt, str(e)[:200])
                    time.sleep(30)
            else:
                sys.exit(f"{var} {year}: monthly means not available")
            with xr.open_dataset(nc) as ds:
                parts.append(ds.to_dataframe().reset_index())
        df = pd.concat(parts)
        if short not in df:  # a renamed variable: its one data column under the usual short name
            data = [k for k in df.columns if k not in ("valid_time", "time", "latitude", "longitude", "expver", "number")]
            df = df.rename(columns={data[0]: short})
        tcol = "valid_time" if "valid_time" in df else "time"
        keep = [k for k in df.columns if k in (tcol, "latitude", "longitude", "expver", short)]
        df[keep].to_csv(mo / f"era5_mean_{var}_obs.csv.gz", index=False, float_format="%.6g")
    print(f"observed weather: {start:%Y-%m} to {last_ok:%Y-%m} (hourly months {len(have)}, metrics {len(done)})")


if __name__ == "__main__":
    main()
