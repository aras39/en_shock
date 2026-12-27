"""Perennial fruits (PF): El Nino shocks estimated crop by crop, each with its own timing, then added up.

Why: the PF shock (scripts/shocks_direct.py --crop pf) is estimated on the PF calorie index as a whole
with one timing (RONI lags 1-4). Crop by crop, the response comes at different lags (December 2026
check): non-Cavendish bananas lose about 1-2 quarters after the El Nino, mango gains first (lags 0-2)
and loses at lags 5-6, pineapple loses at lags 5-6, Cavendish shows no effect. One timing for the index
averages these responses, and lags 5-6 fall outside the 1-4 window.

What it does: the same direct approach as shocks_direct.py (recommended VR/PF specification: Poisson,
region spline trends, one national effect, RONI only; the same controls, paths and bootstrap), with
- four components of the PF index: Cavendish, other bananas (bungulan, lakatan, latundan, saba,
  others), mango, pineapple (calamansi, 0.2% of PF calories in 2021-2025, is left out: its many zero
  quarters make bootstrap draws fail), each in billion kcal (production x the FNRI calorie factor of
  the PF index, recovered exactly from the panel: energy = sum of factor x production);
- RONI lags 1-6 (K = 6) instead of 1-4, so the timing of each crop can reach 6 quarters;
- the components' shocks combined with their neutral production (calorie) shares into the PF shock
  ("pf crop by crop"); the PF index itself is also re-estimated with K = 6 ("pf, lags 1-6") to separate
  the effect of the longer window from that of estimating crop by crop.
Typhoon and flood controls: those of the PF index (no separate exposure for each fruit crop).

Run:  python scripts/shocks_pf_components.py [--reps 200]
Writes outputs/tables/shocks_pfc.csv, shocks_pfc_bootstrap.csv, shocks_pfc_regional.csv,
shocks_pfc_episode_totals.csv, direct_pfc_timing.csv; outputs/figures/shocks_pfc.png. PROVISIONAL.
"""
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import estimation.data as ed  # noqa: E402
import estimate_direct as m  # noqa: E402
import shocks_direct as sd  # noqa: E402
from estimation.direct import binomial_weights  # noqa: E402

PARTS = {"pfc_cavendish": ["banana_cavendish"],
         "pfc_other_banana": ["banana_bungulan", "banana_lakatan", "banana_latundan", "banana_saba",
                              "banana_others"],
         "pfc_mango": ["mango"], "pfc_pineapple": ["pineapple"]}
K6 = "pf_k6"


def calorie_factors():
    """Calorie factor of each PF crop (billion kcal per t), recovered from the panel by least squares:
    the PF energy is an exact linear sum of the crops' production (largest residual is checked)."""
    c = pd.read_csv(ed.PROC / "crop_region_quarter.csv")
    c = c[c.group == "pf"]
    X = c[c.variable == "production_t"].pivot_table(index=["region_code", "period"], columns="series",
                                                    values="value").fillna(0)
    y = (c[(c.series == "pf") & (c.variable == "energy_bkcal")].set_index(["region_code", "period"])
         .value.reindex(X.index).fillna(0))
    f, *_ = np.linalg.lstsq(X.to_numpy(), y.to_numpy(), rcond=None)
    assert np.abs(X.to_numpy() @ f - y.to_numpy()).max() < 1e-4, "PF energy is not an exact sum"
    return pd.Series(f, index=X.columns)


FACTOR = calorie_factors()
_production, _build = ed.production, ed.build


def production(series):
    if series in PARTS:
        c = pd.read_csv(ed.PROC / "crop_region_quarter.csv")
        c = c[c.series.isin(PARTS[series]) & (c.variable == "production_t")].copy()
        c["e"] = c.value * c.series.map(FACTOR)
        p = c.groupby(["region_code", "period"], as_index=False).e.sum().rename(columns={"e": "production_t"})
        return p[p.period <= ed.LAST].reset_index(drop=True)
    return _production("pf" if series == K6 else series)


def build(series, replace_=None):
    """The PF index's controls for each component (typhoon and flood exposure are per series)."""
    if series in PARTS or series == K6:
        base = _build("pf", replace_)
        return base.drop(columns="production_t").merge(production(series), on=["region_code", "period"],
                                                       how="inner", validate="1:1")
    return _build(series, replace_)


for s in list(PARTS) + [K6]:
    ed.GROUP[s] = "pf"
ed.production, ed.build = production, build
m.build, m.production = build, production
for mod in (m, sd):
    if hasattr(mod, "GROUP"):
        mod.GROUP.update({s: "pf" for s in list(PARTS) + [K6]})

_fit = sd.fit_params


def fit_params(d, y, LR, LD, base, model, grid, spec):
    """As shocks_direct.fit_params, after dropping the region x quarter cells that are all zero in the sample:
    a bootstrap draw of a small crop can leave such cells, whose fixed effect then diverges and stops the
    Poisson fit (NaN weights)."""
    y = np.asarray(y, float)
    cell = (d.region_code.astype(str) + d.q.astype(str)).to_numpy()
    tot = pd.Series(y).groupby(cell).transform("sum").to_numpy()
    k = tot > 0
    if k.all():
        return _fit(d, y, LR, LD, base, model, grid, spec)
    return _fit(d[k].reset_index(drop=True), y[k], LR[k], LD[k], base[k].reset_index(drop=True), model, grid, spec)


sd.fit_params = fit_params

_boot = sd.boot


def boot(job):
    """As shocks_direct.boot, but a draw whose Poisson fit still fails (a resample in which a small crop has too
    few non-zero years in a region, so a fixed effect or trend diverges) is replaced by a new resample of years,
    up to 10 times. The replaced draws are counted in the output (column redraws)."""
    rep, *rest = job
    for k in range(11):
        try:
            out = _boot((rep + 100000 * k, *rest))
            return out.assign(rep=rep, redraws=k)
        except ValueError as e:
            if "weights" not in str(e) or k == 10:
                raise
    raise RuntimeError("unreachable")


sd.boot = boot

SPEC = replace(m.RECOMMENDED_VRPF, name="recommended_vrpf_k6", K=6)
m.RECOMMENDED_BY_CROP["pfc"] = SPEC
sd.CONF["pfc"] = {"series": list(PARTS) + [K6], "main": "pf crop by crop",
                  "combine": ("pf crop by crop", list(PARTS)), "dashed": [K6, "pfc_other_banana"]}
sd.LABEL["pfc"] = "perennial fruits (PF), crop by crop"
sd.DASHED_LABEL.update({K6: "PF index, lags 1-6", "pfc_other_banana": "other bananas"})
sd.WORKERS = os.cpu_count() or 2


def timing_table(data, fits):
    rows = []
    for s, (params, tR, _) in fits.items():
        w = binomial_weights(tR, SPEC.K)
        rows.append({"series": s, "theta_R": tR, "R_coef": params.get("R", np.nan),
                     **{f"wR_lag{j + SPEC.first_lag}": round(w[j], 4) for j in range(SPEC.K)}})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    if "--crop" not in sys.argv:
        sys.argv += ["--crop", "pfc"]
    data = {e: sd.prepare(e, SPEC) for e in sd.CONF["pfc"]["series"]}
    fits = {e: sd.fit_params(*data[e], "ppml", sd.THETA_GRID, SPEC) for e in sd.CONF["pfc"]["series"]}
    t = timing_table(data, fits)
    t.to_csv(sd.TAB / "direct_pfc_timing.csv", index=False)
    print(t.to_string(index=False))
    sd.main()
