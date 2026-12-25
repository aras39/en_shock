#!/usr/bin/env python3
"""Does C3S predict the heat of strong El Ninos better than the RONI model? (Alper Aras, 25 December 2026)

Inputs: the national hindcast means of hindcast_national.py (one CSV per system: T and D per start, lead, member),
and the Stage 1 history of the labour grid (hist_fitted_17regions.csv: observed T and the nested hindcast of the
RONI model, national with the agricultural employment weights computed here).

Anomalies: for each source, departures from its own 1993-2016 mean of each calendar month (C3S: of each start
month and lead, the standard bias correction of seasonal forecasts), then the linear trend of 1993-2016 of each
calendar month is removed, so that only the year-to-year signal is compared (the trend is handled separately in
the shocks). C3S: the mean over members of each system, then over systems (multi-system mean).

Scores, 1993-2016, by lead (1-6 months) and for the RONI model (which uses the observed RONI, an upper bound for its
forecast skill): correlation and RMSE over all target months, and the mean anomaly over the strong El Ninos inside
the period (1997Q2-1998Q4, 2015Q2-2016Q4) against the observed one.

  python compare_hindcasts.py RESULTS_DIR VAN_REPO HIST_FITTED_17 OUT_DIR
"""
import pathlib
import sys

import numpy as np
import pandas as pd

res, van, hist, out = map(pathlib.Path, sys.argv[1:5])
sys.path.insert(0, str(van / "src"))
from stage1 import labour as L  # noqa: E402

out.mkdir(parents=True, exist_ok=True)
emp, _ = L.read_regional_employment(van / "data/labour/2025_T11_8.xlsx", "latest")
H = pd.read_csv(hist, parse_dates=["date"])
codes = sorted(H.code.unique())
w = emp.reindex(codes)["agriculture"].astype(float)
w = (w / w.sum()).values
nat = lambda c: H.pivot(index="date", columns="code", values=c)[codes].mul(w).sum(axis=1)
obs = pd.DataFrame({"obs": nat("T_obs"), "stat": nat("T_nested")})
obs = obs[(obs.index.year >= 1993) & (obs.index.year <= 2016)]


def anomaly(s, keys):
    """Departure from the 1993-2016 mean and linear trend within each group of keys."""
    df = s.copy()
    out_ = pd.Series(index=df.index, dtype=float)
    for _, g in df.groupby(keys):
        b = np.polyfit(g["year"], g["v"], 1)
        out_.loc[g.index] = g["v"] - np.polyval(b, g["year"])
    return out_


o = obs.reset_index().rename(columns={"date": "target"})
o["year"], o["m"] = o.target.dt.year, o.target.dt.month
for c in ("obs", "stat"):
    o[c + "_a"] = anomaly(o.assign(v=o[c]), ["m"])

frames = []
for f in sorted(res.glob("*.csv")):
    d = pd.read_csv(f)
    t0 = next(c for c in d.columns if c in ("forecast_reference_time", "time", "valid_time_start"))
    lead = next(c for c in d.columns if c.lower().startswith("forecastmonth") or c in ("leadtime_month", "lead"))
    d["start"] = pd.to_datetime(d[t0])
    d["lead"] = d[lead].astype(int)
    d["target"] = [s + pd.DateOffset(months=l - 1) for s, l in zip(d.start, d.lead)]
    g = d.groupby(["system", "start", "lead", "target"])["T"].mean().reset_index()   # ensemble mean
    g["year"], g["sm"] = g.start.dt.year, g.start.dt.month
    g["T_a"] = anomaly(g.assign(v=g["T"]), ["sm", "lead"])
    frames.append(g)
C = pd.concat(frames)
C.to_csv(out / "c3s_hindcast_anomalies_by_system.csv", index=False)
M = C.groupby(["start", "lead", "target"]).T_a.mean().rename("c3s_a").reset_index()   # multi-system mean
X = M.merge(o[["target", "obs_a", "stat_a"]], on="target")

STRONG = [("1997Q2", "1998Q4"), ("2015Q2", "2016Q4")]
inside = lambda t: any(pd.Period(a, "Q").start_time <= t <= pd.Period(b, "Q").end_time for a, b in STRONG)
X["strong"] = X.target.map(inside)
rows = []
for L_, g in X.groupby("lead"):
    s = g[g.strong]
    rows.append(dict(source="C3S multi-system", lead=L_, corr=g.obs_a.corr(g.c3s_a),
                     rmse=np.sqrt(((g.obs_a - g.c3s_a) ** 2).mean()),
                     strong_obs=s.obs_a.mean(), strong_pred=s.c3s_a.mean()))
g = o.merge(X[["target", "strong"]].drop_duplicates(), on="target")
s = g[g.strong]
rows.append(dict(source="RONI model (observed RONI, nested)", lead=0, corr=g.obs_a.corr(g.stat_a),
                 rmse=np.sqrt(((g.obs_a - g.stat_a) ** 2).mean()), strong_obs=s.obs_a.mean(), strong_pred=s.stat_a.mean()))
S = pd.DataFrame(rows).round(3)
S.to_csv(out / "c3s_vs_roni_model_T.csv", index=False)
per = []
for e, (a, b) in zip(("1997-98", "2015-16"), STRONG):
    m = (X.target >= pd.Period(a, "Q").start_time) & (X.target <= pd.Period(b, "Q").end_time)
    for L_, g in X[m].groupby("lead"):
        per.append(dict(episode=e, lead=L_, obs=g.obs_a.mean(), c3s=g.c3s_a.mean(), stat=g.stat_a.mean()))
pd.DataFrame(per).round(3).to_csv(out / "c3s_strong_episodes_T.csv", index=False)
sysd = C.merge(o[["target", "obs_a"]], on="target").groupby(["system", "lead"]).apply(
    lambda g: pd.Series(dict(corr=g.obs_a.corr(g.T_a), rmse=np.sqrt(((g.obs_a - g.T_a) ** 2).mean())))).round(3)
sysd.to_csv(out / "c3s_by_system_T.csv")
print(S.to_string(index=False))
print(pd.DataFrame(per).round(3).to_string(index=False))
