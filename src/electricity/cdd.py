"""Daily cooling degree days and temperatures by grid from hourly ERA5 t2m (electricity note, Eqs. 1-2).

Same definitions as Van's scripts/helpers/electricity_daily.py (dev_Van 40db708), so that our values for the
months after his record (2026) can sit next to his observed_daily_3grids.csv:
- Hourly cell temperatures rounded to 0.01 deg C, as Van stores them (int16 x 100) before Eq. 1.
- Philippine days (PHT = UTC + 8): day D runs from D-1 16:00 to D 15:00 UTC; only complete days are kept.
- Eq. 1, for each cell: CDD_T* = (1/24) sum over the 24 hours of max(0, T_h - T*), before any averaging.
- Eq. 2: population-weighted mean over the grid, with Van's cell-region pieces and their weights in the grid
  (cell_weights_17regions.csv, w_population_in_grid: NCR in, MIMAROPA out). TMEAN, TMAX and TMIN are the
  weighted means of each cell's daily mean, maximum and minimum.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

GRIDS = ["Luzon", "Visayas", "Mindanao"]
BASES = [22, 23, 24, 25, 26]
WEIGHTS = Path(__file__).resolve().parents[2] / "data/reference/van/40db708/electricity/cell_weights_17regions.csv"


def grid_weights(path=WEIGHTS, col="w_population_in_grid") -> pd.DataFrame:
    """Cell-region pieces with their population weight in the grid (zero rows dropped)."""
    w = pd.read_csv(path)
    return w[w[col] > 0][["cell", "lat", "lon", "code", "grid", col]].rename(columns={col: "w"})


def hourly_cells(files, w: pd.DataFrame, decimals=2) -> pd.DataFrame:
    """Hourly t2m (deg C, rounded as Van's store) of the weighted cells, indexed by PHT time, one column per
    piece of w."""
    parts = []
    for f in files:
        with xr.open_dataset(f) as d:
            t = d["t2m"].sel(latitude=xr.DataArray(w.lat.values, dims="piece"),
                             longitude=xr.DataArray(w.lon.values, dims="piece"), method="nearest", tolerance=1e-3)
            parts.append(pd.DataFrame(np.round(t.values.astype(float) - 273.15, decimals),
                                      index=pd.DatetimeIndex(t.valid_time.values)))
    h = pd.concat(parts).sort_index()
    h = h[~h.index.duplicated()]
    h.index = h.index + pd.Timedelta(hours=8)
    return h


def daily_grid(h: pd.DataFrame, w: pd.DataFrame, bases=BASES) -> pd.DataFrame:
    """Hourly cell table (PHT) -> daily values by grid; days with fewer than 24 hours are dropped."""
    day = h.index.normalize()
    n = pd.Series(1, index=h.index).groupby(day).sum()
    full = n.index[n == 24]
    h = h[day.isin(full)]
    T = h.to_numpy().reshape(len(full), 24, h.shape[1])          # (days, 24, pieces)
    vals = {f"CDD{b}": np.clip(T - b, 0, None).mean(1) for b in bases}
    vals.update(TMEAN=T.mean(1), TMAX=T.max(1), TMIN=T.min(1))
    out = []
    for g in GRIDS:
        m = (w.grid == g).to_numpy()
        wg = w.w.to_numpy()[m] / w.w.to_numpy()[m].sum()
        out.append(pd.DataFrame({"date": full, "grid": g, **{k: v[:, m] @ wg for k, v in vals.items()}}))
    out = pd.concat(out)
    out["grid"] = pd.Categorical(out.grid, GRIDS, ordered=True)
    out = out.sort_values(["date", "grid"]).reset_index(drop=True)
    out["grid"] = out.grid.astype(str)
    return out


def hourly_grid(h: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
    """Population-weighted hourly temperature by grid (as Van's observed_hourly_3grids.csv.gz)."""
    out = {}
    for g in GRIDS:
        m = (w.grid == g).to_numpy()
        wg = w.w.to_numpy()[m] / w.w.to_numpy()[m].sum()
        out[g] = h.to_numpy()[:, m] @ wg
    return pd.DataFrame(out, index=h.index)
