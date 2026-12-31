"""E1: check of Van's electricity files (dev_Van 0228614, 3 Dec 2026; first run on 40db708, 27 Nov) before they
enter the price equation (electricity note, Eqs. 1-3). A check, not a result.

Files (data/reference/van/0228614/): electricity/ observed_daily_3grids.csv, observed_hourly_3grids.csv.gz,
cell_weights_17regions.csv, region_grid_map.csv, shift_by_block_{3grids,17regions}.csv,
simulated_daily_3grids.csv.gz (forecast path, from the onset 2026Q2); scenarios/<name>/roni/
simulated_daily_3grids.csv.gz and shift_by_block_3grids.csv (1997-98, 2015-16, 2023-24, unit); for each path
also the paired bootstrap files simulated_daily_3grids_boot.csv.gz and shift_by_block_3grids_boot.csv (8115ae1:
each draw keeps its historical block and gets its own Stage 1 fit, so the range includes parameter uncertainty).

Checks
1. Structure: rows, dates, grids, draws, missing values (NaN or -9999), plausible temperatures.
2. Weights: grid weights sum to 1, MIMAROPA has none, regions on the grid of region_grid_map.csv.
3. Observed CDD against the temperatures: CDD falls with the base by at most 1 per degree; CDD >= max(0,
   TMEAN - T*) and >= the CDD of the grid's hourly mean temperature (both by convexity, Eq. 1 is per cell
   and per hour); TMIN <= TMEAN <= TMAX; TMEAN = daily mean of the hourly grid file (same PHT days).
4. Simulated vs observed: each simulated day is its historical day plus Eq. 3's shift, so TMEAN, TMAX and
   TMIN of a draw minus the observed values of hist_date equal the grid shift exactly; CDD moves by no more
   than the shift (forecast: bounds from the 17 regions' shifts). Checks 1, 4, 5 and 7 are run on the bootstrap
   files too ("<path> boot"); check 6 is not, since there each draw has its own fit.
5. Same residual days: hist_date is the same month of the year as date, one block (shift in years) per draw,
   the same hist_date in the three grids, and a path month has the days of its historical month.
6. Neutral run: its shift depends only on the historical month, so it is the same in every path.
7. Timing: scenario - neutral is exactly zero in the leading zero months and from 7 months after the last
   non-zero RONI month (the Stage 1 predictors are the RONI of the month and of 6 months earlier).
8. Forecast path: Van's shared/path.csv against ours (data/processed/c3s_path_2026-11.csv) with RONI set to zero
   before the onset 2026Q2 (Alper, 2 Dec), and the months of the simulated forecast table against the path.
9. 2026 observed CDD: our recomputation (src/electricity/cdd.py) reproduces Van's observed days of Nov-Dec 2025
   from the raw hourly ERA5 files (Azure, --check-dir), then gives the same series from Aug 2026 to the latest ERA5T day from our
   t2m files (--era5-2026), which his record (to 2025) does not cover.
10. Bootstrap against main draws: same draws, dates and historical days (paired), one Stage 1 replicate per draw;
   the 10th-90th percentile range across draws of the monthly El Nino effect on CDD24 (scenario - neutral) is
   at least as wide as in the main files (median ratio over month-grids >= 0.95). Not on TMEAN: in the main
   files its effect is the same shift in every draw (the weather cancels in scenario - neutral), so the main
   range is ~0 and the boot range of TMEAN (parameter uncertainty only) is reported in degrees instead.

Layouts (--layout, change log E22): "van" (Van's 0228614 files, as above); Alper's files of 30 Dec 2026
(scripts/download_alper_cdd.py): "racc" (central: Stage 1 temperature with the 12-month accumulated positive RONI),
"roni" and "roni_dmi" (the current model). The observed files (checks 3 and 4) are Van's for every layout: they do
not depend on the model. For racc, check 7 waits 12 months after the last non-zero RONI month (the predictor sums the
12 months to the month); check 8 compares the forecast path with Alper's corrected December path
(forecast-test/2026-12, extras/path.csv); check 9 (our 2026 CDD) runs only with "van".

Run:  python scripts/check_electricity_inputs.py [--layout van|racc|roni|roni_dmi]
                                                 [--check-dir ~/data_tmp/era5_2025_check/full]
                                                 [--era5-2026 ~/data_tmp/era5_2026]
Writes outputs/tables/electricity_inputs_check[_<layout>].csv, electricity_inputs_effects[_<layout>].csv,
outputs/electricity_inputs_check[_<layout>].md, outputs/figures/electricity_inputs_effects[_<layout>].png (no
suffix for "van"); with "van" also data/processed/electricity_observed_daily_3grids_2026.csv
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from electricity.cdd import BASES, GRIDS, daily_grid, grid_weights, hourly_cells, hourly_grid  # noqa: E402

VAN = ROOT / "data/reference/van/0228614"
ONSET = pd.Timestamp("2026-04-01")  # forecast path starts at the onset 2026Q2 (Alper, 2 Dec)
ELEC = VAN / "electricity"   # observed files (all layouts)
OURS_PATH = ROOT / "data/processed/c3s_path_2026-11.csv"
ALPER = ROOT / "data/reference/alper"
A_RACC, A_CUR = ALPER / "electricity-cdd-2026-12-racc_58a8e6d", ALPER / "electricity-cdd-2026-12_1d1dc2f"
ALPER_PATH = ALPER / "forecast-test-2026-12_757fcbf/outputs/forecast/2026-12/extras/path.csv"
LAYOUTS = {  # forecast folder, forecast path file, scenario folder, months after the last non-zero RONI, reference
    "van": (ELEC, VAN / "shared/path.csv", lambda s: VAN / "scenarios" / s / "roni", 6, OURS_PATH),
    "racc": (A_RACC / "outputs/shared/variants/elec_racc/electricity", A_RACC / "path_forecast_corrected.csv",
             lambda s: A_RACC / "outputs/shared/scenarios" / s / "racc", 11, ALPER_PATH),
    "roni": (A_CUR / "outputs/electricity", A_CUR / "path_forecast_corrected.csv",
             lambda s: A_CUR / "outputs/shared/scenarios" / s / "roni", 6, ALPER_PATH),
    "roni_dmi": (A_CUR / "outputs/shared/variants/roni_dmi/electricity", A_CUR / "path_forecast_corrected.csv",
                 lambda s: A_CUR / "outputs/shared/scenarios" / s / "roni_dmi", 6, ALPER_PATH),
}
LAYOUT = "van"
PROC, TAB, FIG, OUT = (ROOT / "data/processed", ROOT / "outputs/tables", ROOT / "outputs/figures",
                       ROOT / "outputs")
TAG = ""
SCEN = ["1997-98", "2015-16", "2023-24", "unit"]
CDD = [f"CDD{b}" for b in BASES]
TV = ["TMEAN", "TMAX", "TMIN"]
VALS = CDD + TV
TOL = 2e-4          # Van's tables keep 6 significant digits (shifts 5 decimals)
INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#d9d8d4"
COLORS = {"Luzon": "#2a78d6", "Visayas": "#eb6834", "Mindanao": "#3a9a5b"}

rows = []


def add(path, check, ok, detail):
    rows.append({"path": path, "check": check, "ok": bool(ok), "detail": detail})
    print(f"[{'ok ' if ok else 'BAD'}] {path:8s} {check}: {detail}")


def load_paths(boot=False):
    """{name: (simulated daily, grid shifts, RONI path)} for the forecast and the four scenarios (boot: the paired
    bootstrap files, names "<path> boot")."""
    b, sfx = ("_boot", " boot") if boot else ("", "")
    fc, fpath, scen, _, _ = LAYOUTS[LAYOUT]
    out = {"forecast" + sfx: (fc / f"simulated_daily_3grids{b}.csv.gz", fc / f"shift_by_block_3grids{b}.csv", fpath)}
    for s in SCEN:
        f = scen(s)
        out[s + sfx] = (f / f"simulated_daily_3grids{b}.csv.gz", f / f"shift_by_block_3grids{b}.csv", f / "path.csv")
    res = {}
    for k, (fs, fh, fp) in out.items():
        sim = pd.read_csv(fs, parse_dates=["date", "hist_date"])
        sh = pd.read_csv(fh, parse_dates=["date", "hist_date"])
        res[k] = (sim, sh, pd.read_csv(fp, parse_dates=["date"]))
    return res


def missing(df, cols):
    x = df[cols]
    return int(x.isna().sum().sum() + (x == -9999).sum().sum())


def check_observed(obs, hourly, w_all, rmap):
    # 1. structure
    d = obs.date
    full = pd.date_range("1950-01-02", "2025-12-31")
    n_ok = obs.groupby("grid").size().eq(len(full)).all() and set(obs.grid) == set(GRIDS)
    add("observed", "1 structure", n_ok and missing(obs, VALS) == 0 and obs.TMEAN.between(10, 35).all(),
        f"{len(obs):,} rows, {d.min():%Y-%m-%d} to {d.max():%Y-%m-%d}, every day x 3 grids: {n_ok}; "
        f"{missing(obs, VALS)} missing; TMEAN {obs.TMEAN.min():.1f} to {obs.TMEAN.max():.1f} °C")
    hh = hourly.set_index("datetime_pht")
    add("observed", "1 structure (hourly)", missing(hourly, GRIDS) == 0 and hh.index.is_monotonic_increasing
        and (hh.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all(),
        f"{len(hh):,} hours, {hh.index.min()} to {hh.index.max()} PHT, no gaps: "
        f"{(hh.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all()}, {missing(hourly, GRIDS)} missing")

    # 2. weights
    s = w_all.groupby("grid").w_population_in_grid.sum()
    mim = w_all[w_all.code == "MIMAROPA"].w_population_in_grid.sum()
    rg = w_all.groupby("code").grid.first()
    same = (rg == rmap.set_index("code").grid.reindex(rg.index)).all()
    add("weights", "2 grid weights", np.allclose(s, 1, atol=1e-5) and mim == 0 and same,
        f"sum by grid {', '.join(f'{g} {s[g]:.6f}' for g in GRIDS)}; MIMAROPA weight {mim}; region -> grid as "
        f"region_grid_map.csv: {same}; {w_all.cell.nunique()} cells in {len(w_all)} cell-region pieces")

    # 3. CDD against temperatures
    c = obs[CDD].to_numpy()
    step = -np.diff(c, axis=1)
    jensen = np.column_stack([obs[f"CDD{b}"] - np.clip(obs.TMEAN - b, 0, None) for b in BASES])
    add("observed", "3 CDD falls with the base, by at most 1 per °C", (step >= -1e-4).all() and (step <= 1 + 1e-4).all(),
        f"step between bases {step.min():.4f} to {step.max():.4f}")
    add("observed", "3 CDD >= max(0, TMEAN - T*)", (jensen >= -TOL).all(),
        f"min difference {jensen.min():.5f}; mean excess at 24 °C {jensen[:, 2].mean():.3f} (hours and cells "
        f"above the base on days whose mean is below it)")
    add("observed", "3 TMIN <= TMEAN <= TMAX", ((obs.TMIN <= obs.TMEAN + TOL) & (obs.TMEAN <= obs.TMAX + TOL)).all(),
        f"{int((~((obs.TMIN <= obs.TMEAN + TOL) & (obs.TMEAN <= obs.TMAX + TOL))).sum())} violations")
    hd = hh.copy()
    hd["date"] = hd.index.normalize()
    hdm = hd.groupby("date")[GRIDS].agg(["mean", "size"])
    hm = pd.concat({g: hdm[g]["mean"][hdm[g]["size"] == 24] for g in GRIDS}, names=["grid", "date"])
    hl = hm.rename("hourly_mean").reset_index()
    m = obs.merge(hl, on=["date", "grid"])
    dmax = (m.TMEAN - m.hourly_mean).abs().max()
    add("observed", "3 TMEAN = daily mean of the hourly grid file", dmax < 2e-3,
        f"{len(m):,} grid-days, max |difference| {dmax:.4f} °C (hourly file has 3 decimals)")
    hc = {b: hd[GRIDS].sub(b).clip(lower=0).groupby(hd.date).mean() for b in BASES}
    lo = pd.concat({g: hc[24][g] for g in GRIDS}, names=["grid", "date"]).rename("cdd24_hourly_grid").reset_index()
    m = m.merge(lo, on=["date", "grid"])
    gap = m.CDD24 - m.cdd24_hourly_grid
    add("observed", "3 CDD >= CDD of the grid's hourly mean", (gap >= -2e-3).all(),
        f"CDD24 minus CDD24 of the hourly grid temperature: min {gap.min():.4f}, mean {gap.mean():.3f}, "
        f"95th pct {gap.quantile(.95):.3f} (cells differ within a grid)")


def check_path(name, sim, sh, path, obs, sh17=None, w_all=None):
    runs = ["scenario", "neutral"]
    cols = [f"{v}_{r}" for r in runs for v in VALS]
    # 1. structure
    months = sim.date.dt.to_period("M")
    nd = sim.draw.nunique()
    dup = sim.duplicated(["draw", "date", "grid"]).sum()
    add(name, "1 structure", missing(sim, cols) == 0 and dup == 0 and set(sim.grid) == set(GRIDS),
        f"{nd} draws, {months.nunique()} months {months.min()} to {months.max()}, {len(sim):,} rows, "
        f"{dup} duplicate draw-day-grid, {missing(sim, cols)} missing")

    # 5. same residual days
    sy = sim.date.dt.year - sim.hist_date.dt.year
    per_draw = sy.groupby(sim.draw).nunique().max()
    same_m = (sim.date.dt.month == sim.hist_date.dt.month).all() and (sim.date.dt.day == sim.hist_date.dt.day).all()
    same_g = sim.groupby(["draw", "date"]).hist_date.nunique().max() == 1
    hd = sim[sim.grid == "Luzon"].drop_duplicates(["draw", "date"])
    nday = hd.groupby([hd.draw, hd.date.dt.to_period("M")]).size()
    hm = hd.groupby([hd.draw, hd.date.dt.to_period("M")]).hist_date.first()
    days_ok = (nday.values == [min(pd.Timestamp(h).days_in_month, p.days_in_month) for h, p in
                               zip(hm.values, nday.index.get_level_values(1))]).all()
    add(name, "5 same residual days (scenario and neutral share one row)", same_m and per_draw == 1 and same_g and days_ok,
        f"hist_date = date shifted by whole years: {same_m}; one shift per draw: {per_draw == 1}; same hist_date in "
        f"the 3 grids: {same_g}; days per month = days of the historical month: {days_ok}; historical years "
        f"{sim.hist_date.dt.year.min()}-{sim.hist_date.dt.year.max()}")

    # 4. simulated = observed of hist_date + shift
    o = obs.rename(columns={v: f"{v}_obs" for v in VALS}).rename(columns={"date": "hist_date"})
    m = sim.merge(o, on=["hist_date", "grid"], how="left")
    shm = sh.rename(columns={"date": "month"})
    m["month"] = m.date.dt.to_period("M").dt.to_timestamp()
    m = m.merge(shm[["draw", "month", "grid", "T_shift_scenario", "T_shift_neutral"]], on=["draw", "month", "grid"],
                how="left")
    nomatch = int(m[[f"{v}_obs" for v in VALS] + ["T_shift_scenario"]].isna().any(axis=1).sum())
    err = max(float((m[f"{v}_{r}"] - m[f"{v}_obs"] - m[f"T_shift_{r}"]).abs().max()) for v in TV for r in runs)
    add(name, "4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift", nomatch == 0 and err < 1e-3,
        f"{nomatch} rows without an observed day or shift; max |error| {err:.5f} °C over the 3 variables and 2 runs")
    if sh17 is not None:
        W = w_all.groupby(["grid", "code"]).w_population_in_grid.sum().rename("W").reset_index()
        s = sh17.merge(W, on=["grid", "code"])
        s = s[s.W > 0]
        bnd = {}
        for r in runs:
            s[f"lo_{r}"] = s.W * s[f"T_shift_{r}"].clip(upper=0)
            s[f"hi_{r}"] = s.W * s[f"T_shift_{r}"].clip(lower=0)
        bnd = s.groupby(["draw", "date", "grid"])[[f"{k}_{r}" for k in ("lo", "hi") for r in runs]].sum()
        bnd = bnd.reset_index().rename(columns={"date": "month"})
        bnd["month"] = pd.to_datetime(bnd.month)
        mm = m.merge(bnd, on=["draw", "month", "grid"], how="left")
        bad = 0
        for r in runs:
            for v in CDD:
                dlt = mm[f"{v}_{r}"] - mm[f"{v}_obs"]
                bad += int(((dlt < mm[f"lo_{r}"] - TOL) | (dlt > mm[f"hi_{r}"] + TOL)).sum())
        add(name, "4 CDD change within the bounds of the regions' shifts", bad == 0 and mm.lo_scenario.notna().all(),
            f"{bad} grid-days outside [sum w min(0, shift), sum w max(0, shift)] over 5 bases x 2 runs")
    else:
        bad = 0
        for r in runs:
            for v in CDD:
                dlt = m[f"{v}_{r}"] - m[f"{v}_obs"]
                bad += int(((dlt * np.sign(m[f"T_shift_{r}"]) < -0.05) |
                            (dlt.abs() > m[f"T_shift_{r}"].abs() + 0.05)).sum())
        add(name, "4 CDD change against the grid shift (loose: regions' shifts not in the file)", bad == 0,
            f"{bad} grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05")

    # 7. timing
    m["dCDD24"] = m.CDD24_scenario - m.CDD24_neutral
    m["dTMEAN"] = m.TMEAN_scenario - m.TMEAN_neutral
    p = path.copy()
    p["month"] = p.date
    active = p[(p.roni != 0) & (p.lead_in.astype(str) == "False")]
    lead = p[p.lead_in.astype(str) == "True"]
    if not name.startswith("forecast"):
        first, last = active.month.min(), active.month.max()
        lag = LAYOUTS[LAYOUT][3]
        quiet = (m.month < first) | (m.month > last + pd.DateOffset(months=lag))
        mx = float(m.loc[quiet, ["dCDD24", "dTMEAN"]].abs().max().max()) if quiet.any() else 0.0
        add(name, f"7 scenario = neutral before the episode and {lag + 1}+ months after it", mx < 1e-6,
            f"RONI non-zero {first:%Y-%m} to {last:%Y-%m}; {int(quiet.sum()):,} grid-days outside, max |diff| {mx:.2g}; "
            f"table ends {m.month.max():%Y-%m}")
    else:
        last = active.month.max()
        lag = LAYOUTS[LAYOUT][3]
        late = m.month > last + pd.DateOffset(months=lag)
        mx = float(m.loc[late, ["dCDD24", "dTMEAN"]].abs().max().max()) if late.any() else 0.0
        add(name, f"7 scenario = neutral {lag + 1}+ months after the last non-zero RONI", mx < 1e-6,
            f"last non-zero RONI {last:%Y-%m}; {int(late.sum()):,} grid-days after {last + pd.DateOffset(months=lag):%Y-%m}, "
            f"max |diff| {mx:.2g}; lead-in months in path.csv {len(lead)}")
    eff = (m.groupby(["month", "grid"])[["dTMEAN", "dCDD24"]].agg(["mean", lambda x: x.quantile(.1),
                                                                    lambda x: x.quantile(.9)]))
    eff.columns = [f"{v}_{s}" for v in ("dTMEAN", "dCDD24") for s in ("mean", "q10", "q90")]
    eff = eff.reset_index()
    eff.insert(0, "path", name)
    return m, eff


def check_neutral(paths):
    allsh = pd.concat([sh.assign(path=k) for k, (_, sh, _) in paths.items()])
    spread = allsh.groupby(["hist_date", "grid"]).T_shift_neutral.agg(lambda x: x.max() - x.min())
    npaths = allsh.groupby(["hist_date", "grid"]).path.nunique()
    add("all", "6 neutral shift depends only on the historical month", spread.max() < 1e-4,
        f"{len(spread):,} historical month-grids, {int((npaths > 1).sum()):,} in more than one path; "
        f"max spread across paths {spread.max():.2g} °C")


def check_forecast_path(sim, path):
    ref = LAYOUTS[LAYOUT][4]
    ours = pd.read_csv(ref, parse_dates=["date"])
    ours.loc[ours.date < ONSET, "roni"] = 0.0
    m = path.merge(ours, on="date", suffixes=("_van", "_ours"))
    d = float((m.roni_van - m.roni_ours).abs().max())
    add("forecast", f"8 RONI path = reference ({ref.name} of {ref.parents[0].name if LAYOUT == 'van' else 'forecast-test/2026-12'}, zero before the onset 2026Q2)",
        d < 1e-5 and len(m) == len(path) == len(ours),
        f"{len(m)} common months ({path.date.min():%Y-%m} to {path.date.max():%Y-%m}), max |difference| {d:.2g}")
    sm = set(sim.date.dt.to_period("M").astype(str))
    pm = set(path[path.lead_in.astype(str) == "False"].date.dt.to_period("M").astype(str))
    add("forecast", "8 simulated months = path months after the lead-in", sm == pm,
        f"simulated {min(sm)} to {max(sm)} ({len(sm)}); path {min(pm)} to {max(pm)} ({len(pm)})")


def check_boot(name, sim, simb):
    key = ["draw", "date", "grid"]
    v = ["TMEAN_scenario", "TMEAN_neutral", "CDD24_scenario", "CDD24_neutral"]
    m = sim[key + ["hist_date"] + v].merge(simb[key + ["hist_date", "replicate"] + v], on=key, how="outer",
                                          suffixes=("", "_b"), indicator=True)
    paired = (m._merge == "both").all() and (m.hist_date == m.hist_date_b).all()
    one_rep = simb.groupby("draw").replicate.nunique().max() == 1
    m["month"] = m.date.dt.to_period("M")
    mm = m.assign(d=m.CDD24_scenario - m.CDD24_neutral, db=m.CDD24_scenario_b - m.CDD24_neutral_b,
                  tb=m.TMEAN_scenario_b - m.TMEAN_neutral_b).groupby(["month", "grid", "draw"])[["d", "db", "tb"]].mean()
    q = mm.groupby(["month", "grid"]).quantile([.1, .9]).unstack()
    w, wb = q[("d", .9)] - q[("d", .1)], q[("db", .9)] - q[("db", .1)]
    wt = q[("tb", .9)] - q[("tb", .1)]
    act = w > 1e-3  # month-grids with an effect (not the zero months)
    r = wb[act] / w[act]
    ratio = float(r.median()) if act.any() else float("nan")
    mean_d = float((mm.db - mm.d).groupby(["month", "grid"]).mean().abs().max())
    add(name + " boot", "10 paired with the main draws; range at least as wide",
        paired and one_rep and ratio >= 0.95,
        f"same draw-day-grid rows and hist_date: {paired}; one replicate per draw: {one_rep}; "
        f"{simb.replicate.nunique()} replicates; 10-90 range of the monthly CDD24 effect, boot / main, median over "
        f"{int(act.sum())} month-grids {ratio:.2f} (min {float(r.min()):.2f}, max {float(r.max()):.2f}); max |mean "
        f"CDD24 effect boot - main| {mean_d:.3f}; boot 10-90 range of the TMEAN effect, median {float(wt[act].median()):.3f}, "
        f"max {float(wt[act].max()):.3f} °C (main: one shift, range 0)")


def check_2026(obs, w, check_dir, era5_2026, hourly_van):
    # validation on Nov-Dec 2025: raw hourly ERA5 -> our daily values vs Van's
    files = sorted(Path(check_dir).glob("era5_*.nc"))
    if files:
        h = hourly_cells(files, w)
        ours = daily_grid(h, w)
        m = ours.merge(obs, on=["date", "grid"], suffixes=("_ours", "_van"))
        err = {v: float((m[f"{v}_ours"] - m[f"{v}_van"]).abs().max()) for v in VALS}
        hv = hourly_van.set_index("datetime_pht")
        hg = hourly_grid(h, w)
        hm = hg.join(hv.add_suffix("_van"), how="inner")
        herr = max(float((hm[g] - hm[f"{g}_van"]).abs().max()) for g in GRIDS)
        add("2026", "9 our CDD reproduces Van's observed days (Nov-Dec 2025, raw Azure files)",
            max(err.values()) < 1e-3 and herr < 2e-3 and len(m) > 0,
            f"{len(m)} grid-days {m.date.min():%Y-%m-%d} to {m.date.max():%Y-%m-%d}; max |error| "
            + ", ".join(f"{k} {v:.1g}" for k, v in err.items()) + f"; hourly grid temperature {herr:.1g} °C")
    else:
        add("2026", "9 our CDD reproduces Van's observed days", False, f"no files in {check_dir}")
    # 2026
    files = sorted(f for f in Path(era5_2026).glob("era5_2026_*.nc") if not f.name.endswith(".old.nc"))
    h = hourly_cells(files, w)
    d26 = daily_grid(h, w)
    PROC.mkdir(parents=True, exist_ok=True)
    d26.round({v: 4 for v in VALS}).to_csv(PROC / "electricity_observed_daily_3grids_2026.csv", index=False, date_format="%Y-%m-%d")
    n_exp = len(pd.date_range(d26.date.min(), d26.date.max()))
    add("2026", f"9 observed daily CDD {d26.date.min():%b}-{d26.date.max():%b %Y} (our t2m, Van's weights)",
        d26.groupby("grid").size().eq(n_exp).all() and missing(d26, VALS) == 0,
        f"{d26.date.min():%Y-%m-%d} to {d26.date.max():%Y-%m-%d}, {n_exp} days x 3 grids, no gaps; "
        f"written to data/processed/electricity_observed_daily_3grids_2026.csv")
    # diagnostic: 2026 against 1991-2020 for the same months
    clim = obs[obs.date.dt.year.between(1991, 2020)]
    clim = clim[clim.date.dt.month.isin(d26.date.dt.month.unique())]
    cm = clim.groupby([clim.date.dt.month.rename("m"), "grid"])[["CDD24", "TMEAN"]].mean()
    hot = obs.groupby([obs.date.dt.year.rename("y"), obs.date.dt.month.rename("m"), "grid"])[["CDD24", "TMEAN"]].mean()
    a26 = d26.groupby([d26.date.dt.month.rename("m"), "grid"])[["CDD24", "TMEAN"]].mean()
    an = (a26 - cm).reset_index()
    rank = []
    for (mo, g), r in a26.iterrows():
        past = hot.xs((mo, g), level=("m", "grid")).CDD24
        rank.append(int((past > r.CDD24).sum()) + 1)
    an["CDD24_2026"] = a26.CDD24.values
    an["rank_of_77"] = rank
    an = an.rename(columns={"CDD24": "CDD24_minus_1991_2020", "TMEAN": "TMEAN_minus_1991_2020"})
    return an


def report(chk, an):
    s = ["# E1: check of Van's electricity files (0228614)", "",
         "A check, not a result. Script: `scripts/check_electricity_inputs.py`.", "",
         f"{int(chk.ok.sum())} of {len(chk)} checks pass.", "", "| path | check | ok | detail |", "|---|---|---|---|"]
    s += [f"| {r.path} | {r.check} | {'yes' if r.ok else '**NO**'} | {r.detail} |" for r in chk.itertuples()]
    s += ["", "## 2026 against 1991-2020 (diagnostic)", "",
          "Monthly mean of daily CDD24 and TMEAN, 2026 minus the 1991-2020 mean of the same month; rank = place of "
          "2026 among 1950-2026 (1 = highest CDD24). Recent days are ERA5T; the last month may be partial.", "",
          "| month | grid | CDD24 2026 | CDD24 - clim | TMEAN - clim | rank |", "|---|---|---|---|---|---|"]
    s += [f"| {r.m} | {r.grid} | {r.CDD24_2026:.2f} | {r.CDD24_minus_1991_2020:+.2f} | {r.TMEAN_minus_1991_2020:+.2f} "
          f"| {r.rank_of_77} |" for r in an.itertuples()]
    (OUT / f"electricity_inputs_check{TAG}.md").write_text("\n".join(s) + "\n")


def figure(eff):
    names = ["forecast"] + SCEN  # main draws only; the boot effects are in the table
    fig, axes = plt.subplots(len(names), 1, figsize=(8, 2.1 * len(names)), sharey=True)
    for ax, k in zip(axes, names):
        e = eff[eff.path == k]
        for g in GRIDS:
            x = e[e.grid == g]
            ax.plot(x.month, x.dCDD24_mean, color=COLORS[g], lw=1.6, label=g)
            ax.fill_between(x.month, x.dCDD24_q10, x.dCDD24_q90, color=COLORS[g], alpha=.12, lw=0)
        ax.axhline(0, color=MUTED, lw=.6)
        ax.set_title(k, loc="left", fontsize=9, color=INK)
        ax.grid(axis="y", color=GRIDC, lw=.5)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(labelsize=8, colors=MUTED)
    axes[0].legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
    fig.supylabel("CDD24, scenario − neutral (°C·day per day)", fontsize=8, color=MUTED)
    fig.suptitle("El Niño effect on daily CDD (base 24 °C) by grid: mean over draws, 10th-90th percentile days",
                 fontsize=9, color=INK)
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"electricity_inputs_effects{TAG}.png", dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-dir", default=str(Path.home() / "data_tmp/era5_2025_check/full"))
    ap.add_argument("--era5-2026", default=str(Path.home() / "data_tmp/era5_2026"))
    ap.add_argument("--layout", default="van", choices=list(LAYOUTS))
    a = ap.parse_args()
    global LAYOUT, TAG
    LAYOUT, TAG = a.layout, ("" if a.layout == "van" else f"_{a.layout}")
    obs = pd.read_csv(ELEC / "observed_daily_3grids.csv", parse_dates=["date"])
    hourly = pd.read_csv(ELEC / "observed_hourly_3grids.csv.gz", parse_dates=["datetime_pht"])
    w_all = pd.read_csv(ELEC / "cell_weights_17regions.csv")
    rmap = pd.read_csv(ELEC / "region_grid_map.csv")
    check_observed(obs, hourly, w_all, rmap)
    paths = load_paths()
    sh17 = pd.read_csv(LAYOUTS[LAYOUT][0] / "shift_by_block_17regions.csv", parse_dates=["date"])
    effs = []
    for k, (sim, sh, path) in paths.items():
        _, e = check_path(k, sim, sh, path, obs, sh17 if k == "forecast" else None, w_all)
        effs.append(e)
    check_neutral(paths)
    for k, (sim, sh, path) in load_paths(boot=True).items():
        _, e = check_path(k, sim, sh, path, obs, None, w_all)
        effs.append(e)
        check_boot(k.removesuffix(" boot"), paths[k.removesuffix(" boot")][0], sim)
    check_forecast_path(paths["forecast"][0], paths["forecast"][2])
    an = check_2026(obs, grid_weights(), a.check_dir, a.era5_2026, hourly) if LAYOUT == "van" else None
    chk = pd.DataFrame(rows)
    eff = pd.concat(effs)
    TAB.mkdir(parents=True, exist_ok=True)
    chk.to_csv(TAB / f"electricity_inputs_check{TAG}.csv", index=False)
    eff.round({c: 5 for c in eff.columns if c.startswith("d")}).to_csv(TAB / f"electricity_inputs_effects{TAG}.csv", index=False, date_format="%Y-%m")
    if an is not None:
        report(chk, an)
    figure(eff)
    print(f"\n{int(chk.ok.sum())} of {len(chk)} checks pass")
    if an is not None:
        print(an.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
