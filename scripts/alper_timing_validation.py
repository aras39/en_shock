"""Quarterly timing check of the direct and two-stage approaches on all eight El Nino episodes (Alper Aras,
December 2026). A diagnostic; the delivered shocks are not changed.

The validations so far (scripts/validate_strict.py, alper_validate_more.py, validate_two_stage.py) compare
the total loss over each episode. This script asks which approach places the loss in the right quarters:
for each episode, each series and each quarter of the episode window, the observed loss and the loss
predicted out of sample are compared.

- Direct approach: the delivered specification (RONI only), re-estimated without the episode and the 4
  quarters after it, with the timing parameter and break year chosen in the fold (the "separate" rows of
  outputs/alper_common_timing/validation.csv; refit as in scripts/alper_common_timing.py). Loss against
  the neutral path (RONI = 0).
- Two-stage approach: scripts/validate_two_stage.py, run() unchanged (Stage 2 re-estimated without the
  same window; Stage 1 through Van's nested hindcast, the weather predicted from RONI alone by a model
  estimated without the block holding that month). Loss against production at average weather.
  Van's file is read from his commit 40db708 (data/reference/van/40db708/, not changed).
Each approach is compared with its own observed loss (the references differ slightly).

Quarterly loss, % of the quarter's reference production: observed 1 - actual/reference, predicted
1 - prediction/reference. Measures by episode and series: correlation of the predicted with the observed
quarterly path (timing alone), root mean square error over the quarters (timing and size), and whether
the quarter of the largest observed loss is also the quarter of the largest predicted loss.

Run:  python scripts/alper_timing_validation.py
Writes outputs/alper_timing_validation/ (quarterly.csv, by_episode.csv, summary.csv, README.md)
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402

import alper_common_timing as ct  # noqa: E402
import validate_two_stage as vts  # noqa: E402
from estimation.direct import climate_design, is_climate  # noqa: E402

OUT = ROOT / "outputs/alper_timing_validation"
SERIES = ["irrigated", "rainfed", "corn"]
EPISODES = ct.EPISODES
STRONG = ["1997-98", "2015-16", "2023-24"]
vts.EPISODES.update(EPISODES)
WORKERS = int(os.environ.get("WORKERS", "2"))


def direct_quarterly(job):
    eco, episode, th, b = job
    d, y, LR, LD, base, train, w = ct.fold_data(eco, episode)
    spec = replace(ct.SPEC_VAL, effect_break=b)
    X = pd.concat([climate_design(d, LR, LD, th, th, spec), base], axis=1)
    Xt = X.loc[train]
    Xt = Xt.loc[:, Xt.abs().sum() > 0]
    res = sm.GLM(y[train], Xt.to_numpy(float), family=sm.families.Poisson()).fit(maxiter=200, tol=1e-10)
    params = pd.Series(res.params, index=Xt.columns)
    Xv = X.reindex(columns=params.index, fill_value=0.0)
    eta = Xv.to_numpy(float) @ params.to_numpy()
    clim = [c for c in params.index if is_climate(c)]
    eta0 = eta - Xv[clim].to_numpy(float) @ params[clim].to_numpy()
    q = pd.DataFrame({"period": d.period[w].to_numpy(), "actual": y[w], "reference": np.exp(eta0[w]),
                      "predicted": np.exp(eta[w])})
    return q.groupby("period").sum().reset_index().assign(series=eco, episode=episode, approach="direct")


def two_stage_quarterly(job):
    eco, episode = job
    q = vts.run(eco, episode)
    return q.rename(columns={"chain": "predicted"})[["period", "actual", "reference", "predicted"]].assign(
        series=eco, episode=episode, approach="two-stage")


def measures(g):
    o = (1 - g.actual / g.reference) * 100
    p = (1 - g.predicted / g.reference) * 100
    return pd.Series(dict(n_quarters=len(g), corr=np.corrcoef(o, p)[0, 1] if o.std() > 0 and p.std() > 0 else np.nan,
                          rmse=float(np.sqrt(((p - o) ** 2).mean())),
                          peak_match=float(g.period.iloc[int(np.argmax(o.to_numpy()))] ==
                                           g.period.iloc[int(np.argmax(p.to_numpy()))]),
                          observed_total=(1 - g.actual.sum() / g.reference.sum()) * 100,
                          predicted_total=(1 - g.predicted.sum() / g.reference.sum()) * 100))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v = pd.read_csv(ROOT / "outputs/alper_common_timing/validation.csv")
    v = v[v.selection == "separate"]
    djobs = [(r.series, r.episode, float(r.theta), None if r.chosen_break == "none" else int(r.chosen_break))
             for r in v.itertuples()]
    tjobs = [(s, e) for s in SERIES for e in EPISODES]
    with ProcessPoolExecutor(WORKERS) as ex:
        parts = list(ex.map(direct_quarterly, djobs)) + list(ex.map(two_stage_quarterly, tjobs))
    q = pd.concat(parts, ignore_index=True)
    rice = q[q.series.isin(["irrigated", "rainfed"])].groupby(["approach", "episode", "period"])[
        ["actual", "reference", "predicted"]].sum().reset_index().assign(series="palay")
    q = pd.concat([q, rice], ignore_index=True)
    q["observed_loss_pct"] = (1 - q.actual / q.reference) * 100
    q["predicted_loss_pct"] = (1 - q.predicted / q.reference) * 100
    q.round(4).to_csv(OUT / "quarterly.csv", index=False)
    be = q.groupby(["approach", "series", "episode"]).apply(measures).reset_index()
    be.round(3).to_csv(OUT / "by_episode.csv", index=False)
    rows = []
    for (a, s), g in be.groupby(["approach", "series"]):
        for name, gg in (("8 episodes", g), ("3 strong", g[g.episode.isin(STRONG)])):
            rows.append(dict(approach=a, series=s, episodes=name, mean_corr=gg["corr"].mean(),
                             mean_rmse=gg.rmse.mean(), peak_match_share=gg.peak_match.mean()))
    summ = pd.DataFrame(rows)
    summ.round(3).to_csv(OUT / "summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(summ.round(2).to_string(index=False))
    print(be.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
