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
def inputs_checks():
    """Van's CDD files: checks passed, by check number (outputs/tables/electricity_inputs_check.csv)."""
    c = pd.read_csv(TAB / "electricity_inputs_check.csv")
    c["no"] = c.check.str.split(" ").str[0].astype(int)
    names = {1: "Structure: rows, dates, draws, missing values", 2: "Population weights by grid",
             3: "Observed CDD consistent with temperatures", 4: "Simulated day = historical day + shift",
             5: "Same historical days in scenario and neutral runs", 6: "Neutral run identical across paths",
             7: "No effect before the episode or 7+ months after it", 8: "Forecast path = ours (from the onset)",
             9: "Our 2026 CDD reproduces Van's method", 10: "Bootstrap draws paired with the main draws"}
    t = c.groupby("no").ok.agg(["sum", "size"]).reset_index()
    t["Check"] = t.no.map(names)
    t["Passed"] = t["sum"].astype(int).astype(str) + " of " + t["size"].astype(str)
    return t[["no", "Check", "Passed"]].rename(columns={"no": "No."}), int(c.ok.sum()), len(c)


def boot_range(path="forecast", month="2027-01", grid="Luzon"):
    """10th-90th percentile of the monthly CDD24 effect, main vs bootstrap draws."""
    e = pd.read_csv(TAB / "electricity_inputs_effects.csv")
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


def main():
    doc = Document()
    setup(doc)
    doc.sections[0].footer.paragraphs[0].runs[0].text = (
        "El Niño shock to the electricity price, Philippines: methodology v5 (December 2026, draft).")
    doc.add_paragraph("El Niño shock to the electricity price in the Philippines", style="Title")
    para(doc, "Results of the electricity channel and the shock for DEFINE-PH (draft)", size=12, color=MUTED)
    para(doc, f"Ginevra Ferraioli · {date.today():%d %B %Y}", size=9.5, color=MUTED)
    para(doc, "Draft in progress. The IEMOP market history requested through the BSP will not be available, so "
              "this version is estimated on the public IEMOP data, which cover about ten months of 2026. "
              "Section 3 explains what this changes relative to methodology v5.",
         italic=True, color=MUTED)

    doc.add_heading("Summary", level=1)
    pending(doc, "after the shocks are computed (step 4).")

    # ------------------------------------------------------------ 1 method
    doc.add_heading("1 Method", level=1)
    para(doc, "The method is Version 1 of the electricity note in methodology v5 (Sections 3–4 and 6). The shock "
              "is the El Niño increase in the marginal generation price of DEFINE-PH (Eq. D168), delivered as one "
              "national quarterly series, since the model has no grids. The steps are:")
    bullets(doc, [
        ("Weather: ", "Stage 1 of the agricultural note gives the El Niño effect on monthly temperature by "
                      "region; the observed hourly temperatures of each historical block are shifted by it and "
                      "turned into daily cooling degree days (CDD) by grid with population weights (v5 Eqs. 1–3). "
                      "These are Van's files (section 2.1)."),
        ("Price equation: ", "for each grid, the daily spot price is related to CDD, with a response that "
                             "depends on the year's reserve margin, and to fuel prices and calendar effects; "
                             "days at the price caps are treated as censored (v5 Eqs. 5–6)."),
        ("Simulation: ", "for each draw, daily prices are predicted under the El Niño path and under a neutral "
                         "path with the same residuals, the WESM caps are applied, and daily prices are "
                         "weighted into quarterly prices by demand (v5 Section 4.4)."),
        ("National shock: ", "the grid shocks are combined with each grid's share of national demand over the "
                             "latest three years (v5 Section 6). The central value is the mean across draws, "
                             "with a range."),
    ])
    para(doc, "As agreed with SOAS, the share of the price set at marginal cost (θ = 0.11) is theirs and is "
              "used here only as a check; the demand shock is not a model input; hydropower is not modelled.")

    # ------------------------------------------------------------ 2 data
    doc.add_heading("2 Data", level=1)
    doc.add_heading("2.1 Weather and cooling degree days", level=2)
    chk, ok, n = inputs_checks()
    (m10, m90), (b10, b90) = boot_range()
    para(doc, f"Van's electricity files (dev_Van 0228614, 3 December 2026) give the daily CDD by grid observed "
              f"in 1950–2025 and simulated for each path, with 73 draws. The forecast path starts at the El "
              f"Niño onset in 2026Q2, with RONI set to zero before April 2026, as for agriculture. Before use, "
              f"the files were checked: {ok} of {n} checks pass (Table 1).")
    table(doc, chk, [1.2, 10.5, 2.6],
          note="Table 1. Checks of the CDD files (scripts/check_electricity_inputs.py). Checks 1, 4, 5 and 7 are "
               "run on each path and on the bootstrap files.")
    para(doc, f"The bootstrap files are used for the shocks. Each draw keeps its historical weather year but "
              f"uses its own Stage 1 fit, so the range includes the uncertainty in the El Niño effect, not only "
              f"the weather. The central values barely change, while the range widens: for Luzon in January "
              f"2027, the 10th–90th percentile range of the El Niño effect on daily CDD24 goes from "
              f"{m10:.2f}–{m90:.2f} to {b10:.2f}–{b90:.2f}.")
    para(doc, "For 2026, which Van's observed series does not cover, the CDD are computed from ERA5 hourly "
              "temperature with the same method and weights; on November–December 2025 this reproduces his "
              "values to within 0.0001.")

    doc.add_heading("2.2 Market data", level=2)
    p, mo = panel_monthly()
    oc = p.groupby("grid").n_at_offer_cap.apply(lambda x: int((x > 0).sum()))
    para(doc, f"The public IEMOP files give five-minute prices (final load-weighted average price) and demand "
              f"by grid. They are combined into a daily price weighted by demand (v5 Eq. 4), so the busy hours "
              f"count for more. The public data cover {p.date.min():%d %B} to {p.date.max():%d %B %Y} "
              f"({p.date.nunique()} days; IEMOP keeps about ten months of files online). In {int(p[p.n_demand_filled > 0].date.nunique())} days "
              f"a few demand values are missing in the source and are filled by interpolation between the "
              f"neighbouring intervals. Table 2 gives the monthly means.")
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
        ("Reserve margin: ", "DOE dependable capacity and system peak by grid, 2003–2025 (v5 Eq. 6). For 2026 "
                             "the 2025 capacity is used until the DOE publishes 2026."),
        ("Fuel prices: ", "crude oil and coal (World Bank Pink Sheet), in pesos with the BSP monthly exchange "
                          "rate, to November 2026 (the November rate is provisional)."),
        ("Calendar: ", "public holidays 2013–2026; the WESM offer cap and secondary cap in force on each day."),
        ("Raw downloads: ", "kept outside the repository and listed with checksums in "
                            "data/electricity/raw_manifest.csv, so that a re-run can confirm it uses the same files."),
    ])

    # ------------------------------------------------------------ to come
    doc.add_heading("3 Price equation", level=1)
    pending(doc, "estimates of v5 Eq. 5 by grid, the choice of base temperature and threshold, the censored days, "
                 "and the DMI test (kept only if it improves out-of-sample prediction).")
    doc.add_heading("4 Simulation and shocks by grid", level=1)
    pending(doc, "quarterly price shocks by grid for the 1997–98, 2015–16 and 2023–24 paths, the unit path and the "
                 "C3S forecast from the onset 2026Q2, with ranges.")
    doc.add_heading("5 National shock for DEFINE-PH", level=1)
    pending(doc, "the national series with demand weights, central value and range, and the delivery file.")
    doc.add_heading("6 Validation", level=1)
    pending(doc, "leave-one-episode-out tests on 2015–16 and 2023–24, and the comparison with the observed "
                 "March–April 2024 price increase (v5 Section 7).")
    doc.add_heading("7 Open points", level=1)
    bullets(doc, [
        "The IEMOP history from December 2013 (requested through the BSP) is not available. With it, the year "
        "effects, the reserve-margin interaction and the leave-one-episode-out validation of v5 could be added.",
        "The days on which the secondary price cap was imposed, and the days on which the ERC suspended the "
        "market, are not in the public files; censored days are therefore identified from the prices.",
        "If the El Niño effect on CDD turns out too weak, the fallback is a scenario based on April 2024, to be "
        "agreed.",
    ])
    para(doc, "Code and results: repository en_shock (src/electricity/, scripts/check_electricity_inputs.py, "
              "scripts/build_electricity_panel.py; tables in outputs/tables).", size=9, color=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
