"""Food production: forecast against realised, quarter by quarter, for the current El Nino (validation only;
the delivered shocks are not changed).

For each harvest quarter of the forecast path (from its first quarter) whose growing window is fully observed:

  PSA loss         the fall in PSA's national production (table 2E4EVCP0), in the workbook's unit (share of a
                   quarter-average of annual production): (y[q, year-1] - y[q, year]) / (Y[year-1] / 4), and the
                   same against the average of the last five years (y and Y averaged over them).
  weather, total   the two-stage model (Stage 2, main compact boosting from 2000; chain_two_stage.fit_variant)
                   with the OBSERVED weather (ERA5 monthly means and hourly metrics, regional, cropland weights),
                   against the model's neutral year (Van's stage-1 neutral runs, mean over draws):
                     S_all = 1 - sum_r ybar f(W_obs) / mean_b sum_r ybar f(W0_b)
  El Nino part     observed weather against the same weather with the El Nino component removed, the component
                   being the forecast's El Nino shift of the weather (scenario minus neutral run, mean over draws,
                   by region and month):  W_cf = W_obs - (W_S - W_0);   S_EN = 1 - sum ybar f(W_obs) / sum ybar f(W_cf)
  other weather    1 - sum ybar f(W_cf) / mean_b sum ybar f(W0_b)  (weather departures not linked to El Nino)
All three scaled like the delivered shocks (Eq. 13b): S_D = S * 4 * (neutral production of the quarter / annual).

Usage: python realised_check.py AGRI_REPO SIM_CSV OBS_MONTHLY_DIR OBS_HOURLY_DIR PSA_CSV OUT_CSV
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

repo, sim_csv, mdir, hdir, psa_csv, out_csv = map(Path, sys.argv[1:7])
sys.path[:0] = [str(repo / "scripts"), str(repo / "src")]
import chain_two_stage as CT  # noqa: E402
from build_stage2_features import calendars  # noqa: E402
from climate.era5 import VARIABLES, _convert, cropland_weights, regional_mean, root_zone  # noqa: E402
from estimation.stage2 import VARS, window_features  # noqa: E402

CW = cropland_weights()
CROPS = {"palay": ["irrigated", "rainfed"], "corn": ["corn"]}
NONNEG = {"P", "RO", "EDD", "EDD30", "EDD32", "NHOT", "NHOT30", "NHOT32", "NDRY", "LDRY", "N50", "VPD", "VPDMAX"}


def observed_weather():
    """Region x month table of the stage-1 variables from the observed ERA5 files."""
    cols = {}
    for var, (short, _) in VARIABLES.items():
        fs = sorted(mdir.glob(f"era5_mean_{var}_*.csv.gz"))
        if not fs:
            continue
        d = pd.concat([pd.read_csv(f) for f in fs])
        tcol = "valid_time" if "valid_time" in d else "time"
        d["time"] = pd.to_datetime(d[tcol]).dt.to_period("M").dt.to_timestamp()
        da = d.drop_duplicates(["time", "latitude", "longitude"]).set_index(["time", "latitude", "longitude"])[short].to_xarray()
        cols[short] = regional_mean(_convert(da, short), CW).stack()
    m = pd.DataFrame(cols)
    m.index.names = ["date", "region_code"]
    m = m.reset_index()
    obs = pd.DataFrame({"date": m.date, "region_code": m.region_code, "T": m.t2m, "P": m.tp,
                        "SM_RZ": root_zone(m.swvl1, m.swvl2, m.swvl3), "SM_DEEP": m.swvl4, "RO": m.ro,
                        "PET": m.pev, "E": m.e, "RS": m.ssrd})
    parts = []
    for f in sorted(glob.glob(str(hdir / "metrics_*.npz"))):
        z = np.load(f)
        t = pd.Timestamp(Path(f).stem[8:].replace("_", "-") + "-01")
        c = {}
        for i, k in enumerate(z["metrics"]):
            da = xr.DataArray(z["values"][i][None], dims=["time", "latitude", "longitude"],
                              coords={"time": [t], "latitude": z["lat"], "longitude": z["lon"]})
            c[str(k)] = regional_mean(da, CW).stack()
        parts.append(pd.DataFrame(c))
    h = pd.concat(parts)
    h.index.names = ["date", "region_code"]
    obs = obs.merge(h.reset_index(), on=["date", "region_code"], how="inner")  # months with both sources
    for v in VARS:
        if v not in obs:
            obs[v] = np.nan
    obs["date"] = pd.to_datetime(obs.date)
    return obs


def main():
    obs = observed_weather()
    last_obs = obs.date.max()
    sim = pd.read_csv(sim_csv).rename(columns={"code": "region_code"})
    sim["date"] = pd.to_datetime(sim.date)
    g = sim.groupby(["path", "date", "region_code"])[[v for v in VARS if v in sim]].mean()
    shift = (g.loc["scenario"] - g.loc["neutral"]).reset_index()
    cf = obs.merge(shift, on=["date", "region_code"], how="left", suffixes=("", "_sh"))
    for v in VARS:
        if v + "_sh" in cf:
            cf[v] = cf[v] - cf[v + "_sh"].fillna(0)
            if v in NONNEG:
                cf[v] = cf[v].clip(lower=0)
    cf = cf[obs.columns]
    neutral = sim[sim.path == "neutral"]
    first_q = str(pd.Period(sim[sim.path == "scenario"].date.min(), "Q"))
    psa = pd.read_csv(psa_csv)

    rows = []
    for crop, members in CROPS.items():
        parts = {}
        for s_ in members:
            f, used, ybar, _ = CT.fit_variant(s_, "gbm", 2000)
            cal = calendars()[s_]
            fo = window_features(obs.assign(path="obs", draw=0), cal, keys=["path", "draw"])
            fc = window_features(cf.assign(path="cf", draw=0), cal, keys=["path", "draw"])
            f0 = window_features(neutral[["path", "draw", "date", "region_code"] + VARS], cal, keys=["path", "draw"])
            ok = fo.groupby("period")[used].apply(lambda x: x.notna().all().all())
            ok0 = f0.groupby("period")[used].apply(lambda x: x.notna().all().all())
            periods = sorted(p for p in ok[ok].index if p >= first_q and ok0.get(p, False))
            out = {}
            for name, ft in (("obs", fo), ("cf", fc), ("neu", f0)):
                ft = ft[ft.period.isin(periods)].copy()
                ft["q"] = ft.period.str[-1].astype(int)
                ft["yb"] = ybar.reindex(pd.MultiIndex.from_frame(ft[["region_code", "q"]])).fillna(0).to_numpy()
                ft["y"] = ft.yb * f(ft)
                out[name] = ft.groupby(["period", "draw"]).y.sum().groupby("period").mean()  # mean over draws
            # neutral production by quarter of the year (all simulated quarters, for the Eq. 13b scaling)
            fa = f0[f0.period.isin(ok0[ok0].index)].copy()
            fa["q"] = fa.period.str[-1].astype(int)
            fa["yb"] = ybar.reindex(pd.MultiIndex.from_frame(fa[["region_code", "q"]])).fillna(0).to_numpy()
            fa["y"] = fa.yb * f(fa)
            out["qshare"] = fa.groupby(["q", "draw", "period"]).y.sum().groupby("q").mean()
            parts[s_] = out
        y = {k: sum(parts[s_][k] for s_ in members) for k in ("obs", "cf", "neu", "qshare")}
        share = y["qshare"] / y["qshare"].sum()
        for p in y["obs"].index:
            sc = 4 * share[int(p[-1])]
            yr, q = int(p[:4]), int(p[-1])
            c = psa[psa.crop == crop]
            cur = c[(c.year == yr) & (c.q == q)].t
            prev_q = c[(c.year == yr - 1) & (c.q == q)].t
            prev_y = c[c.year == yr - 1].t
            avg_q = c[(c.year.between(yr - 5, yr - 1)) & (c.q == q)].t.mean()
            avg_y = c[c.year.between(yr - 5, yr - 1)].groupby(c.year).t.sum().mean()
            have = len(cur) == 1 and len(prev_y) == 4
            rows.append({
                "crop": crop, "period": p,
                "psa_loss_vs_last_year": float((prev_q.iloc[0] - cur.iloc[0]) / (prev_y.sum() / 4)) if have else np.nan,
                "psa_loss_vs_5yr_avg": float((avg_q - cur.iloc[0]) / (avg_y / 4)) if have else np.nan,
                "weather_total": float((1 - y["obs"][p] / y["neu"][p]) * sc),
                "elnino_part": float((1 - y["obs"][p] / y["cf"][p]) * sc),
                "other_weather": float((1 - y["cf"][p] / y["neu"][p]) * sc),
                "weather_through": last_obs.strftime("%Y-%m")})
    res = pd.DataFrame(rows)
    res.to_csv(out_csv, index=False)
    print(res.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
