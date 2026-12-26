#!/usr/bin/env python3
"""Fiji root crops: direct and two-stage tests of an El Nino effect (cassava, taro, sweet potato, yams, all roots).

Direct model, years 1962-2024 (FAOSTAT production):
    ln Q_t = f(t) + sum_w beta_w E_{w,t} + gamma TC_t + e_t
  for six El Nino windows w (as for sugar cane), positive part and full index; compared by leave-one-out error with
  the model without the index.
Two-stage model, 1979-2024, weather of each crop's own growing areas: ERA5 averages over the four divisions
  (data/era5_fiji_divisions_monthly.csv), weighted by the crop's volume harvested by division in the 2020 Agriculture
  Census (data/census/fac2020_volume_by_division.csv); all roots and tubers use the sum of the four crops:
  Stage A  ln Q_t = f(t) + a_wet W_wet,t + a_dry W_dry,t + gamma TC_t + e_t
           W = root-zone soil water anomaly (points), wet = November t-1 to April t, dry = May to October t
  Stage B  W_k,t = c_k + b_k R_k,t + zeta_k (g(t) - g(2000)) + u_k,t   (R = mean RONI of the window, g = global trend)
  El Nino part S_t = 100 (exp(sum_k a_k b_k R_k,t) - 1), on the C3S December 2026 path for 2026-2028.

  python fiji/scripts/root_crops_check.py   (from the repository root)
Writes fiji/results/root_crops_direct_windows.csv and fiji/results/root_crops_two_stage.csv.
"""
import pathlib
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrix

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "results"
CROPS = ["cassava", "taro", "sweet_potato", "yams", "roots_total"]

fa = pd.read_csv(D / "faostat/fiji_target_crops_long.csv")
prod = fa[fa.Element == "Production"].pivot(index="Year", columns="crop", values="Value")
flags = fa[fa.Element == "Production"].pivot(index="Year", columns="crop", values="Flag")
ro = pd.read_csv(D / "enso/roni_nino34_monthly_ersst.csv")
ro = pd.Series(ro.rel_ssta.values, index=pd.to_datetime(ro.month))
c3 = pd.read_csv(D / "enso/c3s_roni_path_2026-12.csv", parse_dates=["date"]).set_index("date")
R = pd.concat([ro[:"2026-03-01"], c3.roni["2026-04-01":]])
R = R[~R.index.duplicated(keep="last")]
gm = pd.read_csv(D / "enso/gmst_trend.csv").set_index("year").gmst_trend
cyc = pd.read_csv(D / "cyclones/cyclones_within_200km_of_fiji_ibtracs.csv").groupby("crop_year").max_wind_kt.max()


def wm(s, y, a, b):
    return s.loc[pd.Timestamp(y, 1, 1) + pd.DateOffset(months=a - 1):pd.Timestamp(y, 1, 1) + pd.DateOffset(months=b - 1)].mean()


def loo(m):
    return np.mean((m.resid / (1 - m.get_influence().hat_matrix_diag)) ** 2) * 1e3


# ---- direct model
YRS = np.arange(1962, 2025)
T = dmatrix("cr(x, df=5)", {"x": YRS}, return_type="dataframe")
T.index = YRS
TC = pd.Series([1.0 if cyc.get(y, 0) >= 96 else 0.0 for y in YRS], index=YRS, name="tc96")
W1 = {"jun_dec_prev": (-6, 0), "jan_apr": (1, 4), "jun_nov": (6, 11), "jun_prev_to_apr": (-6, 4)}
SPECS = {"Jun-Apr": ["jun_prev_to_apr"], "Jun-Dec prev": ["jun_dec_prev"], "Jun-Dec prev + Jan-Apr": ["jun_dec_prev", "jan_apr"],
         "Jun-Nov same year": ["jun_nov"], "Jun-Dec prev + Jun-Nov": ["jun_dec_prev", "jun_nov"],
         "all three": ["jun_dec_prev", "jan_apr", "jun_nov"]}
rows = []
for crop in CROPS:
    y = np.log(prod.loc[YRS, crop])
    base = loo(sm.OLS(y, pd.concat([T, TC], axis=1)).fit())
    est = int((flags.loc[YRS, crop] == "E").sum()) if crop in flags else None
    for name, ws in SPECS.items():
        for kind in ("positive", "full"):
            X = pd.DataFrame({w: [max(wm(R, yy, *W1[w]), 0) if kind == "positive" else wm(R, yy, *W1[w]) for yy in YRS]
                              for w in ws}, index=YRS)
            m = sm.OLS(y, pd.concat([T, X, TC], axis=1)).fit()
            rows.append({"crop": crop, "window": name, "index": kind, "loo_x1e3": round(loo(m), 2),
                         "loo_without_index_x1e3": round(base, 2), "fao_estimated_years": est,
                         "coefficients": "; ".join(f"{w} {m.params[w]:+.3f} (t={m.tvalues[w]:+.1f})" for w in ws)})
dw = pd.DataFrame(rows)
dw.to_csv(OUT / "root_crops_direct_windows.csv", index=False)
best = dw.loc[dw.groupby("crop").loo_x1e3.idxmin()]
print(best[["crop", "window", "index", "loo_x1e3", "loo_without_index_x1e3", "coefficients"]].to_string(index=False))

# ---- two-stage model (all Fiji land)
wd = pd.read_csv(D / "era5_fiji_divisions_monthly.csv")
sw = wd.pivot(index="month", columns="division", values="swvl2")
sw.index = pd.to_datetime(sw.index)
cen = pd.read_csv(D / "census/fac2020_volume_by_division.csv").set_index("crop")
DIVS = ["central", "eastern", "northern", "western"]
vol = cen[[d + "_t" for d in DIVS]].rename(columns=lambda c: c[:-2])
vol.loc["roots_total"] = vol.loc[["cassava", "taro_dalo", "sweet_potato_kumala", "yams"]].sum()
CEN = {"cassava": "cassava", "taro": "taro_dalo", "sweet_potato": "sweet_potato_kumala", "yams": "yams", "roots_total": "roots_total"}
WEIGHTS = {c: (vol.loc[CEN[c]] / vol.loc[CEN[c]].sum()) for c in CROPS}


def soil_for(crop):
    s = (sw[DIVS] * WEIGHTS[crop][DIVS]).sum(axis=1)
    clim = s["1991":"2020"].groupby(s["1991":"2020"].index.month).mean()
    return pd.Series(100 * (s.values - clim.loc[s.index.month].values), index=s.index)


WIN = {"wet": (-1, 4), "dry": (5, 10)}
ALL, FIT = np.arange(1979, 2029), np.arange(1979, 2025)
TA = dmatrix("cr(x, df=5)", {"x": FIT}, return_type="dataframe")
TA.index = FIT
out = []
for crop in CROPS:
    soil = soil_for(crop)
    Z = pd.DataFrame(index=ALL)
    for k, (a, b) in WIN.items():
        Z[k + "_soil"] = [wm(soil, yy, a, b) for yy in ALL]
        Z[k + "_roni"] = [wm(R, yy, a, b) for yy in ALL]
    Z["gmst"] = [gm.get(yy, gm.iloc[-1]) - gm[2000] for yy in ALL]
    Z["tc96"] = [1.0 if cyc.get(yy, 0) >= 96 else 0.0 for yy in ALL]
    B = {k: sm.OLS(Z.loc[FIT, k + "_soil"], sm.add_constant(Z.loc[FIT, [k + "_roni", "gmst"]])).fit() for k in WIN}
    y = np.log(prod.loc[FIT, crop])
    m0 = sm.OLS(y, pd.concat([TA, Z.loc[FIT, ["tc96"]]], axis=1)).fit()
    mA = sm.OLS(y, pd.concat([TA, Z.loc[FIT, ["wet_soil", "dry_soil", "tc96"]]], axis=1)).fit()
    r = {"crop": crop, "weights": "; ".join(f"{d} {100 * WEIGHTS[crop][d]:.0f}%" for d in DIVS),
         "loo_weather_x1e3": round(loo(mA), 2), "loo_without_weather_x1e3": round(loo(m0), 2)}
    for k in WIN:
        r[f"a_{k}"] = round(mA.params[k + "_soil"], 4)
        r[f"t_a_{k}"] = round(mA.tvalues[k + "_soil"], 1)
        r[f"stage_B_{k}_per_roni"] = round(B[k].params[k + "_roni"], 2)
        r[f"stage_B_{k}_t"] = round(B[k].tvalues[k + "_roni"], 1)
    for yy in (2026, 2027, 2028):
        r[f"el_nino_part_{yy}_pct"] = round(100 * (np.exp(sum(mA.params[k + "_soil"] * B[k].params[k + "_roni"] * Z.loc[yy, k + "_roni"] for k in WIN)) - 1), 1)
    out.append(r)
ts = pd.DataFrame(out)
ts.to_csv(OUT / "root_crops_two_stage.csv", index=False)
pd.set_option("display.width", 250)
print(ts.to_string(index=False))
