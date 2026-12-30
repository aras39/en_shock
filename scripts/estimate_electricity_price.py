"""Step 3.2: price threshold of the price equation (methodology v8, electricity note, Eq. 5, Section 4.2) by grid.

With the base temperature T*_g fixed by the demand equation (outputs/tables/electricity_demand_choice.csv, rule
b), the daily price (PHP/kWh, levels) is regressed on CDD, the hinge max(0, CDD - c*_g), calendar month and day
type (public-data form, change log E1), by OLS with Newey-West SEs (7 lags). Every threshold from the 10th to the
90th percentile of CDD (step 5) is fitted, plus a version without the hinge; the hinge is kept only if it improves
the AIC by at least 2 points (rule b, as for demand: change log E10, E12).

OLS for now: days at the caps are not yet treated as censored (step 3.3). Because the offer cap is reached more
often on hot days, OLS flattens the response at the top; the threshold is chosen again in the censored fit.

Run:  python scripts/estimate_electricity_price.py
Writes outputs/tables/electricity_price_threshold_search.csv (all fits), outputs/tables/electricity_price_threshold
_choice.csv (chosen by grid, both rules), outputs/tables/electricity_price_caps_by_cdd.csv (offer-cap days by CDD
quartile), outputs/figures/electricity_price_threshold.png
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

from electricity.cdd import GRIDS  # noqa: E402
from electricity.panel import estimation_sample  # noqa: E402
from electricity.equations import MIN_GAIN, PCTS, calendar_terms, choose, fit, search  # noqa: E402

PANEL = ROOT / "data/processed/electricity_panel_daily.csv"
TAB, FIG = ROOT / "outputs/tables", ROOT / "outputs/figures"
RULE = "b"
RULES = {"v8": -np.inf, "b": MIN_GAIN}
INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#d9d8d4"
COLORS = {"Luzon": "#2a78d6", "Visayas": "#eb6834", "Mindanao": "#3a9a5b"}


def bases():
    c = pd.read_csv(TAB / "electricity_demand_choice.csv")
    return c[c.used].set_index("grid").base.astype(int).to_dict()


def main():
    p = estimation_sample(pd.read_csv(PANEL, parse_dates=["date"]))  # suspended days dropped (v8 §4.2)
    base = bases()
    allfits, choice, caps = [], [], []
    for g in GRIDS:
        d = p[p.grid == g]
        b = base[g]
        t = search(d, "price", bases=[b], nonneg=True).assign(grid=g)
        allfits.append(t)
        nh = t[t.pct.isna()].iloc[0]
        for rule, gain in RULES.items():
            c = choose(t, gain)
            choice.append({"grid": g, "rule": rule, "used": rule == RULE, "base": b, "pct": c.pct,
                           "threshold": c.threshold, "beta": c.coef, "se_beta": c.se,
                           "delta": c.get("coef_hinge"), "se_delta": c.get("se_hinge"), "r2": c.r2,
                           "aic_gain_vs_no_hinge": nh.aic - c.aic, "mean_price": d.price.mean(), "n": c.n})
        q = d.assign(q=pd.qcut(d[f"CDD{b}"], 4, labels=["Q1", "Q2", "Q3", "Q4"]))
        caps.append(q.groupby("q", observed=True).agg(
            days=("date", "size"), share_days_at_offer_cap=("n_at_offer_cap", lambda x: (x > 0).mean()),
            intervals_at_offer_cap=("n_at_offer_cap", "mean"), mean_price=("price", "mean"))
            .reset_index().rename(columns={"q": "cdd_quartile"}).assign(grid=g, base=b))
    allfits = pd.concat(allfits, ignore_index=True)
    choice, caps = pd.DataFrame(choice), pd.concat(caps, ignore_index=True)
    allfits.to_csv(TAB / "electricity_price_threshold_search.csv", index=False)
    choice.to_csv(TAB / "electricity_price_threshold_choice.csv", index=False)
    caps.to_csv(TAB / "electricity_price_caps_by_cdd.csv", index=False)
    for _, c in choice.iterrows():
        hinge = "no hinge" if pd.isna(c.pct) else (f"hinge at p{c.pct:.0f} (CDD {c.threshold:.2f}): "
                                                   f"{c.delta:+.2f} ({c.se_delta:.2f})")
        print(f"{c.grid:9s} {c.rule:3s}{' *' if c.used else '  '} base {c.base} C, beta {c.beta:.3f} ({c.se_beta:.3f}) "
              f"PHP/kWh per CDD, {hinge}; R2 {c.r2:.3f}, AIC gain vs no hinge {c.aic_gain_vs_no_hinge:.2f}")
    figure(p, allfits, choice[choice.rule == "v8"].set_index("grid"), choice[choice.used].set_index("grid"))


def figure(p, allfits, best, used):
    """Top: dAIC by threshold percentile (no hinge as a dashed line). Bottom: daily price net of the calendar
    effects against CDD (binned means), with the chosen OLS fit; days with an interval at the offer cap marked."""
    fig, ax = plt.subplots(2, 3, figsize=(12, 6.8))
    for j, g in enumerate(GRIDS):
        t, c = allfits[allfits.grid == g], used.loc[g]
        h = t[t.pct.notna()]
        a = ax[0, j]
        a.plot(h.pct, h.daic, color=COLORS[g], lw=2, marker="o", ms=6, label="hinge at percentile")
        a.axhline(t[t.pct.isna()].daic.iloc[0], color=MUTED, lw=2, ls="--", label="no hinge")
        a.set_xticks(PCTS[::2])
        a.set_title(f"{g} (base {c.base} °C)", color=INK, loc="left")
        a.set_xlabel("threshold: percentile of CDD", color=MUTED)
        if j == 0:
            a.set_ylabel("ΔAIC from the best fit", color=MUTED)
            a.legend(frameon=False, fontsize=9)
        d = p[p.grid == g].assign(cdd=lambda x: x[f"CDD{c.base}"])
        r = smf.ols("price ~ " + " + ".join(calendar_terms(d)), data=d).fit()
        rc = smf.ols("cdd ~ " + " + ".join(calendar_terms(d)), data=d).fit()
        d["y"], d["x"] = r.resid, rc.resid + d.cdd.mean()
        cap = d.n_at_offer_cap > 0
        bins = d.groupby(pd.qcut(d.x, 15), observed=True)[["x", "y"]].mean()
        res, thr = fit(d, "price", c.base, None if pd.isna(c.pct) else c.pct, nonneg=True)
        xs = np.linspace(d.x.min(), d.x.max(), 100)
        ys = res.params["cdd"] * (xs - d.cdd.mean())
        if thr is not None:  # hinge on the raw CDD scale (approximation for the display)
            ys = ys + res.params["hinge"] * (np.maximum(0, xs - thr) - np.maximum(0, d.cdd - thr).mean())
        a = ax[1, j]
        a.scatter(d.x[~cap], d.y[~cap], s=8, color=COLORS[g], alpha=0.3, lw=0, label="no interval at offer cap")
        a.scatter(d.x[cap], d.y[cap], s=10, facecolors="none", edgecolors=MUTED, lw=0.6, alpha=0.6,
                  label="≥1 interval at offer cap")
        a.plot(bins.x, bins.y, "o", ms=8, color=COLORS[g], mec="white", mew=2)
        a.plot(xs, ys, color=INK, lw=2)
        a.set_xlabel(f"CDD, base {c.base} °C (net of calendar)", color=MUTED)
        if j == 0:
            a.set_ylabel("price net of calendar (PHP/kWh)", color=MUTED)
            a.legend(frameon=False, fontsize=8, loc="lower right")
        lab = "no hinge" if pd.isna(c.pct) else f"hinge at p{c.pct:.0f}"
        a.text(0.03, 0.95, f"{c.beta:.2f} PHP/kWh per CDD, {lab}", transform=a.transAxes, va="top", color=INK,
               fontsize=9)
    for a in ax.flat:
        a.grid(color=GRIDC, lw=0.6)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        a.tick_params(colors=MUTED)
    fig.suptitle("Price equation (v8 Eq. 5), OLS before censoring: choice of the price threshold, "
                 "17 Feb - 25 Nov 2026", color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIG / "electricity_price_threshold.png", dpi=150)


if __name__ == "__main__":
    main()
