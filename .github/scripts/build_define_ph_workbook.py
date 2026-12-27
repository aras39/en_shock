#!/usr/bin/env python3
"""One workbook with every El Nino shock for DEFINE-PH: food production, labour productivity and the world rice price.

  python build_define_ph_workbook.py AGRI_XLSX DELIVERY_DIR OUT_XLSX

AGRI_XLSX     the monthly agricultural workbook (outputs/forecast/<YYYY-MM>/ElNino_agricultural_shocks_*.xlsx)
DELIVERY_DIR  outputs/delivery of the labour and world rice run of the same forecast month (labour_shocks_*,
              labour_shocks_analog_*, world_rice_shocks_*)

The food sheets are those of the agricultural workbook, renamed; the labour and rice price sheets follow the same
layout (scenario, quarter, quarters from start, in El Nino path; one column per sector, or one row per case).
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

AGRI, DEL, OUT = sys.argv[1:4]
HEAD_FILL = PatternFill("solid", fgColor="FFF3F3F3")
BOLD = Font(bold=True)
PCT = "0.00%"

lab = pd.read_csv(f"{DEL}/labour_shocks_define_ph.csv")
labt = pd.read_csv(f"{DEL}/labour_shocks_episode_totals.csv")
ana = pd.read_csv(f"{DEL}/labour_shocks_analog_define_ph.csv")
anat = pd.read_csv(f"{DEL}/labour_shocks_analog_episode_totals.csv")
ric = pd.read_csv(f"{DEL}/world_rice_shocks_define_ph.csv")
rict = pd.read_csv(f"{DEL}/world_rice_shocks_episode_totals.csv")

fc = next(p for p in lab["path"].unique() if p.startswith("C3S forecast"))
m = re.search(r"\((\w+) (\d{4})\)", fc)
FC = f"C3S forecast, {m.group(1)} {m.group(2)}"
NAMES = {fc: FC, "1997-98": "1997–98 replayed", "2015-16": "2015–16 replayed", "2023-24": "2023–24 replayed",
         "unit RONI +1 (4 quarters from Q3)": "Unit path (RONI +1, 4 quarters from Q3)"}
for y in ("1997-98", "2015-16", "2023-24"):
    NAMES[f"observed {y} on the forecast path"] = f"Analogue: observed {y.replace('-', '–')} heat on the {FC[14:]} forecast path"
SECT = {"agriculture": "Agriculture", "electricity": "Electricity", "other": "Other sectors"}

wb = openpyxl.load_workbook(AGRI)
fc_agri = wb["Totals"]["A3"].value
if fc_agri != FC:
    raise SystemExit(f"the agricultural workbook is for {fc_agri!r}, the labour and rice files for {FC!r}")
REPLAY_NOTE = ("Replayed episodes and observed losses", "The replayed paths show what each past El Niño would "
    "cost under today's conditions, not what it cost at the time. Rice has become less sensitive to El Niño since "
    "2000, with wider irrigation, drought-tolerant varieties and early warning, and the model uses today's "
    "response. With the sensitivity of 1998, the model gives a loss of about 11% for irrigated palay in 1998, close "
    "to the El Niño-driven loss of about 14% in the data; with today's sensitivity, the same El Niño gives 5.7% of a "
    "year's rice production. Part of the observed fall in 1998 came from the typhoons of October 1998 and the La Niña "
    "rains that followed; typhoon and flood losses are covered by the catastrophe (CAT) shocks, so they are left out "
    "here to avoid counting them twice. Year-on-year changes in the production data (1998 against 1997) are also not "
    "the same measure as these shocks, which are losses against the production expected without El Niño.")
fn = wb["Notes"]
NOTE_ADD = {  # explanations appended to notes of the agriculture workbook (once)
    "Entry into DEFINE-PH": (" This mostly reflects losses moving between quarters, such as a corn harvest delayed by "
                             "the drought, not a gain from El Niño; over the episode the net effect is a loss."),
    "Net and gross effects": (" With the supply response on, the model produces the recovery itself, so the net shock "
                              "would count it twice."),
    "Rice and corn, timing sensitivity": (
        " The corn loss in 2028Q1 of the central shock, after the El Niño has ended, and the gain in 2027Q3 come from "
        "the lag structure of the direct model (a four-quarter lag of the climate index), which fits past corn losses "
        "best: a three-quarter lag and a growing-season window were tested and fit no better (mean absolute error 4.4 "
        "and 6.2 points, against 4.5). The two-stage path, which has no 2028Q1 loss, shows how far results depend on "
        "this timing."),
    "90% range": (" The lower ends of the range are statistical, not scenarios: in some draws the strong episodes are "
                  "left out, and for corn (net) some draws give recovery gains far larger than any observed (down to "
                  "a gain of more than 80% of a quarter-average in one quarter). Use the stress paths for stress runs."),
}
for r in fn.iter_rows(min_row=3):
    add = NOTE_ADD.get(r[0].value)
    if add and r[1].value and add.strip() not in r[1].value:
        r[1].value = r[1].value.rstrip() + add
if not any(r[0] == REPLAY_NOTE[0] for r in fn.iter_rows(min_row=3, values_only=True)):
    fn.append(list(REPLAY_NOTE))
    fn.cell(fn.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top")
    fn.cell(fn.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
for old, new in [("Totals", "Food totals"), ("Quarterly shocks", "Food quarterly shocks"),
                 ("Quarterly ranges", "Food quarterly ranges"), ("Stress paths", "Food stress paths"),
                 ("Sensitivity paths", "Food sensitivity paths"), ("Notes", "Food notes")]:
    wb[old].title = new


def sheet(title, heading, header, rows, pct_from, widths=None, freeze="C3"):
    ws = wb.create_sheet(title)
    ws.append([heading])
    ws["A1"].font = BOLD
    ws.append(header)
    for c in ws[2]:
        c.font, c.fill = BOLD, HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=3, min_col=pct_from):
        for c in row:
            if isinstance(c.value, (int, float)) and not isinstance(c.value, bool):
                c.number_format = PCT
    ws.column_dimensions["A"].width = 40
    for i, w in enumerate(widths or [], start=2):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    ws.freeze_panes = freeze
    return ws


def notes(title, heading, items):
    ws = wb.create_sheet(title)
    ws.append([heading])
    ws["A1"].font = BOLD
    ws.append(["Topic", "Note"])
    for c in ws[2]:
        c.font, c.fill = BOLD, HEAD_FILL
    for t, n in items:
        ws.append([t, n])
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 140
    for row in ws.iter_rows(min_row=3):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")


# ---------------------------------------------------------------- labour
L = lab.copy()   # the analogue replays are in the labour supplementary report (January 2027 revision)
L["scen"] = L["path"].map(NAMES)
order = [FC] + [NAMES[k] for k in NAMES if k.startswith("observed")] + \
        [NAMES[k] for k in ("1997-98", "2015-16", "2023-24", "unit RONI +1 (4 quarters from Q3)")]
L["o"] = L["scen"].map({s: i for i, s in enumerate(order)})
L = L.sort_values(["o", "step"])
sect = list(SECT)


def wide(col):
    rows = []
    for (s, q), g in L.groupby(["scen", "scenario_q"], sort=False):
        g = g.set_index("sector")
        r0 = g.iloc[0]
        rows.append([s, q, int(r0["step"]), "Yes" if r0["in_path"] else "No"] + [float(g.loc[x, col]) for x in sect])
    return rows


labour_cols = ["Scenario", "Quarter", "Quarters from start", "In El Niño path"] + [SECT[x] for x in sect]
sheet("Labour quarterly shocks", "Quarterly labour productivity shocks for DEFINE-PH (S, share of the quarter's "
      "labour productivity lost; central estimate and upper bound)", labour_cols, wide("S"), 5, [10, 12, 12, 14, 14, 14])
sheet("Labour lower bounds", "Lower bounds of the quarterly labour productivity shocks (S_lower: zero for "
      "agriculture, the 5th percentile for electricity and other sectors); SOAS run both bounds", labour_cols,
      wide("S_lower"), 5, [10, 12, 12, 14, 14, 14])
sheet("Labour stress paths", "Stress paths of the labour productivity shocks (S_stress): consistent quarterly paths "
      "whose total lies between the 92.5th and 97.5th percentiles of the totals", labour_cols, wide("S_stress"), 5,
      [10, 12, 12, 14, 14, 14])
rng = [[r.scen, r.scenario_q, int(r.step), SECT[r.sector], float(r.S), float(r.S_p05), float(r.S_p95)]
       for r in L.itertuples()]
sheet("Labour quarterly ranges", "Quarterly labour productivity shocks with their 90% range (S, S_p05, S_p95)",
      ["Scenario", "Quarter", "Quarters from start", "Sector", "Shock", "90% range, low", "90% range, high"],
      rng, 5, [10, 12, 14, 12, 14, 14], freeze="A3")

T = labt.copy()
T["scen"] = T["path"].map(NAMES)
T["o"] = T["scen"].map({s: i for i, s in enumerate(order)})
T = T.sort_values(["o", "sector"], key=lambda c: c.map({x: i for i, x in enumerate(sect)}) if c.name == "sector" else c)
tot = [[r.scen, SECT[r.sector], r.total_loss_pct_of_annual / 100, r.p05 / 100, r.p95 / 100,
        r.stress_total_pct_of_annual / 100, r.lower_bound / 100] for r in T.itertuples()]
sheet("Labour totals", "Total labour productivity loss over each scenario, % of a year's productivity (Σ S / 4)",
      ["Scenario", "Sector", "Total loss (upper bound)", "90% range, low", "90% range, high", "Stress path total",
       "Lower bound total"], tot, 3, [14, 14, 12, 12, 14, 14], freeze="A3")

# ---------------------------------------------------------------- world rice price
R = ric.copy()
R["scen"] = R["path"].map(NAMES)
R["o"] = R["scen"].map({s: i for i, s in enumerate(order)})
R = R.sort_values(["o", "case", "step"], ascending=[True, False, True])
rows = [[r.scen, r.case, r.scenario_q, int(r.step), "Yes" if r.in_path else "No", float(r.roni_path),
         "Yes" if r.ban else "No", float(r.S), float(r.S_p05), float(r.S_p95), float(r.S_stress)] for r in R.itertuples()]
ws = sheet("Rice price quarterly shocks", "Quarterly world rice price shocks for DEFINE-PH (S, relative change of the "
           "world rice import price from the neutral path), without and with an export ban",
           ["Scenario", "Case", "Quarter", "Quarters from start", "In El Niño path", "Quarterly RONI", "Export ban",
            "Shock", "90% range, low", "90% range, high", "Stress path"], rows, 8, [10, 10, 12, 12, 10, 10, 12, 12, 12, 12])
for row in ws.iter_rows(min_row=3, min_col=6, max_col=6):
    for c in row:
        c.number_format = "0.00"
RT = rict.copy()
RT["scen"] = RT["path"].map(NAMES)
RT["o"] = RT["scen"].map({s: i for i, s in enumerate(order)})
RT = RT.sort_values(["o", "case"], ascending=[True, False])
rows = [[r.scen, r.case, r.total_pct_of_annual / 100, r.p05 / 100, r.p95 / 100, r.stress_total_pct_of_annual / 100,
         int(r.ban_quarters), r.first_ban_quarter if isinstance(r.first_ban_quarter, str) else "",
         r.last_ban_quarter if isinstance(r.last_ban_quarter, str) else ""] for r in RT.itertuples()]
ws = sheet("Rice price totals", "Total world rice price shock over each scenario (Σ S / 4: extra cost of rice imports, "
           "% of one year's import bill at the neutral price, volumes unchanged)",
           ["Scenario", "Case", "Total", "90% range, low", "90% range, high", "Stress path total", "Ban quarters",
            "First ban quarter", "Last ban quarter"], rows, 3, [10, 12, 12, 12, 14, 10, 12, 12], freeze="A3")
for row in ws.iter_rows(min_row=3, min_col=7):
    for c in row:
        c.number_format = "0"

# ---------------------------------------------------------------- scenarios: add the analogues
sc = wb["Scenarios"]
for row in sc.iter_rows(min_row=3):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")

ag, el, ot = (T[(T["scen"] == FC) & (T["sector"] == s)].iloc[0] for s in sect)
# strong-episode check of the WBGT model (Van's repository, outputs/labour/strong_episodes_summary.csv)
_se = pd.read_csv(pathlib.Path(DEL).resolve().parents[1] / "outputs/labour/strong_episodes_summary.csv")
SE = _se[(_se["variable"] == "WBGTSUN_P50") & _se["episodes"].str.startswith("strong since 1970")].iloc[0]
ban = RT[(RT["scen"] == FC) & (RT["case"] == "ban")].iloc[0]
notes("Labour notes", "Notes on the El Niño labour productivity shocks for DEFINE-PH", [
    ("Method", "Hourly wet-bulb globe temperature (WBGT) from ERA5, shifted by the El Niño effect estimated with an "
     "EOF-CCA model of the Relative Oceanic Niño Index (RONI) at lags 0 and 6 months, with a trend that follows the "
     "smoothed global mean temperature (El Niño part removed), passed through the Hothaps "
     "work capacity functions and aggregated to regions, sectors and quarters with 2023 employment weights "
     "(labour note in methodology v5, Sections 9 to 12). National, quarterly, against the neutral path (RONI = 0), "
     "under today's climate."),
    ("Entry into DEFINE-PH", "S is the share of the quarter's labour productivity lost, 1 minus capacity (El Niño) "
     "over capacity (neutral); positive is a loss. DEFINE-PH applies it as λ = λ_N (1 − S) in Eqs. D101 (agriculture), "
     "D162 (electricity) and D218 (other sectors), in its own quarter only."),
    ("Sectors", "Agriculture (outdoor, heavy work), electricity (indoor, moderate) and other sectors (construction, "
     "industry and services, with the outdoor and air-conditioned shares of Table 2a), with national employment "
     "shares for 2023."),
    ("Upper and lower bounds", "S is the full productivity loss and the upper bound on the extra labour cost. The "
     "lower bound ('Labour lower bounds' sheet) is zero for agriculture, where the heat effect on farm work may "
     "already be in the food production shock, and the 5th percentile of the range for electricity and other "
     "sectors, where heat enters DEFINE-PH only through this shock, so a zero lower bound would leave it out "
     "altogether. SOAS run both bounds. In the 'Labour lower bounds' sheet, electricity and the other sectors are also "
     "zero in the quarters set to zero (the onset quarters of the forecast) and outside the El Niño path. The food "
     "production and rice price shocks have no separate lower bound: they come with their 90% range and stress paths."),
    ("Onset quarters", "For the C3S forecast, 2026Q2 and 2026Q3 are set to zero in the central shock, the range and "
     "the stress path: the model's cooling in the months of an onset is not supported by the recent onsets or by "
     "the observed July to September 2026. For the same reason, the onset-quarter gains of the replayed episodes "
     "and the unit path are also set to zero (1997Q2-Q3, 2015Q2-Q3, 2023Q3 and 2001Q3)."),
    ("90% range and stress path", "The range is the 5th to 95th percentile of the draws: 73 historical weather years, "
     "each with its own refit of the WBGT models, and for the C3S forecast each with each of the 100 C3S members' "
     "paths (7,300 draws). The stress path is the mean path of the draws whose total lies between the 92.5th and "
     "97.5th percentiles. For January to March 2027, members whose RONI is above the median path's take the median "
     "path's response, since the model's smaller loss at higher RONI in those months is not supported by the data."),
    ("Results, C3S forecast", f"Total loss, % of a year's productivity: agriculture {ag.total_loss_pct_of_annual:.2f}% "
     f"(90% range {ag.p05:.2f} to {ag.p95:.2f}, stress path {ag.stress_total_pct_of_annual:.2f}%), electricity "
     f"{el.total_loss_pct_of_annual:.2f}% ({el.p05:.2f} to {el.p95:.2f}, stress {el.stress_total_pct_of_annual:.2f}%), "
     f"other sectors {ot.total_loss_pct_of_annual:.2f}% ({ot.p05:.2f} to {ot.p95:.2f}, stress "
     f"{ot.stress_total_pct_of_annual:.2f}%)."),
    ("Strong El Niños", f"The WBGT model captures the average El Niño but underpredicts the strong ones: over "
     f"the five strong El Niños since 1970 (RONI peak of 2 or more: 1972–73, 1982–83, 1991–92, 1997–98, 2015–16) "
     f"the observed heat (outdoor WBGT, national) rose {SE.observed_degC:.2f} °C above that year's neutral weather "
     f"against {SE.predicted_degC:.2f} °C predicted by the model estimated without the episode. Tests of a stronger "
     "response after 2000, of a response that grows faster than RONI and of a model without the same-month RONI did "
     "not support a change to the model. For stress runs, use the 1998-type and worst-case paths ('Worst case' "
     "sheets), which apply the observed heat of the El Niño months of 1997–98 to the forecast path, scaled to the "
     "forecast El Niño. The observed weather of 1997–98 and of 2015–16 applied in full to the forecast path, which "
     "also carries weather that was not El Niño, is in the labour supplementary report."),
    ("Caveats", "The Hothaps functions allow no adaptation (shifting work to cooler hours, longer breaks), one reason S "
     "is an upper end. The outdoor shares of the services groups (Table 2a) are documented assumptions. The air-conditioned "
     "shares are calibrated to the 2025 Jobs and Skills Survey (PSA and ADB; Jandoc et al. 2026, Table 14: 35.7% of "
     "workers have access to air conditioning at work): the central case is half of the calibrated share, the high "
     "case all of it (sensitivity cases in the labour outputs). The forecast RONI peak is above "
     "any value since 1950, so the model extrapolates."),
])
notes("Rice price notes", "Notes on the El Niño world rice price shock for DEFINE-PH", [
    ("Method", "The real export price of Thai 5% broken rice (deflated by the Manufactures Unit Value index, "
     "1960Q1 to 2025Q4) regressed on lagged RONI, urea and oil prices, an export ban indicator, quarter effects and "
     "a trend (price note in methodology v5, Section 2)."),
    ("Entry into DEFINE-PH", "S is the relative change of the world rice price from the neutral path (0.219 = 21.9%). "
     "It raises the food import bill (Eq. D99) and lowers the importers' margin (Eq. D224), applied to rice imports "
     "only. The pass-through to domestic rice prices (Eq. F8) is not part of this shock."),
    ("No ban case", "S = 0 in every quarter: the effect of RONI on the world price is not significant (-3.0% per unit, "
     "p = 0.25) and its sign depends on the timing, so it is set to zero."),
    ("Ban case", f"A separate stress scenario: an export ban by India, or by several large exporters at once, in the "
     f"quarters of the path with RONI of 0.5 or more ({FC}: {int(ban.ban_quarters)} quarters, "
     f"{ban.first_ban_quarter} to {ban.last_ban_quarter}). For the forecast, the ban starts in the first quarter after "
     "the forecast issue, since no export ban by the main exporters was in force when it was issued, so no ban falls in "
     "quarters already past. The price is 21.9% above the neutral path in each ban "
     "quarter (90% range 2.6% to 39.9%). Bans are no more frequent in El Niño quarters, so it can be run alone or "
     "with the El Niño scenarios of the other channels, as in 2023."),
    ("90% range and stress path", "1,000 moving-block bootstrap draws (blocks of 5 years) of the price equation. The "
     "stress path is the mean path of the draws whose total lies between the 92.5th and 97.5th percentiles."),
    ("Pass-through (F8)", "The rice price shock enters the food import bill and the importers' margin. Its effect on the "
     "domestic rice price comes from the model's import elasticity, which can be calibrated to the F8 estimate in the "
     "'Rice pass-through (F8)' sheet. The shock is a shock to the Thai 5% export price: apply 0.25 to it as it is, or "
     "scale it by 0.56 and apply 0.44. Applying 0.44 to the unscaled shock would overstate the rice price effect by "
     "about 1.8 times."),
])

# ---------------------------------------------------------------- rice pass-through (F8)
# Calibration values, not shocks: Van's F8 estimate (outputs/prices/f8_passthrough/summary.txt, branch dev_Van),
# monthly 1995-01 to 2026-09, after the Rice Tariffication Law (RTL) from March 2019
F8 = [
    ["Import price to rice CPI, after the Rice Tariffication Law (RTL), six months", 0.44, "0.30 to 0.58",
     "Central value if the shock is applied as an import price: scale the world rice price shock by 0.56 first"],
    ["Thai 5% world price to import price (US$)", 0.56, "s.e. 0.19",
     "Share of a change in the Thai price that reaches the import price; scales the shock in the first option"],
    ["Thai 5% world price to rice CPI", 0.25, "0.09 to 0.41",
     "Central value if the shock is applied as it is, as a world price (0.56 x 0.44)"],
    ["Lower bound", 0.30, "",
     "Import price to rice CPI, estimated without India's 2023-24 ban period"],
    ["Long run", 0.51, "",
     "Import price to rice CPI, version with lagged rice inflation (short-run sum 0.31)"],
    ["Before the RTL (to February 2019), for reference", 0.04, "-0.02 to 0.10", "Not significant"],
    ["Cumulative, quarter 0", 0.08, "0.03 to 0.14", "Import price to rice CPI, after the RTL"],
    ["Cumulative, quarter 1", 0.28, "0.16 to 0.41", "Import price to rice CPI, after the RTL"],
    ["Cumulative, quarter 2 and after", 0.44, "0.30 to 0.58", "Import price to rice CPI, after the RTL"],
    ["If the elasticity acts on the food price", "0.07 to 0.11", "",
     "Rice is about a quarter of the food CPI"],
]
ws = sheet("Rice pass-through (F8)", "Pass-through of the rice import price to the rice consumer price index (CPI) (Eq. F8): values "
           "proposed for calibrating the import elasticity of DEFINE-PH. These are not shocks.",
           ["Measure", "Value", "90% range", "Use"], F8, pct_from=99, widths=[10, 16, 95], freeze="B3")
ws.column_dimensions["A"].width = 52
for row in ws.iter_rows(min_row=3):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")

# ---------------------------------------------------------------- food price response (benchmark for SOAS)
FP_FILE, FPE_FILE = f"{DEL}/food_price_response_define_ph.csv", f"{DEL}/food_price_response_estimates.csv"
HAS_FP = os.path.exists(FP_FILE) and os.path.exists(FPE_FILE)
if HAS_FP:
    fp, fpe = pd.read_csv(FP_FILE), pd.read_csv(FPE_FILE)
    fp["scen"] = fp["path"].map(lambda x: FC if x.startswith("C3S forecast") else NAMES.get(x, x))
    porder = {p: i for i, p in enumerate([FC] + [NAMES[k] for k in ("1997-98", "2015-16", "2023-24",
                                                                  "unit RONI +1 (4 quarters from Q3)")])}
    iorder = {"Fruits": 0, "Vegetables": 1, "Food": 2, "Rice": 3}
    fp["o1"], fp["o2"] = fp["scen"].map(porder), fp["item"].map(iorder)
    fp["o3"] = fp["data"].map({"national": 0, "regions": 1})
    fp = fp.sort_values(["o1", "o2", "o3", "step"])
    sheet("Food price response", "Total El Niño response of relative food prices (food price index over the all-items "
          "CPI), from PSA CPI 1994-2025: a benchmark for the food prices of DEFINE-PH, not a shock",
          ["Scenario", "Food item", "Estimate", "Quarter", "Quarters from start", "Response", "90% range, low",
           "90% range, high", "Significant at 5%"],
          [[r.scen, r.item, "National CPI" if r.data == "national" else "17 regions (check)", r.scenario_q, int(r.step),
            r.E, r.E_p05, r.E_p95, "Yes" if r.significant else "No"] for r in fp.itertuples()],
          pct_from=6, widths=[12, 18, 10, 10, 12, 12, 12, 12])
    fpe["o2"] = fpe["item"].map({"Fruits": 0, "Vegetables": 1, "Food": 2, "Rice": 3, "Corn": 4, "Fish": 5, "Meat": 6})
    fpe = fpe.sort_values(["o2", "data"])
    ws = sheet("Food price estimates", "Estimates of Eq. (5) of the price note, by food item: effect of El Niño "
               "(RONI above zero) and La Niña (RONI below zero) on the price relative to the all-items CPI",
               ["Food item", "Estimate", "After a year of RONI = 1", "t-statistic, El Niño", "La Niña coefficient, "
                "monthly", "t-statistic, La Niña", "Timing parameter", "Observations"],
               [[r.item, "National CPI" if r.data == "national" else "17 regions", r.el_nino_year_pct / 100,
                 round(r.t_pos, 2), r.b_neg, round(r.t_neg, 2), r.theta, int(r.n)] for r in fpe.itertuples()],
               pct_from=3, widths=[18, 16, 14, 16, 14, 12, 12])
    for row in ws.iter_rows(min_row=3):
        for c in row[3:]:
            c.number_format = "0.000" if c.column != 5 else "0.0000"
        row[7].number_format = "0"
    nat = fpe[fpe["data"] == "national"].set_index("item")
    notes("Food price notes", "Notes on the total El Niño food price response", [
        ("Purpose", "SOAS asked for the total food price response estimated from past data, for food as a whole and "
         "for rice, as a quarterly profile, to compare with the food prices that DEFINE-PH produces and to recalibrate "
         "the model if the two are far apart. It is a benchmark, not a shock: nothing in these sheets is an input."),
        ("Measure", "Each food price index of the PSA consumer price index (CPI, 2018 = 100, January 1994 onwards) "
         "relative to the all-items CPI, as the model's retail food prices are relative to its CPI. Items: food, "
         "rice, corn, vegetables, fruits, fish and meat."),
        ("Method", "Monthly changes in the relative price are related to RONI with the binomial lag profile of the "
         "agricultural note (12 months), with separate effects for El Niño (RONI above zero) and La Niña (RONI below "
         "zero), and controls for oil prices, the exchange rate, export bans by the main rice exporters, the Rice "
         "Tariffication Law, the rice price ceiling, typhoons and floods (price note, Section 2.5). The national CPI "
         "gives the delivered profiles; 17 regions with regional typhoon and flood controls are a check. The 90% range "
         "covers the uncertainty of the El Niño coefficient."),
        ("Results", f"El Niño raises the relative prices of fruits ({nat.loc['Fruits', 'el_nino_year_pct']:.1f}% after "
         f"a year of RONI = 1, t = {nat.loc['Fruits', 't_pos']:.1f}) and vegetables "
         f"({nat.loc['Vegetables', 'el_nino_year_pct']:.1f}%, t = {nat.loc['Vegetables', 't_pos']:.1f}), with a lag of "
         "one to two years. Food as a whole and rice show no significant response "
         f"(food {nat.loc['Food', 'el_nino_year_pct']:.1f}%, t = {nat.loc['Food', 't_pos']:.1f}; rice "
         f"{nat.loc['Rice', 'el_nino_year_pct']:.1f}%, t = {nat.loc['Rice', 't_pos']:.1f})."),
        ("Interpretation", "Rice is stored, by the National Food Authority, traders and households, and imported, so "
         "stocks and imports absorb the shortfall and the relative price barely moves. Fruits and vegetables are "
         "perishable and mostly domestic, so a lower harvest shows in their prices. Their share of the food CPI is "
         "small, and other items move slightly the other way, so food as a whole shows no response. In DEFINE-PH, "
         "which has rice stocks and five food types, the comparison is therefore most informative item by item."),
        ("Reliability", "The fruits result holds for lags of 12 to 24 months, in the regions and with each strong "
         "episode left out in turn. The vegetables result holds for all lag lengths but depends on 1997-98: without "
         "that episode the effect is not significant, so it is indicative. For forecasts with RONI above any observed "
         "value, the responses are extrapolated."),
    ])

# ---------------------------------------------------------------- 1998-type and worst case (January 2027 revision)
WCF = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "worst_case_food.csv")
WCB = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "worst_case_band.csv")
WCL = f"{DEL}/labour_shocks_worst_case_define_ph.csv"
AMPF = f"{DEL}/amplitude_correction.json"
AMP = json.load(open(AMPF)) if os.path.exists(AMPF) else None
HAS_WC = all(os.path.exists(f) for f in (WCF, WCB, WCL))
if HAS_WC:
    wf, wbd, wl = pd.read_csv(WCF), pd.read_csv(WCB), pd.read_csv(WCL)
    FOODS = ["Rice", "Corn (net)", "Corn, gross (timing-adjusted)", "Vegetables", "Fruits"]
    LSEC = [("agriculture", "Labour: agriculture"), ("electricity", "Labour: electricity"),
            ("other", "Labour: other sectors")]
    qs_all = sorted(set(wf["Quarter"]) | set(wl["quarter"]))
    step = {q: i for i, q in enumerate(qs_all)}
    inpath = dict(zip(wf["Quarter"], wf["In El Niño path"]))
    inpath.update({q: ("Yes" if v else "No") for q, v in zip(wl["quarter"], wl["in_path"]) if q not in inpath})
    fpiv = {c: wf.pivot(index="Quarter", columns="Food type", values=c) for c in ("central", "1998-type", "worst case")}
    lpiv = {c: wl.pivot(index="quarter", columns="sector", values=k)
            for c, k in (("central", "S_central"), ("1998-type", "S_1998type"), ("worst case", "S_worst"),
                         ("total heat", "S_totalheat")) if k in wl}
    fpiv["total heat"] = fpiv["central"] * float("nan")   # no food counterpart (see 'Worst case notes')
    CASES = [("1998-type", f"{FC}: 1998-type El Niño"),
             ("worst case", f"{FC}: worst case (upper C3S members, 1998-type)")]
    if "total heat" in lpiv:
        CASES.append(("total heat", f"For information only, labour: all observed heat of 1997–98, scaled to the {FC[14:]} forecast"))

    def val(piv, q, col):
        try:
            v = piv.loc[q, col]
        except KeyError:
            return 0.0
        return None if pd.isna(v) else float(v)
    rows = []
    for case, lab in CASES:
        for q in qs_all:
            fv = [val(fpiv[case], q, f) for f in FOODS]
            lv = [val(lpiv[case], q, s) for s, _ in LSEC]
            if case != "total heat":
                fv = [0.0 if v is None else v for v in fv]
                lv = [0.0 if v is None else v for v in lv]
            rows.append([lab, q, step[q], inpath.get(q, "No")] + fv + lv)
    sheet("Worst case paths", "1998-type and worst-case paths for DEFINE-PH stress runs: quarterly shocks, food S_D "
          "and labour S, as in the other sheets. Upper-bound scenarios, not forecasts (see 'Worst case notes').",
          ["Scenario", "Quarter", "Quarters from start", "In El Niño path"] + FOODS + [n for _, n in LSEC], rows, 5,
          widths=[10, 10, 10] + [14] * (len(FOODS) + len(LSEC)), freeze="E3")
    trows = []
    for f in FOODS:
        t = {c: fpiv[c][f].sum() / 4 for c in fpiv}
        trows.append(["Food: " + f, t["central"], t["1998-type"], t["worst case"]] + ([None] if "total heat" in lpiv else []))
    for s_, n in LSEC:
        t = {c: lpiv[c][s_].sum() / 4 for c in lpiv}
        trows.append([n, t["central"], t["1998-type"], t["worst case"]]
                     + ([t["total heat"]] if "total heat" in t else []))
    sheet("Worst case totals", f"Total loss over the {FC} path, % of a year's production (food) or productivity "
          "(labour): the sum of the quarterly shocks divided by four. Summaries, not model inputs.",
          ["Channel", "Central", "1998-type El Niño", "Worst case"]
          + (["For information: all 1997–98 heat, scaled (labour)"] if "total heat" in lpiv else []),
          trows, 2, widths=[16, 16, 16, 22], freeze="B3")
    fac = wf.groupby("Food type")["factor"].first()
    nsys = wbd.groupby("system").size()
    band_txt = ", ".join(f"{n} from {s}" for s, n in nsys.items())
    smin, smax, smed = wbd["strength"].min(), wbd["strength"].max(), wbd["median_strength_all_members"].iloc[0]
    tot = {r[0]: r[1:4] for r in trows}
    notes("Worst case notes", "Notes on the 1998-type and worst-case paths", [
        ("Purpose", "Two upper-bound scenarios for stress runs of DEFINE-PH, added in the January 2027 revision. "
         "They are not forecasts. The central shocks, the 90% ranges and the stress paths of the other sheets are "
         "unchanged, and all of them, like these two paths, show the El Niño effect only: the weather that is not "
         "El Niño, and the outcomes already observed, belong to the baseline."),
        ("1998-type El Niño", "The El Niño of the forecast (the median C3S path), hitting as hard as the strong El "
         "Niños of the past did. Food: the central shock times the 1998 factor of each food type, the ratio of the "
         "1998 loss to the model's loss in that year: rice "
         f"{fac['Rice']:.2f} and corn {fac['Corn (net)']:.2f} (production data of the Philippine Statistics "
         f"Authority, 1998Q1–Q3), vegetables {fac['Vegetables']:.2f} and fruits {fac['Fruits']:.2f} (FAOSTAT, "
         "1998; these two factors are rough). These are the 1998 stress paths of the 'Food sensitivity paths' "
         "sheet. Labour: the observed wet-bulb globe temperature (WBGT) of 1997–98, as its departure from that "
         "year's neutral weather, kept only in the El Niño months of 1997–98 (monthly RONI of 0.5 or more) and "
         "scaled to the strength of the forecast El Niño (the sum of its positive RONI over that of 1997–98). The "
         "other months take the model's response, which already includes the lagged effect of the El Niño."),
        ("Worst case", "The same 1998 severity applied to a stronger El Niño. The 100 C3S members are ranked by the "
         "strength of their El Niño (the sum of the positive monthly RONI over the forecast months), and the "
         f"{len(wbd)} members between the 85th and 95th percentiles form the upper band ({band_txt}; strength "
         f"{smin:.1f} to {smax:.1f}, against {smed:.1f} for the median member). Each band member is run through the "
         "food model and the labour model, the shocks are averaged quarter by quarter, and the 1998 severity is "
         "applied as above (food: the 1998 factors; labour: the observed heat of the El Niño months of 1997–98, scaled to each member). Food and "
         "labour use the same members, so the two channels describe one El Niño."),
        ("Probability", (
            "No probability can be given to the whole scenario. The El Niño strength part: the members are "
            f"corrected for the forecast's amplitude (sheet 'Forecast correction', k = {AMP['k']:.2f}). In the "
            f"{AMP['hindcast_starts']} comparable C3S hindcast starts of 1993–2016, the observed strength was above "
            f"the 85th percentile of the corrected members in {100 * AMP['share_observed_above_q85_corrected']:.0f}% "
            f"of the starts and above the 95th percentile in {100 * AMP['share_observed_above_q95_corrected']:.0f}% "
            "(k re-estimated without the year of each start; a reliable forecast gives 15% and 5%). Without the "
            f"correction the shares were {100 * AMP['share_observed_above_q85_uncorrected']:.0f}% and "
            f"{100 * AMP['share_observed_above_q95_uncorrected']:.0f}%. So about one comparable El Niño in ten "
            "reached the band, and none went beyond it. "
            if AMP and AMP.get("applies") else
            "No probability can be given to the whole scenario. The El Niño strength part: about 10% of the C3S "
            "members are at least as strong as the band average (raw members; no amplitude correction this month). ")
         + "The severity part: the 1998 factors are what past strong El Niños did, not a probability; for rice, the "
         "1998 loss was about three times the model's. The combined chance of a stronger El Niño that also hits as "
         "hard as 1998 is therefore below 10%."),
        ("Results", "Total loss, % of a year's production or productivity (central, 1998-type, worst case): "
         + "; ".join(f"{k.replace('Food: ', '').lower()} {v[0] * 100:.1f}, {v[1] * 100:.1f}, {v[2] * 100:.1f}"
                     for k, v in tot.items()) + "."),
        ("Corn", "With a stronger El Niño, more of the corn harvest moves to the next quarter, so the gain that "
         "follows the loss also grows. The net worst-case total can therefore be smaller than the 1998-type total "
         "although every loss quarter is larger. The timing-adjusted gross series shows the size of the loss."),
        ("Labour quarters below the central path", "In some quarters the labour 1998-type path is below the central "
         "path (for example 2026Q4 and 2027Q2): in those months the observed 1997–98 heat was lower than what the "
         "model gives for the forecast El Niño. The paths apply an observed episode and are left as they are; "
         "their totals are above the central path."),
        ("Rules applied", "As in the labour sheets: the onset quarters of the forecast are zero in every path, and "
         "in the first quarter of 2027 the band members whose January–March RONI is above the median path's take the "
         "median path's model value (the model gives a smaller loss at higher same-month RONI in those months, which "
         "the data do not support after a strong El Niño)."),
        ("Food: no total-weather path", "No separate 'total weather' path is given for food. The 1998 factor is "
         "computed from the whole observed 1998 loss, so it already holds every part of the loss that the model does "
         "not explain; in the production data the El Niño part cannot be separated from other weather."),
        ("Total heat of 1997–98", "For information only, the last labour rows of 'Worst case paths' apply all the "
         "observed heat of 1997–98 to the forecast path, scaled to the forecast El Niño in the same way, including the heat that was not El "
         "Niño (for example July–August 1998, after the El Niño had ended). They are not an El Niño shock and are not "
         "for DEFINE-PH runs. Food has no such row (see 'Food: no total-weather path')."),
        ("Use in DEFINE-PH", "Run each path as a separate scenario, with every quarter entered as it is. Do not "
         "combine them with the 90% ranges or the stress paths of the other sheets, and do not add the food and "
         "labour paths of different scenarios."),
    ])

# ---------------------------------------------------------------- forecast amplitude correction
if AMP:
    notes("Forecast correction", "Correction of the El Niño amplitude of the C3S forecast (January 2027 revision)", [
        ("Why", "When a strong El Niño is forecast, the C3S multi-system median tends to overstate the El Niño of "
         f"the next six months. Over the C3S hindcasts of 1993–2016 (ten systems, {AMP['all_starts']} starts), the "
         f"observed strength was below the median strength in {AMP['starts_below_median']} of the "
         f"{AMP['hindcast_starts']} comparable starts (defined below); in all starts together the ratio of observed "
         f"to median strength is {AMP['all_starts_ratio']:.2f} (90% interval {AMP['all_starts_ratio_90pct'][0]:.2f} "
         f"to {AMP['all_starts_ratio_90pct'][1]:.2f}), so outside strong El Niños there is no clear bias."),
        ("Strength", "S_m = Σ_t max(RONI_m,t, 0), the sum over the six forecast months t of the positive RONI of "
         "member m; S_med = the median of S_m over the forecast's members."),
        ("Comparable starts", "H = the hindcast starts h whose start month is within one month of the issue month "
         "and whose median strength S_med,h is 3 or more. Each hindcast member path is built as the forecast paths "
         "are (10 members per system, anomalies against the system's 1993–2016 hindcast mean, RONI rescaling, "
         "observed lead-in, centred 3-month mean)."),
        ("Correction factor", "k = Σ_h∈H S_obs,h / Σ_h∈H S_med,h, applied when S_med ≥ 3 and H has at least 10 "
         "starts; otherwise k = 1."),
        ("Corrected paths", "RONI'_m,t = k × RONI_m,t for the forecast months where RONI_m,t > 0; observed months and "
         "negative values are unchanged; the months after the forecast decay linearly from the corrected last "
         "forecast month. The median path, its 10th and 90th percentiles and every member are corrected in the "
         "same way, so the central shocks, the ranges, the stress paths and the worst case all use the corrected "
         "forecast."),
        ("This forecast", (f"Issue month {AMP['issue']}: S_med = {AMP['median_strength']:.1f}; "
         + (f"H = {AMP['hindcast_starts']} starts in {AMP['hindcast_years']} years; k = {AMP['k']:.2f} "
            f"(90% interval {AMP['k_90pct'][0]:.2f} to {AMP['k_90pct'][1]:.2f}, 2,000 bootstrap draws of the "
            "hindcast years). The El Niño of the forecast months is therefore "
            f"{100 * (1 - AMP['k']):.0f}% weaker than the raw C3S median."
            if AMP["applies"] else "no correction (k = 1): the forecast El Niño is not strong enough, or too few "
            "comparable hindcast starts.")) ),
        ("Reliability after correction", ("In the comparable starts, the observed strength was above the 85th "
         f"percentile of the corrected hindcast members in {100 * AMP['share_observed_above_q85_corrected']:.0f}% "
         f"of the starts and above the 95th in {100 * AMP['share_observed_above_q95_corrected']:.0f}% (k "
         f"re-estimated without the year of each start), against {100 * AMP['share_observed_above_q85_uncorrected']:.0f}% "
         f"and {100 * AMP['share_observed_above_q95_uncorrected']:.0f}% without the correction."
         if AMP["applies"] else "Not computed this month (no correction).")),
        ("Code and data", "Hindcast strengths: .github/scripts/c3s/hindcast_strength.py (data in "
         ".github/data/c3s_hindcast, from the hindcast files on Azure, c3s_hindcast/sst/); correction: "
         ".github/scripts/amplitude_correction.py, run each month after the path is built. The uncorrected path "
         "is kept as path_uncorrected.csv in extras/."),
    ])

# ---------------------------------------------------------------- past episodes in the conditions of the time
# (January 2027 revision; Alper, 27 Dec 2026): for calibrating DEFINE-PH against the economic outcomes of the episodes.
PEF = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "past_episodes_then.csv")
PEO = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "past_episodes_observed.csv")
PEL = f"{DEL}/labour_shocks_then_define_ph.csv"
PELT = f"{DEL}/labour_shocks_then_episode_totals.csv"
HAS_PE = all(os.path.exists(f) for f in (PEF, PEO, PEL, PELT))
if HAS_PE:
    pf_ = pd.read_csv(PEF)
    po_ = pd.read_csv(PEO)
    pl_ = pd.read_csv(PEL)
    plt_ = pd.read_csv(PELT)
    EPS = ["1997-98", "2015-16", "2023-24"]
    LAB = lambda e: e.replace("-", "\u2013")
    FOODS = ["Rice", "Corn (net)", "Corn, gross (timing-adjusted)", "Vegetables", "Fruits"]
    OBS_OF = {"Rice": "Rice", "Corn (net)": "Corn", "Corn, gross (timing-adjusted)": "Corn"}
    today = {}
    for r in wb["Food totals"].iter_rows(min_row=3, values_only=True):
        if r[0] and r[1] is not None:
            today[(r[0], r[1])] = r[2]
    rows = []
    for e in EPS:
        for f in FOODS:
            t = pf_[(pf_.episode == e) & (pf_.food_type == f)].iloc[0]
            o = OBS_OF.get(f)
            if o:
                q = po_[(po_.episode == e) & (po_.food_type == o) & (po_.basis == "PSA quarterly")]
                obs, basis = q.observed_loss.sum() / 4, f"PSA quarterly, trend {q.trend_years.iloc[0]}"
                obs2 = (q.observed_loss_excl_moderate.sum() / 4) if "observed_loss_excl_moderate" in q else None
            elif e == "1997-98":
                q = po_[(po_.episode == e) & (po_.food_type == f) & (po_.basis == "FAOSTAT annual")]
                obs = q.set_index("period").observed_loss.to_dict()
                obs2 = None
                obs, basis = None, "FAOSTAT annual: 1997 " + f"{obs['1997']:.1%}" + ", 1998 " + f"{obs['1998']:.1%}" + " (trend 1990-2005 without 1997-1999)"
            else:
                obs2 = None
                obs, basis = None, "not given: quarterly data from 2010 too short for a reliable trend"
            rows.append([f"{LAB(e)}", f, t.total, t.total_p05, t.total_p95, today.get((NAMES[e], f)), obs, obs2,
                         basis, int(t.conditions_year)])
        for sct in ("agriculture", "electricity", "other"):
            t = plt_[(plt_.path == e) & (plt_.sector == sct)].iloc[0]
            tt = labt[(labt.path == e) & (labt.sector == sct)]
            rows.append([f"{LAB(e)}", f"Labour productivity, {SECT[sct].lower()}", t.total_loss_pct_of_annual / 100,
                         t.p05 / 100, t.p95 / 100, (tt.total_loss_pct_of_annual.iloc[0] / 100) if len(tt) else None,
                         None, None, "no observed productivity data", int(t.climate_year)])
    sheet("Past episodes totals", "Past El Niño episodes: El Niño shocks in the conditions of the time, the same "
          "episodes replayed today, and the observed change of production from ALL causes. For calibration only, "
          "not scenarios. Total loss, % of a year's production or productivity (sum of the quarterly values / 4).",
          ["Episode", "Series", "El Niño shock, conditions of the time", "90% range, low", "90% range, high",
           "El Niño shock, today's conditions (replayed)", "Observed loss, ALL causes (not an El Niño shock)",
           "Observed loss, sensitivity: other moderate and strong El Niño years also left out of the trend",
           "Observed loss: basis", "Conditions of year"],
          rows, 3, [44, 22, 14, 14, 22, 24, 26, 60, 12])
    qrows = []
    for e in EPS:
        f0 = pf_[(pf_.episode == e)]
        quarters = list(dict.fromkeys(f0.sort_values("step").quarter))
        lab_e = pl_[pl_.path == e]
        for qq in quarters:
            fr = f0[f0.quarter == qq]
            row = [LAB(e), qq, int(fr.step.iloc[0]), fr.in_path.iloc[0]]
            row += [fr[fr.food_type == f].shock.iloc[0] for f in FOODS]
            for sct in ("agriculture", "electricity", "other"):
                x = lab_e[(lab_e.sector == sct) & (lab_e.scenario_q == qq)]
                row.append(x.S.iloc[0] if len(x) else None)
            for o in ("Rice", "Corn"):
                x = po_[(po_.episode == e) & (po_.food_type == o) & (po_.period == qq)]
                row.append(x.observed_loss.iloc[0] if len(x) else None)
            qrows.append(row)
    sheet("Past episodes quarterly", "Past El Niño episodes, quarterly: El Niño shocks in the conditions of the time "
          "(food and labour) and the observed change of rice and corn production from ALL causes (not El Niño shocks). "
          "For calibration only.",
          ["Episode", "Quarter", "Quarters from start", "In El Niño path"] + [f"El Niño: {f}" for f in FOODS]
          + [f"El Niño: labour, {SECT[s].lower()}" for s in ("agriculture", "electricity", "other")]
          + ["Observed, ALL causes: rice", "Observed, ALL causes: corn"],
          qrows, 5, [10, 10, 10] + [14] * 10, freeze="E3")
    TAB = pathlib.Path(AGRI).resolve().parents[2] / "tables"
    EVF, EVV = TAB / "direct_rice_national_effects.csv", TAB / "validation_strict_rice.csv"
    HAS_EV = EVF.exists() and EVV.exists()
    ev_rows, ev_txt = [], ""
    if HAS_EV:
        ef = pd.read_csv(EVF)
        ef = ef[(ef.model == "ppml") & ef["index"].str.startswith("El Nino")]
        ev_rows.append(["A. El Niño effect on rice production per unit of RONI (Poisson, national; methodology Section 3.5)"])
        ev_rows.append(["Rice type", "Harvest season", "Before 2000", "t-statistic", "From 2000", "t-statistic"])
        eff = {}
        for (eco, sea), g in ef.groupby(["ecosystem", "harvest_season"], sort=False):
            b0, b1 = g[g.period == "before 2000"].iloc[0], g[g.period == "from 2000"].iloc[0]
            eff[(eco, sea)] = (b0["pct_effect_of_+1"], b1["pct_effect_of_+1"], b0.t, b1.t)
            ev_rows.append([eco, sea, b0["pct_effect_of_+1"] / 100, round(float(b0.t), 2),
                            b1["pct_effect_of_+1"] / 100, round(float(b1.t), 2)])
        vv = pd.read_csv(EVV)
        ev_rows += [[], ["B. 1997-98 predicted by the model estimated WITHOUT 1997-98 (leave-one-episode-out, RONI only; "
                         "scripts/validate_strict.py): loss over the episode window"],
                    ["Rice type", "Observed loss", "Model with the change of effect", "Break year chosen on the training data",
                     "Model without the change (v5 as written)", ""]]
        loo = {}
        for eco in ("irrigated", "rainfed"):
            a1 = vv[(vv.series == eco) & (vv.episode == "1997-98") & (vv.variant == "recommended, no DMI (nested break)")].iloc[0]
            a0 = vv[(vv.series == eco) & (vv.episode == "1997-98") & (vv.variant == "v5 as written, no DMI")].iloc[0]
            loo[eco] = (a1.observed_loss_pct, a1.predicted_loss_pct, a0.predicted_loss_pct, a1.chosen_break)
            ev_rows.append([eco, a1.observed_loss_pct / 100, a1.predicted_loss_pct / 100, str(a1.chosen_break),
                            a0.predicted_loss_pct / 100, ""])
        ob = {e: po_[(po_.episode == e) & (po_.food_type == "Rice") & (po_.basis == "PSA quarterly")].observed_loss.sum() / 4
              for e in EPS}
        ev_rows += [[], ["C. Observed national rice loss, all causes (as in 'Past episodes totals')"],
                    ["Episode", "Observed loss", "", "", "", ""]]
        for e in EPS:
            ev_rows.append([LAB(e), ob[e], "", "", "", ""])
        i_d = eff[("irrigated", "dry (Q1-Q2)")]
        ev_txt = (f" Evidence (sheet 'Past episodes evidence'): the El Niño effect on irrigated rice in the dry-season "
                  f"harvest fell from {i_d[0]:.1f}% per unit of RONI before 2000 (t = {i_d[2]:.1f}) to {i_d[1]:.1f}% from "
                  f"2000 (t = {i_d[3]:.1f}). Estimated without 1997-98, the model with this change predicts an irrigated "
                  f"loss of {loo['irrigated'][1]:.1f}% in 1997-98 against {loo['irrigated'][0]:.1f}% observed (without the "
                  f"change: {loo['irrigated'][2]:.1f}%). For rainfed rice it predicts {loo['rainfed'][1]:.1f}% against "
                  f"{loo['rainfed'][0]:.1f}% observed: there, more than half of the 1997-98 loss is not explained by El Niño "
                  "as the model sees it (other causes, or El Niño losses that the model misses). The model without the "
                  "change (v5 as written) also differs in other respects (one El Niño effect, linear trends).")
    def _cmp(food, obs_name, e, qs=None):
        a = pf_[(pf_.episode == e) & (pf_.food_type == food)]
        b = po_[(po_.episode == e) & (po_.food_type == obs_name) & (po_.basis == "PSA quarterly")]
        if qs:
            a, b = a[a.quarter.isin(qs)], b[b.period.isin(qs)]
        return a.shock.sum() / 4, b.observed_loss.sum() / 4
    def _today(e, f):
        v = today.get((NAMES[e], f))
        return f"{v:.1%}" if isinstance(v, (int, float)) else "n/a"
    r97, o97 = _cmp("Rice", "Rice", "1997-98")
    r97q, o97q = _cmp("Rice", "Rice", "1997-98", ["1998Q1", "1998Q2", "1998Q3"])
    parts = []
    for e in EPS:
        rr, ro = _cmp("Rice", "Rice", e)
        cr, co = _cmp("Corn (net)", "Corn", e)
        parts.append(f"{LAB(e)}: rice {rr:.1%} (El Niño, conditions of the time) against {ro:.1%} observed, corn "
                     f"{cr:.1%} against {co:.1%}")
    READ_DIFF = ("The gap between the observed loss and the El Niño shock is partly other causes and partly El Niño "
                 "losses that the model misses; the data cannot separate the two. Totals over the delivered quarters: "
                 + "; ".join(parts) + ". For rice in 1997-98 the El Niño shock of the time is close to the observed "
                 f"loss ({r97q:.1%} against {o97q:.1%} in 1998Q1-Q3). Most of the gap between the replay under "
                 f"today's conditions ({_today('1997-98', 'Rice')}) and the observed loss comes, for irrigated rice, "
                 "from its higher sensitivity to El Niño before 2000; for rainfed rice a large part of the gap is not "
                 "explained. The large loss of 1998Q4 came with the typhoons of October-November 1998." + ev_txt +
                 " The 1998-type path of the 'Worst case' sheets applies the 1998 loss to today's forecast, that is, "
                 "the sensitivity of 1998 to today's rice: it is the upper bound. In 2023-24 the largest observed rice "
                 "loss falls in 2024Q3, after the El Niño quarters, and the trend rests on 2015-2022 only. Typhoon and "
                 "flood losses enter DEFINE-PH through the catastrophe (CAT) shocks, so feeding the observed losses as "
                 "well would count them twice.")
    notes("Past episodes notes", "Past El Niño episodes in the conditions of the time (January 2027 revision)", [
        ("Purpose", "For calibrating DEFINE-PH against the economic outcomes of past El Niños. The replayed episodes "
         "of the other sheets apply each past El Niño to today's conditions (today's El Niño sensitivity and today's "
         "climate), so they are smaller than the losses at the time, above all for rice in 1997-98. The shocks here "
         "use the conditions of each episode's own time. They are not scenarios for the current El Niño."),
        ("Food: conditions of the time", "The same model and stored estimates as the other food sheets (central and "
         "200 block-bootstrap draws for the 90% range), with the scenario set in the episode's first year Y_e instead "
         "of 2025: the El Niño effect of that year (for rice, the effect before 2000 in 1997-98) and the production "
         "expected without El Niño in Y_e. For quarter q: S_q = 1 - exp(sum_k beta_k(Y_e) x_{q,k}), seasonally scaled "
         "as S^D (Eq. 13b). Vegetables and fruits have data only from 2010: for 1997-98 their expected production is "
         "that of 2010 and their effect the one estimated on 2010 onward (no change over time is estimated for them)."),
        ("Labour: climate of the time", "The same draws and Hothaps functions as the replayed episodes, with the "
         "WBGT models evaluated in the climate of the episode's first year (t* = 1997, 2015 or 2023, through the "
         "global-temperature trend) instead of 2026: S_q = 1 - capacity(x^S; t_e) / capacity(0; t_e). The onset "
         "quarters set to zero for the replayed episodes are set to zero here too."),
        ("Observed loss, all causes", "NOT an El Niño shock. The deviation of national production from its trend, "
         "whatever the cause: El Niño, typhoons (for example Babs and Loleng in October-November 1998), prices, "
         "inputs and policy. For quarter q of year y: L_q = (T_q - Y_q) / (sum of the four quarters' T of year y / 4), "
         "with T_q a log-linear trend of each quarter fitted on the trend years without the episode's years "
         "(1997-98: 1990-2005 without 1997-1999, as for the 1998 stress factors; 2015-16: 2007-2023 without "
         "2015-2017; 2023-24: 2015-2025 without 2023-2025, the least reliable trend). Positive = below trend. Rice "
         "and corn: PSA quarterly national production. Vegetables and fruits: only the annual FAOSTAT comparison "
         "for 1997 and 1998; their quarterly data (from 2010) are too short for a reliable trend. Sensitivity: "
         "with the other moderate and strong El Niño years of the window (a quarter of RONI of 1.0 or more, and the "
         "year after) also left out of the trend, the observed losses change by up to a few points (column "
         "'sensitivity'); the main measure keeps more trend years and is the one behind the 1998 stress factors."),
        ("Reading the difference", READ_DIFF),
        ("Use in DEFINE-PH", "Run each path as a separate scenario, with every quarter entered as it is. Do not "
         "combine them with the 90% ranges or the stress paths of the other sheets, and do not add the food and "
         "labour paths of different scenarios."),
    ])

# ---------------------------------------------------------------- forecast amplitude correction
if AMP:
    notes("Forecast correction", "Correction of the El Niño amplitude of the C3S forecast (January 2027 revision)", [
        ("Why", "When a strong El Niño is forecast, the C3S multi-system median tends to overstate the El Niño of "
         f"the next six months. Over the C3S hindcasts of 1993–2016 (ten systems, {AMP['all_starts']} starts), the "
         f"observed strength was below the median strength in {AMP['starts_below_median']} of the "
         f"{AMP['hindcast_starts']} comparable starts (defined below); in all starts together the ratio of observed "
         f"to median strength is {AMP['all_starts_ratio']:.2f} (90% interval {AMP['all_starts_ratio_90pct'][0]:.2f} "
         f"to {AMP['all_starts_ratio_90pct'][1]:.2f}), so outside strong El Niños there is no clear bias."),
        ("Strength", "S_m = Σ_t max(RONI_m,t, 0), the sum over the six forecast months t of the positive RONI of "
         "member m; S_med = the median of S_m over the forecast's members."),
        ("Comparable starts", "H = the hindcast starts h whose start month is within one month of the issue month "
         "and whose median strength S_med,h is 3 or more. Each hindcast member path is built as the forecast paths "
         "are (10 members per system, anomalies against the system's 1993–2016 hindcast mean, RONI rescaling, "
         "observed lead-in, centred 3-month mean)."),
        ("Correction factor", "k = Σ_h∈H S_obs,h / Σ_h∈H S_med,h, applied when S_med ≥ 3 and H has at least 10 "
         "starts; otherwise k = 1."),
        ("Corrected paths", "RONI'_m,t = k × RONI_m,t for the forecast months where RONI_m,t > 0; observed months and "
         "negative values are unchanged; the months after the forecast decay linearly from the corrected last "
         "forecast month. The median path, its 10th and 90th percentiles and every member are corrected in the "
         "same way, so the central shocks, the ranges, the stress paths and the worst case all use the corrected "
         "forecast."),
        ("This forecast", (f"Issue month {AMP['issue']}: S_med = {AMP['median_strength']:.1f}; "
         + (f"H = {AMP['hindcast_starts']} starts in {AMP['hindcast_years']} years; k = {AMP['k']:.2f} "
            f"(90% interval {AMP['k_90pct'][0]:.2f} to {AMP['k_90pct'][1]:.2f}, 2,000 bootstrap draws of the "
            "hindcast years). The El Niño of the forecast months is therefore "
            f"{100 * (1 - AMP['k']):.0f}% weaker than the raw C3S median."
            if AMP["applies"] else "no correction (k = 1): the forecast El Niño is not strong enough, or too few "
            "comparable hindcast starts.")) ),
        ("Reliability after correction", ("In the comparable starts, the observed strength was above the 85th "
         f"percentile of the corrected hindcast members in {100 * AMP['share_observed_above_q85_corrected']:.0f}% "
         f"of the starts and above the 95th in {100 * AMP['share_observed_above_q95_corrected']:.0f}% (k "
         f"re-estimated without the year of each start), against {100 * AMP['share_observed_above_q85_uncorrected']:.0f}% "
         f"and {100 * AMP['share_observed_above_q95_uncorrected']:.0f}% without the correction."
         if AMP["applies"] else "Not computed this month (no correction).")),
        ("Code and data", "Hindcast strengths: .github/scripts/c3s/hindcast_strength.py (data in "
         ".github/data/c3s_hindcast, from the hindcast files on Azure, c3s_hindcast/sst/); correction: "
         ".github/scripts/amplitude_correction.py, run each month after the path is built. The uncorrected path "
         "is kept as path_uncorrected.csv in extras/."),
    ])

# ---------------------------------------------------------------- past episodes in the conditions of the time
# (January 2027 revision; Alper, 27 Dec 2026): for calibrating DEFINE-PH against the economic outcomes of the episodes.
PEF = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "past_episodes_then.csv")
PEO = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "past_episodes_observed.csv")
PEL = f"{DEL}/labour_shocks_then_define_ph.csv"
PELT = f"{DEL}/labour_shocks_then_episode_totals.csv"
HAS_PE = all(os.path.exists(f) for f in (PEF, PEO, PEL, PELT))
if HAS_PE:
    pf_ = pd.read_csv(PEF)
    po_ = pd.read_csv(PEO)
    pl_ = pd.read_csv(PEL)
    plt_ = pd.read_csv(PELT)
    EPS = ["1997-98", "2015-16", "2023-24"]
    LAB = lambda e: e.replace("-", "\u2013")
    FOODS = ["Rice", "Corn (net)", "Corn, gross (timing-adjusted)", "Vegetables", "Fruits"]
    OBS_OF = {"Rice": "Rice", "Corn (net)": "Corn", "Corn, gross (timing-adjusted)": "Corn"}
    today = {}
    for r in wb["Food totals"].iter_rows(min_row=3, values_only=True):
        if r[0] and r[1] is not None:
            today[(r[0], r[1])] = r[2]
    rows = []
    for e in EPS:
        for f in FOODS:
            t = pf_[(pf_.episode == e) & (pf_.food_type == f)].iloc[0]
            o = OBS_OF.get(f)
            if o:
                q = po_[(po_.episode == e) & (po_.food_type == o) & (po_.basis == "PSA quarterly")]
                obs, basis = q.observed_loss.sum() / 4, f"PSA quarterly, trend {q.trend_years.iloc[0]}"
                obs2 = (q.observed_loss_excl_moderate.sum() / 4) if "observed_loss_excl_moderate" in q else None
            elif e == "1997-98":
                q = po_[(po_.episode == e) & (po_.food_type == f) & (po_.basis == "FAOSTAT annual")]
                obs = q.set_index("period").observed_loss.to_dict()
                obs2 = None
                obs, basis = None, "FAOSTAT annual: 1997 " + f"{obs['1997']:.1%}" + ", 1998 " + f"{obs['1998']:.1%}" + " (trend 1990-2005 without 1997-1999)"
            else:
                obs2 = None
                obs, basis = None, "not given: quarterly data from 2010 too short for a reliable trend"
            rows.append([f"{LAB(e)}", f, t.total, t.total_p05, t.total_p95, today.get((NAMES[e], f)), obs, obs2,
                         basis, int(t.conditions_year)])
        for sct in ("agriculture", "electricity", "other"):
            t = plt_[(plt_.path == e) & (plt_.sector == sct)].iloc[0]
            tt = labt[(labt.path == e) & (labt.sector == sct)]
            rows.append([f"{LAB(e)}", f"Labour productivity, {SECT[sct].lower()}", t.total_loss_pct_of_annual / 100,
                         t.p05 / 100, t.p95 / 100, (tt.total_loss_pct_of_annual.iloc[0] / 100) if len(tt) else None,
                         None, None, "no observed productivity data", int(t.climate_year)])
    sheet("Past episodes totals", "Past El Niño episodes: El Niño shocks in the conditions of the time, the same "
          "episodes replayed today, and the observed change of production from ALL causes. For calibration only, "
          "not scenarios. Total loss, % of a year's production or productivity (sum of the quarterly values / 4).",
          ["Episode", "Series", "El Niño shock, conditions of the time", "90% range, low", "90% range, high",
           "El Niño shock, today's conditions (replayed)", "Observed loss, ALL causes (not an El Niño shock)",
           "Observed loss, sensitivity: other moderate and strong El Niño years also left out of the trend",
           "Observed loss: basis", "Conditions of year"],
          rows, 3, [44, 22, 14, 14, 22, 24, 26, 60, 12])
    qrows = []
    for e in EPS:
        f0 = pf_[(pf_.episode == e)]
        quarters = list(dict.fromkeys(f0.sort_values("step").quarter))
        lab_e = pl_[pl_.path == e]
        for qq in quarters:
            fr = f0[f0.quarter == qq]
            row = [LAB(e), qq, int(fr.step.iloc[0]), fr.in_path.iloc[0]]
            row += [fr[fr.food_type == f].shock.iloc[0] for f in FOODS]
            for sct in ("agriculture", "electricity", "other"):
                x = lab_e[(lab_e.sector == sct) & (lab_e.scenario_q == qq)]
                row.append(x.S.iloc[0] if len(x) else None)
            for o in ("Rice", "Corn"):
                x = po_[(po_.episode == e) & (po_.food_type == o) & (po_.period == qq)]
                row.append(x.observed_loss.iloc[0] if len(x) else None)
            qrows.append(row)
    sheet("Past episodes quarterly", "Past El Niño episodes, quarterly: El Niño shocks in the conditions of the time "
          "(food and labour) and the observed change of rice and corn production from ALL causes (not El Niño shocks). "
          "For calibration only.",
          ["Episode", "Quarter", "Quarters from start", "In El Niño path"] + [f"El Niño: {f}" for f in FOODS]
          + [f"El Niño: labour, {SECT[s].lower()}" for s in ("agriculture", "electricity", "other")]
          + ["Observed, ALL causes: rice", "Observed, ALL causes: corn"],
          qrows, 5, [10, 10, 10] + [14] * 10, freeze="E3")
    notes("Past episodes notes", "Past El Niño episodes in the conditions of the time (January 2027 revision)", [
        ("Purpose", "For calibrating DEFINE-PH against the economic outcomes of past El Niños. The replayed episodes "
         "of the other sheets apply each past El Niño to today's conditions (today's El Niño sensitivity and today's "
         "climate), so they are smaller than the losses at the time, above all for rice in 1997-98. The shocks here "
         "use the conditions of each episode's own time. They are not scenarios for the current El Niño."),
        ("Food: conditions of the time", "The same model and stored estimates as the other food sheets (central and "
         "200 block-bootstrap draws for the 90% range), with the scenario set in the episode's first year Y_e instead "
         "of 2025: the El Niño effect of that year (for rice, the effect before 2000 in 1997-98) and the production "
         "expected without El Niño in Y_e. For quarter q: S_q = 1 - exp(sum_k beta_k(Y_e) x_{q,k}), seasonally scaled "
         "as S^D (Eq. 13b). Vegetables and fruits have data only from 2010: for 1997-98 their expected production is "
         "that of 2010 and their effect the one estimated on 2010 onward (no change over time is estimated for them)."),
        ("Labour: climate of the time", "The same draws and Hothaps functions as the replayed episodes, with the "
         "WBGT models evaluated in the climate of the episode's first year (t* = 1997, 2015 or 2023, through the "
         "global-temperature trend) instead of 2026: S_q = 1 - capacity(x^S; t_e) / capacity(0; t_e). The onset "
         "quarters set to zero for the replayed episodes are set to zero here too."),
        ("Observed loss, all causes", "NOT an El Niño shock. The deviation of national production from its trend, "
         "whatever the cause: El Niño, typhoons (for example Babs and Loleng in October-November 1998), prices, "
         "inputs and policy. For quarter q of year y: L_q = (T_q - Y_q) / (sum of the four quarters' T of year y / 4), "
         "with T_q a log-linear trend of each quarter fitted on the trend years without the episode's years "
         "(1997-98: 1990-2005 without 1997-1999, as for the 1998 stress factors; 2015-16: 2007-2023 without "
         "2015-2017; 2023-24: 2015-2025 without 2023-2025, the least reliable trend). Positive = below trend. Rice "
         "and corn: PSA quarterly national production. Vegetables and fruits: only the annual FAOSTAT comparison "
         "for 1997 and 1998; their quarterly data (from 2010) are too short for a reliable trend. Sensitivity: "
         "with the other moderate and strong El Niño years of the window (a quarter of RONI of 1.0 or more, and the "
         "year after) also left out of the trend, the observed losses change by up to a few points (column "
         "'sensitivity'); the main measure keeps more trend years and is the one behind the 1998 stress factors."),
        ("Reading the difference", "The gap between the observed loss and the El Niño shock is partly other causes "
         "and partly El Niño losses that the model misses in strong years; the data cannot separate the two. The "
         "1998-type path of the 'Worst case' sheets counts the whole 1998 gap (1998Q1-Q3, without the typhoon "
         "quarter) as El Niño: it is the upper bound. Typhoon and flood losses enter DEFINE-PH through the "
         "catastrophe (CAT) shocks, so feeding the observed losses as well would count them twice."),
        ("Use in DEFINE-PH", "Run the El Niño shocks of the conditions of the time for each past episode and compare "
         "the model's economic outcomes with those observed; the observed losses show how much of the production "
         "fall of the time the El Niño shock covers. Code: scripts/forecast/past_episodes.py and "
         "observed_episodes.py (branch forecast-auto); scripts/helpers/labour_past_episodes.py and the variants "
         "scen_*_then of config.yaml (branch alper-labour-fixes)."),
    ])
    if HAS_EV:
        ws = wb.create_sheet("Past episodes evidence")
        ws.append(["Why rice lost more in 1997-98 than today's model gives: the El Niño effect before and after 2000"])
        ws["A1"].font = BOLD
        for r in ev_rows:
            ws.append(r)
            if len(r) == 1:
                ws.cell(ws.max_row, 1).font = BOLD
            elif r and r[0] in ("Rice type", "Episode"):
                for c in ws[ws.max_row]:
                    c.font, c.fill = BOLD, HEAD_FILL
                    c.alignment = Alignment(wrap_text=True, vertical="top")
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, float) and c.column in (2, 3, 5) and abs(c.value) < 1.5:
                    c.number_format = PCT
        for col, w in zip("ABCDEF", (22, 16, 22, 18, 22, 12)):
            ws.column_dimensions[col].width = w

# ---------------------------------------------------------------- contents and order
order_sheets = ["Contents"] + (["Forecast correction"] if AMP else []) + ["Scenarios", "Food totals", "Food quarterly shocks", "Food quarterly ranges",
                "Food stress paths", "Food sensitivity paths", "Food notes", "Labour totals", "Labour quarterly shocks",
                "Labour lower bounds", "Labour stress paths", "Labour quarterly ranges", "Labour notes",
                "Rice price totals", "Rice price quarterly shocks", "Rice price notes", "Rice pass-through (F8)"]
if HAS_FP:
    order_sheets += ["Food price response", "Food price estimates", "Food price notes"]
if HAS_WC:
    order_sheets += ["Worst case totals", "Worst case paths", "Worst case notes"]
if HAS_PE:
    order_sheets += ["Past episodes totals", "Past episodes quarterly", "Past episodes notes"]
    if HAS_EV:
        order_sheets += ["Past episodes evidence"]
cs = wb.create_sheet("Contents")
cs.append([f"El Niño shocks for DEFINE-PH: {FC}"])
cs["A1"].font = Font(bold=True, size=13)
cs.append(["All shocks are quarterly, national and measured against the neutral path (RONI = 0). Values are "
           "fractions shown as percentages. Each quarter's value is that quarter's own deviation from the neutral "
           "path, not a cumulative change: enter each quarter as it is. The totals (the sum of the quarterly shocks "
           "divided by four) summarise an episode and are not model inputs."])
cs.append([])
cs.append(["Sheet", "Contents"])
for c in cs[4]:
    c.font, c.fill = BOLD, HEAD_FILL
desc = {
    "Forecast correction": "Correction of the El Niño amplitude of the C3S forecast from the C3S hindcasts: method, factor, reliability",
    "Scenarios": "The El Niño scenarios: the C3S forecast, past episodes replayed today, the unit path",
    "Food totals": "Food production: total loss by scenario and food type, with 90% range",
    "Food quarterly shocks": "Food production: quarterly shocks S_D (central)",
    "Food quarterly ranges": "Food production: quarterly shocks with 90% range",
    "Food stress paths": "Food production: stress paths",
    "Food sensitivity paths": "Food production: sensitivity paths for additional runs",
    "Food notes": "Food production: method, entry into DEFINE-PH, caveats",
    "Labour totals": "Labour productivity: total loss by scenario and sector, range, stress and lower bound",
    "Labour quarterly shocks": "Labour productivity: quarterly shocks S (central, upper bound)",
    "Labour lower bounds": "Labour productivity: quarterly lower bounds S_lower",
    "Labour stress paths": "Labour productivity: stress paths S_stress",
    "Labour quarterly ranges": "Labour productivity: quarterly shocks with 90% range",
    "Labour notes": "Labour productivity: method, entry into DEFINE-PH, bounds, strong El Niños, caveats",
    "Rice price totals": "World rice price: totals without and with an export ban",
    "Rice price quarterly shocks": "World rice price: quarterly shocks, range and stress path, by case",
    "Rice price notes": "World rice price: method, entry into DEFINE-PH, the two cases",
    "Rice pass-through (F8)": "Pass-through of rice import prices to the rice CPI (Eq. F8): values for the calibration",
    "Food price response": "Total El Niño response of relative food prices, by item: quarterly benchmark for SOAS (not a shock)",
    "Food price estimates": "Food price response: estimates by item, El Niño and La Niña effects",
    "Food price notes": "Food price response: purpose, measure, method, results, interpretation, reliability",
    "Worst case totals": "Food and labour: total loss of the central, 1998-type and worst-case paths",
    "Worst case paths": "Food and labour: quarterly 1998-type and worst-case paths for stress runs",
    "Worst case notes": "1998-type and worst-case paths: definition, C3S members used, probability, use",
    "Past episodes totals": "Past El Niños for calibration: El Niño shocks in the conditions of the time, against today's replay and the observed loss from all causes",
    "Past episodes quarterly": "Past El Niños for calibration: quarterly El Niño shocks in the conditions of the time and observed rice and corn losses (all causes)",
    "Past episodes notes": "Past El Niños: purpose, method (conditions of the time), observed losses, how to read the difference",
    "Past episodes evidence": "Why rice lost more in 1997-98: the El Niño effect before and after 2000, and 1997-98 predicted without 1997-98",
}
for s in order_sheets[1:]:
    cs.append([s, desc[s]])
    cs.cell(cs.max_row, 1).hyperlink = f"#'{s}'!A1"
cs.column_dimensions["A"].width = 30
cs.column_dimensions["B"].width = 110
wb._sheets = [wb[s] for s in order_sheets]
wb.active = 0
wb.save(OUT)
print(f"wrote {OUT} ({len(order_sheets)} sheets)")
