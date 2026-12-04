#!/usr/bin/env python3
"""Onset-year check of the labour shocks (Alper, 4 Dec 2026): is the WBGT cooling of the forecast path in
July-September of the onset year, and so the productivity gain of 2026Q3, supported by past El Nino onsets?

For every El Nino onset year Y (RONI >= 0.5 for at least 5 months, first month March-September), and for the
months July-September of Y and March-May of Y+1:
  model effect     W_hat(x_obs(Y); Y) - W_hat(0; Y)      the fitted El Nino effect (in sample, as the shocks use)
  observed         W(Y) - W_hat(0; Y)                     the observed departure from the model's neutral year
  out of sample    W(Y) - W_nested(Y)                     the nested-CV error (> 0: the model is too cool)
for the four WBGT models of the shocks and for mean temperature T, on the 17 regions (population weights) and
nationally (weights: agricultural employment, and population). 90 % intervals across years (t distribution).
The forecast path's July-September 2026 effect is then computed with the lag-6 RONI as in the path (zero
before the onset), as observed (the 2025-26 La Nina), and sustained (equal to the RONI of the month).

  python scripts/helpers/analysis/onset_check.py
Writes outputs/shared/analysis/onset_check/: composite.csv, by_year.csv, forecast_jas2026.csv, summary.txt.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import simulate as SIM  # noqa: E402

WS = "r17_population"
WBGT = ["WBGTSUN_P50", "WBGTSUN_P90", "WBGTSHD_P50", "WBGTSHD_P90"]
SEASONS = {"JAS": ([7, 8, 9], 0), "MAM+1": ([3, 4, 5], 1)}


def onset_years(roni: pd.Series, min_peak: float) -> list[int]:
    r = roni.dropna()
    r = r[r.index >= "1950-01-01"]
    on = (r >= 0.5).astype(int)
    out = []
    for _, s in r.groupby((on.diff() != 0).cumsum()):
        if s.iloc[0] >= 0.5 and len(s) >= 5 and 3 <= s.index[0].month <= 9 and s.max() >= min_peak:
            out.append(s.index[0].year)
    return out


def tint(a):
    a = np.asarray(a, float)
    n = len(a)
    h = stats.t.ppf(0.95, n - 1) * a.std(ddof=1) / np.sqrt(n)
    return a.mean(), a.mean() - h, a.mean() + h


def main():
    cfg = C.load(None)
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    P = D0.P
    MW = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    MT = C.load_pickle(C.work(cfg, "models.pkl"), "scripts/03_fit_climate_model.py")
    W = D0.W(WS)                                           # regions x cells
    _, codes = D0.regions(WS)
    emp, _ = L.read_regional_employment(C.path(cfg, "labour_dir") / cfg["labour"]["regional_employment_table"],
                                        cfg["labour"].get("employment_year", "latest"))
    ag = emp.reindex(codes)["agriculture"].to_numpy(float)
    hw = pd.read_csv(C.out(cfg, "labour", "wbgt_hist_fitted_17regions.csv"), parse_dates=["date"])
    ht = pd.read_csv(C.out(cfg, "labour", "hist_fitted_17regions.csv"), parse_dates=["date"])
    nat_w = {"agri_employment": ag / ag.sum()}
    if "population" in getattr(D0, "weights", {}):
        cp = np.asarray(D0.weights["population"], float)
        rp = np.array([(W[j] > 0) @ cp for j in range(len(codes))])
        nat_w["population"] = rp / rp.sum()

    def regional(model, x, t):
        return model.physical(np.atleast_2d(x), np.atleast_1d(t)) @ W.T   # (len t, regions)

    def table(var):
        return (hw if var.startswith("WBGT") else ht).set_index(["date", "code"])

    out_out = C.out(cfg, "analysis", "onset_check", "x").parent
    out_out.mkdir(parents=True, exist_ok=True)
    lines, comp_rows, year_rows = [], [], []
    sets = {"12 onsets, peak >= 1.2": onset_years(P["roni"], 1.2),
            "16 onsets, peak >= 1.0": onset_years(P["roni"], 1.0)}
    for sname, years in sets.items():
        lines.append(f"{sname}: {years}")
    check = []
    for sname, years in sets.items():
        for var in WBGT + ["T"]:
            M = MW if var.startswith("WBGT") else MT
            tab = table(var)
            for season, (months, dy) in SEASONS.items():
                per_year = []
                for Y in years:
                    acc = {k: [] for k in ("effect", "observed", "oos_error", "roni", "roni_lag6")}
                    for m in months:
                        y = Y + dy
                        mdl = M[(var, m)]
                        d = pd.Timestamp(y, m, 1)
                        x = SIM.x_vector(mdl, P, d)
                        neu = regional(mdl, np.zeros_like(x), y)[0]
                        fit = regional(mdl, x, y)[0]
                        sub = tab.xs(d, level="date").reindex(codes)
                        o, nest, tf = (sub[f"{var}_{k}"].to_numpy(float) for k in ("obs", "nested", "fitted"))
                        check.append(np.abs(fit - tf).max())
                        acc["effect"].append(fit - neu)
                        acc["observed"].append(o - neu)
                        acc["oos_error"].append(o - nest)
                        acc["roni"].append(P.loc[d, "roni"])
                        acc["roni_lag6"].append(P.loc[d - pd.DateOffset(months=6), "roni"])
                    reg = {k: np.mean(acc[k], axis=0) for k in ("effect", "observed", "oos_error")}
                    row = dict(set=sname, var=var, season=season, year=Y, roni=np.mean(acc["roni"]),
                               roni_lag6=np.mean(acc["roni_lag6"]))
                    for wn, w in nat_w.items():
                        for k in reg:
                            row[f"{k}_{wn}"] = float(reg[k] @ w)
                    row["effect_min_region"], row["effect_max_region"] = float(reg["effect"].min()), float(reg["effect"].max())
                    per_year.append(row)
                Y_ = pd.DataFrame(per_year)
                year_rows.append(Y_)
                c = dict(set=sname, var=var, season=season, n_years=len(years), roni=Y_["roni"].mean(),
                         roni_lag6=Y_["roni_lag6"].mean())
                for wn in nat_w:
                    for k in ("effect", "observed", "oos_error"):
                        mu, lo, hi = tint(Y_[f"{k}_{wn}"])
                        c[f"{k}_{wn}"], c[f"{k}_{wn}_p05"], c[f"{k}_{wn}_p95"] = mu, lo, hi
                    c[f"n_years_observed_warmer_than_model_{wn}"] = int((Y_[f"observed_{wn}"] > Y_[f"effect_{wn}"]).sum())
                comp_rows.append(c)
    comp = pd.DataFrame(comp_rows)
    byyear = pd.concat(year_rows, ignore_index=True)
    comp.to_csv(out_out / "composite.csv", index=False)
    byyear.to_csv(out_out / "by_year.csv", index=False)

    # forecast path, July-September 2026, t* = 2026
    path = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"]).set_index("date")
    t_star = float(cfg["period"]["t_star"])
    fr = []
    for var in WBGT + ["T"]:
        M = MW if var.startswith("WBGT") else MT
        for m in (7, 8, 9):
            mdl = M[(var, m)]
            d = pd.Timestamp(2026, m, 1)
            sync = path.loc[d, "roni"]
            for case, lag6 in (("as in the path (lag 6 = 0)", path.loc[d - pd.DateOffset(months=6), "roni"]),
                               ("lag 6 observed (La Nina)", P.loc[d - pd.DateOffset(months=6), "roni"]),
                               ("sustained (lag 6 = lag 0)", sync)):
                names = mdl.x_names()
                x = np.array([sync if n == "roni" else lag6 if n == "roni_lag6" else np.nan for n in names], float)
                eff = regional(mdl, x, t_star)[0] - regional(mdl, np.zeros_like(x), t_star)[0]
                r = dict(var=var, month=m, case=case, roni=sync, roni_lag6=lag6, effect_mean_regions=eff.mean())
                for wn, w in nat_w.items():
                    r[f"effect_{wn}"] = float(eff @ w)
                fr.append(r)
    FR = pd.DataFrame(fr)
    FR.to_csv(out_out / "forecast_jas2026.csv", index=False)
    sh = pd.read_csv(C.out(cfg, "labour", "wbgt_shift_monthly.csv"), parse_dates=["date"])
    sh = sh[(sh["date"].dt.year == 2026) & sh["date"].dt.month.isin([7, 8, 9])]
    ref = sh[sh["environment"].str.startswith("sun")].groupby(sh["date"].dt.month)["shift_median"].mean()
    mine = FR[(FR["var"] == "WBGTSUN_P50") & (FR["case"].str.startswith("as in"))].set_index("month")["effect_mean_regions"]
    lines.append(f"check: fitted values reproduce the hist_fitted tables to {max(check):.2e} °C; "
                 f"forecast sun-median effect vs wbgt_shift_monthly: max diff {np.abs(ref - mine).max():.2e} °C")
    pd.set_option("display.width", 250)
    for wn in nat_w:
        cols = ["set", "var", "season", "roni", "roni_lag6", f"effect_{wn}", f"observed_{wn}", f"observed_{wn}_p05",
                f"observed_{wn}_p95", f"oos_error_{wn}", f"oos_error_{wn}_p05", f"oos_error_{wn}_p95",
                f"n_years_observed_warmer_than_model_{wn}"]
        lines.append(f"\nComposite (°C, national, {wn} weights; 90 % interval across years)\n"
                     + comp[cols].round(3).to_string(index=False))
    piv = FR.pivot_table(index=["var", "case"], values=list(f"effect_{w}" for w in nat_w), aggfunc="mean")
    lines.append("\nForecast path, July-September 2026 (mean of the 3 months, °C)\n" + piv.round(3).to_string())
    txt = "\n".join(lines)
    (out_out / "summary.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
