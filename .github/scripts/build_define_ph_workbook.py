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
from decimal import ROUND_HALF_UP, Decimal


def r2(x: float) -> str:
    """Two decimals rounded half up, as Excel shows the cell (5.145 -> 5.15), not Python's binary rounding."""
    return str(Decimal(repr(float(x))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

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
NAMES = {fc: FC, "1997-98": "1997–98 El Niño under today's conditions", "2015-16": "2015–16 El Niño under today's conditions",
         "2023-24": "2023–24 El Niño under today's conditions",
         "unit RONI +1 (4 quarters from Q3)": "Unit path (RONI +1, 4 quarters from Q3)"}
for y in ("1997-98", "2015-16", "2023-24"):
    NAMES[f"observed {y} on the forecast path"] = f"Analogue: observed {y.replace('-', '–')} heat on the {FC[14:]} forecast path"
SECT = {"agriculture": "Agriculture", "electricity": "Electricity", "other": "Other sectors"}

wb = openpyxl.load_workbook(AGRI)
fc_agri = wb["Totals"]["A3"].value
if fc_agri != FC:
    raise SystemExit(f"the agricultural workbook is for {fc_agri!r}, the labour and rice files for {FC!r}")
REPLAY_NOTE = ("Past episodes under today's conditions", "The rows '... El Niño under today's conditions' (the "
    "past episodes replayed) show what each past El Niño would cost under today's conditions, not what it cost at "
    "the time; the same episodes in the conditions of their own time, for all El Niños since 1986, are in the "
    "'Past episodes' sheets. Rice has become less sensitive to El Niño since "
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
     "EOF-CCA model of the positive Relative Oceanic Niño Index (RONI) accumulated over the 12 months up to each "
     "month, racc_t = Σ_{k=0..11} max(RONI_{t−k}, 0) (January 2027 revision; until December 2026 the RONI of the "
     "month and of six months before), with a trend that follows the "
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
     "zero in the quarters set to zero (the onset quarters of the forecast). After the end of the El Niño path they are "
     "not set to zero: like the central shock, they keep the 5th percentile of the range while the lagged heat effect "
     "of the episode fades out. The food "
     "production and rice price shocks have no separate lower bound: they come with their 90% range and stress paths."),
    ("Onset quarters", "For the C3S forecast, 2026Q2 and 2026Q3 are set to zero in the central shock, the range and "
     "the stress path. The earlier model (RONI of the month and six months before) gave a gain in the months of an "
     "onset, which the recent onsets and the observed July to September 2026 do not support. With the accumulated "
     "RONI the model gives small losses in these quarters instead, but the two quarters have passed and the observed "
     "July to September 2026 gave no loss, so they stay at zero. The onset quarters of the replayed episodes and of "
     "the unit path are also set to zero (1997Q2-Q3, 2015Q2-Q3, 2023Q3 and 2001Q3), so that all paths are treated "
     "alike."),
    ("90% range and stress path", "The range is the 5th to 95th percentile of the draws: 73 historical weather years, "
     "each with its own refit of the WBGT models, and for the C3S forecast each with each of the 100 C3S members' "
     "paths (7,300 draws). The stress path is the mean path of the draws whose total lies between the 92.5th and "
     "97.5th percentiles. For January to March 2027, members whose RONI is above the median path's take the median "
     "path's response, so that a stronger El Niño cannot give a smaller loss than the median path in those months, "
     "which the data after a strong El Niño do not support."),
    ("Results, C3S forecast", f"Total loss, % of a year's productivity: agriculture {r2(ag.total_loss_pct_of_annual)}% "
     f"(90% range {r2(ag.p05)} to {r2(ag.p95)}, stress path {r2(ag.stress_total_pct_of_annual)}%), electricity "
     f"{r2(el.total_loss_pct_of_annual)}% ({r2(el.p05)} to {r2(el.p95)}, stress {r2(el.stress_total_pct_of_annual)}%), "
     f"other sectors {r2(ot.total_loss_pct_of_annual)}% ({r2(ot.p05)} to {r2(ot.p95)}, stress "
     f"{r2(ot.stress_total_pct_of_annual)}%)."),
    ("Strong El Niños", f"Until December 2026 the WBGT model (RONI of the month and six months before) captured the "
     "average El Niño but underpredicted the strong ones: over the five strong El Niños since 1970 (RONI peak of 2 or "
     "more: 1972–73, 1982–83, 1991–92, 1997–98, 2015–16) the observed heat (outdoor WBGT, national) rose 0.22 °C "
     "above that year's neutral weather against 0.12 °C predicted by the model estimated without the episode. An "
     "El Niño heats the Philippines more the longer it lasts, which the two lags could not follow; the model now "
     "uses the positive RONI accumulated over 12 months (January 2027 revision). With it the observed heat of the "
     f"same five episodes rose {SE.observed_degC:.2f} °C above the model's neutral year against "
     f"{SE.predicted_degC:.2f} °C predicted without the episode, and the shocks of the strong El Niños in the "
     "climate of their time come close to the heat loss under the observed weather ('Past episodes totals'), "
     "1997–98 still somewhat below it. For stress runs, use the 1998-type and worst-case paths ('Worst case' "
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
        ("Labour quarters below the central path", "In some quarters the labour 1998-type path can be below the "
         "central path: in those months the observed 1997–98 heat was lower than what the "
         "model gives for the forecast El Niño. The paths apply an observed episode and are left as they are; "
         "their totals are above the central path."),
        ("Rules applied", "As in the labour sheets: the onset quarters of the forecast are zero in every path, and "
         "in the first quarter of 2027 the band members whose January–March RONI is above the median path's take the "
         "median path's model value (so that a stronger El Niño cannot give a smaller loss than the median path in "
         "those months, which the data do not support after a strong El Niño)."),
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
# (January 2027 revision; Alper, 27 Dec 2026): all El Nino episodes since 1986, for calibrating DEFINE-PH against the
# economic outcomes of the episodes. They do not depend on the forecast: computed once and stored (food on
# forecast-auto, labour on alper-labour-fixes data/stored/labour_past_episodes/), copied here each month.
PEF = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "past_episodes_then.csv")
PEO = os.path.join(os.path.dirname(os.path.abspath(AGRI)), "past_episodes_observed.csv")
PEL = f"{DEL}/labour_shocks_then_define_ph.csv"
PELT = f"{DEL}/labour_shocks_then_episode_totals.csv"
PLO = f"{DEL}/labour_observed_weather_define_ph.csv"
PLOT = f"{DEL}/labour_observed_weather_episode_totals.csv"
HAS_PE = all(os.path.exists(f) for f in (PEF, PEO, PEL, PELT))
HAS_EV = False
if HAS_PE:
    pf_ = pd.read_csv(PEF)
    po_ = pd.read_csv(PEO)
    pl_ = pd.read_csv(PEL)
    plt_ = pd.read_csv(PELT)
    HAS_LO = os.path.exists(PLO) and os.path.exists(PLOT)
    plo_ = pd.read_csv(PLO) if HAS_LO else None
    plot_ = pd.read_csv(PLOT) if HAS_LO else None
    EPS = list(dict.fromkeys(pf_.episode))
    LAB = lambda e: e.replace("-", "\u2013")
    FOODS = ["Rice", "Corn (net)", "Corn, gross (timing-adjusted)", "Vegetables", "Fruits"]
    OBS_OF = {"Rice": "Rice", "Corn (net)": "Corn", "Corn, gross (timing-adjusted)": "Corn"}
    PSA = po_[po_.basis == "PSA quarterly"]
    FAO = po_[po_.basis == "FAOSTAT annual"]

    def obs_total(e, o, col="observed_loss"):
        q = PSA[(PSA.episode == e) & (PSA.food_type == o)]
        if not len(q) or col not in q or q[col].isna().all():
            return None, q
        return float(q[col].sum() / 4), q

    rows = []
    for e in EPS:
        for f in FOODS:
            t = pf_[(pf_.episode == e) & (pf_.food_type == f)].iloc[0]
            o = OBS_OF.get(f)
            obs = obs2 = None
            if o:
                obs, q = obs_total(e, o)
                obs2, _ = obs_total(e, o, "observed_loss_excl_moderate")
                n_in = int(q.quarters_in_window.iloc[0]) if len(q) and "quarters_in_window" in q else len(q)
                basis = (f"PSA quarterly, trend {q.trend_years.iloc[0]}" if len(q) else "no data")
                if len(q) and len(q) < n_in:
                    basis += f"; only {len(q)} of {n_in} quarters (data from 1987)"
            else:
                a = FAO[(FAO.episode == e) & (FAO.food_type == f)]
                basis = ("annual FAOSTAT only, see 'Past episodes annual' (no quarterly trend: PSA data from 2010)"
                         if len(a) else "not given: no reliable trend")
            rows.append([LAB(e), f, t.total, t.total_p05, t.total_p95, t.total_today, obs, obs2, basis,
                         int(t.conditions_year)])
        for sct in ("agriculture", "electricity", "other"):
            t = plt_[(plt_.path == e) & (plt_.sector == sct)]
            tt = labt[(labt.path == e) & (labt.sector == sct)]
            ow = plot_[(plot_.path == e) & (plot_.sector == sct)] if HAS_LO else []
            rows.append([LAB(e), f"Labour productivity, {SECT[sct].lower()}",
                         (t.total_loss_pct_of_annual.iloc[0] / 100) if len(t) else None,
                         (t.p05.iloc[0] / 100) if len(t) else None, (t.p95.iloc[0] / 100) if len(t) else None,
                         (tt.total_loss_pct_of_annual.iloc[0] / 100) if len(tt) else None,
                         (ow.total_loss_pct_of_annual.iloc[0] / 100) if len(ow) else None, None,
                         "heat-stress loss under the OBSERVED weather (labour model on the weather as it was; all "
                         "weather causes; not an observed productivity loss)" if len(ow) else
                         "no observed productivity data",
                         int(t.climate_year.iloc[0]) if len(t) else None])
    sheet("Past episodes totals", "Past El Niño episodes since 1986: El Niño shocks in the conditions of the time, the "
          "same episodes under today's conditions, and the observed change from ALL causes. For calibration only, "
          "not scenarios. Total loss, % of a year's production or productivity (sum of the quarterly values / 4).",
          ["Episode", "Series", "El Niño shock, conditions of the time", "90% range, low", "90% range, high",
           "El Niño shock, today's conditions",
           "Observed, ALL causes (not an El Niño shock): food production loss; labour: heat-stress loss under the observed weather",
           "Observed loss, sensitivity: other moderate and strong El Niño years also left out of the trend",
           "Observed: basis", "Conditions of year"],
          rows, 3, [44, 22, 14, 14, 22, 30, 26, 60, 12])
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
                x = PSA[(PSA.episode == e) & (PSA.food_type == o) & (PSA.period == qq)]
                row.append(x.observed_loss.iloc[0] if len(x) else None)
            for sct in ("agriculture", "electricity", "other"):
                x = plo_[(plo_.path == e) & (plo_.sector == sct) & (plo_.scenario_q == qq)] if HAS_LO else []
                row.append(x.S.iloc[0] if len(x) else None)
            qrows.append(row)
    sheet("Past episodes quarterly", "Past El Niño episodes since 1986, quarterly: El Niño shocks in the conditions of "
          "the time (food and labour), the observed change of rice and corn production from ALL causes, and the "
          "labour heat-stress loss under the observed weather (all weather causes). For calibration only.",
          ["Episode", "Quarter", "Quarters from start", "In El Niño path"] + [f"El Niño: {f}" for f in FOODS]
          + [f"El Niño: labour, {SECT[s].lower()}" for s in ("agriculture", "electricity", "other")]
          + ["Observed, ALL causes: rice", "Observed, ALL causes: corn"]
          + [f"Observed weather: labour, {SECT[s].lower()}" for s in ("agriculture", "electricity", "other")],
          qrows, 5, [10, 10, 10] + [14] * 13, freeze="E3")
    arows = []
    for e in EPS:
        for f in ("Vegetables", "Fruits"):
            for _, a in FAO[(FAO.episode == e) & (FAO.food_type == f)].iterrows():
                arows.append([LAB(e), f, int(a.period), a.elnino_then_year if pd.notna(a.elnino_then_year) else None,
                              a.observed_loss, a.observed_loss_excl_moderate if pd.notna(a.observed_loss_excl_moderate) else None,
                              a.trend_resid_sd_pct / 100, a.trend_years])
    if arows:
        sheet("Past episodes annual", "Vegetables and fruits, by calendar year: the El Niño shock of the conditions of "
              "the time (sum of the year's quarterly shocks / 4) against the observed loss from ALL causes (FAOSTAT "
              "calorie index against its trend). Read with the noise of the series: most yearly deviations are within "
              "one or two noise SDs, so they cannot confirm or reject an El Niño shock of this size.",
              ["Episode", "Food type", "Year", "El Niño shock, conditions of the time",
               "Observed loss, ALL causes", "Observed loss, sensitivity (moderate and strong El Niño years out of the trend)",
               "Noise: SD of the yearly deviations from the trend", "Trend years"],
              arows, 4, [10, 8, 16, 16, 20, 16, 30])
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
        ev_rows += [[], ["C. National rice, all episodes: El Niño shock of the conditions of the time, the same under "
                         "today's conditions, and the observed loss from all causes (as in 'Past episodes totals')"],
                    ["Episode", "El Niño, conditions of the time", "Observed loss, all causes",
                     "Observed inside the 90% range?", "El Niño, today's conditions", ""]]
        for e in EPS:
            r_ = pf_[(pf_.episode == e) & (pf_.food_type == "Rice")].iloc[0]
            ob_ = obs_total(e, "Rice")[0]
            ev_rows.append([LAB(e), float(r_.total), ob_,
                            "" if ob_ is None else ("yes" if r_.total_p05 <= ob_ <= r_.total_p95 else "no"),
                            float(r_.total_today), ""])
        # how to read the sheet (29 Dec 2026): what the three parts show and what they do not
        c_rows = [r for r in ev_rows if r and r[0] in [LAB(e) for e in EPS]]
        n_in = sum(1 for r in c_rows if r[3] == "yes")
        n_all = sum(1 for r in c_rows if r[3] in ("yes", "no"))
        ce = {r[0]: r for r in c_rows}
        def _pair(lab):
            r = ce.get(lab)
            return "" if r is None or r[2] is None else f"{100 * r[1]:.1f}% against {100 * r[2]:.1f}%"
        ev_rows += [[], ["How to read this sheet"],
                    ["Part A. The El Niño effect has the expected sign and is significant in the dry-season harvests, "
                     "before and after 2000. It is smaller from 2000 on, which is why the shocks use today's effect "
                     "(methodology, Section 3.5).", ""],
                    ["Part B. This is the hardest test: a model estimated without 1997-98 predicts the loss of 1997-98. "
                     f"For irrigated rice it predicts most of it ({loo['irrigated'][1]:.1f}% against "
                     f"{loo['irrigated'][0]:.1f}% observed). For rainfed rice it predicts less than half "
                     f"({loo['rainfed'][1]:.1f}% against {loo['rainfed'][0]:.1f}%): the 1998 drought was the most severe "
                     "in the data, and with one such event the model cannot learn how much faster losses rise in it. "
                     "The 1998-type and worst-case paths cover this case for stress runs.", ""],
                    ["Part C. The observed column is the fall of rice production from all causes (typhoons, floods, the "
                     "Pinatubo eruption of 1991, prices, policy); the shock is the El Niño part alone. A value outside "
                     "the 90% range therefore does not mean that the model failed: when other shocks hit, the observed "
                     "loss should differ from the El Niño shock, upwards (2009-10, Typhoons Ondoy and Pepeng) or "
                     "downwards (1986-87 and 1991-92). In the strong El Niños with few other shocks the two are close: "
                     f"1997-98 {_pair(LAB('1997-98'))}, 2015-16 {_pair(LAB('2015-16'))}. Observed inside the range: "
                     f"{n_in} of {n_all} episodes.", ""],
                    ["Overall. The model reproduces the average El Niño effect and the strong episodes taken together; "
                     "single episodes differ from it in both directions, because of other causes and of the exceptional "
                     "1998 drought. The central shocks are expected El Niño effects, and the stress paths give a "
                     "1998-type outcome. These results do not show a weak model; they show what an expected effect can "
                     "and cannot say about a single year.", ""]]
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
        b = PSA[(PSA.episode == e) & (PSA.food_type == obs_name)]
        if qs:
            a, b = a[a.quarter.isin(qs)], b[b.period.isin(qs)]
        return a.shock.sum() / 4, b.observed_loss.sum() / 4
    r97q, o97q = _cmp("Rice", "Rice", "1997-98", ["1998Q1", "1998Q2", "1998Q3"])
    parts = []
    for e in EPS:
        rr, ro = _cmp("Rice", "Rice", e)
        cr, co = _cmp("Corn (net)", "Corn", e)
        parts.append(f"{LAB(e)}: rice {rr:.1%} against {ro:.1%}, corn {cr:.1%} against {co:.1%}")
    big = [e for e in EPS if float(pf_[(pf_.episode == e) & (pf_.food_type == "Rice")].total.iloc[0]) >= 0.05]

    def _group(food, obs_name, sel):
        pr = ob = td = 0.0
        n_in = n = 0
        for e in sel:
            r_ = pf_[(pf_.episode == e) & (pf_.food_type == food)].iloc[0]
            o_ = obs_total(e, obs_name)[0]
            if o_ is None:
                continue
            pr, ob, td, n = pr + r_.total, ob + o_, td + r_.total_today, n + 1
            n_in += int(r_.total_p05 <= o_ <= r_.total_p95)
        return pr, ob, td, n_in, n
    pre_o = [e for e in EPS if int(e[:4]) < 2000 and e != "1997-98"]
    post = [e for e in EPS if int(e[:4]) >= 2000]
    rp = _group("Rice", "Rice", pre_o)
    rq = _group("Rice", "Rice", post)
    ra = _group("Rice", "Rice", EPS)
    cross = (" Across all episodes (sums of the episode totals): before 2000 without 1997-98 ("
             + ", ".join(LAB(e) for e in pre_o) + f") the rice El Niño shock of the time adds to {rp[0]:.1%} against "
             f"{rp[1]:.1%} observed, while the same episodes under today's conditions add to {rp[2]:.1%}; from 2000 the "
             f"shock adds to {rq[0]:.1%} against {rq[1]:.1%} observed. The observed loss is inside the 90% range in "
             f"{ra[3]} of {ra[4]} episodes. So the high sensitivity of rice before 2000 explains 1997-98 but overstates "
             "the other El Niños before 2000, for which today's model is closer to the observed losses: read it as "
             "largely specific to 1997-98 (the severity of that drought, irrigation, or an estimate resting on that one "
             "episode), not as a general feature of the years before 2000. Calibrate on all the episodes together, not on "
             "1997-98 alone.")
    t97 = float(pf_[(pf_.episode == "1997-98") & (pf_.food_type == "Rice")].total_today.iloc[0])
    READ_DIFF = ("The gap between the observed loss and the El Niño shock is partly other causes and partly El Niño "
                 "losses that the model misses; the data cannot separate the two. Totals over the quarters of each "
                 "episode (El Niño shock of the conditions of the time against the observed loss from all causes): "
                 + "; ".join(parts) + ". In the weak episodes the observed losses are dominated by other causes and "
                 "often of the other sign (production above trend): one weak episode tells little, and the comparison "
                 "is meaningful mainly for the episodes with a large El Niño shock (rice: " + ", ".join(LAB(e) for e in big)
                 + "). For rice in 1997-98 the El Niño shock of the time is close to the observed loss "
                 f"({r97q:.1%} against {o97q:.1%} in 1998Q1-Q3). Most of the gap between the replay under today's "
                 f"conditions ({t97:.1%}) and the observed loss comes, for irrigated rice, from its higher sensitivity "
                 "to El Niño before 2000; for rainfed rice a large part of the gap is not explained. The large loss of "
                 "1998Q4 came with the typhoons of October-November 1998." + ev_txt + cross +
                 " The 1998-type path of the 'Worst case' sheets applies the 1998 loss to today's forecast, that is, "
                 "the sensitivity of 1998 to today's rice: it is the upper bound. Typhoon and flood losses enter "
                 "DEFINE-PH through the catastrophe (CAT) shocks, so feeding the observed losses as well would count "
                 "them twice.")
    # observed rice losses here and in 'Food model check' (stored table), for the note on comparing the two
    FMC = pd.read_csv(pathlib.Path(__file__).resolve().parents[1] / "data" / "food_model_check.csv")
    _fm = FMC[FMC.food_type.str.startswith("Rice (palay)")].set_index("episode").observed_loss
    _p1 = lambda v: f"{round(v * 100 + 1e-9, 1):.1f}%"        # rounded as Excel shows it
    CMP_FMC = "; ".join(f"for {LAB(e)}, {_p1(obs_total(e, 'Rice')[0])} here against {_p1(_fm[LAB(e)])} there"
                        for e in ("1997-98", "1991-92") if LAB(e) in _fm.index and obs_total(e, "Rice")[0] is not None)
    ep_list = "; ".join(f"{LAB(e)} ({pf_[pf_.episode == e].path.iloc[0].replace('-', ' to ')})" for e in EPS)
    notes("Past episodes notes", "Past El Niño episodes since 1986 in the conditions of the time (January 2027 revision)", [
        ("Purpose", "For calibrating DEFINE-PH against the economic outcomes of past El Niños: the shocks as they "
         "happened, offered for this purpose in December 2026. The replayed episodes of the other sheets apply each "
         "past El Niño to today's conditions (today's El Niño sensitivity and today's climate), so they are smaller "
         "than the losses at the time, above all for rice before 2000. The shocks here use the conditions of each "
         "episode's own time. They are not scenarios for the current El Niño."),
        ("Relation to the validation", "These shocks come from the models estimated on all the data, the episode "
         "included (in sample). The validation of the forecast model is a different test: each episode is predicted "
         "by the model estimated without it (leave-one-episode-out; sheet 'Food model check', the eight El Niño "
         "episodes of 1991-92 to 2023-24). Both show the same picture: single episodes differ from the model by 10 points or more, in both directions "
         "(1991-92 over-predicted; 1997-98 matched here in sample but under-predicted out of sample, as is 2009-10), "
         "while the "
         "errors average close to zero. That is why the episodes are to be used together, not one by one. The "
         "observed losses of the two sheets answer different questions and cannot be compared one to one. Here: how "
         "much less was produced than the normal trend of production (in % of a year's production, over the "
         "episode's path and the four quarters after it)? In 'Food model check': how much less than the production "
         "the model expects without El Niño (in % of production, over the episode's window, which is longer)? ("
         + CMP_FMC + "). The episodes are also cut by different rules, so the same El Niño can carry "
         "different names (here '2002', there '2002-03')."),
        ("Episodes", "All El Niño episodes since 1986, by one rule on quarterly RONI (mean of the three months): a run "
         "of consecutive quarters with RONI of 0.5 or more, kept if it lasts two quarters or more or peaks at 0.9 or "
         "more; its path is those quarters, and the shocks run to four quarters after it. Episodes (path): "
         + ep_list + ". The rule reproduces the three replayed paths of the delivery. The current El Niño (2026) is "
         "the forecast, not a past episode."),
        ("Food: conditions of the time", "The same model and stored estimates as the other food sheets (central and "
         "200 block-bootstrap draws for the 90% range), with the scenario set in the episode's first year Y_e instead "
         "of 2025: the El Niño effect of that year (for rice, the effect before 2000 up to 1999) and the production "
         "expected without El Niño in Y_e (from 1987, the first data year, for 1986-87). For quarter q: "
         "S_q = 1 - exp(sum_k beta_k(Y_e) x_{q,k}), seasonally scaled as S^D (Eq. 13b). Vegetables and fruits have "
         "data only from 2010: before 2010 their expected production is that of 2010 and their effect the one "
         "estimated on 2010 onward (no change over time is estimated for them), so for them the conditions of the "
         "time differ little from today's. The column 'today's conditions' is the same episode with the delivery's "
         "replay method (2025 conditions)."),
        ("Labour: climate of the time", "The same draws and Hothaps functions as the replayed episodes, with the "
         "WBGT models evaluated in the climate of the episode's first year (t* = Y_e, through the global-temperature "
         "trend) instead of 2026: S_q = 1 - capacity(x^S; t_e) / capacity(0; t_e). The path quarters of the onset "
         "year up to July-September are set to zero, as for the replayed episodes and the forecast."),
        ("Observed food loss, all causes", "NOT an El Niño shock. The deviation of national production from its "
         "trend, whatever the cause: El Niño, typhoons (for example Babs and Loleng in October-November 1998), "
         "prices, inputs and policy. For quarter q of year y: L_q = (T_q - Y_q) / (sum of the four quarters' T of "
         "year y / 4), with T_q a log-linear trend of each quarter fitted on the years Y_e-7 to Y_e+8 within "
         "1987-2025, without the episode's years (Y_e to the year after its last path quarter); for 1997-98 this is "
         "1990-2005 without 1997-1999, as for the 1998 stress factors. Positive = below trend. Rice and corn: PSA "
         "quarterly national production (from 1987, so 1986-87 lacks its 1986 quarters). Vegetables and fruits: by "
         "calendar year only, from the FAOSTAT calorie index (1990-2024) with the same trend rule, L_y = (T_y - Y_y) "
         "/ T_y (sheet 'Past episodes annual'); their quarterly PSA data (from 2010) are too short for a reliable "
         "trend. Sensitivity: with the other moderate and strong El Niño years of the window (a quarter of RONI of "
         "1.0 or more, and the year after) also left out of the trend; empty where fewer than five trend years remain."),
        ("Labour: observed weather", "NOT an observed productivity loss and NOT an El Niño shock: the labour model "
         "run on the weather that actually happened. For each month the observed hourly WBGT V is compared with the "
         "same hours shifted to the normal weather of that year, V + D(r), with D_q = W_hat_q(x = 0; y) - O_q(y) for "
         "the median and 90th percentile (O: observed, W_hat(0; y): the WBGT model with neutral ENSO and the trend "
         "of year y) and D(r) = D50 + (D90 - D50)(r - 50)/40 by hour percentile r: S_q = 1 - capacity(V) / "
         "capacity(V + D). It contains every weather cause (El Niño, other heat, rain and cloud), not the economy; "
         "one realisation, no range; no quarters set to zero. It is the labour counterpart of the observed food loss "
         "and a check of the simulated El Niño weather: an El Niño shock well above it would mean the model "
         "overstates the heat of the episode. The normal of a year includes the warming up to that year. In April-May "
         "2024 the WBGT was about half a degree above its 1991-2020 mean, but that rise is the warming of the climate; "
         "El Niño added little above the normal of 2024, so the loss under the observed weather is small (labour "
         "supplementary report, Section 7.8)."),
        ("Reading the difference", READ_DIFF),
        ("Use in DEFINE-PH", "The shocks delivered for DEFINE-PH are the El Niño shocks only; the observed columns "
         "are context, not shocks. The two kinds of column answer different questions. The observed loss from all "
         "causes is the relevant input where the economy's response to the whole fall in production matters, since "
         "the economy of the time responded to the whole fall, whatever its cause (in 1998 part of the rice fall came "
         "with the typhoons). The El Niño shocks of the conditions of the time are the relevant input for checking "
         "the chain from El Niño to the economy, run as separate scenarios against the outcomes observed, part of the "
         "gap being causes other than El Niño. For rice, the shocks of the time are close to the observed losses in "
         "the strong episodes of 1997-98 (22.4% against 23.3%) and 2015-16 (5.4% against 4.4%), which suggests that "
         "El Niño was the main cause of the losses in those years, although the observed losses also include other "
         "causes, such as the typhoons of late 1998. In the other episodes the observed changes also reflect other causes, such as "
         "typhoons, rainfall, prices and policy, and production data alone cannot split them into an El Niño part "
         "and the rest; in some years these causes add to the loss and in others they offset it (in 1986-87 and "
         "1991-92 the observed losses are smaller than the shocks). For calibration, use 1997-98 and 2015-16 as "
         "targets, and the other episodes as checks rather than targets. These paths are not to be combined with the 90% ranges or the stress paths of the "
         "other sheets, nor added across scenarios. Code: "
         "scripts/forecast/episodes.py, past_episodes.py and observed_episodes.py (branch forecast-auto); "
         "scripts/helpers/make_episode_paths.py, labour_past_episodes.py and labour_observed_weather.py (branch "
         "alper-labour-fixes; workflows labour-past-episodes and labour-observed-weather)."),
    ])
    if HAS_EV:
        ws = wb.create_sheet("Past episodes evidence")
        ws.append(["Rice: the El Niño effect before and after 2000, 1997-98 out of sample, and all episodes against the observed losses"])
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
        for row in ws.iter_rows(min_row=2):
            c = row[0]
            if isinstance(c.value, str) and len(c.value) > 120 and c.value.startswith(("Part ", "Overall")):
                ws.merge_cells(start_row=c.row, start_column=1, end_row=c.row, end_column=6)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                ws.row_dimensions[c.row].height = 15 * (len(c.value) // 95 + 1)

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
    order_sheets += ["Past episodes totals", "Past episodes quarterly"]
    if "Past episodes annual" in wb.sheetnames:
        order_sheets += ["Past episodes annual"]
    order_sheets += ["Past episodes notes"]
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
    "Scenarios": "The El Niño scenarios: the C3S forecast, past El Niños under today's conditions, the unit path",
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
    "Past episodes totals": "Past El Niños since 1986 for calibration: El Niño shocks in the conditions of the time, against today's replay and the observed change from all causes",
    "Past episodes quarterly": "Past El Niños since 1986, quarterly: El Niño shocks in the conditions of the time, observed rice and corn losses (all causes), labour heat-stress loss under the observed weather",
    "Past episodes annual": "Past El Niños, vegetables and fruits by calendar year: El Niño shock against the observed loss (FAOSTAT, all causes) and the noise of the series",
    "Past episodes notes": "Past El Niños: purpose, method (conditions of the time), observed losses, how to read the difference",
    "Past episodes evidence": "Rice: the El Niño effect before and after 2000, 1997-98 predicted without 1997-98, and every episode against its observed loss",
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
