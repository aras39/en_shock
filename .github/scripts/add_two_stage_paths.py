#!/usr/bin/env python3
"""Put the two-stage timing paths (rice, corn) of the current forecast into the combined DEFINE-PH workbook.

The monthly update does not recompute the two-stage paths and keeps those of the November 2026 forecast. When the
two-stage chain has been run for the current forecast (chain_two_stage.py on that forecast's stage-1 weather), this
replaces them: the current forecast's rows of 'Food sensitivity paths' get the two columns, the November rows go,
and 'Food totals' and 'Food notes' are updated.

  python add_two_stage_paths.py WORKBOOK TWO_STAGE_SHOCKS_CSV "C3S forecast, Dec 2026"
"""
import sys

import openpyxl
import pandas as pd

NOV = "C3S forecast, Nov 2026"
COLS = {"Rice, two-stage timing (sensitivity)": "palay", "Corn, two-stage timing (sensitivity)": "corn"}


def main(path, csv, label):
    t = pd.read_csv(csv)
    t = t[t.variant == "main (from 2000)"].set_index(["crop", "scenario_q"])["S_D"]
    wb = openpyxl.load_workbook(path)
    ws = wb["Food sensitivity paths"]
    head = [c.value for c in ws[2]]
    jq = head.index("Quarter")
    jc = {head.index(h): crop for h, crop in COLS.items()}
    for r in range(ws.max_row, 2, -1):
        if ws.cell(r, 1).value == NOV:
            ws.delete_rows(r)
    tot = {}
    for r in range(3, ws.max_row + 1):
        if ws.cell(r, 1).value != label:
            continue
        q = ws.cell(r, jq + 1).value
        for j, crop in jc.items():
            v = t.get((crop, q))
            if v is None and q < min(k[1] for k in t.index if k[0] == crop):   # before the first two-stage quarter
                v = 0.0
            ws.cell(r, j + 1).value = None if v is None else round(float(v), 5)
            tot[crop] = tot.get(crop, 0.0) + (0.0 if v is None else float(v))
    ft = wb["Food totals"]
    for r in range(1, ft.max_row + 1):
        if ft.cell(r, 1).value == NOV and ft.cell(r, 2).value in COLS:
            ft.cell(r, 1).value = label
            ft.cell(r, 3).value = round(tot[COLS[ft.cell(r, 2).value]] / 4, 5)
    direct = {}
    for r in range(1, ft.max_row + 1):
        if ft.cell(r, 1).value == label and ft.cell(r, 2).value in ("Rice", "Corn (net)"):
            direct[ft.cell(r, 2).value] = [ft.cell(r, c).value for c in (3, 4, 5)]
    rice, corn = tot["palay"] / 4, tot["corn"] / 4
    inside = all(lo <= v <= hi for v, (_, lo, hi) in ((rice, direct["Rice"]), (corn, direct["Corn (net)"])))
    month = label.replace("C3S forecast, ", "")
    for a, b in {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "Jun": "June", "Jul": "July",
                 "Aug": "August", "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}.items():
        month = month.replace(a + " ", b + " ") if month.startswith(a + " ") else month
    notes = wb["Food notes"]
    for r in range(1, notes.max_row + 1):
        k, cell = notes.cell(r, 1).value, notes.cell(r, 2)
        if k == "Check with the two-stage approach":
            cell.value = (f"The two-stage approach (climate indices to weather to production) was run again for the C3S "
                          f"forecast of {month}, with that forecast's simulated weather. Its totals are "
                          f"{'inside' if inside else 'outside'} the 90% range of the direct approach (rice "
                          f"{rice:.1%}, range {direct['Rice'][1]:.1%} to {direct['Rice'][2]:.1%}; corn {corn:.1%}, "
                          f"range {direct['Corn (net)'][1]:.1%} to {direct['Corn (net)'][2]:.1%}), so only the direct "
                          f"shocks are delivered as central estimates. The two-stage paths are in the 'Sensitivity "
                          f"paths' sheet.")
        elif k == "Sensitivity paths" and cell.value:
            cell.value = cell.value.split(" For the current forecast the two-stage timing paths")[0]
        elif k == "Rice and corn, timing sensitivity" and cell.value:
            v = cell.value
            i = v.find("(C3S forecast of")
            j = v.find("production)", i)
            if i >= 0 and j > i:
                cell.value = (v[:i] + f"(C3S forecast of {month}: rice {rice:.1%} against {direct['Rice'][0]:.1%}, "
                              f"corn {corn:.1%} against {direct['Corn (net)'][0]:.1%} of a year's production)"
                              + v[j + len('production)'):]).replace("For corn there is no loss in 2028Q1", "For corn there is almost no loss in 2028Q1")
    wb.save(path)
    print(f"two-stage totals: rice {rice:.2%} (direct {direct['Rice'][0]:.2%}), corn {corn:.2%} "
          f"(direct {direct['Corn (net)'][0]:.2%}); inside the 90% range: {inside}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
