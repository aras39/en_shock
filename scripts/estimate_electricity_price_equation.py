"""Steps 3.3-3.6: price equation (methodology v8, electricity note, Eq. 5, Section 4.2) by grid: main estimate,
checks and residuals for the simulation (v8 Section 4.4).

Censored days (change log E21, E27): a run of at least 4 consecutive intervals at the secondary cap; v8's "at
least one interval" is a check. Main: daily price (PHP/kWh, levels) on CDD at the base T*_g of the demand equation, the price threshold re-chosen
in the censored fit (rule b, change log E10/E12), calendar month and day type. Censored days (v8: days on which the
secondary price cap was imposed) are estimated as a censored regression (src/electricity/equations.py fit_tobit);
in 2026 there are none (change log E2: on the 12 days where the trigger proxy fires, prices stay far above the
SPC), so the main estimate equals OLS. The offer cap is permanent and its effect is part of the observed price, so
offer-cap days are not censored; censoring them is a sensitivity (the price without the offer cap). Newey-West
SEs (7 lags).

Checks (v8 Sections 4.2-4.3 and change log E6-E7): base temperature -1 and +1 C (where available: the CDD files
start at 22 C), no threshold, three-day mean CDD, prices above the 99th percentile set to it / dropped, without the
days with filled demand, offer-cap days (>= 12 intervals) censored, and Visayas and Mindanao estimated jointly
(common CDD response, grid-specific calendar effects; test of a different Mindanao response). Each is summarised by
the average effect of one more CDD on the daily price over the sample days (beta + delta x share of days above
the threshold).

Run:  python scripts/estimate_electricity_price_equation.py
Writes outputs/tables/electricity_price_equation.csv (all coefficients of the main fit), outputs/tables/
electricity_price_checks.csv, data/processed/electricity_residuals_daily.csv (price and demand residuals by
grid-day, for step 4), outputs/figures/electricity_price_fit.png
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
import patsy  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402

from electricity.cdd import BASES, GRIDS  # noqa: E402
from electricity.panel import estimation_sample  # noqa: E402
from electricity.equations import (NW_LAGS, calendar_terms, censored_days, choose, fit, fit_tobit,  # noqa: E402
                                   tobit_search)

PANEL = ROOT / "data/processed/electricity_panel_daily.csv"
TAB, FIG, PROC = ROOT / "outputs/tables", ROOT / "outputs/figures", ROOT / "data/processed"
RULE = "spc"  # censored days: v8 as written (change log E2)
INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#d9d8d4"
COLORS = {"Luzon": "#2a78d6", "Visayas": "#eb6834", "Mindanao": "#3a9a5b"}


def demand_choice():
    c = pd.read_csv(TAB / "electricity_demand_choice.csv")
    return c[c.used].set_index("grid")


def ame(f, d, base):
    """Average effect of one more CDD on the daily price over the sample days."""
    b = f["params"]["cdd"]
    if f["threshold"] is None:
        return b, f["se"]["cdd"]
    share = float((d[f"CDD{base}"] > f["threshold"]).mean())
    return b + f["params"]["hinge"] * share, np.nan


def row(grid, check, f, d, base, pct, note=""):
    a, a_se = ame(f, d, base)
    return {"grid": grid, "check": check, "base": base, "pct": pct, "threshold": f["threshold"], "n": f["n"],
            "n_censored": f["n_censored"], "beta": f["params"]["cdd"], "se_beta": f["se"]["cdd"],
            "delta": f["params"].get("hinge", np.nan), "se_delta": f["se"].get("hinge", np.nan),
            "avg_effect": a, "se_avg_effect": a_se, "sigma": f["sigma"], "converged": f["converged"], "note": note}


def best(d, base, rule):
    """Threshold chosen inside the censored fit (rule b), then the fit at that threshold."""
    c = choose(tobit_search(d, base, rule))
    pct = None if pd.isna(c.pct) else c.pct
    return fit_tobit(d, base, pct, rule), pct


def joint_vm(p, base):
    """Visayas and Mindanao together: common CDD response (no threshold), grid-specific intercept, month and day
    type; Mindanao difference tested. SEs: Newey-West on the sum of the two grids' scores by day."""
    d = p[p.grid.isin(["Visayas", "Mindanao"])].sort_values(["date", "grid"]).copy()
    d["cdd"] = np.where(d.grid == "Visayas", d[f"CDD{base['Visayas']}"], d[f"CDD{base['Mindanao']}"])
    d["mn"] = (d.grid == "Mindanao").astype(float)
    t = d.date.factorize()[0]
    kw = {"cov_type": "hac-groupsum", "cov_kwds": {"time": t, "maxlags": NW_LAGS}}
    cal = "C(grid) + C(grid):C(month) + C(grid):C(day_type, Treatment('weekday'))"
    common = smf.ols(f"price ~ {cal} + cdd", data=d).fit(**kw)
    diff = smf.ols(f"price ~ {cal} + cdd + cdd:mn", data=d).fit(**kw)
    return common, diff


def main():
    p = estimation_sample(pd.read_csv(PANEL, parse_dates=["date"])).sort_values(["grid", "date"])  # v8 §4.2
    dc = demand_choice()
    base = dc.base.astype(int).to_dict()
    rows, coefs, resid = [], [], []
    for g in GRIDS:
        d = p[p.grid == g].sort_values("date").reset_index(drop=True)
        b = base[g]
        f, pct = best(d, b, RULE)
        rows.append(row(g, "main", f, d, b, pct))
        coefs.append(pd.DataFrame({"grid": g, "term": f["params"].index, "coef": f["params"].values,
                                   "se": f["se"].values}))
        # residuals for step 4: price (Eq. 5) and log demand (Eq. 7) at the chosen specifications
        X = patsy.dmatrix(" + ".join(calendar_terms(d) + ["cdd"] + (["hinge"] if pct is not None else [])),
                          d.assign(cdd=d[f"CDD{b}"], hinge=np.maximum(0, d[f"CDD{b}"] - (f["threshold"] or 0))),
                          return_type="dataframe")
        fitted = X.to_numpy() @ f["params"][X.columns].to_numpy()
        dres, _ = fit(d, "lnE", b, None if pd.isna(dc.loc[g, "pct"]) else dc.loc[g, "pct"])
        resid.append(pd.DataFrame({"date": d.date, "grid": g, "price": d.price, "price_fitted": fitted,
                                   "u_price": d.price - fitted, "censored": censored_days(d, RULE).to_numpy(),
                                   "ln_demand": np.log(d.demand_mwh), "v_demand": dres.resid.to_numpy(),
                                   "base": b, "cdd": d[f"CDD{b}"]}))
        # checks
        for bb in (b - 1, b + 1):
            if bb in BASES:
                fb, pb = best(d, bb, RULE)
                rows.append(row(g, f"base {bb} C", fb, d, bb, pb))
        if pct is not None:
            rows.append(row(g, "no threshold", fit_tobit(d, b, None, RULE), d, b, None))
        else:
            t = tobit_search(d, b, RULE)
            h = t[t.pct.notna()].loc[lambda x: x.aic.idxmin()]
            rows.append(row(g, "best threshold kept", fit_tobit(d, b, h.pct, RULE), d, b, h.pct,
                            note="threshold not kept by the AIC rule; shown for comparison"))
        d3 = d.copy()
        for bb in BASES:  # day and the two before, by calendar date (no mean across the suspension gap)
            d3[f"CDD{bb}"] = d3.set_index("date")[f"CDD{bb}"].rolling("3D", min_periods=3).mean().to_numpy()
        d3 = d3.dropna(subset=[f"CDD{b}"]).reset_index(drop=True)
        f3, p3 = best(d3, b, RULE)
        rows.append(row(g, "three-day mean CDD", f3, d3, b, p3))
        q99 = d.price.quantile(0.99)
        fw, pw = best(d.assign(price=d.price.clip(upper=q99)), b, RULE)
        rows.append(row(g, "prices above p99 set to p99", fw, d, b, pw, note=f"p99 = {q99:.2f}"))
        dd = d[d.price <= q99].reset_index(drop=True)
        fd, pd_ = best(dd, b, RULE)
        rows.append(row(g, "prices above p99 dropped", fd, dd, b, pd_, note=f"{int((d.price > q99).sum())} days"))
        df_ = d[d.n_demand_filled == 0].reset_index(drop=True)
        ff, pf = best(df_, b, RULE)
        rows.append(row(g, "without filled-demand days", ff, df_, b, pf, note=f"{len(d) - len(df_)} days"))
        f1, p1 = best(d, b, "spc1")
        rows.append(row(g, "censored: >= 1 capped interval (v8 as written)", f1, d, b, p1,
                        note="main: a run of >= 4 capped intervals (change log E27)"))
        fc, pc = best(d, b, "cap12")
        rows.append(row(g, "offer-cap days censored (sensitivity)", fc, d, b, pc,
                        note="also days with >= 12 intervals at the offer cap: the price without either cap"))
    common, diff = joint_vm(p, base)
    for g in ("Visayas", "Mindanao"):
        rows.append({"grid": g, "check": "joint Visayas-Mindanao", "base": base[g], "pct": None,
                     "threshold": None, "n": int(common.nobs), "n_censored": 0, "beta": common.params["cdd"],
                     "se_beta": common.bse["cdd"], "delta": np.nan, "se_delta": np.nan,
                     "avg_effect": common.params["cdd"], "se_avg_effect": common.bse["cdd"], "sigma": np.nan,
                     "converged": True,
                     "note": f"common response; Mindanao difference {diff.params['cdd:mn']:+.2f} "
                             f"(se {diff.bse['cdd:mn']:.2f}, p = {diff.pvalues['cdd:mn']:.2f})"})
    checks = pd.DataFrame(rows)
    checks.to_csv(TAB / "electricity_price_checks.csv", index=False)
    pd.concat(coefs).to_csv(TAB / "electricity_price_equation.csv", index=False)
    resid = pd.concat(resid, ignore_index=True)
    resid.to_csv(PROC / "electricity_residuals_daily.csv", index=False)
    pd.set_option("display.width", 200)
    print(checks[["grid", "check", "base", "pct", "n", "n_censored", "beta", "se_beta", "delta", "avg_effect",
                  "converged", "note"]].round(2).to_string(index=False))
    figure(resid, checks[checks.check == "main"].set_index("grid"))


def figure(r, main):
    """Observed and fitted daily price by grid. Lines break where the sample has no days (the market suspension of
    26 Mar - 30 Apr 2026); days at the secondary cap (censored) are marked: there the fitted value is the price
    without the cap, so it may lie above the observed one. R² on the uncensored days."""
    fig, ax = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    for a, g in zip(ax, GRIDS):
        x = r[r.grid == g].set_index("date")
        full = x.reindex(pd.date_range(x.index.min(), x.index.max()))  # NaN on missing days: lines break
        a.plot(full.index, full.price, color=MUTED, lw=1, label="observed")
        a.plot(full.index, full.price_fitted, color=COLORS[g], lw=2, label="fitted (without the secondary cap)")
        c = x[x.censored.astype(bool)]
        a.plot(c.index, c.price, "o", ms=4, mfc="none", mec=INK, mew=0.8, label="day at the secondary cap")
        m = main.loc[g]
        lab = "no threshold" if pd.isna(m.pct) else f"threshold p{m.pct:.0f}"
        u = x[~x.censored.astype(bool)]
        r2 = 1 - (u.u_price ** 2).sum() / ((u.price - u.price.mean()) ** 2).sum()
        a.set_title(f"{g}: base {int(m.base)} °C, {m.beta:.2f} PHP/kWh per CDD, {lab}; {len(c)} capped days; "
                    f"R² {r2:.2f} on the other days", color=INK, loc="left", fontsize=10)
        a.set_ylabel("PHP/kWh", color=MUTED)
        a.grid(color=GRIDC, lw=0.6)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        a.tick_params(colors=MUTED)
    ax[0].legend(frameon=False, fontsize=9, ncol=3, loc="upper left")
    fig.suptitle("Price equation (v8 Eq. 5), main estimate: observed and fitted daily price, 17 Feb - 25 Nov 2026",
                 color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIG / "electricity_price_fit.png", dpi=150)


if __name__ == "__main__":
    main()
