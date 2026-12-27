#!/usr/bin/env python3
"""Checks of the sugar cane direct model reported in the README, for the two data versions (27 December 2026):
FAOSTAT only, and FSC mill records for 1997-2023 with FAOSTAT for the other years (the model in use).

For each: El Nino and severe-cyclone coefficients; El Nino coefficient for trend degrees of freedom 3-7 and for the
halves 1962-1993 and 1994-2024 (3 df); share of 2,000 block-bootstrap draws below zero (3-year blocks, seed 42);
leave-one-episode-out mean squared error (x 1e-3) of the linear and quadratic forms on the El Nino crop years
(window >= 0.5, each left out with its neighbours). Writes results/sugar_cane_model_stats.csv.
Window choice: the six El Nino windows, and the quadratic form of the June-April window, (also used for the root crops), positive part and full index, compared by
leave-one-out error (x 1e-3) with the model without the index. Writes results/sugar_cane_windows.csv.

  python fiji/scripts/sugar_cane_model_stats.py   (run from the repository root)
"""
import pathlib, warnings
import numpy as np, pandas as pd, statsmodels.api as sm
from patsy import dmatrix

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "data"
YEARS = np.arange(1962, 2025)
fa = pd.read_csv(D / "faostat/fiji_target_crops_long.csv")
fao = fa[(fa.Element == "Production") & (fa.crop == "sugar_cane")].set_index("Year").Value.astype(float)
fsc = pd.read_csv(D / "fsc/fsc_national_1997_2023.csv").set_index("season").cane_kt * 1000
spl = fao.copy()
spl.loc[fsc.index] = fsc.values
r = pd.read_csv(D / "enso/roni_nino34_monthly_ersst.csv")
roni = pd.Series(r.rel_ssta.values, index=pd.to_datetime(r.month))
cyc = pd.read_csv(D / "cyclones/cyclones_within_200km_of_fiji_ibtracs.csv").groupby("crop_year").max_wind_kt.max()
ENSO = pd.Series([max(roni.loc[pd.Timestamp(y - 1, 6, 1):pd.Timestamp(y, 4, 1)].mean(), 0) for y in YEARS], YEARS)
TC = pd.Series([1.0 if cyc.get(y, 0) >= 96 else 0.0 for y in YEARS], YEARS)


def fit(s, df=5, years=YEARS, sq=False):
    yrs = np.array(list(years))
    t = dmatrix(f"cr(x, df={df})", {"x": yrs}, return_type="dataframe").values
    e = ENSO.loc[yrs].values
    X = np.column_stack([t, e ** 2 if sq else e, TC.loc[yrs].values])
    y = np.log(s.loc[yrs].values)
    return sm.OLS(y, X).fit(), X, y


rows = []
for name, s in (("FAOSTAT only", fao), ("FSC 1997-2023, FAOSTAT otherwise (in use)", spl)):
    m, X, y = fit(s)
    row = {"data": name, "enso": m.params[-2], "enso_se": m.bse[-2], "severe_cyclone": m.params[-1],
           "t_cyclone": m.tvalues[-1]}
    for d in (3, 4, 5, 6, 7):
        row[f"enso_trend_df{d}"] = fit(s, df=d)[0].params[-2]
    row["enso_1962_1993"] = fit(s, 3, range(1962, 1994))[0].params[-2]
    row["enso_1994_2024"] = fit(s, 3, range(1994, 2025))[0].params[-2]
    rng = np.random.default_rng(42)
    blocks = [np.arange(i, min(i + 3, len(YEARS))) for i in range(0, len(YEARS), 3)]
    B = [sm.OLS(y[idx], X[idx]).fit().params[-2] for idx in
         (np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))]) for _ in range(2000))]
    row["bootstrap_share_below_zero"] = np.mean(np.array(B) < 0)
    for sq, lab in ((False, "loo_mse_linear_x1e3"), (True, "loo_mse_quadratic_x1e3")):
        _, XX, yy = fit(s, sq=sq)
        err = [(yy[k] - XX[k] @ sm.OLS(yy[np.abs(YEARS - yr) > 1], XX[np.abs(YEARS - yr) > 1]).fit().params) ** 2
               for k, yr in enumerate(YEARS) if ENSO[yr] >= 0.5]
        row[lab] = 1e3 * np.mean(err)
    rows.append(row)
o = pd.DataFrame(rows).round(4)
o.to_csv(ROOT / "results/sugar_cane_model_stats.csv", index=False)
print(o.T.to_string())


# ---- window choice (the six windows of root_crops_check.py)
W1 = {"jun_dec_prev": (-6, 0), "jan_apr": (1, 4), "jun_nov": (6, 11), "jun_prev_to_apr": (-6, 4)}
SPECS = {"Jun-Apr": ["jun_prev_to_apr"], "Jun-Dec prev": ["jun_dec_prev"], "Jun-Dec prev + Jan-Apr": ["jun_dec_prev", "jan_apr"],
         "Jun-Nov same year": ["jun_nov"], "Jun-Dec prev + Jun-Nov": ["jun_dec_prev", "jun_nov"],
         "all three": ["jun_dec_prev", "jan_apr", "jun_nov"]}
T = dmatrix("cr(x, df=5)", {"x": YEARS}, return_type="dataframe")
T.index = YEARS


def wm(y, a, b):
    t0 = pd.Timestamp(y, 1, 1)
    return roni.loc[t0 + pd.DateOffset(months=a - 1):t0 + pd.DateOffset(months=b - 1)].mean()


def loo(m):
    return np.mean((m.resid / (1 - m.get_influence().hat_matrix_diag)) ** 2) * 1e3


rows = []
for name, s in (("FAOSTAT only", fao), ("FSC 1997-2023, FAOSTAT otherwise (in use)", spl)):
    y = np.log(s.loc[YEARS])
    base = loo(sm.OLS(y, pd.concat([T, TC.rename("tc96")], axis=1)).fit())
    for spec, ws in SPECS.items():
        for kind in ("positive", "full"):
            X = pd.DataFrame({w: [max(wm(yy, *W1[w]), 0) if kind == "positive" else wm(yy, *W1[w]) for yy in YEARS]
                              for w in ws}, index=YEARS)
            m = sm.OLS(y, pd.concat([T, X, TC.rename("tc96")], axis=1)).fit()
            rows.append({"data": name, "window": spec, "index": kind, "loo_x1e3": round(loo(m), 2),
                         "loo_without_index_x1e3": round(base, 2),
                         "coefficients": "; ".join(f"{w} {m.params[w]:+.3f} (t={m.tvalues[w]:+.1f})" for w in ws)})
    for lab, e in (("Jun-Apr squared (quadratic form)", ENSO ** 2),):
        m = sm.OLS(y, pd.concat([T, e.rename("q"), TC.rename("tc96")], axis=1)).fit()
        rows.append({"data": name, "window": lab, "index": "positive", "loo_x1e3": round(loo(m), 2),
                     "loo_without_index_x1e3": round(base, 2), "coefficients": f"squared {m.params['q']:+.3f} (t={m.tvalues['q']:+.1f})"})
w = pd.DataFrame(rows)
w.to_csv(ROOT / "results/sugar_cane_windows.csv", index=False)
print(w.sort_values(["data", "loo_x1e3"]).to_string(index=False))
