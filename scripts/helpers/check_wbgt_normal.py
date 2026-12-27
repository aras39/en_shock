#!/usr/bin/env python3
"""Check of the 'normal' WBGT behind the labour heat-stress loss under the observed weather (Alper, 28 Dec 2026).

The observed-weather loss of 2024Q2 is close to zero, although April-May 2024 was very hot in the Philippines. For
chosen months this prints, for the national (labour-weighted) WBGT in the sun and the shade, median and 90th
percentile of the working hours:

  observed      O(y)                 the month's observed value (fields of the WBGT models)
  clim 91-20    mean of O over 1991-2020 for that month (no trend)
  normal        W_hat(x = 0; y)      model, neutral climate modes, global-temperature trend of year y
  normal, g22   the same with the trend fitted on data up to 2022 and extended with its last 10-year slope
  fitted        W_hat(x_obs; y)      model with the observed RONI of the time
  El Nino part  fitted - normal      what the model attributes to El Nino in that month

and the differences observed - normal, observed - clim. Writes outputs/delivery/check_wbgt_normal.csv.
  python scripts/helpers/check_wbgt_normal.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/helpers"))
from stage1 import config as C  # noqa: E402
from stage1 import engine as EN  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import wbgt as WB  # noqa: E402

MONTHS = (["1987-0%d" % m for m in (3, 4, 5)] + ["1998-0%d" % m for m in (3, 4, 5)]
          + ["2016-0%d" % m for m in (3, 4, 5)] + ["2019-0%d" % m for m in (3, 4, 5)]
          + ["2024-0%d" % m for m in (3, 4, 5, 6)])


def gmst_cut():
    import gmst_trend as G
    g = pd.read_csv(ROOT / "data/indices/gmst/gmst_noaa_monthly.csv", comment="#")
    g.columns = ["ym", "anom"]
    g["date"] = pd.to_datetime(g.ym.astype(str), format="%Y%m")
    g = g.set_index("date").anom.astype(float)
    g = g[(g.index >= "1950-01-01") & (g.index < "2023-01-01")].dropna()
    r = pd.read_csv(ROOT / "data/indices/roni/roni_nino34_monthly_ersst.csv")
    r["date"] = pd.to_datetime(r.month + "-01")
    roni = r.set_index("date").rel_ssta.rolling(3, center=True, min_periods=1).mean()
    x = roni.shift(G.LAG).reindex(g.index).to_numpy()
    t = (g.index.year + (g.index.month - 0.5) / 12).to_numpy(float)
    res = g.to_numpy() - G.local_linear(t, g.to_numpy(), G.FRAC)
    ok = np.isfinite(x)
    c = float(np.polyfit(x[ok], res[ok], 1)[0])
    sm = pd.Series(G.local_linear(t, g.to_numpy() - c * np.nan_to_num(x), G.FRAC), index=g.index)
    ann = sm.groupby(sm.index.year).mean()
    sl = np.polyfit(ann.index[-10:], ann.values[-10:], 1)[0]
    for y in range(2023, 2028):
        ann.loc[y] = ann.loc[2022] + sl * (y - 2022)
    return ann


def main():
    cfg = C.load()
    models = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "scripts/helpers/labour_wbgt_hourly.py")
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    D = F.Data(cfg, FW["fields"], D0.cwb_clim, D0.weights, D0.P)
    ws = F.weight_sets(cfg)["labour"][0]
    Wm = D.W(ws)
    w = Wm.sum(axis=0)
    w = w / w.sum()                                        # national weights of the cells
    tr = pd.read_csv(ROOT / cfg["model"]["trend"]["file"])
    full = dict(zip(tr.year, tr.gmst_trend))
    cut = gmst_cut()
    rows = []
    for ds in MONTHS:
        d = pd.Timestamp(ds + "-01")
        for e in WB.ENVS:
            for q in (50, 90):
                v = f"WBGT{e}_P{q}"
                mdl = models[(v, d.month)]
                Fv = FW["fields"][v]
                Fv = Fv[Fv.index.month == d.month]
                Fv = Fv.set_axis(Fv.index.year)                   # observed values of the fields, physical units
                if d.year not in Fv.index:
                    continue
                o = float(Fv.loc[d.year].to_numpy() @ w)
                clim = float(np.mean([Fv.loc[yy].to_numpy() @ w for yy in range(1991, 2021) if yy in Fv.index]))
                x0 = np.zeros(len(mdl.x_names()))
                EN.set_gmst(list(full), list(full.values()))
                normal = float(mdl.physical(x0, float(d.year))[0] @ w)
                fy, fv = F.historical_fitted(D, mdl)
                fy = np.asarray(fy)
                fitted = float(np.asarray(fv)[fy == d.year][0] @ w) if d.year in fy else np.nan
                EN.set_gmst(list(cut.index), list(cut.values))
                normal22 = float(mdl.physical(x0, float(d.year))[0] @ w)
                EN.set_gmst(list(full), list(full.values()))
                rows.append(dict(month=ds, variable=v, observed=o, clim_1991_2020=clim, normal=normal,
                                 normal_trend_to_2022=normal22, fitted=fitted, elnino_part=fitted - normal,
                                 obs_minus_normal=o - normal, obs_minus_normal22=o - normal22,
                                 obs_minus_clim=o - clim))
    out = pd.DataFrame(rows)
    p = C.path(cfg, "outputs_dir") / "delivery"
    p.mkdir(parents=True, exist_ok=True)
    out.to_csv(p / "check_wbgt_normal.csv", index=False)
    pd.set_option("display.width", 250)
    print(out[out.variable == "WBGTSUN_P50"].round(2).to_string(index=False))
    print(out.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
