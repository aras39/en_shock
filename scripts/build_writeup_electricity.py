"""Build the Word write-up of the electricity results, the supplementary report for the electricity shock:
outputs/writeup/electricity_results.docx. Separate from the agricultural write-up (scripts/build_writeup.py),
which has been delivered; the formatting helpers are shared with it.

A living document: the text is written here, every number and figure is read from the results tables in
outputs/, so re-running this script after an update refreshes it. Sections still to be written are marked as
such and filled in as each step of the pipeline is done.

Run:  uv run -q --no-project --python 3.12 --with pandas,numpy,matplotlib,python-docx python \
          scripts/build_writeup_electricity.py
"""
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_writeup import MUTED, bullets, figure, para, setup, table  # noqa: E402

TAB, FIG = ROOT / "outputs/tables", ROOT / "outputs/figures"
PROC = ROOT / "data/processed"
OUT = ROOT / "outputs/writeup/electricity_results.docx"
GRIDS = ["Luzon", "Visayas", "Mindanao"]


def pending(doc, what):
    para(doc, f"To be written: {what}", italic=True, color=MUTED)


# ---------------------------------------------------------------- numbers from outputs
def inputs_checks(layout="racc"):
    """Checks of the CDD files used (Alper's racc files of 30 Dec 2026), by check number
    (outputs/tables/electricity_inputs_check_<layout>.csv)."""
    c = pd.read_csv(TAB / f"electricity_inputs_check_{layout}.csv")
    c["no"] = c.check.str.split(" ").str[0].astype(int)
    names = {1: "Structure: rows, dates, draws, missing values", 2: "Population weights by grid",
             3: "Observed CDD consistent with temperatures", 4: "Simulated day = historical day + shift",
             5: "Same historical days in scenario and neutral runs", 6: "Neutral run identical across paths",
             7: "No effect outside the episode and its lags", 8: "Forecast path = Alper's corrected path (onset 2026Q2)",
             9: "Our 2026 CDD reproduces Van's method", 10: "Bootstrap draws paired with the main draws"}
    t = c.groupby("no").ok.agg(["sum", "size"]).reset_index()
    t["Check"] = t.no.map(names)
    t["Passed"] = t["sum"].astype(int).astype(str) + " of " + t["size"].astype(str)
    return t[["no", "Check", "Passed"]].rename(columns={"no": "No."}), int(c.ok.sum()), len(c)


def boot_range(path="forecast", month="2027-01", grid="Luzon", layout="racc"):
    """10th-90th percentile of the monthly CDD24 effect, main vs bootstrap draws."""
    e = pd.read_csv(TAB / f"electricity_inputs_effects_{layout}.csv")
    e = e[(e.month == month) & (e.grid == grid)].set_index("path")
    return e.loc[path, ["dCDD24_q10", "dCDD24_q90"]].tolist(), e.loc[f"{path} boot", ["dCDD24_q10", "dCDD24_q90"]].tolist()


def panel_monthly():
    p = pd.read_csv(PROC / "electricity_panel_daily.csv", parse_dates=["date"])
    m = p.assign(Month=p.date.dt.strftime("%b %Y")).groupby(["Month", "grid"], sort=False).agg(
        days=("date", "size"), price=("price", "mean"), demand=("demand_mwh", "mean"), cdd=("CDD24", "mean"),
        oc=("n_at_offer_cap", "sum")).reset_index()
    m["order"] = m.grid.map({g: i for i, g in enumerate(GRIDS)})
    m = m.sort_values(["order"], kind="stable").drop(columns="order")
    m["demand"] = m.demand / 1000
    m["oc"] = m.oc.astype(int).astype(str)
    m["days"] = m.days.astype(str)
    return p, m.rename(columns={"grid": "Grid", "days": "Days", "price": "Price (PHP/kWh)",
                                "demand": "Demand (GWh/day)", "cdd": "CDD24", "oc": "Intervals at offer cap"})


def _the(g):
    return f"the {g}" if g == "Visayas" else g


def above(beta, delta, unit="PHP/kWh"):
    """Words for the slope above a threshold."""
    tot = beta + delta
    if abs(tot) < 1e-9:
        return "flat above it"
    return f"{tot:.2f} {unit} per CDD above it"


def demand_choice():
    """Eq. 7, chosen specification by grid (rule b; outputs/tables/electricity_demand_choice.csv)."""
    c = pd.read_csv(TAB / "electricity_demand_choice.csv")
    u = c[c.used].set_index("grid").loc[GRIDS]
    t = pd.DataFrame({
        "Grid": u.index, "Base (°C)": u.base.astype(str).values, "Demand per CDD (%)": 100 * u.eta.values,
        "SE": 100 * u.se_eta.values, "Threshold": ["none" if pd.isna(x) else f"p{x:.0f}" for x in u.pct],
        "Change above (%)": 100 * u.eta_hinge.values, "R²": u.r2.values})
    return t, u, c[c.rule == "v8"].set_index("grid").loc[GRIDS]


def price_choice():
    """Eq. 5 by OLS, price threshold by grid (rule b; outputs/tables/electricity_price_threshold_choice.csv)."""
    c = pd.read_csv(TAB / "electricity_price_threshold_choice.csv")
    u = c[c.used].set_index("grid").loc[GRIDS]
    v = c[c.rule == "v8"].set_index("grid").loc[GRIDS]
    t = pd.DataFrame({
        "Grid": u.index, "Base (°C)": u.base.astype(str).values, "Price per CDD (PHP/kWh)": u.beta.values,
        "SE": u.se_beta.values, "Best threshold": [f"p{x:.0f}" for x in v.pct],
        "Change above": v.delta.values, "SE ": v.se_delta.values, "AIC gain": v.aic_gain_vs_no_hinge.values,
        "Kept": ["yes" if pd.notna(x) else "no" for x in u.pct], "R²": u.r2.values})
    return t, u, v


def caps_by_cdd():
    """Share of days with at least one interval at the offer cap, by CDD quartile (at each grid's base)."""
    q = pd.read_csv(TAB / "electricity_price_caps_by_cdd.csv")
    w = q.pivot(index="grid", columns="cdd_quartile", values="share_days_at_offer_cap").loc[GRIDS] * 100
    t = w.reset_index().rename(columns={"grid": "Grid", "Q1": "Coolest quarter of days", "Q2": "Second",
                                        "Q3": "Third", "Q4": "Hottest quarter of days"})
    return t, w


def price_checks():
    """Average effect of one more CDD on the daily price by check and grid (outputs/tables/electricity_price_checks
    .csv); the joint Visayas-Mindanao test."""
    c = pd.read_csv(TAB / "electricity_price_checks.csv")
    names = {"main": "Main estimate", "no threshold": "No threshold",
             "best threshold kept": "Best threshold kept (not kept by the AIC rule)",
             "three-day mean CDD": "Three-day mean CDD", "prices above p99 set to p99": "Prices above p99 set to p99",
             "prices above p99 dropped": "Prices above p99 dropped",
             "without filled-demand days": "Without the 4 days with filled demand",
             "censored: >= 1 capped interval (v8 as written)": "Censored days: at least one capped interval (v8)",
             "joint Visayas-Mindanao": "Visayas and Mindanao jointly (common response)",
             "offer-cap days censored (sensitivity)": "Sensitivity: offer-cap days censored (no offer cap)"}
    c["Check"] = c.check.map(names).fillna(c.check.str.replace("base ", "Base ").str.replace(" C", " °C"))
    c.loc[c.check.str.startswith("base"), "Check"] = "Base temperature " + c.base.astype(str) + " °C"
    w = c.pivot_table(index="Check", columns="grid", values="avg_effect", sort=False)[GRIDS]
    first = ["Main estimate"] + sorted(k for k in w.index if k.startswith("Base temperature"))
    last = [names["joint Visayas-Mindanao"], names["offer-cap days censored (sensitivity)"]]
    w = w.loc[first + [k for k in w.index if k not in first + last] + last]
    j = c[c.check == "joint Visayas-Mindanao"].iloc[0]
    import re
    m = re.search(r"difference ([+-][\d.]+) \(se ([\d.]+), p = ([\d.]+)\)", j.note)
    jt = {"common": j.beta, "diff": float(m.group(1)), "se": float(m.group(2)), "p": float(m.group(3))}
    return w.reset_index(), w.loc["Main estimate"], jt


def cdd_effects():
    """Forecast El Niño effect on CDD24 by quarter, Luzon, for the three Stage 1 models."""
    out = {}
    for lay, name in (("racc", "racc"), ("roni", "RONI"), ("roni_dmi", "RONI + DMI")):
        e = pd.read_csv(TAB / f"electricity_inputs_effects_{lay}.csv")
        e = e[(e.path == "forecast") & (e.grid == "Luzon")].copy()
        e["q"] = pd.PeriodIndex(e.month, freq="M").asfreq("Q").astype(str)
        out[name] = e.groupby("q").dCDD24_mean.mean()
    return pd.DataFrame(out).loc["2026Q4":"2027Q4"]


def sensitivity_table():
    """National forecast shock, central value, for the central run and the sensitivities."""
    runs = {"Central (racc, secondary cap)": "", "Without the secondary cap": "_nocap",
            "Current temperature model (RONI)": "_roni", "Censored days as v8 (>= 1 capped interval)": "_censor1"}
    out = {}
    for name, sfx in runs.items():
        f = TAB / f"electricity_shocks_quarterly{sfx}.csv"
        if f.exists():
            d = pd.read_csv(f)
            out[name] = d[(d.path == "forecast") & (d.grid == "National")].set_index("quarter").central * 100
    t = pd.DataFrame(out)
    t = t[(t.abs() >= 0.05).any(axis=1)] + 0.0
    return t.reset_index().rename(columns={"quarter": "Quarter"})


def shock_tables():
    """Forecast table by grid; national shock by path and quarter of the path; the forecast's national series by
    quarter; the largest share of days above the 2026 CDD range; the Sep-Nov 2026 price level by grid."""
    d = pd.read_csv(TAB / "electricity_shocks_quarterly.csv")
    f = d[(d.path == "forecast") & (d.central.abs() + d.p95.abs() > 1e-9)].copy()
    pc = lambda x: f"{100 * x + 0.0:.1f}".replace("-0.0", "0.0")  # noqa: E731
    f["v"] = f.apply(lambda r: f"{pc(r.central)} ({pc(r.p05)} to {pc(r.p95)})", axis=1)
    ft = f.pivot(index="quarter", columns="grid", values="v")[GRIDS + ["National"]].reset_index().rename(
        columns={"quarter": "Quarter"})
    n = d[(d.grid == "National") & (d.central.abs() > 1e-12)].copy()
    first = n.groupby("path").quarter.transform("min")
    n["k"] = (n.quarter.str[:4].astype(int) - first.str[:4].astype(int)) * 4 + n.quarter.str[-1].astype(int)
    n["label"] = n.k.map(lambda k: f"Q{(k - 1) % 4 + 1} of year {1 + (k - 1) // 4}")
    nt = (n.pivot_table(index=["k", "label"], columns="path", values="central") * 100).droplevel("k")
    nt = nt[["forecast", "1997-98", "2015-16", "2023-24", "unit"]].rename(columns={"forecast": "Forecast"})
    q = d[(d.path == "forecast") & (d.grid == "National")].set_index("quarter").central * 100
    c = pd.read_csv(TAB / "electricity_simulation_checks.csv")
    sc = c[[k for k in c.columns if k.startswith("share_days_above")]].max()
    p = pd.read_csv(PROC / "electricity_panel_daily.csv", parse_dates=["date"])
    lp = p[p.date.dt.month.isin([9, 10, 11])].groupby("grid").apply(
        lambda x: (x.price * x.demand_mwh).sum() / x.demand_mwh.sum())
    return ft, nt, q, sc, lp


def validation_2024():
    """March -> April 2024 comparison (outputs/tables/electricity_validation_2024*.csv), calendar months."""
    t = pd.read_csv(TAB / "electricity_validation_2024.csv")
    v = t[t.months == "billing"].set_index("grid").loc[GRIDS]
    vt = pd.DataFrame({
        "Grid": v.index, "Reported (PHP/kWh)": v.reported_change.values, "Reported (%)": v.reported_pct.values,
        "Predicted (PHP/kWh)": [f"{a:+.2f} ({b:+.2f} to {c:+.2f})" for a, b, c in
                                zip(v.predicted_change, v.predicted_p05, v.predicted_p95)],
        "Predicted (%)": v.predicted_pct.values, "Share explained": v.share_explained.values})
    sp = pd.read_csv(TAB / "electricity_validation_2024_spc.csv").set_index("grid")
    p = pd.read_csv(PROC / "electricity_panel_daily.csv")
    w = p.groupby("grid").demand_mwh.sum()
    w = w / w.sum()
    nat = {"pred": float((v.predicted_change * w).sum()), "obs": float((v.reported_change * w).sum())}
    return vt, v, sp, nat


def main():
    doc = Document()
    setup(doc)
    doc.sections[0].footer.paragraphs[0].runs[0].text = (
        "El Niño shock to the electricity price, Philippines: methodology v8 (29 December 2026), draft.")
    doc.add_paragraph("El Niño shock to the electricity price in the Philippines", style="Title")
    para(doc, "Results of the electricity channel and the shock for DEFINE-PH (draft)", size=12, color=MUTED)
    para(doc, f"Ginevra Ferraioli · {date.today():%d %B %Y}", size=9.5, color=MUTED)
    para(doc, "Draft in progress. The IEMOP market history requested through the BSP will not be available, so "
              "this version is estimated on the public IEMOP data, which cover about ten months of 2026. "
              "Section 3 explains what this changes relative to methodology v8.",
         italic=True, color=MUTED)

    doc.add_heading("Summary", level=1)
    pending(doc, "after the shocks are computed (step 4).")

    # ------------------------------------------------------------ 1 method
    doc.add_heading("1 Method", level=1)
    para(doc, "The method is Version 1 of the electricity note in methodology v8 (ENSO and IOD methodology for "
              "DEFINE-PH, version of 29 December 2026; Sections 3–4 and 6). The shock "
              "is the El Niño increase in the marginal generation price of DEFINE-PH (Eq. D168), delivered as one "
              "national quarterly series, since the model has no grids. The steps are:")
    bullets(doc, [
        ("Weather: ", "Stage 1 of the agricultural note gives the El Niño effect on monthly temperature by "
                      "region; the observed hourly temperatures of each historical block are shifted by it and "
                      "turned into daily cooling degree days (CDD) by grid with population weights (v8 Eqs. 1–3). "
                      "These are Alper's runs of Van's Stage 1 code (section 2.1)."),
        ("Price equation: ", "for each grid, the daily spot price is related to CDD, with a steeper or flatter "
                             "response above a threshold, and to calendar effects; days at the price caps are "
                             "treated as censored (v8 Eq. 5). With one year of public data, the year effects, "
                             "the reserve-margin interaction and the fuel prices of v8 cannot be estimated "
                             "(section 3.4)."),
        ("Simulation: ", "for each draw, daily prices are predicted under the El Niño path and under a neutral "
                         "path with the same residuals, the WESM caps are applied, and daily prices are "
                         "weighted into quarterly prices by demand (v8 Section 4.4)."),
        ("National shock: ", "the grid shocks are combined with each grid's share of national demand over the "
                             "latest three years (v8 Section 6). The central value is the mean across draws, "
                             "with a range."),
    ])
    para(doc, "As agreed with SOAS, the share of the price set at marginal cost (θ = 0.11) is theirs and is "
              "used here only as a check; the demand shock is not a model input; hydropower is not modelled.")

    # ------------------------------------------------------------ 2 data
    doc.add_heading("2 Data", level=1)
    doc.add_heading("2.1 Weather and cooling degree days", level=2)
    chk, ok, n = inputs_checks()
    (m10, m90), (b10, b90) = boot_range()
    ce = cdd_effects()
    oth = {lay: inputs_checks(lay)[1:] for lay in ("roni", "roni_dmi")}
    para(doc, f"The CDD by grid (v8 Eqs. 1–3) come from the Stage 1 runs made by Alper on 30 December 2026 with "
              f"Van's code (repository aras39/en_shock, branches electricity-cdd-2026-12-racc and "
              f"electricity-cdd-2026-12). The Stage 1 models are refitted with the global-temperature trend (v8 "
              f"Section 3.3), and the forecast path is the C3S forecast of December 2026 after the amplitude "
              f"correction (k = 0.78), starting at the El Niño onset in 2026Q2. Each path has 73 draws, each a "
              f"historical weather year, in a main and a paired bootstrap version. Before use, the files were "
              f"checked: {ok} of {n} checks pass for the central files (Table 1), and "
              f"{oth['roni'][0]} of {oth['roni'][1]} and {oth['roni_dmi'][0]} of {oth['roni_dmi'][1]} for the "
              f"two sensitivity versions.")
    table(doc, chk, [1.2, 10.5, 2.6],
          note="Table 1. Checks of the central CDD files (scripts/check_electricity_inputs.py --layout racc). Checks "
               "1, 4, 5 and 7 are run on each path and on the bootstrap files.")
    para(doc, f"For electricity, the central Stage 1 temperature model uses the positive RONI accumulated over the "
              f"12 months to each month (racc), as the labour heat models do since the January 2027 revision; the "
              f"current model, with the RONI of the month and of six months earlier, is the sensitivity (Alper, 31 "
              f"December 2026). On the strong El Niños since 1970, each left out of the fit, the racc model catches "
              f"about 96% of the observed warming, against about 77% for the current model (population weights); "
              f"across all 12 El Niños since 1986 it is slightly less accurate (mean absolute error 0.29 against "
              f"0.26 °C). The racc model gives a larger and longer effect on CDD: for Luzon, the El Niño effect on "
              f"daily CDD24 under the forecast is {ce.loc['2027Q1', 'racc']:.2f} in 2027Q1 and "
              f"{ce.loc['2027Q2', 'racc']:.2f} in 2027Q2, against {ce.loc['2027Q1', 'RONI']:.2f} and "
              f"{ce.loc['2027Q2', 'RONI']:.2f} with the current model, and it lasts until 12 months after the "
              f"last El Niño month. Unlike the current model, it gives no cooling in the onset months.")
    para(doc, f"The bootstrap files are used for the ranges. Each draw keeps its historical weather year but "
              f"uses its own Stage 1 fit, so the range includes the uncertainty in the El Niño effect, not only "
              f"the weather: for Luzon in January 2027, the 10th–90th percentile range of the El Niño effect on "
              f"daily CDD24 goes from {m10:.2f}–{m90:.2f} to {b10:.2f}–{b90:.2f}.")
    para(doc, "The observed CDD of 2026, used to estimate the price equation, are computed from ERA5 hourly "
              "temperature with the same method and population weights as Van's observed series (the weights in "
              "Alper's files are identical); on November–December 2025 this reproduces his values to within "
              "0.0001. They do not depend on the Stage 1 model, so the new trend and the racc model leave them "
              "unchanged. September–December 2026 are preliminary ERA5T data, which ECMWF replaces with the final "
              "release after two to three months; the revisions are usually very small.")

    doc.add_heading("2.2 Market data", level=2)
    p, mo = panel_monthly()
    oc = p.groupby("grid").n_at_offer_cap.apply(lambda x: int((x > 0).sum()))
    para(doc, f"The public IEMOP files give five-minute prices (final load-weighted average price) and demand "
              f"by grid. They are combined into a daily price weighted by demand (v8 Eq. 4), so the busy hours "
              f"count for more. The public data cover {p.date.min():%d %B} to {p.date.max():%d %B %Y} "
              f"({p.date.nunique()} days; IEMOP keeps about ten months of files online). On {int(p[p.n_demand_filled > 0].date.nunique())} days "
              f"a few demand values are missing in the source and are filled by interpolation between the "
              f"neighbouring intervals. Table 2 gives the monthly means.")
    sus = p[p.market_suspended.astype(bool)]
    spread = sus.pivot(index="date", columns="grid", values="price")
    para(doc, f"From {sus.date.min():%d %B} to {sus.date.max():%d %B %Y} the ERC suspended the market in all three "
              f"grids, under the national energy emergency declared over fuel supply, and administered prices "
              f"applied; trading resumed on 1 May. In these {sus.date.nunique()} days the three grids have the "
              f"same price to within PHP {(spread.max(axis=1) - spread.min(axis=1)).max():.2f}/kWh and no interval "
              f"reaches the offer cap. As v8 asks (Section 4.2), they are dropped from the estimation, which "
              f"leaves {p.date.nunique() - sus.date.nunique()} days per grid; April 2026 is therefore not in the "
              f"estimation sample.")
    table(doc, mo, [2.2, 2.2, 1.4, 2.6, 2.8, 1.6, 2.8],
          note="Table 2. Public IEMOP months: means of the daily price, daily demand and CDD24 by grid, and the "
               "number of five-minute intervals at or above the offer cap (PHP 32/kWh).",
          fmt={"Price (PHP/kWh)": "{:.2f}", "Demand (GWh/day)": "{:.1f}", "CDD24": "{:.2f}"})
    figure(doc, FIG / "electricity_panel_daily.png", 15,
           "Figure 1. Daily price and CDD24 by grid, public IEMOP months.")
    para(doc, f"Prices in the Visayas and Mindanao were much higher than in Luzon in these months and reached "
              f"the offer cap in at least one five-minute interval on most days ({oc['Visayas']} and {oc['Mindanao']} of {p.date.nunique()} days, "
              f"against {oc['Luzon']} in Luzon). The public files do not show when the secondary price cap "
              f"was imposed, so the days treated as censored are set out with the price equation (section 3).")

    doc.add_heading("2.3 Other inputs", level=2)
    bullets(doc, [
        ("Reserve margin: ", "DOE dependable capacity and system peak by grid, 2003–2025 (v8 Eq. 6). For 2026 "
                             "the 2025 capacity is used until the DOE publishes 2026."),
        ("Fuel prices: ", "crude oil and coal (World Bank Pink Sheet), in pesos with the BSP monthly exchange "
                          "rate, to November 2026 (the November rate is provisional)."),
        ("Calendar: ", "public holidays 2013–2026; the WESM offer cap and secondary cap in force on each day."),
        ("Raw downloads: ", "kept outside the repository and listed with checksums in "
                            "data/electricity/raw_manifest.csv, so that a re-run can confirm it uses the same files."),
    ])

    # ------------------------------------------------------------ 3 price equation
    doc.add_heading("3 Price equation", level=1)
    para(doc, "The price equation is estimated in steps (v8 Sections 4.2–4.3): the demand equation chooses the "
              "base temperature of the CDD; with that base fixed, the price threshold is chosen; then the "
              "treatment of the price caps is decided and checks are run (section 3.3).")

    doc.add_heading("3.1 Demand equation and base temperature", level=2)
    dt, du, dv = demand_choice()
    nh = du.daic_no_hinge_same_base
    para(doc, "For each grid, the log of daily demand is regressed on CDD, a threshold term (the CDD above a "
              "chosen percentile) and calendar effects: calendar month and day type (weekday, Saturday, Sunday, "
              "holiday) (v8 Eq. 7). The month effects absorb the seasons, so the CDD effect comes from day-to-day "
              "changes in temperature within a month. Every base temperature from 22 to 26 °C and every "
              "threshold from the 10th to the 90th percentile (in steps of 5) is fitted, and the best fit (lowest "
              "AIC) is chosen. A threshold is kept only if it improves the AIC by at least 2 points over the "
              "equation without it, the usual rule for an extra parameter. Standard errors allow for serial "
              "correlation (Newey–West, 7 days).")
    table(doc, dt, [2.2, 1.8, 2.6, 1.3, 2.0, 2.6, 1.4],
          note="Table 3. Demand equation (v8 Eq. 7) by grid, chosen specification. Demand per CDD: % change in "
               "daily demand for one more CDD (one degree of daily mean temperature above the base). Change above: "
               "change in that effect above the threshold. Newey–West standard errors.",
          fmt={"Demand per CDD (%)": "{:.1f}", "SE": "{:.1f}", "Change above (%)": "{:.1f}", "R²": "{:.2f}"})
    bases = du.base.astype(int)
    by_base = {b: [g for g in GRIDS if bases[g] == b] for b in sorted(set(bases))}
    para(doc, f"Within a month, one more CDD raises daily demand by {dt['Demand per CDD (%)'].min():.1f}–"
              f"{dt['Demand per CDD (%)'].max():.1f}% (below any threshold). The chosen base temperatures are "
              + "; ".join(f"{b} °C in " + " and ".join(_the(g) for g in gs) for b, gs in by_base.items())
              + " (Figure 2, top). The fit is fairly flat in the base temperature where the profile in Figure 2 is "
              "flat, as v8 expects; the check with one degree more and less is in Table 6."
              + (" Where the base is 22 °C, the lowest tried, demand keeps rising with temperature even on the "
                 "coolest days; a lower base would give the same fit, since hardly any hour is cooler than 22 °C, so "
                 "the check one degree lower is not informative there." if 22 in by_base else ""))
    parts = []
    for g in GRIDS:
        if pd.notna(du.loc[g, "pct"]):
            e0, e1 = 100 * du.loc[g, "eta"], 100 * (du.loc[g, "eta"] + du.loc[g, "eta_hinge"])
            parts.append(f"In {_the(g)} demand {'flattens' if e1 < e0 else 'rises faster'} above the "
                         f"{du.loc[g, 'pct']:.0f}th percentile of CDD: the effect goes from {e0:.1f}% to {e1:.1f}% per "
                         f"CDD (without the threshold the AIC is {nh[g]:.0f} points higher)"
                         + (", as when most air conditioners already run at full load."
                            if e1 < e0 and du.loc[g, "pct"] >= 50 else "."))
        else:
            parts.append(f"In {g} a threshold does not improve the fit by 2 AIC points and is not kept"
                         + f" (the best, at the {dv.loc[g, 'pct']:.0f}th percentile, gains "
                           f"{dv.loc[g, 'daic_no_hinge_same_base'] - dv.loc[g, 'daic']:.1f}).")
    para(doc, " ".join(parts))
    figure(doc, FIG / "electricity_demand_fit.png", 15,
           "Figure 2. Demand equation. Top: fit (ΔAIC from the best) by base temperature, with the best "
           "threshold and without one. Bottom: log demand against CDD at the chosen base, both net of the "
           "calendar effects; large dots are means of 15 bins, the line is the chosen fit.")

    doc.add_heading("3.2 Price threshold", level=2)
    pt, pu, pv = price_choice()
    cq, cw = caps_by_cdd()
    para(doc, "With the base temperature fixed, the daily price (PHP/kWh, in levels, since prices can be negative) "
              "is regressed on CDD, the threshold term and the same calendar effects (v8 Eq. 5), for every "
              "threshold from the 10th to the 90th percentile, and the threshold is chosen by the same rule as "
              "for demand. Above the threshold the price may rise faster or slower, or stay flat, but it may not "
              "fall as CDD rise: a fit in which it would fall is replaced by the one with the price flat above "
              "the threshold, which has one parameter fewer. This step uses ordinary least squares; the "
              "treatment of the days at the caps follows in section 3.3.")
    table(doc, pt, [1.8, 1.4, 2.4, 1.1, 1.8, 1.6, 1.1, 1.4, 1.4, 1.1],
          note="Table 4. Price equation (v8 Eq. 5) by OLS, before censoring. Price per CDD: chosen specification. "
               "Best threshold, change above and AIC gain: the best fit with a threshold, and how much it "
               "improves on the fit without one (kept if at least 2). Newey–West standard errors.",
          fmt={"Price per CDD (PHP/kWh)": "{:.2f}", "SE": "{:.2f}", "Change above": "{:+.2f}", "SE ": "{:.2f}",
               "AIC gain": "{:.1f}", "R²": "{:.2f}"})
    sh = []
    for g in GRIDS:
        if pd.isna(pu.loc[g, "pct"]):
            sh.append(f"In {g} the response is linear (no threshold kept).")
        elif pu.loc[g, "delta"] > 0:
            sh.append(f"In {g} the price rises faster above the {pu.loc[g, 'pct']:.0f}th percentile of CDD, "
                      f"by {pu.loc[g, 'beta'] + pu.loc[g, 'delta']:.2f} PHP/kWh per CDD, as v8 expects when demand approaches the "
                      f"available capacity and the most expensive plants set the price.")
        else:
            tot = pu.loc[g, "beta"] + pu.loc[g, "delta"]
            sh.append(f"In {_the(g)} the price is "
                      + ("flat" if abs(tot) < 1e-9 else f"rises by only {tot:.2f} PHP/kWh per CDD")
                      + f" above the {pu.loc[g, 'pct']:.0f}th percentile of CDD.")
    para(doc, f"Below any threshold, one more CDD raises the daily price by PHP {pu.beta.min():.2f}–"
              f"{pu.beta.max():.2f} per kWh. " + " ".join(sh) + f" A price that rises less on the hottest days "
              f"is the opposite of what a shortage of capacity would suggest, and it is most likely the effect of "
              f"the offer cap: the share of days with at least one interval at the cap "
              f"rises from {cw.loc['Visayas', 'Q1']:.0f}% on the coolest quarter of days to "
              f"{cw.loc['Visayas', 'Q4']:.0f}% on the hottest in the Visayas, and from "
              f"{cw.loc['Mindanao', 'Q1']:.0f}% to {cw.loc['Mindanao', 'Q4']:.0f}% in Mindanao (Table 5). OLS "
              f"treats the capped prices as if they were the price the market would have set, and so flattens "
              f"the response at the top, as v8 notes; whether to correct for this is discussed in section 3.3.")
    table(doc, cq, [2.2, 3.4, 2.0, 2.0, 3.4],
          note="Table 5. Share of days (%) with at least one five-minute interval at or above the offer cap, by "
               "quarter of the CDD distribution (each grid at its base temperature).",
          fmt={c: "{:.0f}" for c in ["Coolest quarter of days", "Second", "Third", "Hottest quarter of days"]})
    figure(doc, FIG / "electricity_price_threshold.png", 15,
           "Figure 3. Price threshold (OLS). Top: fit (ΔAIC from the best) by threshold percentile; dashed: "
           "without a threshold. Bottom: daily price against CDD, both net of the calendar effects; open circles "
           "are days with at least one interval at the offer cap; large dots are means of 15 bins, the line is "
           "the chosen fit.")

    doc.add_heading("3.3 Price caps, main estimate and checks", level=2)
    ck, cm, jt = price_checks()
    p_ = pd.read_csv(PROC / "electricity_panel_daily.csv", parse_dates=["date"])
    prox = p_[p_.spc_trigger_proxy]
    para(doc, f"The WESM has two caps. The offer cap (PHP 32/kWh) applies in every five-minute interval, at all "
              f"times. The secondary cap (PHP 7.423/kWh) is imposed only after the average price over 72 hours has "
              f"passed a trigger (PHP 12.413/kWh), and then holds every interval at that level. v8 treats as "
              f"censored the days on which the secondary cap applied: the price the market would have set is at "
              f"least the observed one, the equation is estimated as a censored regression, and the cap is put "
              f"back in the simulation (v8 Sections 4.2 and 4.4).")
    est = p_[~p_.market_suspended.astype(bool)]
    ns = est.groupby("grid").agg(days=("spc_run_max", lambda x: int((x >= 4).sum())),
                                 days1=("n_at_spc", lambda x: int((x > 0).sum())), iv=("n_at_spc", "sum"),
                                 n=("date", "size"))
    para(doc, f"In 2026 the secondary cap was applied: according to IEMOP, in the June 2026 billing month it was in "
              f"force in 11.10% of the trading intervals in Luzon, 14.75% in the Visayas and 15.55% in Mindanao, and "
              f"in about 3% in July. Until the July billing month the trigger was the system-wide 72-hour average; "
              f"by the ERC order of 10 September 2026, retroactive to the August billing month, each grid's own "
              f"average is used. In the five-minute prices, an interval held at the cap shows a regional price "
              f"1.5–2.6% above it (about PHP 7.56–7.59/kWh, the cap plus losses); "
              + ", ".join(f"{100 * ns.loc[g, 'iv'] / (288 * ns.loc[g, 'n']):.1f}%" for g in GRIDS)
              + " of the intervals in the three grids, most in June and, in Mindanao, in September. IEMOP does "
              f"not publish which intervals were capped, and a price can also pass through this narrow band by "
              f"chance. In the weeks when the cap could not be in force (17 February to 25 March 2026, with prices "
              f"far below the trigger), such chance passages last at most three intervals in a row, while the cap "
              f"holds prices at its level for long runs. A day is therefore treated as capped if it has a run of "
              f"at least four consecutive intervals at the cap: {ns.loc['Luzon', 'days']} days in Luzon, "
              f"{ns.loc['Visayas', 'days']} in the Visayas and {ns.loc['Mindanao', 'days']} in Mindanao, of "
              f"{ns.loc['Luzon', 'n']}. v8's rule, at least one interval, gives {ns.loc['Luzon', 'days1']}, "
              f"{ns.loc['Visayas', 'days1']} and {ns.loc['Mindanao', 'days1']} days and is reported as a check. As v8 "
              f"asks, the capped days are treated as censored: the price the market would have set is at least "
              f"the observed one, and the "
              f"equation is estimated as a censored regression, with the threshold chosen again in it; the cap "
              f"is put back in the simulation. The offer-cap days are not censored: the offer cap is permanent and "
              f"will apply in any El Niño, so the clipped prices are the prices DEFINE-PH should see, and since no "
              f"daily price reaches PHP 32/kWh the simulation could not put the cap back if it were removed in the "
              f"estimation. Treating also the days with at least one hour at the offer cap as censored gives the "
              f"price without either cap, reported as a sensitivity (Table 6, last row).")
    mn = pd.read_csv(TAB / "electricity_price_checks.csv").query("check == 'main'").set_index("grid")

    def _g(g, php=False):  # shape of the censored main estimate (Table 6, first row)
        lead = f"{'PHP ' if php else ''}{cm[g]:.2f}{'/kWh' if php else ''} in {_the(g)}"
        if pd.isna(mn.loc[g, "pct"]):
            return lead
        return (f"{lead} (on average over the days: PHP {mn.loc[g, 'beta']:.2f} per CDD up to the "
                f"{mn.loc[g, 'pct']:.0f}th percentile and {above(mn.loc[g, 'beta'], mn.loc[g, 'delta'], 'PHP')})")
    para(doc, f"The main estimate (Figure 4) gives, for one more CDD, a rise in the daily price of "
              f"{_g('Luzon', php=True)}, {_g('Visayas')} and {_g('Mindanao')}. The checks of v8 change little (Table 6). The three-day mean of CDD fits no better "
              f"and gives no consistent sign that heat waves raise the price more than single hot days. Estimated "
              f"together, the Visayas and Mindanao have a common response of PHP {jt['common']:.2f}/kWh; Mindanao's "
              f"is {jt['diff']:+.2f} higher (standard error {jt['se']:.2f}, p = {jt['p']:.2f}), so separate "
              f"equations are kept. Without either cap the response would be larger, by "
              f"{100 * (ck.iloc[-1]['Mindanao'] / cm['Mindanao'] - 1):.0f}% in Mindanao and "
              f"{100 * (ck.iloc[-1]['Visayas'] / cm['Visayas'] - 1):.0f}% in the Visayas: the cap limits how much "
              f"heat can raise the price.")
    table(doc, ck, [6.4, 2.4, 2.4, 2.4],
          note="Table 6. Average effect of one more CDD on the daily price (PHP/kWh) over the sample days, main "
               "estimate and checks (each with its threshold chosen again; base −1 °C only where the CDD files "
               "go that low).", fmt={g: "{:.2f}" for g in GRIDS})
    figure(doc, FIG / "electricity_price_fit.png", 15,
           "Figure 4. Observed and fitted daily price by grid, main estimate (estimation sample: the suspended "
           "days of 26 March to 30 April are left out, so the lines break there). Circles mark the days at the "
           "secondary cap, treated as censored: the fitted value is the price without the cap, so it may lie above "
           "the observed price on those days. R² is computed on the other days.")
    para(doc, "In the Visayas and Mindanao the price level rose sharply in May 2026 and stayed high (Figure 4). "
              "The month effects absorb this, so the CDD effect is not affected, but the shock is the rise in the "
              "price relative to its level, so the level assumed for December and January, which the public data "
              "do not cover, matters for the shock in those months (section 4). The daily residuals of the price "
              "and demand equations are saved for the simulation.")
    para(doc, "The DMI is not part of the price equation; it enters through the RONI + DMI variant of the CDD and "
              "is tested out of sample in the simulation (section 4).")

    doc.add_heading("3.4 Departures from methodology v8", level=2)
    para(doc, "Version 1 of v8 was designed for the IEMOP history from December 2013. On the public 2026 data, "
              "the following changes are needed. If the history becomes available, the full v8 specification is "
              "run with the same code.")
    bullets(doc, [
        ("One year of data: ", "no year effects, no reserve-margin interaction and no fuel prices (monthly fuel "
                               "prices cannot be told apart from the month effects within one year); the "
                               "five-minute dispatch indicator is the same on every day. In the simulation v8 "
                               "holds these at their latest values anyway, so the CDD effect is identified from "
                               "day-to-day changes in temperature within each month."),
        ("Mindanao on its own: ", "v8 estimates Mindanao with the Visayas because its market data start in "
                                  "2023; in 2026 all grids have the same days, so each grid has its own "
                                  "equation, and the joint version is a check."),
        ("Thresholds: ", "kept only if they improve the AIC by at least 2 points, in both the demand and the "
                         "price equation; above the price threshold the price may flatten but not fall."),
        ("Price level: ", "with one year, the month effects mix the season with the rise in prices from May "
                          "2026, and the public data have no days from December to mid-February; the "
                          "simulation therefore holds the level of September–November 2026 in every month "
                          "(section 4)."),
        ("Ranges: ", "the bootstrap over years of v8 is not possible with one year; seven-day blocks within each "
                     "month of 2026 are used (section 4)."),
        ("Onset quarters: ", "set to zero, as for labour productivity (section 4); not in the v8 electricity note."),
        ("Checks and validation: ", "the checks without the 2023–24 episode, with the same-year reserve margin "
                                    "and for the years before 2014, and the leave-one-episode-out validation, "
                                    "need more than one year and are not run. The validation compares the fit "
                                    "with the March–April 2024 price increases reported by IEMOP."),
    ])

    # ------------------------------------------------------------ 4 simulation
    doc.add_heading("4 Simulation and shocks by grid", level=1)
    ft, nt, qf, sc, lev = shock_tables()
    para(doc, "The shock is computed by simulation (v8 Section 4.4). For each of the 73 weather draws, the daily "
              "price and demand of each grid are predicted from the CDD of the El Niño path and of the neutral "
              "path, with the same residuals in both, so that the difference reflects only El Niño. The steps are:")
    bullets(doc, [
        ("Price level: ", "the calendar effects are held at their level of September–November 2026 in every "
                          "month (demand-weighted: Luzon PHP " + f"{lev['Luzon']:.2f}, Visayas {lev['Visayas']:.2f}, "
                          f"Mindanao {lev['Mindanao']:.2f}/kWh). With one year of data, the month effects mix the "
                          "season with the rise in prices from May 2026, which came from tight supply in the "
                          "Visayas and Mindanao (plant outages, the Mindanao earthquake), and the public data "
                          "have no days from December to mid-February; v8 also holds the year effects at their "
                          "latest values. The 2026 month pattern is a sensitivity."),
        ("Residuals: ", "every draw's weather comes from a year outside 2026, so each seven-day period is matched "
                        "to one of the five seven-day periods of 2026 that start within 15 days of the same "
                        "date and have the closest neutral CDD, drawn at random, and its price and demand "
                        "residuals are used for the three grids together (v8 Section 4.4). Where 2026 has too few "
                        "such periods (December to mid-February), the nearest periods by date are used. On days at "
                        "the secondary cap only a lower bound of the residual is known; the residual is drawn from "
                        "those of uncapped days of the same grid within 45 days of the date that exceed the bound, "
                        "or set to the bound if there are fewer than ten (v8 Section 4.4)."),
        ("Caps: ", "the offer cap (PHP 32/kWh) is applied to the daily price, and the secondary cap with the "
                   "rule that holds for 2027: when the mean price of a grid over the three previous days exceeds "
                   "PHP 12.413/kWh, its daily price is capped at PHP 7.423/kWh (each grid's own trigger, ERC order "
                   "of 10 September 2026; the three-day mean is the daily form of the 72-hour rule). The case "
                   "without the secondary cap is a sensitivity."),
        ("Quarters and shock: ", "daily prices are weighted by demand into quarterly prices (v8 Eq. 8), and the "
                                 "shock is the El Niño price over the neutral price, minus one (Eq. 9). As for "
                                 "labour productivity, the onset quarters (2026Q2–Q3 of the forecast, 1997Q2–Q3, "
                                 "2015Q2–Q3, 2023Q3 and 2001Q3 of the unit path) are set to zero: the slight "
                                 "cooling that Stage 1 gives there is not supported by the recent onsets."),
        ("Central value and range: ", "the central value is the mean over the draws with the equations "
                                      "estimated on all 2026 days. The range (5th–95th percentile) comes from "
                                      "the paired draws, in which each draw also uses its own Stage 1 refit "
                                      "(the bootstrap CDD files) and its own re-estimate of the price and demand "
                                      "equations on 2026 resampled in seven-day blocks within each month, with "
                                      "the base temperature and thresholds chosen again."),
    ])
    table(doc, ft, [2.0, 3.0, 3.0, 3.0, 3.0],
          note="Table 7. C3S forecast path (December 2026, corrected; onset 2026Q2): rise in the quarterly spot "
               "price by grid and national, central value (5th–95th percentile), %. Onset quarters are zero.")
    figure(doc, FIG / "electricity_shocks_forecast.png", 15,
           "Figure 5. C3S forecast path: quarterly shock by grid and national, central value with the 5th–95th "
           "percentile range.")
    qpk = qf.idxmax()
    pk = pd.read_csv(TAB / "electricity_shocks_quarterly.csv").query("path == 'forecast' and quarter == @qpk")
    pk = pk.set_index("grid").central * 100
    steep = [g for g in GRIDS if pd.notna(mn.loc[g, "pct"]) and mn.loc[g, "delta"] > 0]
    flatg = [g for g in GRIDS if pd.notna(mn.loc[g, "pct"]) and mn.loc[g, "delta"] < 0]
    para(doc, f"The national shock peaks in {qpk} at {qf[qpk]:.1f}% ("
              + ", ".join(f"{_the(g)} {pk[g]:.1f}%" for g in GRIDS) + ")"
              + (f"; it is largest where the price rises faster on the hottest days ("
                 + " and ".join(_the(g) for g in steep) + ")" if steep else "")
              + (f", and smaller where the price flattens above the threshold as the offer cap binds ("
                 + " and ".join(_the(g) for g in flatg) + ")" if flatg else "")
              + f". In the Visayas and Mindanao, where the price level is already close to the trigger of the "
              f"secondary cap, the cap holds the shock down most. With the accumulated RONI the shock comes early "
              f"in 2027 and lasts into 2028, as the heat of the El Niño builds up and stays after its peak. The past episodes replayed in today's conditions give peaks of "
              f"{nt['1997-98'].max():.1f}% (1997–98), {nt['2015-16'].max():.1f}% (2015–16) and "
              f"{nt['2023-24'].max():.1f}% (2023–24) (Table 8).")
    table(doc, nt.reset_index().rename(columns={"label": "Quarter of the path"}),
          [3.0, 2.2, 2.2, 2.2, 2.2, 2.2],
          note="Table 8. National shock by path, central value, %, by quarter of the path's calendar years (year 1 "
               "= the onset year; forecast: 2026). Onset quarters are zero and not shown.",
          fmt={c: "{:.1f}" for c in nt.columns})
    st = sensitivity_table()
    table(doc, st, [2.2, 3.3, 3.3, 3.3, 3.3],
          note="Table 9. C3S forecast path: national shock, central value, %, for the central run and the "
               "sensitivities (each changes one element).", fmt={c: "{:.1f}" for c in st.columns if c != "Quarter"})
    stx = st.set_index("Quarter")
    cen = stx["Central (racc, secondary cap)"]
    qcap = (stx["Without the secondary cap"] - cen).idxmax()
    para(doc, f"The secondary cap matters most in {qcap}, when the hottest days of the year come: without it the "
              f"national shock would be {stx.loc[qcap, 'Without the secondary cap']:.1f}% instead of "
              f"{cen[qcap]:.1f}%. The temperature model matters as much: with the current Stage 1 model the shock "
              f"in {qpk} is {stx.loc[qpk, 'Current temperature model (RONI)']:.1f}% instead of {cen[qpk]:.1f}%.")
    bc = pd.read_csv(TAB / "electricity_bootstrap_choices.csv")
    br = bc.groupby("grid").base.agg(["min", "max"])
    para(doc, f"Checks. Replacing the El Niño path by the neutral path gives a shock of exactly zero in every draw "
              f"and quarter. The share of simulated days with CDD above the 2026 maximum is at most "
              + ", ".join(f"{100 * sc[f'share_days_above_2026_max_{g}']:.1f}% in {_the(g)}" for g in GRIDS)
              + " (v8 asks to flag these days, since the price equation is then used outside its range). In the "
              "bootstrap, the base temperature ranges over "
              + ", ".join(f"{br.loc[g, 'min']}–{br.loc[g, 'max']} °C in {_the(g)}" if br.loc[g, 'min'] != br.loc[g, 'max']
                          else f"{br.loc[g, 'min']} °C in {_the(g)}" for g in GRIDS)
              + "; no replicate gives a price that falls with heat.")
    para(doc, "Market suspension. From 26 March to 30 April 2026 the market was suspended, with administered prices, "
              "after the fuel price surge linked to the crisis in the Middle East. These days are left out of the "
              "estimation, and no suspension is modelled in the shocks: it was a response to the fuel crisis, not "
              "to El Niño, and one event gives no rule for when it would happen again. If a strong El Niño "
              "coincided with a fuel price shock, the government could again suspend the market, as in 2026. "
              "Consumer prices would then rise less than the shock shows, but the cost would move to compensation "
              "payments to the generators.")
    doc.add_heading("5 National shock for DEFINE-PH", level=1)
    pending(doc, "the national series with demand weights, central value and range, and the delivery file.")
    doc.add_heading("6 Validation", level=1)
    vt, v, sp, nat = validation_2024()
    para(doc, "v8 (Section 7) tests Version 1 in two ways: by re-estimating the equations without each past El Niño "
              "and predicting it, and by comparing the predicted change in prices from March to April 2024 with "
              "the one reported by IEMOP. The first needs several years of market data and cannot be done on the "
              "public 2026 data. The second is done here. The past episodes of section 4 are replays in today's "
              "conditions and are not compared with the prices of their own time.")
    para(doc, "The 2026 price equation predicts the part of the March–April change that comes from the weather "
              "and the calendar: the observed CDD of March and April 2024 (April was very hot in Luzon) and the "
              "day types of 2024, with the month effects left out, since those of 2026 do not describe 2024. The "
              "rest of the observed change (outages, the market in 2024) is not predicted.")
    table(doc, vt, [2.2, 2.4, 2.4, 3.6, 2.6, 2.6],
          note="Table 10. March to April 2024: change in the average spot price reported by IEMOP and the part "
               "predicted from the weather and the calendar by the 2026 equation (billing months, 26th to 25th, as "
               "IEMOP reports them; 5th–95th percentile over the 73 bootstrap replicates). Calendar months give "
               "the same pattern.",
          fmt={"Reported (PHP/kWh)": "{:+.2f}", "Reported (%)": "{:+.0f}", "Predicted (%)": "{:+.0f}",
               "Share explained": "{:.1f}"})
    def _sh(g):
        x = v.loc[g, "share_explained"]
        return f"{x:.1f} times the observed rise" if x >= 1.15 else (
            f"about the observed rise ({x:.2f} times)" if x >= 0.85 else f"{100 * x:.0f}% of the observed rise")
    para(doc, "The equation predicts " + "; ".join(f"{_sh(g)} in {_the(g)}" for g in GRIDS)
              + f" (Table 10). With the grids' demand shares, the "
              f"predicted national change is {nat['pred']:.2f} PHP/kWh against {nat['obs']:.2f} observed, "
              f"{nat['pred'] / nat['obs']:.1f} times. Part of the Luzon gap comes from the market rules of 2024: "
              f"the secondary cap, then PHP 6.245/kWh with a trigger of PHP 9.0/kWh, applied in about a fifth of "
              f"the April trading intervals (19.68%, against 7.04% in March; IEMOP, 22 May 2024). Applying "
              f"the 2024 cap rule to the predicted daily prices lowers the April price in Luzon from PHP "
              f"{sp.loc['Luzon', 'predicted_apr_uncapped']:.2f} to {sp.loc['Luzon', 'predicted_apr_spc2024']:.2f}/kWh "
              f"(capped on {sp.loc['Luzon', 'april_days_capped']} of 30 days), against "
              f"{sp.loc['Luzon', 'reported_apr']:.2f} reported, so the cap explains part of the gap but not all; "
              f"the market suspension of 2024 started only on 1 May (ERC order of 30 April), after the April "
              f"billing month, so it does not affect this comparison. With the 2024 cap rule, the predicted April "
              f"price is PHP {sp.loc['Visayas', 'predicted_apr_spc2024']:.2f}/kWh in the Visayas and "
              f"{sp.loc['Mindanao', 'predicted_apr_spc2024']:.2f} in Mindanao, against "
              f"{sp.loc['Visayas', 'reported_apr']:.2f} and {sp.loc['Mindanao', 'reported_apr']:.2f} reported. In "
              f"Luzon, the steep rise of the 2026 price on the hottest days, estimated from one year, may overstate "
              f"the response in a month as hot as April 2024, at the top of the range of the 2026 data.")
    para(doc, "This is one month of one episode, under market rules that differ from today's, so it is a rough "
              "check rather than a validation. It suggests that the national shock may be on the high side, "
              "mainly through Luzon, which carries most of the national weight.")
    doc.add_heading("7 Open points", level=1)
    bullets(doc, [
        "The IEMOP history from December 2013 (requested through the BSP) is not available. With it, the year "
        "effects, the reserve-margin interaction and the leave-one-episode-out validation of v8 could be added.",
        "The public files do not mark the intervals with the secondary cap or the days of market suspension: the "
        "capped intervals are identified from the prices (section 3.3) and the suspension of 26 March to 30 April "
        "2026 from the ERC (section 2.2).",
        "Luzon: the predicted rise in the hot April of 2024 is well above the observed one (section 6); the steep "
        "response on the hottest days rests on one year of data.",
    ])
    para(doc, "Code and results: repository en_shock (src/electricity/, scripts/check_electricity_inputs.py, "
              "scripts/build_electricity_panel.py, scripts/estimate_electricity_demand.py, "
              "scripts/estimate_electricity_price.py, scripts/estimate_electricity_price_equation.py, "
              "scripts/simulate_electricity.py, scripts/validate_electricity_2024.py; tables in outputs/tables).", size=9, color=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
