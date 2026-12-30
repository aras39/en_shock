"""Step 3.1: demand equation (methodology v8, electricity note, Eq. 7, Section 4.3) by grid, to choose the base
temperature T*_g (22-26 C) used in the price equation, and the demand threshold c*E_g (percentile of CDD).

Eq. (7) on the daily panel (data/processed/electricity_panel_daily.csv; public IEMOP 17 Feb - 25 Nov 2026):
log daily demand on CDD, hinge max(0, CDD - c*E), calendar month and day type (weekday, saturday, sunday,
holiday); year effects only with more than one year (change log E1). Newey-West SEs (7 lags). Every base and
every threshold (10th-90th percentile, step 5) is fitted, plus a version without the hinge.

Choice rules (both reported; RULE selects the one used downstream, src/electricity/equations.py choose):
- "v8":  v8 as written: always a hinge, at the lowest SSR (same number of parameters);
- "b":   the hinge is kept only if it improves the AIC by at least 2 points over the best fit without it
         (change log E10; Ginevra, 29 Dec).

Run:  python scripts/estimate_electricity_demand.py
Writes outputs/tables/electricity_demand_search.csv (all fits), outputs/tables/electricity_demand_choice.csv
(chosen specification by grid, both rules; read by the price equation), outputs/figures/electricity_demand_fit.png
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402

from electricity.cdd import BASES, GRIDS  # noqa: E402
from electricity.panel import estimation_sample  # noqa: E402
from electricity.equations import MIN_GAIN, calendar_terms, choose, demand_search, fit_demand  # noqa: E402

PANEL = ROOT / "data/processed/electricity_panel_daily.csv"
TAB, FIG = ROOT / "outputs/tables", ROOT / "outputs/figures"
RULE = "b"
RULES = {"v8": -np.inf, "b": MIN_GAIN}
INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#d9d8d4"
COLORS = {"Luzon": "#2a78d6", "Visayas": "#eb6834", "Mindanao": "#3a9a5b"}


def main():
    p = estimation_sample(pd.read_csv(PANEL, parse_dates=["date"]))  # suspended days dropped (v8 §4.2)
    search, choice = [], []
    for g in GRIDS:
        d = p[p.grid == g]
        t = demand_search(d).assign(grid=g)
        search.append(t)
        nohinge = t[t.pct.isna()].set_index("base").daic
        for rule, gain in RULES.items():
            c = choose(t, gain)
            choice.append({"grid": g, "rule": rule, "used": rule == RULE, "base": int(c.base),
                           "pct": c.pct, "threshold": c.threshold, "eta": c.coef, "se_eta": c.se,
                           "eta_hinge": c.get("coef_hinge"), "se_hinge": c.get("se_hinge"), "r2": c.r2,
                           "daic": c.daic, "daic_no_hinge_same_base": nohinge[c.base], "n": c.n,
                           "sample": f"{d.date.min():%Y-%m-%d} to {d.date.max():%Y-%m-%d}"})
    search = pd.concat(search, ignore_index=True)
    choice = pd.DataFrame(choice)
    search.to_csv(TAB / "electricity_demand_search.csv", index=False)
    choice.to_csv(TAB / "electricity_demand_choice.csv", index=False)
    for _, c in choice.iterrows():
        hinge = "no hinge" if pd.isna(c.pct) else (f"hinge at p{c.pct:.0f} (CDD {c.threshold:.2f}): "
                                                   f"{c.eta_hinge:+.4f} ({c.se_hinge:.4f})")
        print(f"{c.grid:9s} {c.rule:3s}{' *' if c.used else '  '} base {c.base} C, eta {c.eta:.4f} ({c.se_eta:.4f}), "
              f"{hinge}; R2 {c.r2:.3f}, dAIC {c.daic:.2f} (no hinge at this base {c.daic_no_hinge_same_base:.2f})")
    figure(p, search, choice[choice.used])


def figure(p, search, used):
    """Top: fit profile over the base temperature (dAIC; best threshold vs no hinge). Bottom: demand net of the
    calendar effects against CDD at the chosen base (binned means), with the chosen fit."""
    fig, ax = plt.subplots(2, 3, figsize=(12, 6.8))
    for j, g in enumerate(GRIDS):
        t, c = search[search.grid == g], used[used.grid == g].iloc[0]
        a = ax[0, j]
        best = t[t.pct.notna()].groupby("base").daic.min()
        nh = t[t.pct.isna()].set_index("base").daic
        a.plot(best.index, best.values, color=COLORS[g], lw=2, marker="o", ms=8, label="best threshold")
        a.plot(nh.index, nh.values, color=MUTED, lw=2, marker="o", ms=8, ls="--", label="no hinge")
        a.set_xticks(BASES)
        a.set_title(g, color=INK, loc="left")
        a.set_xlabel("base temperature (°C)", color=MUTED)
        if j == 0:
            a.set_ylabel("ΔAIC from the best fit", color=MUTED)
            a.legend(frameon=False, fontsize=9)
        # bottom: partial relation at the chosen base
        d = p[p.grid == g].assign(lnE=lambda x: np.log(x.demand_mwh), cdd=lambda x: x[f"CDD{int(c.base)}"])
        r = smf.ols("lnE ~ " + " + ".join(calendar_terms(d)), data=d).fit()
        rc = smf.ols("cdd ~ " + " + ".join(calendar_terms(d)), data=d).fit()
        d["y"] = r.resid * 100
        d["x"] = rc.resid + d.cdd.mean()
        bins = d.groupby(pd.qcut(d.x, 15), observed=True)[["x", "y"]].mean()
        res, thr = fit_demand(d, int(c.base), None if pd.isna(c.pct) else c.pct)
        xs = np.linspace(d.x.min(), d.x.max(), 100)
        ys = res.params["cdd"] * (xs - d.cdd.mean())
        if thr is not None:  # hinge evaluated at the raw CDD scale (approximation for the display)
            ys = ys + res.params["hinge"] * (np.maximum(0, xs - thr) - np.maximum(0, d.cdd - thr).mean())
        a = ax[1, j]
        a.scatter(d.x, d.y, s=8, color=COLORS[g], alpha=0.25, lw=0)
        a.plot(bins.x, bins.y, "o", ms=8, color=COLORS[g], mec="white", mew=2)
        a.plot(xs, ys * 100, color=INK, lw=2)
        a.set_xlabel(f"CDD, base {int(c.base)} °C (net of calendar)", color=MUTED)
        if j == 0:
            a.set_ylabel("log demand net of calendar (%)", color=MUTED)
        lab = "no hinge" if pd.isna(c.pct) else f"hinge at p{c.pct:.0f}"
        a.text(0.03, 0.95, f"{100 * c.eta:.1f}% per CDD, {lab}", transform=a.transAxes, va="top", color=INK,
               fontsize=9)
    for a in ax.flat:
        a.grid(color=GRIDC, lw=0.6)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        a.tick_params(colors=MUTED)
    fig.suptitle("Demand equation (v8 Eq. 7): choice of base temperature and threshold, 17 Feb - 25 Nov 2026",
                 color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIG / "electricity_demand_fit.png", dpi=150)


if __name__ == "__main__":
    main()
