#!/usr/bin/env python3
"""Numbers of the sugar cane sections of the Fiji methodology note and supplementary report (27 December 2026).

Robustness of the El Nino coefficient (trend 4, 5, 6 and 8 degrees of freedom; halves of the sample), block bootstrap
summary, Ljung-Box test of the residuals, summary of the out-of-sample check by El Nino crop year, the crush-year
window test, unexplained part of the onset-year crushes, replayed episodes on today's model, and the 2026 gap
against the path without El Nino with the 1962-2024 fit. Cane crushed as in sugar_cane_direct_model.py (FSC
1997-2023, FAOSTAT otherwise); --faostat-only gives the earlier FAOSTAT-only numbers.

  python fiji/scripts/sugar_cane_report_tables.py [--faostat-only]   (from the repository root)
Writes fiji/results/sugar_cane_report_tables[_faostat_only].csv (one row per number).
"""
import pathlib, sys, warnings
import numpy as np, pandas as pd, statsmodels.api as sm
from patsy import dmatrix
from statsmodels.stats.diagnostic import acorr_ljungbox

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "results"
FAO_ONLY = "--faostat-only" in sys.argv
YEARS = np.arange(1962, 2025)
fa = pd.read_csv(D / "faostat/fiji_target_crops_long.csv")
cane = fa[(fa.Element == "Production") & (fa.crop == "sugar_cane")].set_index("Year").Value.astype(float)
if not FAO_ONLY:
    fsc = pd.read_csv(D / "fsc/fsc_national_1997_2023.csv").set_index("season").cane_kt * 1000
    cane.loc[fsc.index] = fsc.values
r = pd.read_csv(D / "enso/roni_nino34_monthly_ersst.csv")
roni = pd.Series(r.rel_ssta.values, index=pd.to_datetime(r.month))
c3 = pd.read_csv(D / "enso/c3s_roni_path_2026-12.csv", parse_dates=["date"]).set_index("date")
R = pd.concat([roni[:"2026-03-01"], c3.roni["2026-04-01":"2026-10-01"]])
R = R[~R.index.duplicated(keep="last")]
cyc = pd.read_csv(D / "cyclones/cyclones_within_200km_of_fiji_ibtracs.csv").groupby("crop_year").max_wind_kt.max()


def wm(y, a, b, s=R):
    t0 = pd.Timestamp(y, 1, 1)
    return s.loc[t0 + pd.DateOffset(months=a - 1):t0 + pd.DateOffset(months=b - 1)].mean()


ALL = np.arange(1962, 2027)
E = pd.Series([max(wm(y, -6, 4), 0) for y in ALL], ALL)
TC = pd.Series([1.0 if cyc.get(y, 0) >= 96 else 0.0 for y in ALL], ALL)
y = np.log(cane.loc[YEARS])
rows = []


def put(k, v):
    rows.append((k, round(float(v), 4)))


def design(years, df=5, extra=None):
    years = np.array(list(years))
    t = dmatrix(f"cr(x, df={df})", {"x": years}, return_type="dataframe")
    t.index = years
    X = pd.concat([t, E.loc[years].rename("enso"), TC.loc[years].rename("tc96")], axis=1)
    return X if extra is None else pd.concat([X, extra.loc[years]], axis=1)


def loo(m):
    return np.mean((m.resid / (1 - m.get_influence().hat_matrix_diag)) ** 2) * 1e3


m = sm.OLS(y, design(YEARS)).fit()
b = m.params["enso"]
put("enso_central", b); put("enso_central_se", m.bse["enso"]); put("enso_central_loss_per_unit_pct", 100 * (np.exp(b) - 1))
put("cyclone", m.params["tc96"]); put("cyclone_t", m.tvalues["tc96"]); put("cyclone_loss_pct", 100 * (np.exp(m.params["tc96"]) - 1))
put("loo_central", loo(m))
for df in (4, 6, 8):
    mm = sm.OLS(y, design(YEARS, df)).fit()
    put(f"enso_df{df}", mm.params["enso"]); put(f"enso_df{df}_se", mm.bse["enso"])
for a, z in ((1962, 1993), (1994, 2024)):
    yrs = np.arange(a, z + 1)
    mm = sm.OLS(y.loc[yrs], design(yrs, 3)).fit()
    put(f"enso_{a}_{z}", mm.params["enso"]); put(f"enso_{a}_{z}_se", mm.bse["enso"])
lb = acorr_ljungbox(m.resid, lags=[1, 2], return_df=True)
put("ljung_box_p_lag1", lb.lb_pvalue.iloc[0]); put("ljung_box_p_lag2", lb.lb_pvalue.iloc[1])
rng = np.random.default_rng(42)
blocks = [YEARS[i:i + 3] for i in range(0, len(YEARS), 3)]
X = design(YEARS)
Bd = np.array([sm.OLS(y.loc[idx].values, X.loc[idx].values).fit().params[-2] for idx in
               (np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))]) for _ in range(2000))])
put("bootstrap_median", np.median(Bd)); put("bootstrap_p5", np.percentile(Bd, 5)); put("bootstrap_p95", np.percentile(Bd, 95))
put("bootstrap_share_below_zero", np.mean(Bd < 0))

v = pd.read_csv(OUT / ("sugar_cane_episode_validation" + ("_faostat_only" if FAO_ONLY else "") + ".csv"))
for lab, s in (("strong", v[v.roni_window_jun_prev_to_apr >= 1.4]), ("weaker", v[v.roni_window_jun_prev_to_apr < 1.4])):
    put(f"val_{lab}_central", s.linear_out_of_sample_pct.mean()); put(f"val_{lab}_quadratic", s.quadratic_out_of_sample_pct.mean())
    put(f"val_{lab}_observed", s.observed_el_nino_part_pct.mean())
put("val_mae_central", (v.linear_out_of_sample_pct - v.observed_el_nino_part_pct).abs().mean())
put("val_mae_quadratic", (v.quadratic_out_of_sample_pct - v.observed_el_nino_part_pct).abs().mean())

# crush-year test, onset-year residuals and the 2026 gap: spline knots over 1962-2026 (so that 2026 is inside the
# trend's span), fit on 1962-2024
S = np.arange(1962, 2027)
TS = dmatrix("cr(x, df=5)", {"x": S}, return_type="dataframe")
TS.index = S
XS = pd.concat([TS, E.rename("enso"), TC.rename("tc96")], axis=1)
ms = sm.OLS(y, XS.loc[YEARS]).fit()
put("crushyear_none_loo", loo(ms))
for lab, (a, z) in (("apr_jul", (4, 7)), ("apr_aug", (4, 8)), ("may_sep", (5, 9)), ("jun_nov", (6, 11))):
    cy = pd.Series([max(wm(yy, a, z), 0) for yy in S], S, name="cy")
    mm = sm.OLS(y, pd.concat([XS, cy], axis=1).loc[YEARS]).fit()
    put(f"crushyear_{lab}_coef", mm.params["cy"]); put(f"crushyear_{lab}_t", mm.tvalues["cy"]); put(f"crushyear_{lab}_loo", loo(mm))
for yy in YEARS:  # unexplained part of the onset-year crushes (April-August window of 0.5 or more)
    if wm(yy, 4, 8) >= 0.5:
        put(f"onset_unexplained_{yy}_pct", 100 * (np.exp(ms.resid[yy]) - 1))
path26 = XS.loc[[2026]].drop(columns=["enso", "tc96"]).values @ ms.params.drop(["enso", "tc96"]).values
put("gap_2026_fit_1962_pct", 100 * (1126599.0 / np.exp(path26[0]) - 1))
# replayed episodes: growing-season window of each year applied to today's model
for yy in (1983, 1998, 2016):
    put(f"replay_{yy}_pct", 100 * (np.exp(b * E[yy]) - 1))
o = pd.DataFrame(rows, columns=["item", "value"])
o.to_csv(OUT / ("sugar_cane_report_tables" + ("_faostat_only" if FAO_ONLY else "") + ".csv"), index=False)
print(o.to_string(index=False))
