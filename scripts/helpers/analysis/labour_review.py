#!/usr/bin/env python3
"""Review of the labour productivity shocks before delivery to SOAS (Alper Aras, 5 December 2026).

Three additions to the labour delivery of 4 December 2026 (outputs/delivery/labour_shocks_define_ph.csv):

1. Strength of the El Nino (C3S forecast). The delivered forecast uses the median RONI path of the 100 C3S
   members, so its 90 % range covers weather and model parameters but not the strength of the El Nino. Here the
   shocks are also computed for a weak path (the members around the 10th percentile of the mean RONI of
   November 2026 - April 2027) and a strong path (around the 90th percentile).

   The hourly WBGT and the fitted WBGT models are not in the repository, so the scenario run cannot be repeated.
   The shocks are computed instead with an emulator built from the scenario outputs that are in it:
     a. WBGT shift. The shift of the median and 90th percentile WBGT against the neutral path is linear in the
        RONI of the month and of six months before (lag set sync+lag6). The two coefficients of every region,
        environment, percentile and calendar month are recovered exactly from the four scenario runs
        (wbgt_shift_monthly.csv; largest residual below 1e-6 degC).
     b. Capacity. The change in regional capacity of every region, environment, intensity and calendar month is
        a linear function of the two shifts, fitted on the four scenario runs (capacity_regional_monthly.csv).
        Leave-one-scenario-out error: RMSE 0.0004 against a standard deviation of 0.0075 of the changes.
     c. Sectors. Regional capacities are combined into sectors and quarters with src/stage1/labour.py, as in
        the scenario runs.
   Check: the emulator reproduces the delivered C3S median shocks, which it was not fitted on, to within 0.1
   percentage point in every quarter. Being linear, it understates the loss slightly as the shift grows (total
   for agriculture 2.47 % against 2.53 %). The weak and strong shocks are therefore delivered as the delivered
   median plus the emulated difference from the median, quarter by quarter.

2. Onset quarter. The forecast gives a gain in work capacity in 2026Q3 (agriculture -4.1 %), because the WBGT
   model cools July - September of an onset year. These months are now observed. The Philippine Atmospheric,
   Geophysical and Astronomical Services Administration (PAGASA) reported slightly above- to above-average mean
   temperatures over most of the country in July, August and September 2026, with new station records for
   maximum temperature in each month. The model gives a cooling of the mean temperature of 0.05 - 0.18 degC in
   these months. PAGASA compares with the 1991-2020 normal and the model with today's climate, so this does
   not disprove the cooling, but it does not support it. A variant with the shocks of the quarters before the
   El Nino reached its peak strength set to zero where they are gains (2026Q2 and 2026Q3) is added.

3. Lower bound. The delivered S_lower is zero for all sectors. The zero lower bound was agreed for agriculture
   only; for electricity and the other sectors the heat productivity shock is the only channel, so S_lower is set
   equal to S for them.

  python scripts/helpers/analysis/labour_review.py
Writes outputs/shared/analysis/labour_review/ and outputs/delivery/labour_shocks_define_ph_supplement.csv.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import labour as L  # noqa: E402
from stage1.wbgt import ENVS, INTENSITIES  # noqa: E402

OUT = ROOT / "outputs/shared/analysis/labour_review"
SCEN = ["1997-98", "2015-16", "2023-24", "unit"]
SC = ROOT / "outputs/shared/scenarios"
ENVN = {"sun (outdoor)": "SUN", "shade (indoor, no air conditioning)": "SHD"}
SECTORS = ["agriculture", "electricity", "other", "construction", "industry", "services"]
C3S = "C3S forecast (Nov 2026)"
BANDS = {"weak (10th percentile)": (0.05, 0.15), "strong (90th percentile)": (0.85, 0.95)}

cfg = yaml.safe_load(open(ROOT / "config.yaml"))
LD = ROOT / cfg["paths"]["labour_dir"]
EMP, _ = L.read_regional_employment(LD / cfg["labour"]["regional_employment_table"],
                                    cfg["labour"].get("employment_year", "latest"))
SVC = L.read_services_table(LD / cfg["labour"]["services_table"])


def full_months(path: pd.Series) -> pd.Series:
    """The path with twelve zero months before it, for the lag of six months."""
    idx = pd.date_range(path.index.min() - pd.DateOffset(months=12), path.index.max(), freq="MS")
    return path.reindex(idx).fillna(0.0)


def shift_coefficients() -> pd.DataFrame:
    """Step a: coefficients of RONI(t) and RONI(t-6) in the WBGT shifts, exact from the scenario runs."""
    rows = []
    for s in SCEN:
        p = full_months(pd.read_csv(SC / s / "roni/path.csv", parse_dates=["date"]).set_index("date").roni)
        sh = pd.read_csv(SC / s / "roni/labour/wbgt_shift_monthly.csv", parse_dates=["date"])
        sh["r0"] = sh.date.map(p)
        sh["r6"] = sh.date.map(lambda d: p[d - pd.DateOffset(months=6)])
        rows.append(sh)
    d = pd.concat(rows)
    d["m"] = d.date.dt.month
    out, worst = [], 0.0
    for (code, env, m), g in d.groupby(["code", "environment", "m"]):
        X = g[["r0", "r6"]].to_numpy()
        for v in ("shift_median", "shift_p90"):
            b, *_ = np.linalg.lstsq(X, g[v].to_numpy(), rcond=None)
            worst = max(worst, np.abs(g[v].to_numpy() - X @ b).max())
            out.append(dict(code=code, environment=env, month=m, shift=v, coef_roni=b[0], coef_roni_lag6=b[1]))
    print(f"WBGT shift: largest residual of the linear fit {worst:.1e} degC")
    return pd.DataFrame(out)


def capacity_training() -> pd.DataFrame:
    rows = []
    for s in SCEN:
        cap = pd.read_csv(SC / s / "roni/labour/capacity_regional_monthly.csv", parse_dates=["date"])
        sh = pd.read_csv(SC / s / "roni/labour/wbgt_shift_monthly.csv", parse_dates=["date"])
        sh = sh.rename(columns={"shift_median": "D50", "shift_p90": "D90"})
        x = cap.merge(sh[["date", "code", "environment", "D50", "D90"]], on=["date", "code", "environment"])
        x["scenario"] = s
        rows.append(x)
    t = pd.concat(rows)
    t["month"] = t.date.dt.month
    t["dC"] = t.capacity_scenario - t.capacity_neutral
    return t


def capacity_coefficients(t: pd.DataFrame) -> tuple[pd.DataFrame, float, float]:
    """Step b: change in capacity = b50 D50 + b90 D90, by region, environment, intensity and month, with the
    leave-one-scenario-out error."""
    keys = ["code", "environment", "intensity", "month"]
    err = []
    for hold in SCEN:
        tr, te = t[t.scenario != hold], t[t.scenario == hold].set_index(keys).sort_index()
        for k, g in tr.groupby(keys):
            if k not in te.index:
                continue
            b, *_ = np.linalg.lstsq(g[["D50", "D90"]].to_numpy(), g.dC.to_numpy(), rcond=None)
            ge = te.loc[[k]]
            err.append(ge.dC.to_numpy() - ge[["D50", "D90"]].to_numpy() @ b)
    e = np.concatenate(err)
    rmse = float(np.sqrt((e ** 2).mean()))
    out = []
    for k, g in t.groupby(keys):
        b, *_ = np.linalg.lstsq(g[["D50", "D90"]].to_numpy(), g.dC.to_numpy(), rcond=None)
        out.append(dict(zip(keys, k), b50=b[0], b90=b[1], capacity_neutral=g.capacity_neutral.mean()))
    print(f"Capacity: leave-one-scenario-out RMSE {rmse:.5f} (standard deviation of the changes {t.dC.std():.5f})")
    return pd.DataFrame(out), rmse, float(t.dC.std())


def to_array(x: pd.DataFrame, col: str):
    dates = sorted(x.date.unique())
    codes = list(EMP.index)
    A = np.full((len(dates), len(ENVS), len(INTENSITIES), len(codes)), np.nan)
    di = {d: i for i, d in enumerate(dates)}
    ci = {c: i for i, c in enumerate(codes)}
    ei = {e: i for i, e in enumerate(ENVS)}
    ii = {s: i for i, s in enumerate(INTENSITIES)}
    for r in x.itertuples():
        A[di[r.date], ei[ENVN[r.environment]], ii[r.intensity], ci[r.code]] = getattr(r, col)
    return pd.DatetimeIndex(dates), A


def quarterly(dates, cn, cs) -> pd.DataFrame:
    n, s = L.sector_capacity(cn, EMP, SVC), L.sector_capacity(cs, EMP, SVC)
    lab, pos, days = L.quarters_of(dates)
    return pd.DataFrame({k: {q: 1 - (s[k][p] * days[p]).sum() / (n[k][p] * days[p]).sum() for q, p in zip(lab, pos)}
                         for k in n})


def emulate(path: pd.Series, sc: pd.DataFrame, cc: pd.DataFrame) -> pd.DataFrame:
    """Quarterly sector shocks of a monthly RONI path (steps a to c)."""
    f = full_months(path)
    rows = []
    for d in path.index:
        c = sc[sc.month == d.month].copy()
        c["v"] = c.coef_roni * f[d] + c.coef_roni_lag6 * f[d - pd.DateOffset(months=6)]
        w = c.pivot_table(index=["code", "environment"], columns="shift", values="v").reset_index()
        w["date"], w["month"] = d, d.month
        rows.append(w)
    sh = pd.concat(rows).rename(columns={"shift_median": "D50", "shift_p90": "D90"})
    x = sh.merge(cc, on=["code", "environment", "month"])
    x["capacity_scenario"] = x.capacity_neutral + x.b50 * x.D50 + x.b90 * x.D90
    dates, cn = to_array(x, "capacity_neutral")
    _, cs = to_array(x, "capacity_scenario")
    return quarterly(dates, cn, cs)


def band_paths(median: pd.Series) -> tuple[dict, pd.DataFrame]:
    """Weak and strong RONI paths: the mean path of the members whose mean RONI over November 2026 - April 2027
    lies in the band; observed months and the tail (linear decay to zero over May and June 2027) as in the
    median path."""
    m = pd.read_csv(ROOT / "outputs/shared/path_members.csv", parse_dates=["date"])
    fc = m[m.forecast]
    strength = fc[(fc.date >= "2026-11-01") & (fc.date <= "2027-04-01")].groupby(["system", "member"]).roni.mean()
    paths, info = {"median": median}, [dict(path="median", members=100, mean_roni_nov_apr=strength.median())]
    for name, (lo, hi) in BANDS.items():
        a, b = strength.quantile(lo), strength.quantile(hi)
        keep = strength[(strength >= a) & (strength <= b)].index
        mean = fc.set_index(["system", "member"]).loc[keep].reset_index().groupby("date").roni.mean()
        p = median.copy()
        months = mean.index[mean.index >= "2026-11-01"]
        p.loc[months] = mean.loc[months].to_numpy()
        apr = p.loc["2027-04-01"]
        p.loc["2027-05-01"], p.loc["2027-06-01"] = apr * 2 / 3, apr / 3
        paths[name] = p
        info.append(dict(path=name, members=len(keep), mean_roni_nov_apr=strength.loc[keep].mean()))
    return paths, pd.DataFrame(info)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    deliv = pd.read_csv(ROOT / "outputs/delivery/labour_shocks_define_ph.csv")
    sc = shift_coefficients()
    t = capacity_training()
    cc, rmse, sd = capacity_coefficients(t)
    sc.to_csv(OUT / "wbgt_shift_coefficients.csv", index=False)
    cc.to_csv(OUT / "capacity_coefficients.csv", index=False)

    median = pd.read_csv(ROOT / "outputs/shared/path.csv", parse_dates=["date"]).set_index("date").roni
    median = median.loc["2026-04-01":]
    qs = list(deliv[(deliv.path == C3S) & (deliv.sector == "agriculture")].sort_values("step").scenario_q)

    # validation on the delivered C3S median
    em = emulate(median, sc, cc)
    van = pd.read_csv(ROOT / "outputs/labour/shocks_quarterly.csv")
    van = van[van.case == "central"].pivot(index="quarter", columns="sector", values="shock_mean").loc[qs, SECTORS]
    val = pd.concat({"delivered": van, "emulator": em.loc[qs, SECTORS]}, axis=1)
    val.to_csv(OUT / "validation_c3s_median.csv")
    gap = (val["emulator"] - val["delivered"]).abs().to_numpy().max()
    print(f"Validation on the C3S median (not used in the fit): largest quarterly gap {gap * 100:.2f} pp")

    paths, info = band_paths(median)
    pd.DataFrame(paths).to_csv(OUT / "roni_paths.csv", index_label="date")
    info.to_csv(OUT / "roni_paths_members.csv", index=False)
    rows = []
    for name, p in paths.items():
        e = emulate(p, sc, cc).loc[qs, SECTORS] if name != "median" else em.loc[qs, SECTORS]
        s = van + (e - em.loc[qs, SECTORS])
        for q in qs:
            rows.append(dict(path=name, quarter=q, **s.loc[q].to_dict()))
    strength = pd.DataFrame(rows)
    strength.to_csv(OUT / "shocks_by_strength.csv", index=False)

    # supplement to the delivery file
    sup = []
    step = dict(zip(qs, range(len(qs))))
    for name in ["weak (10th percentile)", "median", "strong (90th percentile)"]:
        x = strength[strength.path == name]
        for _, r in x.iterrows():
            for s in ["agriculture", "electricity", "other"]:
                sup.append(dict(sector=s, path=f"{C3S}, {name} El Nino", scenario_q=r.quarter, step=step[r.quarter],
                                S=r[s], S_lower=0.0 if s == "agriculture" else r[s],
                                status="emulator of the labour channel (labour_review.py), median plus emulated difference"))
    # onset variant: gains before the peak set to zero, on the median path
    x = deliv[deliv.path == C3S].copy()
    onset = x.scenario_q.isin(["2026Q2", "2026Q3"]) & (x.S < 0)
    x.loc[onset, "S"] = 0.0
    for _, r in x.iterrows():
        sup.append(dict(sector=r.sector, path=f"{C3S}, onset gain removed", scenario_q=r.scenario_q, step=r.step,
                        S=r.S, S_lower=0.0 if r.sector == "agriculture" else r.S,
                        status="delivered median with the gains of 2026Q2 and 2026Q3 set to zero"))
    sup = pd.DataFrame(sup)
    sup.to_csv(ROOT / "outputs/delivery/labour_shocks_define_ph_supplement.csv", index=False)

    tot = sup.groupby(["path", "sector"]).S.sum().div(4).mul(100).round(3).rename("total_loss_pct_of_annual")
    tot.to_csv(OUT / "totals.csv")
    lines = [
        "Labour review (labour_review.py)",
        f"WBGT shift: exact linear in RONI(t), RONI(t-6) by region, environment, percentile and month",
        f"Capacity: leave-one-scenario-out RMSE {rmse:.5f}, standard deviation of the changes {sd:.5f}",
        f"Validation on the C3S median: largest quarterly gap {gap * 100:.2f} percentage points",
        "", info.round(2).to_string(index=False), "", tot.to_string(),
    ]
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[4:]))


if __name__ == "__main__":
    main()
