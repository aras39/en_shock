#!/usr/bin/env python3
"""Add the 'Food model check' sheet to the combined DEFINE-PH workbook: the leave-one-episode-out check of the direct
food model on past El Ninos (.github/data/food_model_check.csv). The check does not change with the forecast, so the
table is stored; it was added by hand to the workbook of 24 December 2026 and is now part of the monthly update
(25 December 2026, with 1991-92, a strong El Nino by the RONI; 27 December 2026, all eight El Nino episodes of the
validation of 6 December 2026).

  python add_food_model_check.py WORKBOOK
"""
import copy
import pathlib
import sys

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

DATA = pathlib.Path(__file__).resolve().parents[1] / "data" / "food_model_check.csv"
B, N = Font(bold=True, size=10), Font(size=10)
HEAD = PatternFill("solid", fgColor="FFF3F3F3")
TITLE = ("Model check: observed against predicted food production losses in past El Niño episodes (each episode left "
         "out of the estimation)")
HEADER = ["Food type", "Episode", "Observed loss", "Predicted loss (model estimated without the episode)",
          "Error (predicted − observed), percentage points"]
NOTES = [
    ("What this shows", "For each past El Niño episode, the food production model was estimated again without that "
     "episode, and its predicted loss is compared with the loss observed in the data of the Philippine Statistics "
     "Authority (PSA). This is an out-of-sample check: the model has not seen the episode it predicts. The model is "
     "the one used for the shocks in this workbook (direct approach, RONI only)."),
    ("Episodes", "All eight El Niño episodes inside the production data (from 1987; quarters with quarterly RONI of "
     "0.5 or more): 1991–92, 1994–95, 1997–98, 2002–03, 2009–10, 2015–16, 2018–19 and 2023–24. By the RONI, an El "
     "Niño with a monthly peak of 2 or more is strong: 1991–92, 1997–98 and 2015–16. 1991–92 overlaps the eruption "
     "of Pinatubo (June 1991), which the model controls for. (The 'Past episodes' sheets also give 2004 and 2006, "
     "short episodes of one or two quarters, which this check does not use.)"),
    ("Unit", "Loss in % of production on the model's neutral path (RONI = 0) over the episode and the quarters after "
     "it, for all regions (1991–92: 1991Q1 to 1993Q1). This is not the same unit as the totals in 'Food totals' (% of "
     "a year's production), so the two cannot be compared directly."),
    ("Rice", "Rice is estimated separately for irrigated and rainfed palay. The combined rows weight them by their "
     "share of national palay production in the two years of each episode (irrigated about 72 to 77%)."),
    ("Vegetables and fruits", "Quarterly data start in 2010, so only 2015–16, 2018–19 and 2023–24 can be checked. The 1998 "
     "losses in the annual data of the Food and Agriculture Organization (FAOSTAT) are used for the stress paths "
     "instead (see 'Food sensitivity paths')."),
    ("Result", "Over the eight episodes the errors go both ways and average about zero (mean error −1.2 points for "
     "irrigated rice, 0.0 for rainfed rice, −1.0 for corn), so the model is not biased in one direction; but single "
     "episodes differ by 10 points or more (mean absolute error 3.0, 6.9 and 5.2 points). For 1997–98, the most "
     "severe drought, the model under-predicts the loss of rainfed rice (11% against 28%) and of corn (a small gain "
     "against a 5% loss), while irrigated rice is close (11% against 14%). 2009–10 is also under-predicted (rice 0.4% "
     "against 11%), and 2002–03 for corn (5% against 19%). 1991–92 is over-predicted (rice 16% against 12%, corn a "
     "6% loss against a 4% gain). Against the FAOSTAT national data, the "
     "strong El Niños since 1965 cost more than the model gives in all but one case. The central shocks therefore "
     "describe an average strong El Niño; for a 1997–98-type drought, use the stress paths, including the rice and "
     "corn 1998 stress paths of 'Food sensitivity paths'."),
    ("Crop model check", "Process-based crop models of the Inter-Sectoral Impact Model Intercomparison Project "
     "(ISIMIP3a, 13 models, 1961–2016), which hold planted area fixed and assume full irrigation, show small "
     "weather-only yield losses in El Niño years, except for the dry-season rainfed rice crop. The production data "
     "used for the shocks also capture area not planted and reduced irrigation water, which account for most of the "
     "loss in strong El Niño years. The stress paths describe a strong El Niño in which these channels act as in "
     "1997–98 (check of 26 December 2026)."),
    ("Source", "Leave-one-episode-out validation of the agricultural model (Supplementary Report on the agricultural "
     "results, Table 2a and the corresponding tables for corn, vegetables and fruits; section 8.4 and Table 32 for all "
     "eight episodes; scripts/alper_validate_more.py and outputs/alper_validation_more/ on branch "
     "alper-agri-growing-window, 6 December 2026). The combined rice rows weight irrigated and rainfed palay by their "
     "share of national production in the two years of each episode."),
]


def main(path):
    d = pd.read_csv(DATA)
    wb = openpyxl.load_workbook(path)
    if "Food model check" in wb.sheetnames:
        del wb["Food model check"]
    ws = wb.create_sheet("Food model check", wb.sheetnames.index("Food notes") + 1)
    ws.cell(1, 1, TITLE).font = Font(bold=True, size=12)
    for j, h in enumerate(HEADER, 1):
        c = ws.cell(2, j, h)
        c.font, c.fill, c.alignment = B, HEAD, Alignment(wrap_text=True, vertical="top")
    for i, r in enumerate(d.itertuples(index=False), 3):
        for j, v in enumerate(r, 1):
            c = ws.cell(i, j, v)
            c.font = N
            if j in (3, 4):
                c.number_format = "0.0%"
            if j == 5:
                c.number_format = "0.0"
    r0 = 3 + len(d) + 1
    ws.cell(r0, 1, "Notes").font = B
    for k, (a, b) in enumerate(NOTES, r0 + 1):
        ws.cell(k, 1, a).font = B
        c = ws.cell(k, 2, b)
        c.font, c.alignment = N, Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=k, start_column=2, end_row=k, end_column=5)
        ws.row_dimensions[k].height = max(30, 15 * (len(b) // 110 + 1))
    for col, w in zip("ABCDE", (44, 12, 14, 30, 30)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A3"
    if "Contents" in wb.sheetnames:
        ct = wb["Contents"]
        names = [ct.cell(r, 1).value for r in range(1, ct.max_row + 1)]
        if "Food model check" not in names and "Food notes" in names:
            r = names.index("Food notes") + 2
            ct.insert_rows(r)
            ct.cell(r, 1, "Food model check").hyperlink = "#'Food model check'!A1"
            ct.cell(r, 1).font = copy.copy(ct.cell(r - 1, 1).font)
            ct.cell(r, 2, "Food production: observed against predicted losses in past El Niño episodes "
                          "(out-of-sample check)").font = copy.copy(ct.cell(r - 1, 2).font)
    wb.save(path)


if __name__ == "__main__":
    main(sys.argv[1])
