#!/usr/bin/env python3
"""Add the 'Rice early-season check' sheet to a workbook (the DEFINE-PH workbook or the monitoring workbook) from the
CSV of .github/scripts/monitoring/rice_trigger.py, and, in the DEFINE-PH workbook, state in the 'Food notes' row
'Rice and corn, 1998 stress' whether the rice 1998 stress path is the recommended rice shock this month.

  python add_rice_trigger_sheet.py WORKBOOK RICE_TRIGGER_CSV [AFTER_SHEET]
Added on 26 December 2026.
"""
import pathlib
import sys

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

B, N = Font(bold=True, size=10), Font(size=10)
HEAD = PatternFill("solid", fgColor="FFF3F3F3")
MARK = PatternFill("solid", fgColor="FFFDE9D9")
SHEET = "Rice early-season check"

EVIDENCE = [  # year, El Nino, index (% of 1991-2020), rice area change, source
    ("1983", "1982–83 (strong), decay year", "Annual harvested area −9.4% against 1978–82 (FAOSTAT)"),
    ("1998", "1997–98 (strong), decay year", "Annual harvested area −14.3% against 1993–97 (FAOSTAT); second half "
     "−13.4% against the five years before (PSA)"),
    ("2026", "2026–27, onset year", "Second-half harvested area −12.6% against 2021–25 (PSA: Q3 actual, Q4 forecast "
     "of 1 November 2026); yield −0.9%"),
]

NOTES = [
    ("What this checks", "The April–July rainfall of the Luzon rice regions (Ilocos, Cagayan Valley, Central Luzon, "
     "Calabarzon, MIMAROPA, Bicol, Cordillera; ERA5, weighted by harvested palay area), in % of its 1991–2020 mean. "
     "This is the planting season of the wet-season crop, harvested in Q3 and Q4."),
    ("Why", "Since 1979, the April–July rainfall of the Luzon rice regions fell 30% or more below normal only in 1983, "
     "1998 and 2026, each time in an El Niño, and each time the harvested rice area fell sharply (table above). In "
     "the years just above the threshold (2007 −25%, 1987 −24%, 1993 −21%) it did not. The models of this workbook "
     "work through yields and the average response of past episodes; they cannot learn a threshold seen in two past "
     "years. In 2026, rice production in 2026Q3 fell about 18% on 2025Q3 (PSA), almost all through the harvested "
     "area (−17.6%; yield −0.2%), while the central rice shock of 2026Q3 is close to zero."),
    ("Rule", "When the index reaches −30% in an El Niño year (onset or decay year), the 'Rice, 1998 stress' path of "
     "'Food sensitivity paths' is the recommended rice shock for DEFINE-PH, in place of the central rice path. The "
     "rule is about rice only: corn is grown mostly in Mindanao, where April–July 2026 was wetter than normal."),
    ("Caveats", "Two past cases, so the threshold is a judgement, not an estimate; 2026 is just past it (−30.9%). "
     "Part of the fall in planted area in 2026 is put by the Department of Agriculture on fuel and fertiliser costs, "
     "and 1998 also had the Asian financial crisis, so not all of the area loss is weather. The 1998 path is scaled to "
     "the 1998 national loss in 1998Q1–Q3; it carries the whole of that loss, El Niño and other causes."),
    ("Updated", "Monthly by the monitoring run (ERA5, with the preliminary ERA5T of the latest months); the index of a "
     "year is final once its July is in. Script: .github/scripts/monitoring/rice_trigger.py."),
]


def pct(x):
    return f"{x:+.1f}%".replace("-", "−")


def main(path, csv, after=None):
    d = pd.read_csv(csv)
    wb = openpyxl.load_workbook(path)
    if SHEET in wb.sheetnames:
        del wb[SHEET]
    pos = wb.sheetnames.index(after) + 1 if after and after in wb.sheetnames else len(wb.sheetnames)
    ws = wb.create_sheet(SHEET, pos)
    cur = d.iloc[-1]
    if cur.reached:
        status = (f"{int(cur.year)}: April–July rainfall of the Luzon rice regions {pct(cur.luzon_apr_jul_rain_pct)} "
                  f"of normal, at or below the threshold of −30%. Use the 'Rice, 1998 stress' path "
                  "of 'Food sensitivity paths' as the rice shock.")
    elif cur.months_observed < 4:
        status = (f"{int(cur.year)}: {int(cur.months_observed)} of the four months observed, "
                  f"{pct(cur.luzon_apr_jul_rain_pct)} of normal so far (threshold −30%).")
    else:
        status = (f"{int(cur.year)}: April–July rainfall of the Luzon rice regions {pct(cur.luzon_apr_jul_rain_pct)} "
                  f"of normal, above the threshold of −30%. The central rice path applies.")
    ws.cell(1, 1, "Rice: early-season rainfall in Luzon and the 1998 stress path").font = Font(bold=True, size=12)
    c = ws.cell(2, 1, status)
    c.font, c.fill = Font(bold=True, size=10), MARK
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=5)
    ws.row_dimensions[2].height = 30
    c.alignment = Alignment(wrap_text=True, vertical="top")

    r = 4
    ws.cell(r, 1, "Past cases at or below the threshold since 1979").font = B
    for j, h in enumerate(["Year", "El Niño", "April–July rainfall, Luzon rice regions (% of 1991–2020)",
                           "Rice harvested area"], 1):
        c = ws.cell(r + 1, j, h)
        c.font, c.fill, c.alignment = B, HEAD, Alignment(wrap_text=True, vertical="top")
    idx = d.set_index("year").luzon_apr_jul_rain_pct
    for i, (y, e, a) in enumerate(EVIDENCE, r + 2):
        for j, v in enumerate([int(y), e, idx.get(int(y)) / 100 if int(y) in idx.index else None, a], 1):
            c = ws.cell(i, j, v)
            c.font, c.alignment = N, Alignment(wrap_text=True, vertical="top")
            if j == 3:
                c.number_format = "+0.0%;-0.0%"
        ws.row_dimensions[i].height = 30
    r = r + 2 + len(EVIDENCE) + 1
    ws.cell(r, 1, "Notes").font = B
    for k, (a, b) in enumerate(NOTES, r + 1):
        ws.cell(k, 1, a).font = B
        c = ws.cell(k, 2, b)
        c.font, c.alignment = N, Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=k, start_column=2, end_row=k, end_column=5)
        ws.row_dimensions[k].height = max(30, 15 * (len(b) // 105 + 1))
    r = r + len(NOTES) + 2
    ws.cell(r, 1, "All years").font = B
    for j, h in enumerate(["Year", "Months of April–July observed",
                           "April–July rainfall, Luzon rice regions (% of 1991–2020)", "At or below the threshold"], 1):
        c = ws.cell(r + 1, j, h)
        c.font, c.fill, c.alignment = B, HEAD, Alignment(wrap_text=True, vertical="top")
    for i, row in enumerate(d.itertuples(index=False), r + 2):
        vals = [row.year, row.months_observed, row.luzon_apr_jul_rain_pct / 100, "yes" if row.reached else ""]
        for j, v in enumerate(vals, 1):
            c = ws.cell(i, j, v)
            c.font = N
            if j == 3:
                c.number_format = "+0.0%;-0.0%"
            if row.reached:
                c.fill = MARK
    for col, w in zip("ABCDE", (22, 30, 24, 60, 20)):
        ws.column_dimensions[col].width = w

    # DEFINE-PH workbook: say in the 1998 stress note what applies this month
    if "Food notes" in wb.sheetnames:
        fn = wb["Food notes"]
        for row in fn.iter_rows(min_col=1, max_col=2):
            if row[0].value == "Rice and corn, 1998 stress":
                text = str(row[1].value).split(" Rice early-season check:")[0]
                if cur.reached:
                    text = text.replace("A 1998-type outcome for stress runs, not the expected one:",
                                        "A 1998-type outcome:")
                add = (" Rice early-season check: the April–July rainfall of the Luzon rice regions was "
                       f"{pct(cur.luzon_apr_jul_rain_pct)} of normal in {int(cur.year)}"
                       + (", at or below the threshold of −30% reached since 1979 only in 1983 and 1998, when rice area fell "
                          "9–14%; the rice 1998 stress path is therefore the recommended rice shock this month (sheet "
                          "'Rice early-season check')." if cur.reached else
                          "; the threshold of −30% is not reached and the central rice path applies (sheet 'Rice "
                          "early-season check')."))
                row[1].value = text + add
                fn.row_dimensions[row[1].row].height = max(fn.row_dimensions[row[1].row].height or 15,
                                                           15 * (len(text + add) // 110 + 1))
    if "Contents" in wb.sheetnames:
        ct = wb["Contents"]
        names = [ct.cell(i, 1).value for i in range(1, ct.max_row + 1)]
        if SHEET not in names:
            for i in range(1, ct.max_row + 1):
                if ct.cell(i, 1).value == "Food model check":
                    ct.insert_rows(i + 1)
                    ct.cell(i + 1, 1, SHEET).font = N
                    ct.cell(i + 1, 2, "April–July rainfall of the Luzon rice regions against the threshold at which "
                            "the rice 1998 stress path becomes the recommended rice shock").font = N
                    break
    wb.save(path)
    print(status)


if __name__ == "__main__":
    main(*sys.argv[1:4])
