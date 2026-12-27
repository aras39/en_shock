#!/usr/bin/env python3
"""Fiji El Nino framework, agriculture: direct model for sugar cane (RONI -> cane crushed), as for the Philippines.

Model (annual, crop years 1962-2024; sugar cane crushed: Fiji Sugar Corporation (FSC) mill records for the crushing
seasons 1997-2023 (data/fsc/fsc_national_1997_2023.csv, from fsc_check.py), FAOSTAT for the other years):
    log(cane_t) = smooth trend (natural cubic spline, 5 df)
                  + b * max(RONI mean June of t-1 to April of t, 0)
                  + c * severe cyclone (>= 96 kt within 200 km of Fiji, November t-1 to October t) + e_t
The window is the growing season before the June-December crush: El Nino brings drought in the dry season of the
onset year and a weak wet season after it, which cuts the next crush (1998 after 1997). Only El Nino enters (positive
part); La Nina years count as neutral. A quadratic form (b2 * window^2) is reported as an alternative.

Outputs (fiji/results): episode validation (leave-one-episode-out), coefficients, and the shocks for the crop years
2026-2028 on the C3S December 2026 RONI path, in % of the crop year's cane crush against the same year without El Nino.

  python fiji/scripts/sugar_cane_direct_model.py [--faostat-only]   (run from the repository root)

--faostat-only reproduces the earlier FAOSTAT-only version (to stdout and *_faostat_only files) for comparison.
"""
import pathlib
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrix

ROOT = pathlib.Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "results"
OUT.mkdir(exist_ok=True)
YEARS = np.arange(1962, 2025)
rng = np.random.default_rng(42)

fa = pd.read_csv(D / "faostat/fiji_target_crops_long.csv")
cane = fa[(fa.Element == "Production") & (fa.crop == "sugar_cane")].set_index("Year").Value.astype(float)
FAO_ONLY = "--faostat-only" in sys.argv
SUF = "_faostat_only" if FAO_ONLY else ""
if not FAO_ONLY:  # FSC mill records (thousand tonnes) replace FAOSTAT where they exist
    fsc = pd.read_csv(D / "fsc/fsc_national_1997_2023.csv").set_index("season").cane_kt * 1000
    cane.loc[fsc.index] = fsc.values
roni = pd.read_csv(D / "enso/roni_nino34_monthly_ersst.csv")
roni = pd.Series(roni.rel_ssta.values, index=pd.to_datetime(roni.month))
c3 = pd.read_csv(D / "enso/c3s_roni_path_2026-12.csv", parse_dates=["date"]).set_index("date")
cyc = pd.read_csv(D / "cyclones/cyclones_within_200km_of_fiji_ibtracs.csv").groupby("crop_year").max_wind_kt.max()


def window(series, y):
    return max(series.loc[pd.Timestamp(y - 1, 6, 1):pd.Timestamp(y, 4, 1)].mean(), 0.0)


X0 = pd.DataFrame(index=YEARS)
X0["enso"] = [window(roni, y) for y in YEARS]
X0["enso2"] = X0.enso ** 2
X0["tc96"] = [1.0 if cyc.get(y, 0) >= 96 else 0.0 for y in YEARS]
y = np.log(cane.loc[YEARS])


def design(cols):
    t = dmatrix("cr(x, df=5)", {"x": YEARS}, return_type="dataframe")
    t.index = YEARS
    return pd.concat([t, X0[list(cols)]], axis=1)


def shock(x, c):
    return 100 * (np.exp(c * x) - 1)


lin, quad = ("enso", "tc96"), ("enso2", "tc96")
m_l, m_q = sm.OLS(y, design(lin)).fit(), sm.OLS(y, design(quad)).fit()
b, bq = m_l.params["enso"], m_q.params["enso2"]

# leave-one-episode-out (the episode year and its neighbours left out)
rows = []
for e in [yy for yy in YEARS if X0.enso[yy] >= 0.5]:
    keep = [yy for yy in YEARS if abs(yy - e) > 1]
    pl = sm.OLS(y.loc[keep], design(lin).loc[keep]).fit().params["enso"]
    pq = sm.OLS(y.loc[keep], design(quad).loc[keep]).fit().params["enso2"]
    obs = y[e] - (m_l.fittedvalues[e] - b * X0.enso[e])
    rows.append([e, round(X0.enso[e], 2), int(X0.tc96[e]), round(shock(X0.enso[e], pl), 1),
                 round(shock(X0.enso[e] ** 2, pq), 1), round(100 * (np.exp(obs) - 1), 1)])
pd.DataFrame(rows, columns=["crop_year", "roni_window_jun_prev_to_apr", "severe_cyclone", "linear_out_of_sample_pct",
                            "quadratic_out_of_sample_pct", "observed_el_nino_part_pct"]).to_csv(
    OUT / f"sugar_cane_episode_validation{SUF}.csv", index=False)
pd.DataFrame({"term": m_l.params.index, "coef": m_l.params.values, "se": m_l.bse.values}).to_csv(
    OUT / f"sugar_cane_model_linear_coefficients{SUF}.csv", index=False)

# block bootstrap of the coefficients (3-year blocks)
blocks = [YEARS[i:i + 3] for i in range(0, len(YEARS), 3)]
B, Bq = [], []
for _ in range(2000):
    idx = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
    B.append(sm.OLS(y.loc[idx].values, design(lin).loc[idx].values).fit().params[-2])
    Bq.append(sm.OLS(y.loc[idx].values, design(quad).loc[idx].values).fit().params[-2])
B, Bq = np.array(B), np.array(Bq)

# forecast windows: observed RONI to March 2026, then the C3S path (observed to October 2026, median after)
full = pd.concat([roni[:"2026-03-01"], c3.roni["2026-04-01":]])
full = full[~full.index.duplicated(keep="last")]
q10, q90 = full.copy(), full.copy()
for col, s in (("roni_q10", q10), ("roni_q90", q90)):
    v = c3[col].dropna()
    s.loc[v.index] = v
fc = {yy: window(full, yy) for yy in (2026, 2027, 2028)}
sd = (window(q90, 2027) - window(q10, 2027)) / 2.563
xs = np.clip(rng.normal(fc[2027], sd, len(B)), 0, None)
d27, dq = shock(xs, B), shock(xs ** 2, Bq)


def stress(d):
    return round(d[(d <= np.percentile(d, 7.5)) & (d >= np.percentile(d, 2.5))].mean(), 1)


S = pd.DataFrame({
    "crop_year": [2026, 2027, 2028],
    "roni_window_jun_prev_to_apr": [round(fc[k], 2) for k in (2026, 2027, 2028)],
    "linear_central_pct": [round(shock(fc[k], b), 1) for k in (2026, 2027, 2028)],
    "linear_range_5_pct": [0.0, round(np.percentile(d27, 5), 1), round(np.percentile(shock(fc[2028], B), 5), 1)],
    "linear_range_95_pct": [0.0, round(np.percentile(d27, 95), 1), round(np.percentile(shock(fc[2028], B), 95), 1)],
    "linear_stress_pct": [0.0, stress(d27), None],
    "quadratic_central_pct": [round(shock(fc[k] ** 2, bq), 1) for k in (2026, 2027, 2028)],
    "quadratic_range_5_pct": [0.0, round(np.percentile(dq, 5), 1), None],
    "quadratic_range_95_pct": [0.0, round(np.percentile(dq, 95), 1), None],
})
S.to_csv(OUT / f"sugar_cane_el_nino_shocks_C3S_2026-12{SUF}.csv", index=False)
print(S.to_string(index=False))
