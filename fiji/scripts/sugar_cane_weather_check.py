#!/usr/bin/env python3
"""Fiji sugar cane: weather check of the El Nino effect (two stages), as the rice check for the Philippines.

Stage A (weather -> cane), crop years 1979-2024 (satellite era); cane crushed: FSC mill records for 1997-2023,
FAOSTAT for the other years (as in sugar_cane_direct_model.py):
    log(cane_t) = trend (natural spline, 5 df) + a1 * soil(Jun-Oct t-1) + a2 * soil(Nov t-1 - Apr t)
                  + a3 * soil(Jun-Nov t) + c * severe cyclone + e_t
  soil = ERA5 root-zone soil water (layer 2, 7-28 cm) anomaly against 1991-2020, in % volume, averaged over the cane
  belt (west Viti Levu 63%, Labasa 37%: shares of the 2019 crush by mill).
Stage B (El Nino -> weather): each window's soil anomaly on the RONI mean of the same window and the global-temperature
  trend, zeta (g(t) - g(2000)), with g the smoothed global mean surface temperature with its El Nino part removed
  (data/enso/gmst_trend.csv, as in the Stage 1 of the El Nino framework), 1979-2024.
El Nino part of a crop year = sum over windows of a_k * (stage B slope_k * RONI_k); all weather = sum of a_k * soil_k.
Also: rainfall anomalies (% of 1991-2020) by window, and the leave-one-out error of the weather model against the
direct model (RONI -> cane).

  python fiji/scripts/sugar_cane_weather_check.py   (from the repository root)
Writes fiji/results/sugar_cane_weather_check.csv and fiji/results/sugar_cane_weather_model.csv.
"""
import pathlib

import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrix

ROOT = pathlib.Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "results"

fa = pd.read_csv(D / "faostat/fiji_target_crops_long.csv")
cane = fa[(fa.Element == "Production") & (fa.crop == "sugar_cane")].set_index("Year").Value.astype(float)
fsc = pd.read_csv(D / "fsc/fsc_national_1997_2023.csv").set_index("season").cane_kt * 1000
cane.loc[fsc.index] = fsc.values  # FSC mill records for 1997-2023, as in the direct model
cane.loc[2025], cane.loc[2026] = 1467000.0, 1126599.0  # FSC seasons 2025 and 2026 (press reports), not in the fit
ro = pd.read_csv(D / "enso/roni_nino34_monthly_ersst.csv")
ro = pd.Series(ro.rel_ssta.values, index=pd.to_datetime(ro.month))
c3 = pd.read_csv(D / "enso/c3s_roni_path_2026-12.csv", parse_dates=["date"]).set_index("date")
R = pd.concat([ro[:"2026-03-01"], c3.roni["2026-04-01":"2026-10-01"]])  # observed RONI to October 2026
R = R[~R.index.duplicated(keep="last")]
gm = pd.read_csv(D / "enso/gmst_trend.csv").set_index("year").gmst_trend
cyc = pd.read_csv(D / "cyclones/cyclones_within_200km_of_fiji_ibtracs.csv").groupby("crop_year").max_wind_kt.max()

w = pd.read_csv(D / "era5_fiji_cane_belt_monthly.csv")
p = w.pivot(index="month", columns="region", values=["rain_mm", "swvl2"])
cb = pd.DataFrame({v: 0.63 * p[(v, "west_viti_levu")] + 0.37 * p[(v, "labasa")] for v in ["rain_mm", "swvl2"]})
cb.index = pd.to_datetime(cb.index)
clim = cb["1991":"2020"].groupby(cb["1991":"2020"].index.month).mean()
rain_pct = 100 * (cb.rain_mm.values / clim.loc[cb.index.month, "rain_mm"].values - 1)
soil = 100 * (cb.swvl2.values - clim.loc[cb.index.month, "swvl2"].values)
rain_pct, soil = pd.Series(rain_pct, index=cb.index), pd.Series(soil, index=cb.index)


def wm(s, y, a, b):
    return s.loc[pd.Timestamp(y, 1, 1) + pd.DateOffset(months=a - 1):pd.Timestamp(y, 1, 1) + pd.DateOffset(months=b - 1)].mean()


WIN = {"dry_prev": (-6, -2), "wet": (-1, 4), "harv": (6, 11)}  # Jun-Oct t-1, Nov t-1 - Apr t, Jun-Nov t
ALL, FIT = np.arange(1979, 2027), np.arange(1979, 2025)
Z = pd.DataFrame(index=ALL)
for k, (a, b) in WIN.items():
    Z[k + "_soil"] = [wm(soil, y, a, b) for y in ALL]
    Z[k + "_rain_pct"] = [wm(rain_pct, y, a, b) for y in ALL]
    Z[k + "_roni"] = [wm(R, y, a, b) for y in ALL]
Z["gmst"] = [gm.get(y, gm.iloc[-1]) - gm[2000] for y in ALL]
Z["tc96"] = [1.0 if cyc.get(y, 0) >= 96 else 0.0 for y in ALL]
Z["enso_direct"] = [max(wm(R, y, -6, 4), 0) for y in ALL]

T = dmatrix("cr(x, df=5)", {"x": ALL}, return_type="dataframe")
T.index = ALL
y = np.log(cane.loc[FIT])
sc = [k + "_soil" for k in WIN]
mA = sm.OLS(y, pd.concat([T, Z[sc + ["tc96"]]], axis=1).loc[FIT]).fit()
mD = sm.OLS(y, pd.concat([T, Z[["enso_direct", "tc96"]]], axis=1).loc[FIT]).fit()


def loo(m):
    return np.mean((m.resid / (1 - m.get_influence().hat_matrix_diag)) ** 2) * 1e3


B = {k: sm.OLS(Z.loc[FIT, k + "_soil"], sm.add_constant(Z.loc[FIT, [k + "_roni", "gmst"]])).fit() for k in WIN}
rows = [["stage_A_" + k, mA.params[k + "_soil"], mA.tvalues[k + "_soil"], None] for k in WIN]
rows += [["stage_B_" + k, B[k].params[k + "_roni"], B[k].tvalues[k + "_roni"], B[k].rsquared] for k in WIN]
rows += [["stage_B_gmst_" + k, B[k].params["gmst"], B[k].tvalues["gmst"], None] for k in WIN]
rows += [["loo_weather_model_x1e3", loo(mA), None, None], ["loo_direct_model_x1e3", loo(mD), None, None]]
pd.DataFrame(rows, columns=["term", "estimate", "t", "r2"]).round(4).to_csv(OUT / "sugar_cane_weather_model.csv", index=False)

out = []
for yy in (1983, 1987, 1998, 2016, 2024, 2025, 2026):
    wx = sum(mA.params[k + "_soil"] * Z.loc[yy, k + "_soil"] for k in WIN)
    en = sum(mA.params[k + "_soil"] * B[k].params[k + "_roni"] * Z.loc[yy, k + "_roni"] for k in WIN)
    hv = mA.params["harv_soil"] * Z.loc[yy, "harv_soil"]
    base = mD.predict(pd.concat([T, Z[["enso_direct", "tc96"]]], axis=1).loc[[yy]])[yy] - mD.params["enso_direct"] * Z.loc[yy, "enso_direct"]
    out.append({"crop_year": yy,
                **{k + "_rain_pct": round(Z.loc[yy, k + "_rain_pct"], 1) for k in WIN},
                **{k + "_soil": round(Z.loc[yy, k + "_soil"], 2) for k in WIN},
                **{k + "_roni": round(Z.loc[yy, k + "_roni"], 2) for k in WIN},
                "all_weather_pct": round(100 * (np.exp(wx) - 1), 1),
                "el_nino_part_pct": round(100 * (np.exp(en) - 1), 1),
                "harvest_season_soil_effect_pct": round(100 * (np.exp(hv) - 1), 1),
                "observed_vs_no_el_nino_path_pct": round(100 * (cane[yy] / np.exp(base) - 1), 1)})
res = pd.DataFrame(out)

# two-stage paths on the C3S December 2026 forecast (crop years 2026-2028): El Nino part through the soil water,
# with a pairs bootstrap of both stages (2,000 draws, 3-year blocks) for the range
full = pd.concat([ro[:"2026-03-01"], c3.roni["2026-04-01":]])
full = full[~full.index.duplicated(keep="last")]
FC = {yy: {k: wm(full, yy, a, b) for k, (a, b) in WIN.items()} for yy in (2026, 2027, 2028)}
rng = np.random.default_rng(42)
blocks = [FIT[i:i + 3] for i in range(0, len(FIT), 3)]
XA = pd.concat([T, Z[sc + ["tc96"]]], axis=1).loc[FIT]
draws = {yy: [] for yy in FC}
for _ in range(2000):
    idx = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
    a = sm.OLS(y.loc[idx].values, XA.loc[idx].values).fit().params
    a = dict(zip(XA.columns, a))
    bb = {k: sm.OLS(Z.loc[idx, k + "_soil"].values, sm.add_constant(Z.loc[idx, [k + "_roni", "gmst"]]).values).fit().params[1] for k in WIN}
    for yy in FC:
        draws[yy].append(100 * (np.exp(sum(a[k + "_soil"] * bb[k] * FC[yy][k] for k in WIN)) - 1))
tp = []
for yy in FC:
    c = 100 * (np.exp(sum(mA.params[k + "_soil"] * B[k].params[k + "_roni"] * FC[yy][k] for k in WIN)) - 1)
    d = np.array(draws[yy])
    tp.append({"crop_year": yy, **{k + "_roni": round(FC[yy][k], 2) for k in WIN}, "two_stage_central_pct": round(c, 1),
               "two_stage_range_5_pct": round(np.percentile(d, 5), 1), "two_stage_range_95_pct": round(np.percentile(d, 95), 1)})
pd.DataFrame(tp).to_csv(OUT / "sugar_cane_two_stage_paths_C3S_2026-12.csv", index=False)
print(pd.DataFrame(tp).to_string(index=False))
res.to_csv(OUT / "sugar_cane_weather_check.csv", index=False)
print(pd.read_csv(OUT / "sugar_cane_weather_model.csv").to_string(index=False))
print(res.to_string(index=False))
