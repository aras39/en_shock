"""Growing-window variant of the direct approach (Alper Aras, 6 Dec 2026). Ginevra's estimates and
outputs are not changed; this script writes to outputs/alper_growing_window/ only.

Why. The recommended direct specification links production in quarter q to RONI in the four
quarters before it, with binomial lag weights common to every quarter of the year (Eqs. 4-5). The
weights are estimated mostly from the delay of planting and harvest during an El Nino, but they
also apply after it: for the C3S path the corn shock is a 17% loss in 2028Q1 (and 5% a year after
the 1997-98 and 2015-16 replays), from lags 3 and 4 of the 2027Q1-Q2 peak, although the 2028Q1
crop is planted in October-December 2027, when the path is back at zero. Observed corn in 1999Q1
and 2017Q1 was above trend.

What. The lagged RONI terms are replaced by the mean RONI over the growing window of the crop
harvested in quarter q, by region (data/processed/rice_growing_window.csv for irrigated and rainfed
palay; corn_growing_window.csv, rainfed calendar, for corn, as in build_stage2_features.py):

    z_{c,r,q} = sum_l w_{c,r,qtr(q),l} RONI_{m(q,l)} / sum_l w_{c,r,qtr(q),l}

with l the months before the last month of q and w the share of the month in the window. A crop
responds only to the El Nino conditions while it is in the ground; there is no timing parameter.
Everything else is the recommended specification of scripts/estimate_direct.py (El Nino / La Nina
split, wet-season shift, spline trends, the effect change from 2000 for palay, RONI only, Poisson,
the same controls and break dummies), and the shocks, neutral production, aggregation and seasonal
scaling are those of src/estimation/shocks.py.

Checks. (1) Out of sample: the stricter leave-one-episode-out validation of validate_strict.py
(episode + 4 quarters held out, trends on the training years, break year chosen inside each fold
for palay), with the growing-window regressor in place of the lags. (2) The shocks of all paths,
next to Ginevra's delivered shocks.

  python scripts/alper_growing_window.py
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from dataclasses import replace  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402

import estimate_direct as m  # noqa: E402
import validate_strict as vs  # noqa: E402
from agriculture.regions import REGIONS  # noqa: E402
from climate.indices import monthly  # noqa: E402
from estimation.direct import base_design, climate_design, is_climate  # noqa: E402
from estimation.setup import break_dummies  # noqa: E402
from estimation.shocks import (T_STAR_YEAR, aggregate, combine, neutral_production,  # noqa: E402
                               seasonal_scaling)

PROC = ROOT / "data/processed"
OUT = ROOT / "outputs/alper_growing_window"
SERIES = {"rice": ["irrigated", "rainfed"], "corn": ["corn"]}
WINDOW = {"irrigated": ("rice_growing_window.csv", "ecosystem", "irrigated"),
          "rainfed": ("rice_growing_window.csv", "ecosystem", "rainfed"),
          "corn": ("corn_growing_window.csv", "calendar", "rainfed")}
K_AFTER = 4                     # quarters delivered after the path, as in shocks_direct.py
GRID = np.array([0.5])          # no timing parameter: K = 1, weight 1
FORECAST_FILE = PROC / "c3s_path_2026-11.csv"


def window(series):
    f, col, val = WINDOW[series]
    w = pd.read_csv(PROC / f)
    w = w[(w[col] == val) & (w.weight > 0)][["region_code", "quarter", "lag", "weight"]]
    return w


def z_matrix(periods: pd.Series, regions: pd.Series, series: str, roni_m: pd.Series) -> np.ndarray:
    """Mean RONI over the growing window of each (region, quarter) row; roni_m: monthly Series
    indexed by pd.Period('M'), zero where missing (outside a path)."""
    w = window(series)
    per = pd.PeriodIndex(periods.astype(str), freq="Q")
    last = per.asfreq("M", how="end")
    out = np.zeros(len(per))
    by = {k: g for k, g in w.groupby(["region_code", "quarter"])}
    for i, (r, p, lm) in enumerate(zip(regions, per, last)):
        g = by.get((r, p.quarter))
        if g is None:
            continue
        vals = np.array([roni_m.get(lm - int(l), 0.0) for l in g.lag])
        out[i] = (vals * g.weight.to_numpy()).sum() / g.weight.sum()
    return out[:, None]


def spec_of(crop):
    return replace(m.RECOMMENDED_BY_CROP[crop], K=1, name=m.RECOMMENDED_BY_CROP[crop].name + "_gw")


def roni_monthly():
    s = monthly("roni")
    s.index = pd.PeriodIndex(s.index, freq="M") if not isinstance(s.index, pd.PeriodIndex) else s.index
    return s


def prepare(series, spec, roni_m):
    p = m.build(series)
    d, y = m.sample(p, "ppml", m.GROUP[series])
    Z = z_matrix(d.period, d.region_code, series, roni_m)
    base = base_design(d, m.CONTROLS, break_dummies(d, m.GROUP[series]), spec.trend)
    return d, y.to_numpy(float), Z, base


def fit(d, y, Z, base, spec):
    base = base.loc[:, base.abs().sum() > 0]
    X = pd.concat([climate_design(d, Z, Z, 0.5, 0.5, spec), base], axis=1)
    X = X.loc[:, X.abs().sum() > 0]
    res = sm.GLM(y, X.to_numpy(float), family=sm.families.Poisson()).fit(maxiter=200, tol=1e-10)
    return pd.Series(res.params, index=X.columns), X


# ------------------------------------------------------------------ paths (monthly RONI)
def episode_quarters():
    return {"1997-98": ("1997Q2", "1998Q1"), "2015-16": ("2015Q2", "2016Q1"),
            "2023-24": ("2023Q3", "2024Q1")}


def paths(roni_m):
    """Monthly RONI of each path, zero outside it, as in shocks_direct.paths(): the months of the
    episode quarters (RONI >= 0.5) replayed; the unit path; the C3S path from the onset (2026Q2) to
    2027Q2."""
    out = {}
    for name, (a, b) in episode_quarters().items():
        months = pd.period_range(pd.Period(a, "Q").asfreq("M", "start"), pd.Period(b, "Q").asfreq("M", "end"), freq="M")
        out[name] = (pd.Series({mo: float(roni_m[mo]) for mo in months}), pd.Period(a, "Q"), pd.Period(b, "Q"))
    months = pd.period_range("2001-07", "2002-06", freq="M")
    out["unit RONI +1 (4 quarters from Q3)"] = (pd.Series(1.0, index=months), pd.Period("2001Q3", "Q"),
                                                pd.Period("2002Q2", "Q"))
    f = pd.read_csv(FORECAST_FILE)
    f["m"] = pd.PeriodIndex(pd.to_datetime(f.date), freq="M")
    f = f[(f.m >= pd.Period("2026-04", "M")) & (f.m <= pd.Period("2027-06", "M"))]
    out["C3S forecast (Nov 2026)"] = (pd.Series(f.roni.to_numpy(float), index=f.m), pd.Period("2026Q2", "Q"),
                                      pd.Period("2027Q2", "Q"))
    return out


def regional_shocks(params, spec, series, path_m, start, end):
    qs = pd.period_range(start, end + K_AFTER, freq="Q")
    rows = pd.DataFrame([(r, q) for q in qs for r in REGIONS], columns=["region_code", "scenario_q"])
    rows["q"] = rows.scenario_q.dt.quarter
    rows["period"] = [f"{T_STAR_YEAR}Q{k}" for k in rows.q]
    rows["t"] = spec.t_today
    Z = z_matrix(rows.scenario_q.astype(str), rows.region_code, series, path_m)
    C = climate_design(rows, Z, Z, 0.5, 0.5, spec)
    cols = [c for c in C.columns if c in params.index]
    rows["S"] = 1 - np.exp(C[cols].to_numpy(float) @ params[cols].to_numpy())
    return rows[["region_code", "scenario_q", "q", "S"]]


def shocks(crop):
    spec = spec_of(crop)
    rm = roni_monthly()
    data = {s: prepare(s, spec, rm) for s in SERIES[crop]}
    fits = {s: fit(*data[s], spec) for s in SERIES[crop]}
    rows = []
    for name, (pm, a, b) in paths(rm).items():
        nats, y0q = {}, {}
        for s in SERIES[crop]:
            params, X = fits[s]
            d = data[s][0]
            reg = regional_shocks(params, spec, s, pm, a, b)
            y0 = neutral_production(params, X, d, m.CONTROLS)
            nat = aggregate(reg, y0)
            y0q[s] = y0.groupby(level="q").sum()
            nat["S_D"] = seasonal_scaling(nat, y0q[s])
            nats[s] = nat
        if crop == "rice":
            c = combine(nats)
            c["S_D"] = seasonal_scaling(c, sum(y0q.values()))
            nats = {"rice": c}
        for s, nat in nats.items():
            rows.append(nat.assign(path=name, category=s, step=[(q - a).n for q in nat.scenario_q],
                                   in_path=nat.scenario_q <= b))
    coefs = pd.concat([f[0][[c for c in f[0].index if is_climate(c)]].rename(s) for s, f in fits.items()], axis=1)
    return pd.concat(rows, ignore_index=True), coefs


# ------------------------------------------------------------------ validation
def validate(job):
    crop, series, episode = job
    spec0 = replace(vs.REC, dmi=False, K=1)
    rm = roni_monthly()
    p = m.build(series)
    d, yser = m.sample(p, "ppml", m.GROUP[series])
    y = yser.to_numpy(float)
    Z = z_matrix(d.period, d.region_code, series, rm)
    per = pd.PeriodIndex(d.period, freq="Q")
    a, z = vs.EPISODES[episode]
    held = (per >= pd.Period(a, "Q")) & (per <= pd.Period(z, "Q") + vs.EXTRA_AFTER)
    win = np.asarray((per >= pd.Period(a, "Q")) & (per <= pd.Period(z, "Q")))
    train = ~np.asarray(held)
    base = vs.base_design(d, train, spec0, break_dummies(d, m.GROUP[series]))
    cands = vs.BREAKS  # as in validate_strict.py for palay and corn
    fits = {}
    for brk in cands:
        spec = replace(spec0, effect_break=brk)
        X = pd.concat([climate_design(d, Z, Z, 0.5, 0.5, spec), base], axis=1)
        Xt = X.loc[train]
        Xt = Xt.loc[:, Xt.abs().sum() > 0]
        res = sm.GLM(y[train], Xt.to_numpy(float), family=sm.families.Poisson()).fit(maxiter=200, tol=1e-10)
        fits[brk] = (pd.Series(res.params, index=Xt.columns), X, res.deviance + Xt.shape[1] * np.log(train.sum()))
    chosen = min(fits, key=lambda b: fits[b][2])
    params, X, _ = fits[chosen]
    Xv = X.reindex(columns=params.index, fill_value=0.0)
    eta = Xv.to_numpy(float) @ params.to_numpy()
    clim = [c for c in params.index if is_climate(c)]
    eta0 = eta - Xv[clim].to_numpy(float) @ params[clim].to_numpy()
    obs = 1 - y[win].sum() / np.exp(eta0[win]).sum()
    pred = 1 - np.exp(eta[win]).sum() / np.exp(eta0[win]).sum()
    return dict(crop=crop, series=series, episode=episode, chosen_break="none" if chosen is None else chosen,
                observed_loss_pct=obs * 100, predicted_loss_pct=pred * 100, error_pts=(pred - obs) * 100)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(c, s, e) for c in SERIES for s in SERIES[c] for e in vs.EPISODES]
    with ProcessPoolExecutor(6) as ex:
        val = pd.DataFrame(list(ex.map(validate, jobs)))
    val.round(3).to_csv(OUT / "validation_growing_window.csv", index=False)
    print(val.round(2).to_string(index=False))
    allsh, allco = [], []
    for crop in SERIES:
        sh, co = shocks(crop)
        allsh.append(sh)
        allco.append(co)
    sh = pd.concat(allsh, ignore_index=True)
    sh["scenario_q"] = sh.scenario_q.astype(str)
    sh.round(6).to_csv(OUT / "shocks_growing_window.csv", index=False)
    pd.concat(allco, axis=1).round(5).to_csv(OUT / "coefficients_growing_window.csv")
    print((sh.groupby(["category", "path"]).S_D.sum() / 4 * 100).round(2).to_string())


if __name__ == "__main__":
    main()
