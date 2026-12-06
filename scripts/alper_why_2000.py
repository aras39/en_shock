"""Why is the El Nino effect on rice smaller after 2000? A test with measured regional variables
(Alper Aras, December 2026). A diagnostic; the delivered shocks are not changed.

The delivered rice model lets the El Nino (and La Nina) effect shift from 2000 by a common amount in all
regions. Here the shift is replaced, or complemented, by the interaction of the El Nino terms with
variables measured by region and year from the same PSA data (data/processed/rice_region_quarter.csv):
  irr   irrigated share of palay area harvested in the region (irrigated / (irrigated + rainfed)),
        mean of the three previous years (lagged, so that a drought's loss of rainfed area does not enter)
  yld   log palay yield of the region (production / area harvested, both ecosystems), mean of the three
        previous years (a measure of technology: varieties, inputs, practices)
Both are standardised over the sample. If a measured variable explains the smaller effect, the model
with it should fit at least as well as the step in 2000, and adding it to the step should make the step
small; if not, the step remains.

Models (Poisson, timing profiled on the 0.05 grid as in the main estimation, specification otherwise as
delivered for rice): M0 no change over time; M1 step in 2000 (delivered); M2 irr; M3 yld; M4 step + irr;
M5 step + yld; M6 linear decline over time (as in section 2.3). Information criterion = deviance + k ln n
(lower is better). t-statistics with Driscoll-Kraay standard errors (estimation.panel).

Run:  python scripts/alper_why_2000.py
Writes outputs/alper_why_2000/ (models.csv, variables_by_period.csv)
"""
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402

import shocks_direct as sd  # noqa: E402
from estimation.direct import THETA_GRID, blended, climate_design  # noqa: E402
from estimation.panel import fit  # noqa: E402

OUT = ROOT / "outputs/alper_why_2000"


def regional_variables():
    r = pd.read_csv(ROOT / "data/processed/rice_region_quarter.csv")
    r = r[r.ecosystem.isin(["irrigated", "rainfed"])].copy()
    r["year"] = r.period.str[:4].astype(int)
    a = r.groupby(["region_code", "year", "ecosystem"])[["production_t", "area_ha"]].sum().unstack("ecosystem")
    v = pd.DataFrame({"irr_raw": a[("area_ha", "irrigated")] / (a[("area_ha", "irrigated")] + a[("area_ha", "rainfed")]),
                      "yld_raw": np.log((a[("production_t", "irrigated")] + a[("production_t", "rainfed")])
                                        / (a[("area_ha", "irrigated")] + a[("area_ha", "rainfed")]))}).reset_index()
    out = []
    for reg, g in v.groupby("region_code"):
        g = g.sort_values("year").set_index("year")
        lag = g[["irr_raw", "yld_raw"]].shift(1).rolling(3, min_periods=1).mean()
        lag = lag.fillna(g[["irr_raw", "yld_raw"]].iloc[0])  # first year: its own value
        out.append(lag.rename(columns={"irr_raw": "irr", "yld_raw": "yld"}).assign(region_code=reg).reset_index())
    lv = pd.concat(out)
    return v, lv


def design(d, LR, th, spec, xvars, X):
    C = climate_design(d, LR, LR, th, th, spec)
    zp = blended(np.clip(LR, 0, None), th)
    zn = blended(np.clip(LR, None, 0), th)
    for x in xvars:
        C[f"SRP_{x}"] = zp * X[x].to_numpy()
        C[f"SRN_{x}"] = zn * X[x].to_numpy()
    return C


def run_model(eco, spec, xvars, lv):
    d, y, LR, LD, base = sd.prepare(eco, spec)
    base = base.loc[:, base.abs().sum() > 0]
    yr = d.period.str[:4].astype(int)
    X = d[["region_code"]].assign(year=yr.values).merge(lv, on=["region_code", "year"], how="left")
    for x in ("irr", "yld"):
        X[x] = (X[x] - X[x].mean()) / X[x].std()
    X.index = d.index
    best = None
    for th in THETA_GRID:
        M = pd.concat([design(d, LR, th, spec, xvars, X), base], axis=1)
        M = M.loc[:, M.abs().sum() > 0]
        dev = sm.GLM(y, M.to_numpy(float), family=sm.families.Poisson()).fit(maxiter=200, tol=1e-10).deviance
        if best is None or dev < best[0]:
            best = (dev, th, M)
    dev, th, M = best
    res = fit(pd.Series(y), M.reset_index(drop=True), d.period.reset_index(drop=True), "ppml")
    t = res["params"] / pd.Series(res["se"], index=res["params"].index)
    keep = [c for c in M.columns if c.startswith("SRP_")]
    return dict(series=eco, theta=th, deviance=dev, k=M.shape[1], ic=dev + M.shape[1] * np.log(len(y)),
                **{f"coef_{c}": res["params"][c] for c in keep}, **{f"t_{c}": t[c] for c in keep})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v, lv = regional_variables()
    per = pd.cut(v.year, [1986, 1999, 2009, 2025], labels=["1987-1999", "2000-2009", "2010-2025"])
    v.assign(period=per, yield_t_ha=np.exp(v.yld_raw)).groupby("period", observed=True)[["irr_raw", "yield_t_ha"]].agg(
        ["mean", "std"]).round(3).to_csv(OUT / "variables_by_period.csv")
    base = replace(sd.spec_of("rice"), effect_break=None)
    models = {"M0 no change": (base, []), "M1 step 2000 (delivered)": (sd.spec_of("rice"), []),
              "M2 irrigated share": (base, ["irr"]), "M3 yield": (base, ["yld"]),
              "M4 step + irrigated share": (sd.spec_of("rice"), ["irr"]),
              "M5 step + yield": (sd.spec_of("rice"), ["yld"]),
              "M6 linear decline": (replace(base, effect_trend=True), [])}
    rows = []
    for eco in ("irrigated", "rainfed"):
        for name, (spec, xv) in models.items():
            r = run_model(eco, spec, xv, lv)
            rows.append(dict(model=name, **r))
            print(eco, name, round(r["ic"], 1), {k: round(v_, 3) for k, v_ in r.items() if k.startswith(("coef", "t_"))})
    t = pd.DataFrame(rows)
    t["ic_vs_step"] = t.ic - t.groupby("series").ic.transform(lambda s: s[t.loc[s.index, "model"] == "M1 step 2000 (delivered)"].iloc[0])
    t.round(4).to_csv(OUT / "models.csv", index=False)
    print(t[["series", "model", "theta", "ic_vs_step"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
