"""Irrigation check (27 Dec 2026, Alper Aras): does the direct model of irrigated palay miss the irrigation channel?

Question: El Nino cuts irrigation water (NIA dry-season irrigated area of the national systems fell by 8-14% in
1983, 1987-88 and 1998). The direct model sees this only through RONI. If the loss also depends on how much water
the reservoirs hold when El Nino comes, the model misses part of the channel.

Reservoir state (storage proxy): ERA5-Land runoff over the catchments of the irrigation reservoirs (branch
ph-reservoirs-results): San Roque for Ilocos (R01), Magat for Cagayan Valley (R02), the mean of Pantabangan and
Angat for Central Luzon (R03). For dry-season harvests (Q1, Q2): log inflow of June of the year before to January
(what fills the reservoirs for the dry-season crop); for wet-season harvests (Q3, Q4): log inflow of the 6 months
to the end of the quarter. Anomaly from the region-quarter mean, 1987-2025. Zero in the other regions (no large
reservoir system).

Test: the recommended irrigated-palay model (scripts/estimate_direct.py, Poisson) plus
  W   = storage anomaly (water itself, a control),
  RxW = blended El Nino (RONI+) x (- storage anomaly) (El Nino hurts more when the reservoirs are low),
both with the timing of the main model. Reported: coefficients and t (sandwich SE clustered by year), change in
deviance, and an out-of-sample check: both models estimated without 1997-1998, then irrigated production of the
reservoir regions and of the country predicted for 1997Q3-1998Q4 and compared with the actual.

Second run ("regional"): the same test with each region's own ERA5 runoff as the water proxy, in all regions,
for the run-of-river national irrigation systems (most national systems have no reservoir).

Run:  python scripts/test_irrigation_reservoir.py CATCHMENT_CSV   (or: regional)
Writes data/processed/reservoir_storage_proxy.csv and outputs/tables/irrigation_reservoir_test.csv.
Check only: nothing delivered changes.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import shocks_direct as sd  # noqa: E402
from estimation.direct import blended, climate_design  # noqa: E402

REG = {"R01": ["san_roque"], "R02": ["magat"], "R03": ["pantabangan", "angat"]}


def storage(cat_csv):
    if cat_csv == "regional":
        # run-of-river check: each region's own ERA5 runoff (data/processed/weather_region_month.csv), all regions
        w = pd.read_csv(ROOT / "data/processed/weather_region_month.csv")
        w["date"] = pd.to_datetime(w.month)
        ro = w.pivot(index="date", columns="region_code", values="ro_mm")
        reg_map = {r: [r] for r in ro.columns}
    else:
        c = pd.read_csv(cat_csv)
        c["date"] = pd.to_datetime(c.month)
        ro = c.pivot(index="date", columns="catchment", values="runoff_mm")
        reg_map = REG
    rows = []
    for reg, cs in reg_map.items():
        for y in range(1986, 2027):
            for q in range(1, 5):
                if q in (1, 2):
                    ms = [pd.Timestamp(y - 1, 6, 1) + pd.DateOffset(months=k) for k in range(8)]
                else:
                    e = pd.Timestamp(y, 3 * q, 1)
                    ms = [e - pd.DateOffset(months=k) for k in range(6)]
                if max(ms) > ro.index.max() or min(ms) < ro.index.min():
                    continue
                rows.append((reg, f"{y}Q{q}", q, np.log(ro.loc[ms, cs].sum().mean())))
    s = pd.DataFrame(rows, columns=["region_code", "period", "q", "lnU"])
    base = s[s.period.str[:4].astype(int).between(1987, 2025)].groupby(["region_code", "q"]).lnU.mean()
    s["W"] = s.lnU - s.set_index(["region_code", "q"]).index.map(base).to_numpy()
    return s


def design(d, LR, LD, base, tR, tD, spec, S, extra):
    C = climate_design(d, LR, LD, tR, tD, spec)
    X = pd.concat([C, base.loc[:, base.abs().sum() > 0]], axis=1)
    if extra:
        w = d[["region_code", "period"]].merge(S[["region_code", "period", "W"]], how="left").W.fillna(0).to_numpy()
        X["W"] = w
        X["BRxW_all"] = blended(np.clip(LR, 0, None), tR) * (-w)
    return X.loc[:, X.abs().sum() > 0]


def fit(X, y, groups):
    return sm.GLM(y, X.to_numpy(float), family=sm.families.Poisson()).fit(
        maxiter=300, tol=1e-10, cov_type="cluster", cov_kwds={"groups": groups})


if __name__ == "__main__":
    S = storage(sys.argv[1])
    tag = "_regional" if sys.argv[1] == "regional" else ""
    S.round(4).to_csv(ROOT / f"data/processed/reservoir_storage_proxy{tag}.csv", index=False)
    spec = sd.spec_of("rice")
    d, y, LR, LD, base = sd.prepare("irrigated", spec)
    params, tR, tD = sd.fit_params(d, y, LR, LD, base, "ppml", sd.THETA_GRID, spec)
    yr = d.period.str[:4].astype(int).to_numpy()
    rows, out = [], []
    for extra in (False, True):
        X = design(d, LR, LD, base, tR, tD, spec, S, extra)
        r = fit(X, y, yr)
        b = pd.Series(r.params, index=X.columns)
        t = pd.Series(r.tvalues, index=X.columns)
        row = {"model": "with reservoir terms" if extra else "main", "theta_R": tR, "deviance": round(r.deviance, 1)}
        if extra:
            row.update(W=round(b.W, 4), W_t=round(t.W, 2), RxW=round(b.BRxW_all, 4), RxW_t=round(t.BRxW_all, 2))
        # out of sample: drop 1997-1998, predict 1997Q3-1998Q4
        keep = ~np.isin(yr, [1997, 1998])
        r2 = sm.GLM(y[keep], X[keep].to_numpy(float), family=sm.families.Poisson()).fit(maxiter=300, tol=1e-10)
        pred = np.exp(X.to_numpy(float) @ r2.params) * sd.m.PPML_SCALE["palay"]
        win = d.period.between("1997Q3", "1998Q4").to_numpy()
        luz = d.region_code.isin(list(REG)).to_numpy()
        for name, msk in (("reservoir regions", win & luz), ("other regions", win & ~luz), ("Philippines", win)):
            act = d.production_t.to_numpy()[msk].sum()
            row[f"oos_error_pct_{name}"] = round(100 * (pred[msk].sum() / act - 1), 1)
        rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv(ROOT / f"outputs/tables/irrigation_reservoir_test{tag}.csv", index=False)
    pd.set_option("display.width", 220)
    print(R.to_string(index=False))
    if tag:
        sys.exit(0)
    print("\nStorage anomaly, dry-season harvests (Q1):")
    print(S[S.q == 1].pivot(index="period", columns="region_code", values="W").loc[
        ["1983Q1", "1988Q1", "1992Q1", "1998Q1", "2010Q1", "2016Q1", "2019Q1", "2024Q1", "2026Q1"]
        if "1983Q1" in set(S.period) else ["1988Q1", "1992Q1", "1998Q1", "2010Q1", "2016Q1", "2019Q1", "2024Q1", "2026Q1"]].round(2))
