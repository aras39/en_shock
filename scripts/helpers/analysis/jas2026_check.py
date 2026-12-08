#!/usr/bin/env python3
"""July-September 2026 against the WBGT model (Alper, 8 Dec 2026, point 1): is the cooling that gives the forecast's
2026Q3 gain in the data, now that the months are observed?

The hourly WBGT of June-October 2026 is computed from the ERA5 files as for every other month (labour_wbgt_hourly.py
--months 2026-06 2026-10 --no-tables; ERA5 of recent months is the preliminary ERA5T). For July, August and September:

  WBGT    observed monthly P50 and P90 (sun and shade) at the cells, against the model's
            neutral year    W_hat(0; 2026)
            forecast path   W_hat(x_path; 2026)      x_path: path.csv (RONI 0 before April 2026, so lag 6 = 0)
            observed RONI   W_hat(x_obs; 2026)       with the observed lag-6 RONI (the 2025-26 La Nina)
          and the same for mean temperature T (the mean of the hourly t2m), to compare with Alper's check.
  shock   the 2026Q3 productivity shock by sector (central case of Table 2a, 2023 employment): the observed hours
          against the same hours moved to the neutral year (the percentile shift of labour_shocks.py, with the
          observed P50 and P90 in place of the fitted ones), i.e. the realised departure from the neutral year in
          shock units; and the model's shock on the forecast path and with the observed RONI, in the hours of 2026.
  noise   the realised-minus-fitted shock of July-September in every year 1951-2025 (each year's hours against its
          fitted values W_hat(x_obs(Y); Y)): the year-to-year spread of the model's errors in shock units.

National values: agricultural employment weights (2023) for WBGT and T; sector employment for the shocks.

  python scripts/helpers/analysis/jas2026_check.py
Writes outputs/shared/analysis/jas2026/: wbgt.csv, shock_2026q3.csv, noise_history.csv and summary.txt.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import xarray as xr

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import simulate as SIM  # noqa: E402
from stage1 import wbgt as WB  # noqa: E402

WS = "r17_population"
MONTHS = (7, 8, 9)
YEAR = 2026
SECTORS = ["agriculture", "electricity", "other"]
MODEL_RUNS = ("neutral", "path", "obs_roni")


def prank(V):
    n = V.shape[0]
    return (np.argsort(np.argsort(V, axis=0, kind="stable"), axis=0) + 0.5) / n * 100.0


def main():
    cfg = C.load(None)
    S_ = WB.settings(cfg)
    q50, q90 = (float(p) for p in S_["percentiles"])
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    P = D0.P
    MW = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    MT = C.load_pickle(C.work(cfg, "models.pkl"), "scripts/03_fit_climate_model.py")
    Mf = C.load_pickle(C.work(cfg, "fields_monthly.pkl"), "scripts/01_prepare_inputs.py")
    cells, lat, lon = Mf["cells"], Mf["lat"], Mf["lon"]
    W = D0.W(WS)
    _, codes = D0.regions(WS)
    lc = cfg["labour"]
    ld = C.path(cfg, "labour_dir")
    emp, emp_year = L.read_regional_employment(ld / lc["regional_employment_table"], lc.get("employment_year", "latest"))
    emp = emp.loc[codes]
    svc = L.read_services_table(ld / lc["services_table"])
    ag = emp["agriculture"].to_numpy(float)
    wag = ag / ag.sum()
    path = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"]).set_index("date")
    store = C.work(cfg, "wbgt_hourly")
    folder = C.path(cfg, "era5_hourly_dir")
    out = C.out(cfg, "analysis", "jas2026", "x").parent
    out.mkdir(parents=True, exist_ok=True)
    wvars = [f"WBGT{e}_P{int(q)}" for e in WB.ENVS for q in (q50, q90)]

    def xvec(M, var, d, which):
        mdl = M[(var, d.month)]
        if which == "neutral":
            return np.zeros(len(mdl.x_names()))
        return SIM.x_vector(mdl, path if which == "path" else P, d)

    def cellpred(M, var, d, which, t):
        mdl = M[(var, d.month)]
        return mdl.physical(np.atleast_2d(xvec(M, var, d, which)), np.atleast_1d(float(t)))[0]

    def hourly_T(y, m):
        """Mean of the hourly 2 m temperature of the UTC month at the model cells (deg C)."""
        ds = xr.open_dataset(folder / cfg["paths"]["hourly_pattern"].format(year=y, month=m))
        tname = "valid_time" if "valid_time" in ds.dims else "time"
        t2 = ds["t2m"].mean(tname).values - 273.15
        la, lo = ds["latitude"].values, ds["longitude"].values
        clat, clon = lat[cells // len(lon)], lon[cells % len(lon)]
        ii = np.array([np.argmin(np.abs(la - v)) for v in clat])
        jj = np.array([np.argmin(np.abs(lo - v)) for v in clon])
        return t2[ii, jj]

    # ------------------------------------------------------------------ WBGT and T, July-September 2026
    ht = pd.read_csv(C.out(cfg, "labour", "hist_fitted_17regions.csv"), parse_dates=["date"])
    hw = pd.read_csv(C.out(cfg, "labour", "wbgt_hist_fitted_17regions.csv"), parse_dates=["date"])
    tab25 = ht[ht["date"] == pd.Timestamp(2025, 7, 1)].set_index("code").reindex(codes)["T_obs"].to_numpy(float)
    checkT = float(np.abs(hourly_T(2025, 7) @ W.T - tab25).max())
    rows = []
    for m in MONTHS:
        d = pd.Timestamp(YEAR, m, 1)
        st, nd = WB.month_stats(WB.load_month(WB.store_path(store, d), cells), S_)
        if not st:
            raise SystemExit(f"{d:%Y-%m}: incomplete hourly WBGT ({nd} complete days)")
        obsT = hourly_T(YEAR, m)
        for var in wvars + ["T"]:
            M = MW if var.startswith("WBGT") else MT
            series = {"observed": (st[var] if var.startswith("WBGT") else obsT) @ W.T}
            series.update({k: cellpred(M, var, d, k, YEAR) @ W.T for k in MODEL_RUNS})
            for k, v in series.items():
                rows.append(dict(var=var, month=m, series=k, national=float(v @ wag), **dict(zip(codes, v))))
    R = pd.DataFrame(rows)
    R.to_csv(out / "wbgt.csv", index=False)

    def resid_sd(var):
        """Standard deviation across years 1950-2025 of the July-September mean of observed minus fitted (national)."""
        t = (hw if var.startswith("WBGT") else ht)
        t = t[t["date"].dt.month.isin(MONTHS)].copy()
        t["e"] = t[f"{var}_obs"] - t[f"{var}_fitted"]
        g = t.pivot_table(index=t["date"].dt.year, columns="code", values="e", aggfunc="mean").reindex(columns=codes)
        return float(np.std(g.to_numpy() @ wag, ddof=1))

    # ------------------------------------------------------------------ shocks: 2026Q3 and the history
    def capacities_year(Y, targets):
        """Regional capacities [run, month, env, intensity, region] for July-September of year Y: run 0 = the
        observed hours; then one run per target (var -> list of cell arrays by month): the same hours moved so that
        their P50 and P90 equal the target's (linear in the percentile rank, as in labour_shocks.py)."""
        Cr = np.empty((1 + len(targets), len(MONTHS), len(WB.ENVS), len(WB.INTENSITIES), len(codes)))
        days = []
        for jm, m in enumerate(MONTHS):
            d = pd.Timestamp(Y, m, 1)
            Wh = WB.load_month(WB.store_path(store, d), cells)
            st, _ = WB.month_stats(Wh, S_)
            Wh = Wh[:, np.isfinite(Wh).all(axis=(0, 2, 3))]
            days.append(d.days_in_month)
            for ke, e in enumerate(WB.ENVS):
                V = Wh[ke].reshape(-1, len(cells)).astype(float)
                r = (prank(V) - q50) / (q90 - q50)
                v50, v90 = f"WBGT{e}_P{int(q50)}", f"WBGT{e}_P{int(q90)}"
                runs = [V]
                for tg in targets:
                    d50, d90 = tg[v50][jm] - st[v50], tg[v90][jm] - st[v90]
                    runs.append(V + d50 + (d90 - d50) * r)
                for kr, Vs in enumerate(runs):
                    for ki, it in enumerate(WB.INTENSITIES):
                        Cr[kr, jm, ke, ki] = WB.hothaps(Vs, it).mean(axis=0) @ W.T
        return Cr, np.array(days, float)

    def quarter_caps(Cr, days):
        cap = L.sector_capacity(Cr, emp, svc, "central")             # sector -> [run, month]
        return {s: (cap[s] * days).sum(-1) / days.sum() for s in cap}

    def target(Y, which):
        return {v: [cellpred(MW, v, pd.Timestamp(Y, m, 1), which, Y) for m in MONTHS] for v in wvars}

    Cr, days = capacities_year(YEAR, [target(YEAR, k) for k in MODEL_RUNS])
    qc = quarter_caps(Cr, days)
    deliv = pd.read_csv(C.out(cfg, "labour", "shocks_quarterly.csv"))
    deliv = deliv[(deliv["case"] == "central") & (deliv["quarter"] == f"{YEAR}Q3")].set_index("sector")["shock_mean"]
    sh = []
    for s in ["agriculture", "electricity", "other", "construction", "industry", "services"]:
        obs, neu, pth, orn = qc[s]
        sh.append(dict(sector=s, realised=1 - obs / neu, model_path=1 - pth / neu, model_obs_roni=1 - orn / neu,
                       delivered_mean_of_draws=deliv.get(s, np.nan)))
    SH = pd.DataFrame(sh)
    SH["realised_minus_path"] = SH["realised"] - SH["model_path"]
    SH.to_csv(out / "shock_2026q3.csv", index=False)

    hist = []
    for Y in range(1951, 2026):
        Cr, days = capacities_year(Y, [target(Y, "neutral"), target(Y, "obs_roni")])
        qc = quarter_caps(Cr, days)
        for s in SECTORS:
            obs, neu, fit = qc[s]
            hist.append(dict(year=Y, sector=s, realised=1 - obs / neu, fitted=1 - fit / neu,
                             realised_minus_fitted=(fit - obs) / neu))
    H = pd.DataFrame(hist)
    H.to_csv(out / "noise_history.csv", index=False)

    # ------------------------------------------------------------------ summary
    nat = R.pivot_table(index="var", columns="series", values="national", aggfunc="mean")   # JAS mean
    lines = [f"July-September {YEAR} (ERA5/ERA5T) against the model, °C, national with agricultural employment weights "
             f"({emp_year}). Check: T from the hourly files reproduces the observed table (July 2025) to {checkT:.3f} °C.",
             "", "Departure from the model's neutral year, JAS mean:",
             f"{'variable':13}{'observed':>9}{'path':>8}{'obs RONI':>10}{'obs-path':>10}{'resid sd':>10}{'z':>6}"
             f"{'regions obs > path':>20}"]
    for var in wvars + ["T"]:
        g = nat.loc[var]
        reg = R[R["var"] == var].groupby("series")[codes].mean()
        sd = resid_sd(var)
        dev = g["observed"] - g["path"]
        lines.append(f"{var:13}{g['observed'] - g['neutral']:>+9.2f}{g['path'] - g['neutral']:>+8.2f}"
                     f"{g['obs_roni'] - g['neutral']:>+10.2f}{dev:>+10.2f}{sd:>10.2f}{dev / sd:>+6.1f}"
                     f"{int((reg.loc['observed'] > reg.loc['path']).sum()):>14} of {len(codes)}")
    lines += ["", f"Shock of {YEAR}Q3 (% of productivity; > 0 = loss), central case:",
              (100 * SH.set_index("sector")[["realised", "model_path", "model_obs_roni", "delivered_mean_of_draws",
                                              "realised_minus_path"]]).round(2).to_string()]
    lines += ["", "Year-to-year spread of the model's errors in shock units, July-September 1951-2025 (realised minus "
              "fitted, percentage points):"]
    for s in SECTORS:
        h = H[H["sector"] == s]
        sdv = 100 * h["realised_minus_fitted"].std(ddof=1)
        dev = 100 * SH.set_index("sector").loc[s, "realised_minus_path"]
        rank = int((100 * h["realised_minus_fitted"] < dev).sum())
        lines.append(f"  {s:12} sd {sdv:.2f}; 2026 realised minus path {dev:+.2f} (z {dev / sdv:+.1f}; above "
                     f"{rank} of {len(h)} past years' errors)")
    txt = "\n".join(lines)
    (out / "summary.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
