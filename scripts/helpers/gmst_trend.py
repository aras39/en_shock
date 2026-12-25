#!/usr/bin/env python3
"""The global-temperature trend of Stage 1 (config.yaml, model.trend.covariate: gmst).

The trend term of the Stage 1 models was linear in time, zeta (t - 2000). Warming in the Philippines has sped up, so a
straight line through 1950-2025 is too cool today (about 0.2 deg C for mean temperature, 0.35 for night-time
temperature, in a test of the regional series, Dec 2026). With the global-temperature trend the term is
zeta (g(t) - g(2000)), g the global mean surface temperature, smoothed and with its El Nino part removed:

  1. monthly global land and ocean temperature anomaly, NOAA NCEI (NOAAGlobalTemp, Climate at a Glance), from 1950;
  2. the El Nino part removed: the monthly anomaly less a local trend (step 3 on the raw series) is regressed on the
     RONI three months earlier (3-month centred mean of data/indices/roni/roni_nino34_monthly_ersst.csv), and that
     part is subtracted, so that the trend does not take up El Nino's own warming, which the RONI terms carry;
  3. smoothed with a local linear regression (tricube weights, 25% of the months in each window, about 19 years,
     no robustness iterations);
  4. annual means (complete and partial years; the last year is the mean of its months so far).

Writes data/indices/gmst/gmst_trend.csv (year, gmst_trend) and the downloaded series as gmst_noaa_monthly.csv. If the
download fails, the stored copy is used (said in the output).

  python scripts/helpers/gmst_trend.py                       # the settings above
  python scripts/helpers/gmst_trend.py --frac 0.15 --no-enso   # sensitivity: shorter window, no El Nino step
"""
from __future__ import annotations

import argparse
import io
import pathlib
import sys
import urllib.request

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data/indices/gmst"
URL = ("https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/global/time-series/globe/tavg/land_ocean/1/0/"
       "1850-{end}/data.csv")
FRAC = 0.25
LAG = 3


def local_linear(x: np.ndarray, y: np.ndarray, frac: float) -> np.ndarray:
    """Local linear regression with tricube weights on the nearest frac*n points (lowess without robustness steps)."""
    n = len(x)
    k = max(int(np.ceil(frac * n)), 3)
    out = np.empty(n)
    for i in range(n):
        d = np.abs(x - x[i])
        h = np.partition(d, k - 1)[k - 1]
        w = np.clip(1 - (d / h) ** 3, 0, None) ** 3
        X = np.c_[np.ones(n), x - x[i]]
        WX = X * w[:, None]
        out[i] = np.linalg.solve(X.T @ WX, WX.T @ y)[0]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frac", type=float, default=FRAC, help="share of the months in each smoothing window")
    ap.add_argument("--no-enso", action="store_true", help="do not remove the El Nino part (sensitivity)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    raw_f = OUT / "gmst_noaa_monthly.csv"
    try:
        req = urllib.request.Request(URL.format(end=pd.Timestamp.now("UTC").year))
        txt = urllib.request.urlopen(req, timeout=120).read().decode()
        raw_f.write_text(txt)
        print("NOAA global temperature: downloaded")
    except Exception as e:  # noqa: BLE001
        if not raw_f.exists():
            sys.exit(f"NOAA global temperature: download failed ({type(e).__name__}) and no stored copy")
        print(f"NOAA global temperature: download failed ({type(e).__name__}); the stored copy is used")
        txt = raw_f.read_text()
    g = pd.read_csv(io.StringIO(txt), comment="#")
    g.columns = ["ym", "anom"]
    g["date"] = pd.to_datetime(g["ym"].astype(str), format="%Y%m")
    g = g.set_index("date")["anom"].astype(float)
    g = g[g.index >= "1950-01-01"].dropna()

    r = pd.read_csv(ROOT / "data/indices/roni/roni_nino34_monthly_ersst.csv")
    r["date"] = pd.to_datetime(r["month"] + "-01")
    roni = r.set_index("date")["rel_ssta"].rolling(3, center=True, min_periods=1).mean()
    x = roni.shift(LAG).reindex(g.index).to_numpy()

    t = (g.index.year + (g.index.month - 0.5) / 12).to_numpy(float)
    res = g.to_numpy() - local_linear(t, g.to_numpy(), a.frac)
    ok = np.isfinite(x)
    c = 0.0 if a.no_enso else float(np.polyfit(x[ok], res[ok], 1)[0])
    adj = g.to_numpy() - c * np.nan_to_num(x)
    sm = pd.Series(local_linear(t, adj, a.frac), index=g.index)
    ann = sm.groupby(sm.index.year).mean()
    out = pd.DataFrame({"year": ann.index, "gmst_trend": ann.round(4).to_numpy()})
    out.to_csv(OUT / "gmst_trend.csv", index=False)
    print(f"El Nino part removed: {c:.3f} deg C per RONI unit, {LAG} months later; smoothed with {a.frac:.0%} windows")
    print(f"gmst_trend.csv: {out.year.min()}-{out.year.max()} (last month {g.index[-1]:%Y-%m}); "
          + ", ".join(f"{y}: {v:.2f}" for y, v in zip(out.year, out.gmst_trend) if y in (1950, 1980, 2000, 2010, 2020)
                      or y == out.year.max()))


if __name__ == "__main__":
    main()
