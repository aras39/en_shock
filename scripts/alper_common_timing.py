"""Common timing parameter test (Alper Aras, December 2026). An experiment; the delivered shocks are not changed.

Question: do the quarterly 90% ranges narrow, without making the out-of-sample fit worse, if irrigated and
rainfed palay (and, as a second variant, corn as well) share one timing parameter theta (the binomial lag
weights of RONI, methodology v5 Eq. 5) instead of each series choosing its own?

Selections compared, all from the same profile curves (Poisson deviance on the theta grid, per series):
  separate          each series its own theta (as delivered; reproduces the delivered estimates)
  rice_common       irrigated and rainfed: theta minimising the sum of their deviances; corn its own
  rice_corn_common  irrigated, rainfed and corn: theta minimising the sum of the three deviances
White and yellow corn (checks) keep their own theta throughout. Summing Poisson deviances is the joint
quasi-likelihood of the series with independent errors; all are in thousand tonnes (estimation.data).

Ranges: the block bootstrap of scripts/shocks_direct.py (same seeds 1000 + rep, so the same years are drawn
for rice and corn and for every selection; 0.10 grid), with the three selections made inside each draw.
Estimation uncertainty only (no C3S member spread), so compare with the "estimates only" ranges.

Validation: the strict leave-one-episode-out test of scripts/validate_strict.py (held-out window = episode
+ 4 quarters; break year chosen inside each fold among 2000, 2005, 2010 and none; trends set on the training
years), on all eight El Nino episodes (validate_strict.EPISODES and alper_validate_more.MORE), delivered
specification (RONI only). With a common theta, the theta minimises the sum over series of each series'
best information criterion (deviance + k ln n) over the break years; each series then keeps its own break.

Ginevra's scripts are imported, not changed.

Run (GitHub Actions: .github/workflows/alper-common-timing.yml):
  python scripts/alper_common_timing.py boot --chunk central|0..7 --out part
  python scripts/alper_common_timing.py validate --episode 1997-98 --out part
  python scripts/alper_common_timing.py combine --parts part
Writes outputs/alper_common_timing/
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse  # noqa: E402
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
import shocks_direct as sd  # noqa: E402
import validate_strict as vs  # noqa: E402
from alper_validate_more import MORE  # noqa: E402
from estimation.direct import THETA_GRID, climate_design, is_climate, profile  # noqa: E402
from estimation.setup import break_dummies  # noqa: E402

OUT = ROOT / "outputs/alper_common_timing"
REPS = int(os.environ.get("REPS", "200"))
CHUNKS = int(os.environ.get("CHUNKS", "8"))
WORKERS = int(os.environ.get("WORKERS", "4"))
GRID_BOOT = sd.BOOT_GRID
SELECTIONS = {"separate": [], "rice_common": ["irrigated", "rainfed"],
              "rice_corn_common": ["irrigated", "rainfed", "corn"]}
KEEP = ["palay", "irrigated", "rainfed", "corn"]
EPISODES = {**vs.EPISODES, **MORE}
STRONG = ["1997-98", "2015-16", "2023-24"]  # vs.EPISODES is extended by alper_validate_more on import


# ---------------------------------------------------------------- shocks and bootstrap
def curve(d, y, LR, LD, base, spec, grid):
    base = base.loc[:, base.abs().sum() > 0]
    prof = profile(d, y, LR, LD, base, "ppml", spec, grid)
    return prof.set_index("theta_R").loss, base


def fit_at(d, y, LR, LD, base, spec, th):
    X = pd.concat([climate_design(d, LR, LD, th, th, spec), base], axis=1)
    X = X.loc[:, X.abs().sum() > 0]
    res = sm.GLM(y, X.to_numpy(float), family=sm.families.Poisson()).fit(maxiter=200, tol=1e-10)
    return pd.Series(res.params, index=X.columns), float(th), float(th)


def choose(curves):
    """series -> theta under each selection."""
    out = {}
    for sel, joint in SELECTIONS.items():
        th = {s: float(c.idxmin()) for s, c in curves.items()}
        if joint:
            tc = float(sum(curves[s] for s in joint).idxmin())
            th.update({s: tc for s in joint})
        out[sel] = th
    return out


def one_rep(rep):
    """rep = -1: the full sample on the 0.05 grid (central); else bootstrap draw `rep`."""
    specs = {"rice": sd.spec_of("rice"), "corn": sd.spec_of("corn")}
    data, sample, crop_of = {}, {}, {}
    for crop, spec in specs.items():
        for eco in sd.CONF[crop]["series"]:
            data[eco] = sd.prepare(eco, spec)
            crop_of[eco] = crop
    grid = THETA_GRID if rep < 0 else GRID_BOOT
    if rep >= 0:
        rng = np.random.default_rng(1000 + rep)
        years = np.arange(1987, 2026)
        draw = rng.choice(years, size=len(years), replace=True)
    curves, bases = {}, {}
    for eco, (d, y, LR, LD, base) in data.items():
        if rep >= 0:
            yr = d.period.str[:4].astype(int).to_numpy()
            idx = np.concatenate([np.flatnonzero(yr == v) for v in draw])
            d, y, LR, LD, base = (d.iloc[idx].reset_index(drop=True), y[idx], LR[idx], LD[idx],
                                  base.iloc[idx].reset_index(drop=True))
        sample[eco] = (d, y, LR, LD)
        curves[eco], bases[eco] = curve(d, y, LR, LD, base, specs[crop_of[eco]], grid)
    cache, rows = {}, []
    for sel, th in choose(curves).items():
        for crop, spec in specs.items():
            fits = {}
            for eco in sd.CONF[crop]["series"]:
                key = (eco, th[eco])
                if key not in cache:
                    cache[key] = fit_at(*sample[eco], bases[eco], spec, th[eco])
                fits[eco] = cache[key]
            nat, _ = sd.shocks(fits, {e: data[e] for e in sd.CONF[crop]["series"]}, crop, spec)
            nat = nat[nat.crop.isin(KEEP)]
            rows.append(nat.assign(selection=sel, rep=rep,
                                   theta=nat.crop.map(lambda c: th.get(c, np.nan))))
    out = pd.concat(rows, ignore_index=True)
    out["scenario_q"] = out.scenario_q.astype(str)
    return out[["selection", "rep", "path", "crop", "scenario_q", "step", "in_path", "S", "S_D", "theta"]]


def run_boot(chunk, out):
    out.mkdir(parents=True, exist_ok=True)
    if chunk == "central":
        reps = [-1]
    else:
        c = int(chunk)
        reps = [r for r in range(REPS) if r % CHUNKS == c]
    with ProcessPoolExecutor(WORKERS) as ex:
        res = pd.concat(list(ex.map(one_rep, reps)), ignore_index=True)
    res.round(6).to_csv(out / f"boot_{chunk}.csv", index=False)
    print(chunk, len(reps), "reps done")


# ---------------------------------------------------------------- validation
SPEC_VAL = vs.VARIANTS_ALL["recommended, no DMI (nested break)"]
VAL_SERIES = ["irrigated", "rainfed", "corn"]


def fold_data(eco, episode):
    p = m.build(eco)
    d, yser = m.sample(p, "ppml", m.GROUP[eco])
    y = yser.to_numpy(float)
    LR = m.index_lags("roni", d.period, SPEC_VAL.K, SPEC_VAL.first_lag)
    LD = m.index_lags("dmi", d.period, SPEC_VAL.K, SPEC_VAL.first_lag)
    per = pd.PeriodIndex(d.period, freq="Q")
    a, z = EPISODES[episode]
    held = (per >= pd.Period(a, "Q")) & (per <= pd.Period(z, "Q") + vs.EXTRA_AFTER)
    window = np.asarray((per >= pd.Period(a, "Q")) & (per <= pd.Period(z, "Q")))
    train = ~np.asarray(held)
    base = vs.base_design(d, train, SPEC_VAL, break_dummies(d, m.GROUP[eco]))
    return d, y, LR, LD, base, train, window


def ic_curve(job):
    eco, episode, b = job
    d, y, LR, LD, base, train, _ = fold_data(eco, episode)
    spec = replace(SPEC_VAL, effect_break=b)
    bt = base.loc[train]
    bt = bt.loc[:, bt.abs().sum() > 0].reset_index(drop=True)
    dt = d.loc[train].reset_index(drop=True)
    prof = profile(dt, y[train], LR[train], LD[train], bt, "ppml", spec, THETA_GRID)
    C = climate_design(dt, LR[train], LD[train], 0.5, 0.5, spec)
    k = int((C.abs().sum() > 0).sum()) + bt.shape[1]
    ic = prof.set_index("theta_R").loss + k * np.log(train.sum())
    return eco, b, ic


def refit(job):
    eco, episode, th, b = job
    d, y, LR, LD, base, train, w = fold_data(eco, episode)
    spec = replace(SPEC_VAL, effect_break=b)
    X = pd.concat([climate_design(d, LR, LD, th, th, spec), base], axis=1)
    Xt = X.loc[train]
    Xt = Xt.loc[:, Xt.abs().sum() > 0]
    res = sm.GLM(y[train], Xt.to_numpy(float), family=sm.families.Poisson()).fit(maxiter=200, tol=1e-10)
    params = pd.Series(res.params, index=Xt.columns)
    Xv = X.reindex(columns=params.index, fill_value=0.0)
    eta = Xv.to_numpy(float) @ params.to_numpy()
    clim = [c for c in params.index if is_climate(c)]
    eta0 = eta - Xv[clim].to_numpy(float) @ params[clim].to_numpy()
    obs = 1 - y[w].sum() / np.exp(eta0[w]).sum()
    pred = 1 - np.exp(eta[w]).sum() / np.exp(eta0[w]).sum()
    return obs * 100, pred * 100


def run_validate(episode, out):
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(eco, episode, b) for eco in VAL_SERIES for b in vs.BREAKS]
    with ProcessPoolExecutor(WORKERS) as ex:
        res = list(ex.map(ic_curve, jobs))
    ic = {}
    for eco, b, c in res:
        ic.setdefault(eco, {})[b] = c
    best = {eco: pd.concat(v, axis=1).min(axis=1) for eco, v in ic.items()}  # best over breaks, by theta
    rows, fits = [], []
    for sel, joint in SELECTIONS.items():
        for eco in VAL_SERIES:
            if eco in joint:
                th = float(sum(best[s] for s in joint).idxmin())
            else:
                th = float(best[eco].idxmin())
            b = min(ic[eco], key=lambda bb: ic[eco][bb].loc[th])
            rows.append(dict(selection=sel, series=eco, episode=episode, theta=th,
                             chosen_break="none" if b is None else str(b)))
            fits.append((eco, episode, th, b))
    with ProcessPoolExecutor(WORKERS) as ex:
        losses = list(ex.map(refit, fits))
    t = pd.DataFrame(rows)
    t["observed_loss_pct"] = [o for o, _ in losses]
    t["predicted_loss_pct"] = [p for _, p in losses]
    t["error_pts"] = t.predicted_loss_pct - t.observed_loss_pct
    t.round(3).to_csv(out / f"validate_{episode}.csv", index=False)
    print(t.round(2).to_string(index=False))


# ---------------------------------------------------------------- combine
def run_combine(parts):
    OUT.mkdir(parents=True, exist_ok=True)
    boot = pd.concat([pd.read_csv(f) for f in sorted(parts.glob("boot_*.csv"))], ignore_index=True)
    cen = boot[boot.rep == -1]
    drw = boot[boot.rep >= 0]
    key = ["selection", "path", "crop"]
    # totals over each scenario, % of a year's production
    tc = cen.groupby(key).S_D.sum().div(4).mul(100).rename("central")
    td = drw.groupby(key + ["rep"]).S_D.sum().div(4).mul(100)
    tq = td.groupby(key).quantile([0.05, 0.95]).unstack().rename(columns={0.05: "p05", 0.95: "p95"})
    tot = pd.concat([tc, tq], axis=1).reset_index()
    tot["width"] = tot.p95 - tot.p05
    tot.round(2).to_csv(OUT / "totals.csv", index=False)
    # quarterly ranges of S_D (the DEFINE-PH shock)
    qk = key + ["scenario_q", "step", "in_path"]
    qc = cen.groupby(qk).S_D.sum().mul(100).rename("central")
    qq = drw.groupby(qk).S_D.quantile([0.05, 0.95]).mul(100).unstack().rename(columns={0.05: "p05", 0.95: "p95"})
    qr = pd.concat([qc, qq], axis=1).reset_index()
    qr["width"] = qr.p95 - qr.p05
    qr.round(2).to_csv(OUT / "quarterly_ranges.csv", index=False)
    w = qr.groupby(key).width.mean().unstack("selection")
    for s in ("rice_common", "rice_corn_common"):
        w[f"{s}_vs_separate_pct"] = (w[s] / w["separate"] - 1) * 100
    w.round(2).to_csv(OUT / "quarterly_width_summary.csv")
    # thetas
    th = (cen.groupby(["selection", "crop"]).theta.first().unstack("crop"))
    th.to_csv(OUT / "thetas_central.csv")
    thd = drw.groupby(["selection", "crop", "rep"]).theta.first().groupby(["selection", "crop"]).describe()
    thd.round(3).to_csv(OUT / "thetas_bootstrap.csv")
    # validation
    val = pd.concat([pd.read_csv(f) for f in sorted(parts.glob("validate_*.csv"))], ignore_index=True)
    val.round(3).to_csv(OUT / "validation.csv", index=False)
    vsum = []
    for (sel, eco), g in val.groupby(["selection", "series"]):
        s = g[g.episode.isin(STRONG)]
        vsum.append(dict(selection=sel, series=eco, mean_error=g.error_pts.mean(),
                         mae_8=g.error_pts.abs().mean(), mae_strong3=s.error_pts.abs().mean(),
                         max_abs_error=g.error_pts.abs().max()))
    vsum = pd.DataFrame(vsum)
    vsum.round(2).to_csv(OUT / "validation_summary.csv", index=False)
    pd.set_option("display.width", 200)
    lines = ["# Common timing parameter test: results\n",
             "Built by `scripts/alper_common_timing.py` (see its docstring). Estimation uncertainty only.\n",
             "## Central theta by selection\n", th.to_markdown(), "",
             "## Totals, % of a year's production (central, bootstrap 5th-95th)\n",
             tot[tot.crop.isin(["palay", "corn"])].round(2).to_markdown(index=False), "",
             "## Mean width of the quarterly 90% ranges of S_D (points) and change against separate\n",
             w.round(2).to_markdown(), "",
             "## Validation, eight episodes (error = predicted - observed, points)\n",
             vsum.round(2).to_markdown(index=False), "",
             "## Validation by episode\n",
             val.pivot_table(index=["series", "episode"], columns="selection", values="error_pts").round(2).to_markdown(), ""]
    (OUT / "RESULTS.md").write_text("\n".join(lines))
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("boot")
    b.add_argument("--chunk", required=True)
    b.add_argument("--out", default="part")
    v = sub.add_parser("validate")
    v.add_argument("--episode", required=True, choices=list(EPISODES))
    v.add_argument("--out", default="part")
    c = sub.add_parser("combine")
    c.add_argument("--parts", default="part")
    a = ap.parse_args()
    if a.cmd == "boot":
        run_boot(a.chunk, Path(a.out))
    elif a.cmd == "validate":
        run_validate(a.episode, Path(a.out))
    else:
        run_combine(Path(a.parts))


if __name__ == "__main__":
    main()
