"""Hourly ERA5 (t2m, d2m, tp), Nov 2025 - Nov 2026, Philippine box of the stage-1 hourly files, reduced to the
monthly hourly metrics of stage 1 (src/stage1/hourly.py, month_metrics, copied unchanged below, settings of
config.yaml) on the full 0.25 deg grid. One .npz per month is kept (metrics x lat x lon); the hourly files are not."""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd, xarray as xr, cdsapi

H = {"t_star": 35.0, "t_star_extra": [30.0, 32.0], "dry_mm": 1.0, "heavy_mm": 50.0, "utc_offset_hours": 8.0,
     "allow_partial_months": False}
AREA = [21.5, 116.0, 4.5, 127.0]
MONTHS = pd.date_range("2025-11-01", "2026-11-01", freq="MS")
OUT = Path("era5_2026_hourly_metrics"); OUT.mkdir(exist_ok=True)


def sat_vapour_pressure_kpa(t_c):
    return 0.6108 * np.exp(17.27 * t_c / (t_c + 237.3))


def month_metrics(cur, prev, year, month, H, allow_partial):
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
    if len(ok_days) < len(days) and not allow_partial:
        return None, len(ok_days)
    sel_i = np.concatenate([np.where(day_inst == d)[0] for d in ok_days])
    sel_a = np.concatenate([np.where(day_acc == d)[0] for d in ok_days])
    nd = len(ok_days); shp = T.shape[1:]
    Tc = (T[sel_i] - 273.15).reshape(nd, 24, *shp)
    Tdc = (Td[sel_i] - 273.15).reshape(nd, 24, *shp)
    Pd = (np.clip(P[sel_a], 0, None) * 1000.0).reshape(nd, 24, *shp).sum(1)
    vpd = np.clip(sat_vapour_pressure_kpa(Tc) - sat_vapour_pressure_kpa(Tdc), 0, None)
    tmax, tmin = Tc.max(1), Tc.min(1)
    tstar = H["t_star"]; dry = Pd < H["dry_mm"]
    run = np.zeros(shp, np.int16); longest = np.zeros(shp, np.int16)
    for d in range(nd):
        run = (run + 1) * dry[d]; longest = np.maximum(longest, run)
    scale = len(days) / nd
    m = {"TMAX": tmax.mean(0), "TMIN": tmin.mean(0), "EDD": np.clip(Tc - tstar, 0, None).sum((0, 1)) / 24.0 * scale,
         "NHOT": (tmax > tstar).sum(0) * scale, "NDRY": dry.sum(0) * scale, "LDRY": longest.astype(float),
         "N50": (Pd >= H["heavy_mm"]).sum(0) * scale, "VPDMAX": vpd.max(1).mean(0), "VPD": vpd.mean((0, 1))}
    for t in H.get("t_star_extra", []):
        m[f"EDD{t:g}"] = np.clip(Tc - t, 0, None).sum((0, 1)) / 24.0 * scale
        m[f"NHOT{t:g}"] = (tmax > t).sum(0) * scale
    return m, nd


def download(t):
    f = Path(f"/tmp/era5_{t.year}_{t.month:02d}.nc")
    if f.exists():
        return f
    req = {"product_type": ["reanalysis"], "variable": ["2m_temperature", "2m_dewpoint_temperature", "total_precipitation"],
           "year": [str(t.year)], "month": [f"{t.month:02d}"], "day": [f"{d:02d}" for d in range(1, t.days_in_month + 1)],
           "time": [f"{h:02d}:00" for h in range(24)], "data_format": "netcdf", "download_format": "unarchived",
           "area": AREA}
    for attempt in range(3):
        try:
            cdsapi.Client().retrieve("reanalysis-era5-single-levels", req, str(f)); return f
        except Exception as e:
            print(t, "attempt", attempt, str(e)[:300], flush=True); time.sleep(30)
    return None


def read(f):
    import zipfile, tempfile
    with open(f, "rb") as fh:
        is_zip = fh.read(2) == b"PK"
    if is_zip:  # the CDS sends instantaneous and accumulated variables as a zip of two NetCDF files
        tmp = Path(tempfile.mkdtemp())
        with zipfile.ZipFile(f) as zf:
            zf.extractall(tmp)
        ds = xr.merge([xr.open_dataset(x) for x in sorted(tmp.glob("*.nc"))], compat="override")
    else:
        ds = xr.open_dataset(f)
    tn = "valid_time" if "valid_time" in ds.dims else "time"
    out = {v: ds[v].transpose(tn, "latitude", "longitude").values.astype(np.float32) for v in ("t2m", "d2m", "tp")}
    out["time"] = pd.DatetimeIndex(ds[tn].values); out["lat"] = ds.latitude.values; out["lon"] = ds.longitude.values
    return out


prev = None
for t in MONTHS:
    f = download(t)
    if f is None:
        print(t, "not available"); prev = None; continue
    try:
        cur = read(f)
    except Exception as e:
        print(t, 'read failed', repr(e)[:300], flush=True); raise
    m, nd = month_metrics(cur, prev, t.year, t.month, H, False) if prev is not None or t == MONTHS[0] else (None, 0)
    if t == MONTHS[0]:
        m = None  # first month only serves as the previous month of December
    if m is not None:
        names = list(m)
        np.savez_compressed(OUT / f"metrics_{t.year}_{t.month:02d}.npz", values=np.stack([m[k] for k in names]).astype(np.float32),
                            metrics=np.array(names), lat=cur["lat"], lon=cur["lon"], days=np.int32(nd),
                            settings=np.array(json.dumps(H, sort_keys=True)))
        print(t.strftime("%Y-%m"), "ok", nd, "days", flush=True)
    else:
        print(t.strftime("%Y-%m"), "no metrics (first month or incomplete)", nd, flush=True)
    prev = cur
