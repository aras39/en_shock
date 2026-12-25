#!/usr/bin/env python3
"""Leave-one-episode-out check of the WBGT models (Alper, 8 Dec 2026, point 3): how well does the model predict
the WBGT of an El Nino episode when that episode is left out of the fit?

For every El Nino episode since 1950 (onset year Y: RONI >= 0.5 for at least 5 months, first month March-
September, peak >= 1.2; the 12 onsets of onset_check.py), the four WBGT models of the labour shocks (sun and shade,
P50 and P90) and the temperature model T are refitted without the years Y and Y+1, with the configuration chosen on
all years (EOF and CCA modes, lag set, as for the agricultural hold-out), and predict
  predicted effect   W_hat_-e(x_obs; y) - W_hat_-e(0; y)    the held-out model's El Nino effect
  observed effect    W(y) - W_hat_-e(0; y)                  the observed departure from its neutral year
  in-sample effect   W_hat(x_obs; y) - W_hat(0; y)          the model fitted on all years, as the shocks use
for March-May of Y+1 (the peak months after the onset) and, for the three strong episodes of the agricultural
validation (1997-98, 2015-16, 2023-24), for every quarter from Q2 of Y to Q4 of Y+1. Regions: the 17 regions
(population weights within regions); national: agricultural employment weights and population weights.

  python scripts/helpers/analysis/wbgt_episodes.py
Writes outputs/shared/analysis/wbgt_episodes/: peak_mam.csv (episode x variable), quarters_strong.csv,
regions_peak_mam.csv (episode x variable x region) and summary.txt.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import bootstrap as BS  # noqa: E402
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402

WS = "r17_population"
VARS = ["WBGTSUN_P50", "WBGTSUN_P90", "WBGTSHD_P50", "WBGTSHD_P90", "T"]
STRONG = [1957, 1965, 1972, 1982, 1991, 1997, 2015, 2023]


def onset_years(roni: pd.Series, min_peak: float = 1.2) -> list[int]:
    r = roni.dropna()
    r = r[r.index >= "1950-01-01"]
    on = (r >= 0.5).astype(int)
    out = []
    for _, s in r.groupby((on.diff() != 0).cumsum()):
        if s.iloc[0] >= 0.5 and len(s) >= 5 and 3 <= s.index[0].month <= 9 and s.max() >= min_peak:
            out.append(s.index[0].year)
    return out


def main():
    cfg = C.load(None)
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "scripts/helpers/labour_wbgt_hourly.py")
    DW = F.Data(cfg, FW["fields"], D0.cwb_clim, D0.weights, D0.P)
    MW = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    MT = C.load_pickle(C.work(cfg, "models.pkl"), "scripts/03_fit_climate_model.py")
    detrend = D0.S.get("detrend_predictors", False)
    W = D0.W(WS)
    _, codes = D0.regions(WS)
    emp, emp_year = L.read_regional_employment(C.path(cfg, "labour_dir") / cfg["labour"]["regional_employment_table"],
                                               cfg["labour"].get("employment_year", "latest"))
    ag = emp.reindex(codes)["agriculture"].to_numpy(float)
    cp = np.asarray(D0.weights["population"], float) if "population" in D0.weights else None
    nat = {"agri_employment": ag / ag.sum()}
    if cp is not None:
        rp = np.array([(W[j] > 0) @ cp for j in range(len(codes))])
        nat["population"] = rp / rp.sum()
    hw = pd.read_csv(C.out(cfg, "labour", "wbgt_hist_fitted_17regions.csv"), parse_dates=["date"]).set_index(["date", "code"])
    ht = pd.read_csv(C.out(cfg, "labour", "hist_fitted_17regions.csv"), parse_dates=["date"]).set_index(["date", "code"])
    years_ep = onset_years(D0.P["roni"])
    out = C.out(cfg, "analysis", "wbgt_episodes", "x").parent
    out.mkdir(parents=True, exist_ok=True)
    cache = {}

    def models_for(var, m, Y):
        """(full model, held-out replicate (prep, prepx, G), years, Xl) for target month m without years Y, Y+1."""
        k = (var, m, Y)
        if k not in cache:
            M, D = (MW, DW) if var.startswith("WBGT") else (MT, D0)
            mdl = M[(var, m)]
            years, Y_, X = D.month_data(var, m)
            Xl = X[mdl.lagset]
            keep = years.astype(int)
            keep = keep[(keep != Y) & (keep != Y + 1)]
            rep = BS.refit(mdl, years, Y_, Xl, C.PREDICTANDS[var][3], keep, detrend)
            cache[k] = (mdl, rep, years.astype(int), Xl)
        return cache[k]

    def one(var, Y, y, m):
        """Regional (observed, predicted held-out effect, observed effect vs held-out neutral, in-sample effect)."""
        mdl, rep, yi, Xl = models_for(var, m, Y)
        k = int(np.searchsorted(yi, y))
        if k >= len(yi) or yi[k] != y:
            return None
        x = Xl[k]
        h_x = BS.predict(rep, x, float(y)) @ W.T
        h_0 = BS.predict(rep, np.zeros_like(x), float(y)) @ W.T
        f_x = mdl.physical(np.atleast_2d(x), np.atleast_1d(float(y)))[0] @ W.T
        f_0 = mdl.physical(np.atleast_2d(np.zeros_like(x)), np.atleast_1d(float(y)))[0] @ W.T
        tab = hw if var.startswith("WBGT") else ht
        sub = tab.xs(pd.Timestamp(y, m, 1), level="date").reindex(codes)
        o = sub[f"{var}_obs"].to_numpy(float)
        chk = np.abs(f_x - sub[f"{var}_fitted"].to_numpy(float)).max()
        return dict(pred=h_x - h_0, obs=o - h_0, insample=f_x - f_0, err=o - h_x, chk=chk)

    def summarise(acc, base):
        reg = {k: np.mean([a[k] for a in acc], axis=0) for k in ("pred", "obs", "insample", "err")}
        row = dict(base)
        for wn, w in nat.items():
            for k in ("obs", "pred", "insample", "err"):
                row[f"{k}_{wn}"] = float(reg[k] @ w)
        row["regions_same_sign"] = int((np.sign(reg["pred"]) == np.sign(reg["obs"])).sum())
        row["corr_regions"] = float(np.corrcoef(reg["pred"], reg["obs"])[0, 1]) if reg["obs"].std() > 0 else np.nan
        row["rmse_regions"] = float(np.sqrt(np.mean(reg["err"] ** 2)))
        return row, reg

    checks, peak, regs, quarters = [], [], [], []
    for Y in years_ep:
        for var in VARS:
            acc = [one(var, Y, Y + 1, m) for m in (3, 4, 5)]
            acc = [a for a in acc if a is not None]
            if not acc:            # an episode whose peak months are not in the data yet (e.g. the onset of 2026)
                continue
            checks += [a["chk"] for a in acc]
            row, reg = summarise(acc, dict(episode=f"{Y}-{str(Y + 1)[2:]}", onset_year=Y, var=var, months="MAM",
                                           roni_mam=float(D0.P.loc[f"{Y + 1}-03":f"{Y + 1}-05", "roni"].mean())))
            peak.append(row)
            for j, c in enumerate(codes):
                regs.append(dict(episode=row["episode"], var=var, code=c, observed=reg["obs"][j], predicted=reg["pred"][j],
                                 in_sample=reg["insample"][j], error=reg["err"][j]))
        if Y in STRONG:
            for q in pd.period_range(f"{Y}Q2", f"{Y + 1}Q4", freq="Q"):
                for var in VARS:
                    acc = [one(var, Y, q.year, m) for m in range(3 * q.quarter - 2, 3 * q.quarter + 1)]
                    acc = [a for a in acc if a is not None]
                    if not acc:
                        continue
                    row, _ = summarise(acc, dict(episode=f"{Y}-{str(Y + 1)[2:]}", quarter=str(q), var=var))
                    quarters.append(row)
    P_ = pd.DataFrame(peak)
    Q_ = pd.DataFrame(quarters)
    P_.to_csv(out / "peak_mam.csv", index=False)
    Q_.to_csv(out / "quarters_strong.csv", index=False)
    pd.DataFrame(regs).to_csv(out / "regions_peak_mam.csv", index=False)

    lines = [f"El Nino episodes (onset year, RONI peak >= 1.2): {years_ep}",
             f"check: the full models reproduce the hist_fitted tables to {max(checks):.2e} (in-sample values)",
             "Each episode's onset year and the following year are left out of the fit; °C; national = agricultural "
             f"employment weights ({emp_year}). obs = observed minus the held-out model's neutral year; pred = the "
             "held-out model's El Nino effect; err = observed minus held-out prediction.", ""]
    pd.set_option("display.width", 250)
    for var in VARS:
        t = P_[P_["var"] == var]
        e = t["err_agri_employment"]
        lines.append(f"{var}, March-May after the onset")
        lines.append(t[["episode", "roni_mam", "obs_agri_employment", "pred_agri_employment", "insample_agri_employment",
                        "err_agri_employment", "regions_same_sign", "corr_regions", "rmse_regions"]].round(3).to_string(index=False))
        o, p = t["obs_agri_employment"], t["pred_agri_employment"]
        lines.append(f"  across episodes: mean observed {o.mean():+.3f}, mean predicted {p.mean():+.3f}, mean error "
                     f"{e.mean():+.3f}, mean absolute error {e.abs().mean():.3f}, correlation {np.corrcoef(o, p)[0, 1]:.2f}, "
                     f"same sign in {int((np.sign(o) == np.sign(p)).sum())} of {len(t)}\n")
    for var in ("WBGTSUN_P50", "WBGTSHD_P50"):
        t = Q_[Q_["var"] == var].pivot(index="quarter", columns="episode", values=["obs_agri_employment", "pred_agri_employment"])
        lines.append(f"{var}, strong episodes by quarter (obs | pred, °C)\n" + t.round(3).to_string() + "\n")
    txt = "\n".join(lines)
    (out / "summary.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
