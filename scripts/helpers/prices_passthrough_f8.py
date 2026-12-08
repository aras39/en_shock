"""Pass-through of import prices to domestic rice prices: Equation F8 of the framework paper (Section 4.4),
as estimated for SOAS's calibration of DEFINE-PH's rice import elasticity (request via Alper, Nov 2026).
See src/prices/passthrough.py for the equations.

Main specification (F8'): monthly log change of the rice CPI (PSA, 2018 = 100), Jan 1995 - Sep 2026, on
the log change of the rice import unit value in pesos (PSA CIF / net quantity x BSP PHP/USD), lags 0-6,
with separate coefficients before and after the Rice Tariffication Law (March 2019); RONI lags 1-12 with
the binomial profile (timing by profile estimation); the log change of the crude oil price in pesos (lags
0-2); the change in the share of the month under a mandated retail price ceiling; month-of-year
effects; an RTL intercept shift. Months with a flagged unit value are filled by log-linear interpolation.
Newey-West errors.

Second link (W): monthly log change of the unit value in dollars on the Viet Nam 5% export price (Pink
Sheet), lags 0-4, Mar 2019 - Sep 2026, month effects.

Checks: post-RTL sample alone; pre-RTL periods from Jul 2005 and from 2011; flagged unit values dropped;
landed cost with the tariff; prices relative to the all-items CPI; the food CPI; the DMI added; 0-3 and 0-9
import-price lags; no oil or price-ceiling controls; trade-policy dummies; India's 2023-24 ban period left
out; the sample ending before the 2025 import suspension; lagged rice inflation (ARDL long run); a wider
Newey-West bandwidth; the reduced form (world price in pesos straight into the rice CPI). For (W): Thai 5%, 0-6 lags, 2004-2026, flagged months dropped.

Run:  python scripts/helpers/prices_passthrough_f8.py
Also: the lag profile converted to quarters (quarterly.csv), and the world-to-CPI pass-through
beta-bar x chi-bar with Eq. (W) on the Thai 5% price, the price of the world rice shock (note 2.4).
Writes outputs/prices/f8_passthrough/: summary.txt, passthrough.csv, quarterly.csv, coefficients.csv, world_link.csv,
checks.csv, checks_world.csv, profile.csv, estimation_data.csv, figure_passthrough.png
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # the en_shock repository
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from prices import passthrough as P  # noqa: E402
from prices import world_rice as W  # noqa: E402

OUT = W.OUTPUTS / "prices" / "f8_passthrough"      # set again from --config in main()
MAIN = P.Spec()
WMAIN = P.WSpec()
POLICY = ("d_import_suspension", "d_spsic_restriction", "d_import_volume_cap", "d_grade_restriction")

CHECKS = [
    ("main: pooled 1995-2026, rice CPI, CIF unit value, lags 0-6", MAIN),
    ("post-RTL sample alone (Mar 2019 - Sep 2026)", replace(MAIN, start=P.RTL_START)),
    ("pooled from Jul 2005 (HS-era trade data from 2007, QR extension)", replace(MAIN, start="2005-07")),
    ("pooled from Jan 2011 (after the NFA contract years 2008-10)", replace(MAIN, start="2011-01")),
    ("flagged unit values dropped, not interpolated", replace(MAIN, uv_rule="drop")),
    ("landed cost with the tariff (post-RTL only)", replace(MAIN, pm="dl_pm_landed", start=P.RTL_START)),
    ("prices relative to the all-items CPI", replace(MAIN, dep="dl_rice_rel", pm="dl_pm_rel")),
    ("food CPI as the dependent variable (F8 as written)", replace(MAIN, dep="dl_food")),
    ("DMI added (own binomial profile)", replace(MAIN, dmi=True)),
    ("import-price lags 0-3", replace(MAIN, K_M=3)),
    ("import-price lags 0-9", replace(MAIN, K_M=9)),
    ("no oil or price-ceiling controls", replace(MAIN, oil_lags=-1, ceiling=False)),
    ("trade-policy dummies added (suspension, SPSIC, volume cap, grade)", replace(MAIN, extra=POLICY)),
    ("India's 2023-24 ban period left out (Aug 2023 - Jun 2024)", replace(MAIN, exclude=(("2023-08", "2024-06"),))),
    ("sample ends Aug 2025 (before the import suspension)", replace(MAIN, end="2025-08")),
    ("lagged rice inflation added (ARDL; long run = sum / (1 - rho))", replace(MAIN, extra=("dl_rice_l1",))),
    ("Newey-West bandwidth 12", replace(MAIN, bandwidth=12)),
]
REDUCED = ("reduced form: Viet Nam 5% in pesos -> rice CPI, lags 0-9, post-RTL",
           replace(MAIN, pm="dl_pw_viet_php", K_M=9, start=P.RTL_START))
WCHECKS = [
    ("main: Viet Nam 5%, lags 0-4, Mar 2019 - Sep 2026", WMAIN),
    ("Thai 5%", replace(WMAIN, pw="dl_pw_thai")),
    ("lags 0-6", replace(WMAIN, J=6)),
    ("Jan 2004 - Sep 2026 (Viet Nam 5% from Dec 2003)", replace(WMAIN, start="2004-02")),
    ("Jan 2004 - Feb 2019 (before the RTL)", replace(WMAIN, start="2004-02", end="2019-02")),
    ("flagged unit values dropped", replace(WMAIN, uv_rule="drop")),
]


def p_of(b, s):
    return W.p_value(b / s) if s > 0 else np.nan


def check_row(name, fit):
    r = dict(check=name, dep=fit.spec.dep, import_price=fit.spec.pm, lags=f"0-{fit.spec.K_M}", sample=fit.sample,
             n=fit.n, r2=fit.r2, theta_R=fit.theta_R)
    for reg in ("pre", "post"):
        if reg in P.regimes_of(fit):
            b, s = P.total(fit, reg)
            r.update({f"chi_{reg}": b, f"chi_{reg}_se": s, f"chi_{reg}_p": p_of(b, s),
                      f"chi_{reg}_lo90": b - 1.645 * s, f"chi_{reg}_hi90": b + 1.645 * s})
    if len(P.regimes_of(fit)) == 2:
        d, ds = fit.lincom({**{f"chi_post_{k}": 1.0 for k in range(fit.spec.K_M + 1)},
                            **{f"chi_pre_{k}": -1.0 for k in range(fit.spec.K_M + 1)}})
        r.update(post_minus_pre=d, post_minus_pre_p=p_of(d, ds))
    if "dl_rice_l1" in fit.params:
        rho = fit.params["dl_rice_l1"]
        r.update(rho=rho, chi_post_longrun=r["chi_post"] / (1 - rho),
                 chi_pre_longrun=r.get("chi_pre", np.nan) / (1 - rho))
    b, s, lag = P.roni_effect(fit)
    r.update(roni_B=b, roni_B_se=s, roni_B_p=p_of(b, s), roni_mean_lag_months=lag)
    if fit.spec.dmi:
        d, ds = fit.lincom({"dmi_profile": 1.0})
        r.update(dmi_B=d, dmi_B_p=p_of(d, ds), theta_D=fit.theta_D)
    return r


def world_row(name, fit):
    b, s = P.world_total(fit)
    return dict(check=name, world_price=fit.spec.pw, lags=f"0-{fit.spec.J}", sample=fit.sample, n=fit.n, r2=fit.r2,
                beta=b, beta_se=s, beta_p=p_of(b, s), beta_lo90=b - 1.645 * s, beta_hi90=b + 1.645 * s)


def figure(fit, wfit, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for reg, col in (("pre", "#9aa0a6"), ("post", "#1f5fbf")):
        t = P.passthrough(fit, reg)
        ax[0].plot(t.months_after, t.cumulative, "o-", color=col, label={"pre": "before the RTL (1995 - Feb 2019)",
                                                                         "post": "after the RTL (Mar 2019 - Sep 2026)"}[reg])
        ax[0].fill_between(t.months_after, t.cumulative_lo90, t.cumulative_hi90, color=col, alpha=0.18, lw=0)
    ax[0].axhline(0, color="k", lw=0.7)
    ax[0].set(xlabel="months after the import-price change", ylabel="cumulative pass-through (elasticity)",
              title="a  Import unit value (pesos) to rice CPI")
    ax[0].legend(frameon=False, fontsize=8)
    t = P.world_passthrough(wfit)
    ax[1].plot(t.months_after, t.cumulative, "o-", color="#c0571b")
    ax[1].fill_between(t.months_after, t.cumulative_lo90, t.cumulative_hi90, color="#c0571b", alpha=0.18, lw=0)
    ax[1].axhline(0, color="k", lw=0.7)
    ax[1].axhline(1, color="k", lw=0.5, ls=":")
    ax[1].set(xlabel="months after the world-price change", ylabel="cumulative elasticity",
              title="b  Viet Nam 5% (USD) to import unit value (USD)")
    from matplotlib.ticker import MaxNLocator
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
        a.xaxis.set_major_locator(MaxNLocator(integer=True))
    fig.text(0.01, 0.01, "Shaded: 90% intervals, Newey-West. Monthly, PSA/BSP/World Bank data.", fontsize=7, color="0.4")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None):
    global OUT
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", help="config file (default: config.yaml): paths of the inputs and outputs")
    a = ap.parse_args(argv)
    W.configure(a.config)
    OUT = W.OUTPUTS / "prices" / "f8_passthrough"
    OUT.mkdir(parents=True, exist_ok=True)
    frames = {r: P.frame(r) for r in ("interpolate", "drop")}
    fit = P.estimate(frames["interpolate"], MAIN)
    wfit = P.estimate_world(frames["interpolate"], WMAIN)

    pt = pd.concat([P.passthrough(fit, r) for r in P.regimes_of(fit)])
    pt.to_csv(OUT / "passthrough.csv", index=False)
    pd.DataFrame({"coef": fit.params, "se": fit.se, "p": [p_of(b, s) for b, s in zip(fit.params, fit.se)]}) \
        .rename_axis("term").to_csv(OUT / "coefficients.csv")
    fit.profile.to_csv(OUT / "profile.csv", index=False)
    wt = P.world_passthrough(wfit)
    wt.to_csv(OUT / "world_link.csv", index=False)
    qt = pd.concat([P.quarterly(fit, r) for r in P.regimes_of(fit)])
    qt.to_csv(OUT / "quarterly.csv", index=False)
    wthai = P.estimate_world(frames["interpolate"], replace(WMAIN, pw="dl_pw_thai"))

    rows = []
    for name, spec in CHECKS + [REDUCED]:
        f = fit if spec == MAIN else P.estimate(frames[spec.uv_rule], spec)
        rows.append(check_row(name, f))
    checks = pd.DataFrame(rows)
    checks.to_csv(OUT / "checks.csv", index=False)
    wrows = [world_row(name, wfit if ws == WMAIN else P.estimate_world(frames[ws.uv_rule], ws)) for name, ws in WCHECKS]
    wchecks = pd.DataFrame(wrows)
    wchecks.to_csv(OUT / "checks_world.csv", index=False)

    keep = ["cpi_rice", "cpi_food", "cpi_all", "unit_value_usd_per_t", "uv_flag", "php_per_usd", "ln_pm", "dl_rice",
            "dl_pm", "dl_pm_usd", "dl_pw_viet", "dl_oil_php", "dd_ceiling", "roni", "d_rtl", "tariff_applied_pct"]
    frames["interpolate"].loc["1994-01":"2026-10", keep].rename_axis("month").to_csv(OUT / "estimation_data.csv")
    figure(fit, wfit, OUT / "figure_passthrough.png")

    # summary
    pre, pre_s = P.total(fit, "pre")
    post, post_s = P.total(fit, "post")
    d = checks.iloc[0]
    beta, beta_s = P.world_total(wfit)
    comp = beta * post
    comp_s = np.sqrt((post * beta_s) ** 2 + (beta * post_s) ** 2)
    bth, bth_s = P.world_total(wthai)
    comp_th = bth * post
    comp_th_s = np.sqrt((post * bth_s) ** 2 + (bth * post_s) ** 2)      # the two equations estimated separately
    pd.DataFrame([dict(world_price="Viet Nam 5% (main)", beta_bar=beta, beta_bar_se=beta_s, chi_bar_post=post,
                       chi_bar_post_se=post_s, product=comp, product_se=comp_s),
                  dict(world_price="Thai 5% (price of the world rice shock)", beta_bar=bth, beta_bar_se=bth_s,
                       chi_bar_post=post, chi_bar_post_se=post_s, product=comp_th, product_se=comp_th_s)]) \
        .assign(product_lo90=lambda t: t["product"] - 1.645 * t.product_se,
                product_hi90=lambda t: t["product"] + 1.645 * t.product_se) \
        .to_csv(OUT / "world_to_cpi.csv", index=False)
    rb, rs, rlag = P.roni_effect(fit)
    red = checks.iloc[-1]
    L = [
        "F8 pass-through of import prices to domestic rice prices (framework paper Eq. 8; src/prices/passthrough.py)",
        f"Main: {fit.sample}, n = {fit.n}, R2 = {fit.r2:.3f}; import-price lags 0-{MAIN.K_M}; Newey-West errors.",
        "",
        "Pass-through chi-bar (sum of chi_k): % change in the rice CPI from a sustained 1% rise in the import unit value",
        f"  before the RTL (to Feb 2019): {pre:.3f} (s.e. {pre_s:.3f}, p = {p_of(pre, pre_s):.3f}; 90%: {pre - 1.645 * pre_s:.3f} to {pre + 1.645 * pre_s:.3f})",
        f"  after the RTL (from Mar 2019): {post:.3f} (s.e. {post_s:.3f}, p = {p_of(post, post_s):.3f}; 90%: {post - 1.645 * post_s:.3f} to {post + 1.645 * post_s:.3f})",
        f"  difference after - before: {d.post_minus_pre:.3f} (p = {d.post_minus_pre_p:.3f})",
        "",
        "Cumulative pass-through by month (after the RTL):",
    ]
    for _, r in P.passthrough(fit, "post").iterrows():
        L.append(f"  {int(r.months_after)} months: {r.cumulative:.3f} (90%: {r.cumulative_lo90:.3f} to {r.cumulative_hi90:.3f})")
    L += ["", "Converted to quarters (after the RTL; sustained 1% rise from the first month of quarter 0): cumulative "
          "pass-through and quarterly lag coefficient"]
    for _, r in qt[qt.regime == "post"].iterrows():
        L.append(f"  quarter {int(r.quarter_after)}: cumulative {r.cumulative:.3f} (90%: {r.cumulative_lo90:.3f} to "
                 f"{r.cumulative_hi90:.3f}); coefficient {r.quarterly_coef:.3f} (s.e. {r.quarterly_coef_se:.3f})")
    L += ["", "Cumulative pass-through by month (before the RTL):"]
    for _, r in P.passthrough(fit, "pre").iterrows():
        L.append(f"  {int(r.months_after)} months: {r.cumulative:.3f} (90%: {r.cumulative_lo90:.3f} to {r.cumulative_hi90:.3f})")
    L += [
        "",
        f"RONI (domestic channel, holding the import price): B^R = {rb:.4f} (s.e. {rs:.4f}, p = {p_of(rb, rs):.3f}); "
        f"theta^R = {fit.theta_R} (mean lag {rlag:.1f} months{', grid edge' if fit.on_grid_edge else ''}).",
        f"  Each month of RONI at +1 raises the rice CPI by {100 * (np.exp(rb) - 1):.2f}% over the following 12 months.",
        "",
        f"World link (W): Viet Nam 5% (USD) -> import unit value (USD), {wfit.sample}, n = {wfit.n}:",
        f"  beta-bar = {beta:.3f} (s.e. {beta_s:.3f}; 90%: {beta - 1.645 * beta_s:.3f} to {beta + 1.645 * beta_s:.3f})",
        f"World price (USD) -> rice CPI after the RTL: beta-bar x chi-bar = {comp:.3f} (s.e. {comp_s:.3f}, delta method)",
        f"  with Eq. (W) on the Thai 5% price (the price of the world rice shock): beta-bar = {bth:.3f} (s.e. {bth_s:.3f}); "
        f"beta-bar x chi-bar = {comp_th:.3f} (s.e. {comp_th_s:.3f}; 90%: {comp_th - 1.645 * comp_th_s:.3f} to "
        f"{comp_th + 1.645 * comp_th_s:.3f})",
        f"  reduced-form check (Viet Nam 5% in pesos straight into the rice CPI, lags 0-9): {red.chi_post:.3f} "
        f"(s.e. {red.chi_post_se:.3f})",
        "",
        "Checks (pass-through before / after the RTL):",
    ]
    for _, r in checks.iterrows():
        pre_txt = f"{r.chi_pre:.3f}" if pd.notna(r.get("chi_pre")) else "  -  "
        lr = f"; long run {r.chi_post_longrun:.3f}" if pd.notna(r.get("chi_post_longrun")) else ""
        L.append(f"  {r.check}: {pre_txt} / {r.chi_post:.3f} (p {r.chi_post_p:.3f}{lr}), n = {r.n}")
    L += ["", "World-link checks (beta-bar):"]
    for _, r in wchecks.iterrows():
        L.append(f"  {r.check}: {r.beta:.3f} (s.e. {r.beta_se:.3f}), {r['sample']}, n = {r.n}")
    (OUT / "summary.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
