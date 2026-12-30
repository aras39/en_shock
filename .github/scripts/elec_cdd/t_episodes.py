#!/usr/bin/env python3
"""Stage 1 temperature (T) in the strong El Ninos, left out of the fit: the current model (RONI of the month and six
months before) against the accumulated RONI (racc, the positive RONI summed over the 12 months to the month), as the
labour check of the WBGT models (scripts/helpers/analysis/wbgt_episodes.py, which this follows step by step).

For every El Nino episode since 1950 (onset year Y, as wbgt_episodes.py), each model is refitted without the years Y
and Y+1 with its own configuration, and gives
  predicted effect   T_hat_-e(x_obs; y) - T_hat_-e(0; y)
  observed effect    T(y) - T_hat_-e(0; y)
by quarter from Q2 of Y to Q4 of Y+1 for the strong episodes, and for March-May of Y+1 for every episode. National
values: population weights (as electricity) and agricultural employment weights (as the labour check).

  python t_episodes.py VAN_DIR OUT_DIR main elec_racc      # the variants to compare ("main" = config.yaml as it is)
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

van, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
labels = sys.argv[3:]
sys.path.insert(0, str(van / "src"))
sys.path.insert(0, str(van / "scripts" / "helpers" / "analysis"))
from stage1 import bootstrap as BS  # noqa: E402
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from wbgt_episodes import onset_years  # noqa: E402

WS = "r17_population"
STRONG70 = [1972, 1982, 1991, 1997, 2015]
STRONG = [1957, 1965] + STRONG70 + [2023]
out.mkdir(parents=True, exist_ok=True)

cw = pd.read_csv(van / "outputs/electricity/cell_weights_17regions.csv")
pop_by_code = cw.groupby("code")["population"].sum()

rows_q, rows_p = [], []
for lab in labels:
    cfg = C.load(None, None if lab == "main" else lab)
    D, _, _ = F.load_data(cfg, refresh_indices=False)
    M = C.load_pickle(C.work(cfg, "models.pkl"), "scripts/03_fit_climate_model.py")
    detrend = D.S.get("detrend_predictors", False)
    W = D.W(WS)
    _, codes = D.regions(WS)
    emp, _ = L.read_regional_employment(C.path(cfg, "labour_dir") / cfg["labour"]["regional_employment_table"],
                                        cfg["labour"].get("employment_year", "latest"))
    ag = emp.reindex(codes)["agriculture"].to_numpy(float)
    pop = pop_by_code.reindex(codes).to_numpy(float)
    nat = {"population": pop / pop.sum(), "agri_employment": ag / ag.sum()}
    obs_tab = pd.read_csv(van / "outputs/labour/hist_fitted_17regions.csv", parse_dates=["date"]).set_index(["date", "code"])
    mdl0 = M[("T", 1)]
    print(f"{lab}: predictors {getattr(mdl0, 'predictors', '?')}, lag set {mdl0.lagset}", flush=True)
    cache = {}

    def fit_wo(m, Y):
        if (m, Y) not in cache:
            mdl = M[("T", m)]
            years, Y_, X = D.month_data("T", m)
            Xl = X[mdl.lagset]
            keep = years.astype(int)
            keep = keep[(keep != Y) & (keep != Y + 1)]
            cache[(m, Y)] = (BS.refit(mdl, years, Y_, Xl, C.PREDICTANDS["T"][3], keep, detrend), years.astype(int), Xl)
        return cache[(m, Y)]

    def one(Y, y, m):
        rep, yi, Xl = fit_wo(m, Y)
        k = int(np.searchsorted(yi, y))
        if k >= len(yi) or yi[k] != y:
            return None
        x = Xl[k]
        h_x = BS.predict(rep, x, float(y)) @ W.T
        h_0 = BS.predict(rep, np.zeros_like(x), float(y)) @ W.T
        o = obs_tab.xs(pd.Timestamp(y, m, 1), level="date").reindex(codes)["T_obs"].to_numpy(float)
        return dict(pred=h_x - h_0, obs=o - h_0)

    def nat_row(acc, base):
        reg = {k: np.mean([a[k] for a in acc], axis=0) for k in ("pred", "obs")}
        r = dict(base, model=lab)
        for wn, w in nat.items():
            r[f"obs_{wn}"], r[f"pred_{wn}"] = float(reg["obs"] @ w), float(reg["pred"] @ w)
        return r

    for Y in onset_years(D.P["roni"]):
        acc = [a for a in (one(Y, Y + 1, m) for m in (3, 4, 5)) if a]
        if acc:
            rows_p.append(nat_row(acc, dict(episode=f"{Y}-{str(Y + 1)[2:]}", onset_year=Y)))
        if Y in STRONG:
            for i, q in enumerate(pd.period_range(f"{Y}Q2", f"{Y + 1}Q4", freq="Q")):
                acc = [a for a in (one(Y, q.year, m) for m in range(3 * q.quarter - 2, 3 * q.quarter + 1)) if a]
                if acc:
                    rows_q.append(nat_row(acc, dict(episode=f"{Y}-{str(Y + 1)[2:]}", onset_year=Y, quarter=str(q), step=i)))
    print(f"{lab}: done", flush=True)

Q = pd.DataFrame(rows_q)
P = pd.DataFrame(rows_p)
Q.to_csv(out / "t_quarters_strong.csv", index=False)
P.to_csv(out / "t_peak_mam.csv", index=False)
lines = []
cols = ["obs_population", "pred_population", "obs_agri_employment", "pred_agri_employment"]
s = Q[Q.onset_year.isin(STRONG70)]
lines.append("Strong El Ninos since 1970 (1972-73, 1982-83, 1991-92, 1997-98, 2015-16), mean over Q2 Y to Q4 Y+1, degC")
lines.append(s.groupby("model")[cols].mean().round(3).to_string())
lines.append("\nBy quarter of the episode (step 0 = Q2 of the onset year), population weights")
lines.append(s.pivot_table(index="step", columns="model", values=["obs_population", "pred_population"]).round(3).to_string())
lines.append("\nBy episode, population weights")
lines.append(s.groupby(["episode", "model"])[["obs_population", "pred_population"]].mean().unstack().round(3).to_string())
lines.append("\nMarch-May after the onset, all episodes: mean absolute error (obs - pred) and correlation, population weights")
for lab, t in P.groupby("model"):
    e = t.obs_population - t.pred_population
    lines.append(f"  {lab}: MAE {e.abs().mean():.3f}, mean error {e.mean():+.3f}, corr {np.corrcoef(t.obs_population, t.pred_population)[0, 1]:.2f}, n {len(t)}")
txt = "\n".join(lines)
(out / "summary.txt").write_text(txt + "\n")
print(txt)
