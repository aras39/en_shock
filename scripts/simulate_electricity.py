"""Step 4: simulation of the El Niño electricity price shock (methodology v8, electricity note, Section 4.4), by
grid and national, for the forecast and the four scenario paths, on Van's simulated daily CDD (Eq. 3).

Main (change log E4, E5, E17, E18, E21-E24): Alper's racc CDD files (--cdd; roni and roni_dmi as sensitivities),
price equation as a censored regression on the secondary-cap days, calendar effects at their latest level
(Sep-Nov 2026), residuals matched by week (censored days: a draw above the bound, v8 §4.4), offer cap and secondary
cap applied (2027 rule: each grid's own three-day mean; --no-spc as sensitivity), onset quarters zero (as labour). Two runs: "point" (the equations fitted on
all 2026 days, Van's main files) gives the central value, the mean over the 73 draws; "paired" (Van's _boot files,
weather + Stage 1 replicate, with our replicate b of the 2026 price and demand equations for draw b) gives the range
and percentiles.

Checks: (1) zero test: x_S replaced by x_0 gives S = 0 in every draw and quarter; (2) share of draw-days with CDD
above the 2026 maximum of the grid (v8 §4.4 flag); (3) replicates: base temperatures and thresholds chosen.

Run:  python scripts/simulate_electricity.py [--cdd racc|roni|roni_dmi|van] [--level latest|pattern] [--no-spc]
                                             [--paths forecast 1997-98 ...] [--draws N] [--tag NAME]
Writes outputs/tables/electricity_shocks_quarterly[_tag].csv (delivered: central + paired range),
electricity_shocks_quarterly_variants[_tag].csv (both runs), electricity_shocks_by_draw[_tag].csv
(draw-level quarterly), electricity_simulation_checks[_tag].csv, electricity_bootstrap_choices.csv
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from electricity.cdd import GRIDS  # noqa: E402
from electricity.panel import estimation_sample  # noqa: E402
from electricity.simulate import (bootstrap_models, delivered, estimate, holiday_calendar, quarterly,  # noqa: E402
                                  simulate_path, summarise, zero_onset)

PANEL = ROOT / "data/processed/electricity_panel_daily.csv"
HOLIDAYS = ROOT / "data/electricity/ph_holidays_2013_2026.csv"
TAB, FIG = ROOT / "outputs/tables", ROOT / "outputs/figures"
INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#d9d8d4"
COLORS = {"Luzon": "#2a78d6", "Visayas": "#eb6834", "Mindanao": "#3a9a5b", "National": "#0b0b0b"}
PATHS = ["forecast", "1997-98", "2015-16", "2023-24", "unit"]
N_REPS = 73


ALPER = ROOT / "data/reference/alper"
A_RACC, A_CUR = ALPER / "electricity-cdd-2026-12-racc_58a8e6d", ALPER / "electricity-cdd-2026-12_1d1dc2f"
VAN = ROOT / "data/reference/van/0228614"
CDD_FILES = {  # forecast folder, scenario folder (change log E22, E24): racc = central, roni / roni_dmi = sensitivity
    "racc": (A_RACC / "outputs/shared/variants/elec_racc/electricity", lambda s: A_RACC / "outputs/shared/scenarios" / s / "racc"),
    "roni": (A_CUR / "outputs/electricity", lambda s: A_CUR / "outputs/shared/scenarios" / s / "roni"),
    "roni_dmi": (A_CUR / "outputs/shared/variants/roni_dmi/electricity", lambda s: A_CUR / "outputs/shared/scenarios" / s / "roni_dmi"),
    "van": (VAN / "electricity", lambda s: VAN / "scenarios" / s / "roni"),
}


def sim_file(cdd, path, boot):
    sfx = "_boot" if boot else ""
    fc, scen = CDD_FILES[cdd]
    return (fc if path == "forecast" else scen(path)) / f"simulated_daily_3grids{sfx}.csv.gz"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cdd", default="racc", choices=list(CDD_FILES), help="CDD files (racc = central)")
    ap.add_argument("--level", default="latest", choices=["latest", "pattern"])
    ap.add_argument("--no-spc", action="store_true", help="sensitivity: no secondary cap (change log E21)")
    ap.add_argument("--censor", default="spc", choices=["spc", "spc1"],
                    help="censored days: run of >= 4 capped intervals (spc) or >= 1 (spc1, v8 as written)")
    ap.add_argument("--paths", nargs="+", default=PATHS)
    ap.add_argument("--draws", type=int, default=None, help="first N draws only (test)")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    spc = not a.no_spc
    sfx = f"_{a.tag}" if a.tag else ""
    t0 = time.time()
    panel = estimation_sample(pd.read_csv(PANEL, parse_dates=["date"])).sort_values(["grid", "date"]).reset_index(drop=True)
    cal = holiday_calendar(HOLIDAYS)
    main_models = {g: estimate(panel, g, rule=a.censor) for g in GRIDS}
    w = panel.groupby("grid").demand_mwh.sum()
    weights = (w / w.sum()).to_dict()
    n_reps = a.draws or N_REPS
    reps = bootstrap_models(panel, n_reps, seed=0, rule=a.censor)
    ch = pd.DataFrame([{"replicate": i, "grid": g, "base": m.base, "thr_demand": m.thr_demand,
                        "thr_price": m.thr_price, "beta": m.price["cdd"], "delta": m.price.get("hinge", np.nan)}
                       for i, r in enumerate(reps) for g, m in r.items()])
    ch.to_csv(TAB / f"electricity_bootstrap_choices{sfx}.csv", index=False)
    print(f"estimation and {n_reps} replicates: {time.time() - t0:.0f} s; weights "
          + ", ".join(f"{g} {weights[g]:.3f}" for g in GRIDS))
    smax = {g: {b: panel[panel.grid == g][f"CDD{b}"].max() for b in range(22, 27)} for g in GRIDS}
    summ, draws, checks = [], [], []
    for path in a.paths:
        for variant, boot in (("paired", True), ("point", False)):
            sim = pd.read_csv(sim_file(a.cdd, path, boot), parse_dates=["date"])
            if a.draws:
                sim = sim[sim.draw < a.draws]
            by_draw = (lambda b: reps[b]) if boot else (lambda b: main_models)
            daily = simulate_path(sim, by_draw, panel, cal, level=a.level, spc=spc)
            q = zero_onset(quarterly(daily, weights), path)
            s = summarise(q).assign(path=path, variant=variant)
            summ.append(s)
            draws.append(q.assign(path=path, variant=variant))
            if variant == "paired":
                # check 1: zero test (x_S := x_0)
                z = sim.copy()
                for c in [c for c in z.columns if c.endswith("_scenario")]:
                    z[c] = z[c.replace("_scenario", "_neutral")]
                zq = quarterly(simulate_path(z, by_draw, panel, cal, level=a.level, spc=spc), weights)
                # check 2: CDD beyond the 2026 range
                daily["above"] = [cd > smax[g][reps[b][g].base] for cd, g, b in
                                  zip(daily.cdd_scenario, daily.grid, daily.draw)]
                out = daily.groupby("grid").above.mean()
                checks.append({"path": path, "zero_test_max_abs_S": float(zq.S.abs().max()),
                               **{f"share_days_above_2026_max_{g}": float(out[g]) for g in GRIDS}})
            print(f"{path:9s} {variant:6s} done ({time.time() - t0:.0f} s)")
    summ = pd.concat(summ, ignore_index=True)
    summ.to_csv(TAB / f"electricity_shocks_quarterly_variants{sfx}.csv", index=False)
    deliv = delivered(summ[summ.variant == "point"], summ[summ.variant == "paired"])
    deliv.to_csv(TAB / f"electricity_shocks_quarterly{sfx}.csv", index=False)
    pd.concat(draws, ignore_index=True).to_csv(TAB / f"electricity_shocks_by_draw{sfx}.csv", index=False)
    pd.DataFrame(checks).to_csv(TAB / f"electricity_simulation_checks{sfx}.csv", index=False)
    pd.set_option("display.width", 200)
    print(pd.DataFrame(checks).round(4).to_string(index=False))
    s = deliv[deliv.grid == "National"]
    print(s.pivot_table(index="quarter", columns="path", values="central").mul(100).round(2).to_string())
    if not a.tag:
        figure(deliv)


def figure(deliv):
    """Forecast path: quarterly shock by grid and national, central value with the 5th-95th percentile range."""
    d = deliv[(deliv.path == "forecast") & deliv.quarter.between("2026Q4", "2028Q2")]
    qs = sorted(d.quarter.unique())
    fig, ax = plt.subplots(figsize=(11, 4.8))
    names = GRIDS + ["National"]
    wbar = 0.8 / len(names)
    for i, g in enumerate(names):
        x = d[d.grid == g].set_index("quarter").loc[qs]
        pos = np.arange(len(qs)) + (i - (len(names) - 1) / 2) * wbar
        ax.bar(pos, 100 * x.central, wbar * 0.9, color=COLORS[g], label=g)
        ax.errorbar(pos, 100 * x.central, yerr=[100 * (x.central - x.p05), 100 * (x.p95 - x.central)],
                    fmt="none", ecolor=MUTED, elinewidth=1, capsize=2)
    ax.set_xticks(np.arange(len(qs)), qs)
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_ylabel("rise in the quarterly price (%)", color=MUTED)
    ax.grid(axis="y", color=GRIDC, lw=0.6)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED)
    ax.legend(frameon=False, ncol=4, fontsize=9, loc="upper left")
    ax.set_title("El Niño shock to the spot price, C3S forecast (December 2026, corrected): central value and "
                 "5th-95th percentile range", color=INK, loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "electricity_shocks_forecast.png", dpi=150)


if __name__ == "__main__":
    main()
