"""Strong El Nino test (26 Dec 2026, Alper Aras): does the El Nino loss grow faster than linearly in RONI?

Adds one national term to the recommended direct model of rice (irrigated, rainfed) and corn: the El Nino part of
RONI squared, (RONI+)^2, lag by lag, blended with the same timing weights as RONI+ ("BRP2_all"). Everything
else is the recommended specification (scripts/estimate_direct.py). The squared term is not interacted with the
season or the post-2000 change (one coefficient, so that three strong episodes can carry it).

Reports, for each series: the squared coefficient and its t (Poisson, sandwich SE from estimation.panel.fit),
the change in deviance; the shocks of the paths (1997-98, 2015-16, 2023-24, unit, C3S) under the linear and the
squared model (central, no bootstrap); and an out-of-sample check: both models re-estimated without 1997-98
(years 1997-1998 dropped), then the 1997-98 replay compared with the full-sample replay.

Run:  python scripts/test_strong_elnino_term.py
Writes outputs/tables/strong_elnino_term_coefficients.csv, strong_elnino_term_shocks.csv. Check only: nothing
delivered changes.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import estimation.direct as edir  # noqa: E402
import estimation.shocks as esh  # noqa: E402
import shocks_direct as sd  # noqa: E402

_cd = edir.climate_design
SQUARED = {"on": False}


def climate_design(p, lagsR, lagsD, tR, tD, spec=edir.Spec()):
    C = _cd(p, lagsR, lagsD, tR, tD, spec)
    if SQUARED["on"]:
        C["BRP2_all"] = edir.blended(np.clip(lagsR, 0, None) ** 2, tR)
    return C


for mod in (edir, esh, sd):
    mod.climate_design = climate_design


def run(crop, squared, drop_years=None):
    SQUARED["on"] = squared
    spec = sd.spec_of(crop)
    data = {}
    for eco in sd.CONF[crop]["series"]:
        d, y, LR, LD, base = sd.prepare(eco, spec)
        if drop_years:
            keep = ~d.period.str[:4].astype(int).isin(drop_years).to_numpy()
            d, y, LR, LD, base = (d[keep].reset_index(drop=True), y[keep], LR[keep], LD[keep],
                                  base[keep].reset_index(drop=True))
        data[eco] = (d, y, LR, LD, base)
    fits, coef = {}, []
    for eco, (d, y, LR, LD, base) in data.items():
        params, tR, tD = sd.fit_params(d, y, LR, LD, base, "ppml", sd.THETA_GRID, spec)
        fits[eco] = (params, tR, tD)
        X = pd.concat([climate_design(d, LR, LD, tR, tD, spec), base.loc[:, base.abs().sum() > 0]], axis=1)
        X = X.loc[:, X.abs().sum() > 0][params.index]
        res = sm.GLM(y, X.to_numpy(float), family=sm.families.Poisson()).fit(
            maxiter=200, tol=1e-10, cov_type="cluster", cov_kwds={"groups": d.period.str[:4].astype(int)})
        b = pd.Series(res.params, index=X.columns)
        se = pd.Series(res.bse, index=X.columns)
        coef.append({"series": eco, "squared": squared, "dropped": bool(drop_years), "theta_R": tR,
                     "deviance": res.deviance,
                     "RP2": b.get("BRP2_all", np.nan),
                     "RP2_t": b.get("BRP2_all", np.nan) / se.get("BRP2_all", np.nan)})
    nat, _ = sd.shocks(fits, data, crop, spec)
    return pd.DataFrame(coef), nat


if __name__ == "__main__":
    coefs, shocks = [], []
    for crop in ("rice", "corn"):
        for squared in (False, True):
            for drop in (None, [1997, 1998]):
                c, n = run(crop, squared, drop)
                coefs.append(c.assign(crop=crop))
                shocks.append(n.assign(squared=squared, dropped=bool(drop)))
                print(crop, "squared" if squared else "linear", "without 1997-98" if drop else "full", flush=True)
    C = pd.concat(coefs)
    S = pd.concat(shocks)
    C.round(4).to_csv(ROOT / "outputs/tables/strong_elnino_term_coefficients.csv", index=False)
    S.round(5).to_csv(ROOT / "outputs/tables/strong_elnino_term_shocks.csv", index=False)
    pd.set_option("display.width", 200)
    print(C.round(3).to_string(index=False))
    main = S[S.crop.isin(["palay", "corn"])]
    tot = (main.groupby(["crop", "path", "squared", "dropped"]).S_D.sum() / 4 * 100).round(2).unstack(["squared", "dropped"])
    print("\nEpisode total, % of a year's production (S_D summed / 4):")
    print(tot.to_string())
