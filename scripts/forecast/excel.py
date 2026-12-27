"""Write the delivery workbook for a new forecast: version 2 of the workbook (6 December 2026) is the template;
the rows of the C3S forecast are replaced in every sheet, the other scenarios are kept as they are, and the
texts that describe the forecast are rewritten."""
import copy
import re
from pathlib import Path

import openpyxl
import pandas as pd

DATA_SHEETS = ["Totals", "Quarterly shocks", "Quarterly ranges", "Stress paths"]


def _style(cell):
    return dict(font=copy.copy(cell.font), number_format=cell.number_format, alignment=copy.copy(cell.alignment),
                border=copy.copy(cell.border), fill=copy.copy(cell.fill))


def _replace_rows(ws, label, new_rows):
    header = [c.value for c in ws[2]]
    ncol = len(header)
    styles = [_style(ws.cell(3, j + 1)) for j in range(ncol)]
    old = [[c.value for c in row[:ncol]] for row in ws.iter_rows(min_row=3, max_row=ws.max_row)]
    old = [r for r in old if r[0] is not None and not str(r[0]).startswith("C3S forecast")]
    rows = [[label] + [r.get(h) for h in header[1:]] for r in new_rows] + old
    for r in range(3, ws.max_row + 1):
        for j in range(ncol):
            ws.cell(r, j + 1).value = None
    for i, vals in enumerate(rows):
        for j, v in enumerate(vals):
            c = ws.cell(3 + i, j + 1)
            v = v.item() if hasattr(v, "item") else v
            c.value = round(v, 6) if isinstance(v, float) else v
            for k, s in styles[j].items():
                setattr(c, k, copy.copy(s))
    if ws.max_row > 2 + len(rows):
        ws.delete_rows(3 + len(rows), ws.max_row - 2 - len(rows))


NOV = "C3S forecast, Nov 2026"
# 1998 stress factors: vegetables and fruits, FAOSTAT 1998 loss below trend / model loss in 1998 (supplementary report,
# Table 11a and section 8.2); rice and corn, PSA 1998Q1-Q3 loss below trend / model loss in the same quarters
# (scripts/check_1998_stress_rice_corn.py, outputs/tables/stress_1998_rice_corn.csv; 25 Dec 2026)
STRESS_K = {"Vegetables": 3.17 / 0.39, "Fruits": 6.32 / 1.41}
_K = pd.read_csv(Path(__file__).resolve().parents[2] / "outputs/tables/stress_1998_rice_corn.csv")
_K = _K[_K.window.str.contains("main")].set_index("crop").factor
STRESS_K.update({"Rice": float(_K["rice"]), "Corn (net)": float(_K["corn"])})
SENS_HEAD = "Sensitivity and stress paths"


def _cut_block(ws):
    """Remove the sensitivity block at the end of 'Totals' (blank row, header, rows) and return it."""
    start = next((r for r in range(3, ws.max_row + 1) if str(ws.cell(r, 1).value or "").startswith(SENS_HEAD)), None)
    if start is None:
        return None
    ncol = ws.max_column
    head = (ws.cell(start, 1).value, _style(ws.cell(start, 1)))
    rows = [[ws.cell(r, j + 1).value for j in range(ncol)] for r in range(start + 1, ws.max_row + 1)]
    styles = [_style(ws.cell(start + 1, j + 1)) for j in range(ncol)]
    ws.delete_rows(start - 1, ws.max_row - start + 2)
    return head, rows, styles


def _put(ws, r, vals, styles):
    for j, v in enumerate(vals):
        c = ws.cell(r, j + 1)
        v = v.item() if hasattr(v, "item") else v
        c.value = round(v, 6) if isinstance(v, float) else v
        for k, st in styles[j].items():
            setattr(c, k, copy.copy(st))


def _totals_block(ws, block, label, tabs):
    head, rows, styles = block
    t = tabs["Totals"].set_index("Food type")
    out = []
    for r in rows:
        if r[0] is None:
            continue
        name = str(r[1])
        if str(r[0]).startswith("C3S forecast") and "1998 stress" in name:
            k = STRESS_K[name.split(",")[0]]
            x = t.loc[name.split(",")[0]]
            r = [label, name, x["Total loss"] * k, x["90% range, low"] * k, x["90% range, high"] * k] + r[5:]
        out.append(r)
    r0 = ws.max_row + 2
    c = ws.cell(r0, 1, head[0])
    for k, st in head[1].items():
        setattr(c, k, copy.copy(st))
    for i, r in enumerate(out):
        _put(ws, r0 + 1 + i, r, styles)


def _sensitivity(ws, label, tabs):
    """C3S rows of the 'Sensitivity paths' sheet: the vegetable and fruit 1998 stress paths are the new central
    paths times the 1998 factors; the two-stage timing paths (rice, corn) are not recomputed monthly, so they
    are kept for the November 2026 forecast (rows labelled with that forecast) and left blank for a newer one."""
    header = [c.value for c in ws[2]]
    ncol = len(header)
    styles = [_style(ws.cell(3, j + 1)) for j in range(ncol)]
    two = [j for j, h in enumerate(header) if h and "two-stage" in str(h)]
    stress = {j: str(h).split(",")[0] for j, h in enumerate(header) if h and "1998 stress" in str(h)}
    old = [[c.value for c in row[:ncol]] for row in ws.iter_rows(min_row=3, max_row=ws.max_row)]
    old = [r for r in old if r[0] is not None]
    nov = {r[1]: r for r in old if r[0] == NOV}
    keep = [r for r in old if not str(r[0]).startswith("C3S forecast")]
    q = tabs["Quarterly shocks"]
    new = []
    for _, x in q.iterrows():
        row = [label, x["Quarter"], x["Quarters from start"], x["In El Niño path"]] + [None] * (ncol - 4)
        for j in two:
            row[j] = nov[x["Quarter"]][j] if (label == NOV and x["Quarter"] in nov) else None
        for j, cat in stress.items():
            row[j] = x[cat] * STRESS_K[cat]
        new.append(row)
    if label != NOV:
        for r in old:
            if r[0] == NOV:
                new.append([r[k] if (k < 4 or k in two) else None for k in range(ncol)])
    rows = new + keep
    for r in range(3, ws.max_row + 1):
        for j in range(ncol):
            ws.cell(r, j + 1).value = None
    for i, vals in enumerate(rows):
        _put(ws, 3 + i, vals, styles)
    if ws.max_row > 2 + len(rows):
        ws.delete_rows(3 + len(rows), ws.max_row - 2 - len(rows))


# Names of the past episodes under today's conditions (January 2027 revision, Alper 27 Dec 2026): the template's
# "1997–98 replayed" did not say which of the two versions of an episode it is, now that the workbook also gives the
# episodes in the conditions of their own time.
EPISODE_NAMES = {f"{y} replayed": f"{y} El Niño under today's conditions" for y in ("1997–98", "2015–16", "2023–24")}


def rename_episodes(wb):
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value in EPISODE_NAMES:
                    c.value = EPISODE_NAMES[c.value]


def write(template, out, label, tabs, info, version):
    wb = openpyxl.load_workbook(template)
    rename_episodes(wb)
    block = _cut_block(wb["Totals"])
    for name in DATA_SHEETS:
        _replace_rows(wb[name], label, tabs[name].to_dict("records"))
    if block:
        _totals_block(wb["Totals"], block, label, tabs)
    if "Sensitivity paths" in wb.sheetnames:
        _sensitivity(wb["Sensitivity paths"], label, tabs)
    sc = wb["Scenarios"]
    for r in range(3, sc.max_row + 1):
        if str(sc.cell(r, 1).value or "").startswith("C3S forecast"):
            sc.cell(r, 1).value = label
            sc.cell(r, 2).value = f"{info['peak_q']:.1f} ({info['peak_quarter']})"
            sc.cell(r, 3).value = scenario_text(info)
    notes = wb["Notes"]
    if "forecast_spread" in info:
        _forecast_notes(notes, info)
    for r in range(3, notes.max_row + 1):
        topic, cell = notes.cell(r, 1).value, notes.cell(r, 2)
        if topic == "Scenarios":
            cell.value = re.sub(r"the C3S forecast of \w+ \d{4}", f"the C3S forecast of {info['issue_long']}",
                                cell.value)
        elif topic == "Use in stress scenarios":
            cell.value = stress_text(info, tabs)
        elif topic == "Check with the two-stage approach":
            cell.value = ("The two-stage approach (climate indices to weather to production) gave totals inside the 90% "
                          "range of the direct approach for every scenario of the version of 3 December 2026 (C3S "
                          "forecast of November 2026), so only the direct shocks are delivered. The monthly forecast "
                          "update recomputes the direct shocks only; the two-stage check is not repeated. For rice "
                          "and corn, the two-stage paths are given in the 'Sensitivity paths' sheet.")
        elif topic == "Sensitivity paths" and label != NOV:
            cell.value = cell.value.rstrip() + (" For the current forecast the two-stage timing paths are not recomputed "
                                                "each month: the rows labelled 'C3S forecast, Nov 2026' give them for the "
                                                "November 2026 forecast.")
        elif topic in ("Corn, timing sensitivity", "Rice and corn, timing sensitivity"):
            cell.value = cell.value.replace("(C3S forecast: ", "(C3S forecast of November 2026: ")
        elif topic == "Vegetables and fruits, 1998 stress":
            t = tabs["Totals"].set_index("Food type")["Total loss"]
            cell.value = re.sub(r"C3S forecast[^:]*totals: vegetables [0-9.]+% \(central [0-9.]+%\), fruits [0-9.]+% "
                                r"\(central [0-9.]+%\)",
                                f"C3S forecast of {info['issue_long']} totals: vegetables "
                                f"{t['Vegetables'] * STRESS_K['Vegetables'] * 100:.1f}% (central {t['Vegetables'] * 100:.1f}%), "
                                f"fruits {t['Fruits'] * STRESS_K['Fruits'] * 100:.1f}% (central {t['Fruits'] * 100:.1f}%)",
                                cell.value)
        elif topic == "Rice and corn, 1998 stress":
            t = tabs["Totals"].set_index("Food type")["Total loss"]
            cell.value = re.sub(r"C3S forecast[^:]*totals: rice [0-9.]+% \(central [0-9.]+%\), corn [0-9.]+% "
                                r"\(central [0-9.]+%\)",
                                f"C3S forecast of {info['issue_long']} totals: rice "
                                f"{t['Rice'] * STRESS_K['Rice'] * 100:.1f}% (central {t['Rice'] * 100:.1f}%), "
                                f"corn {t['Corn (net)'] * STRESS_K['Corn (net)'] * 100:.1f}% (central {t['Corn (net)'] * 100:.1f}%)",
                                cell.value)
            if "El Niño part alone" not in cell.value:      # 26 Dec 2026: the factor checked on the El Niño part
                cell.value = cell.value.rstrip() + " " + RICE_98_PART
        elif topic == "Stress paths":
            cell.value = re.sub(r":\s*for rice, the stress path spreads the loss[^.]*\.", ".", cell.value)
        elif topic == "Version":
            cell.value = version
    wb.save(out)


RICE_98_PART = ("Measured by the El Niño part alone (the weather that the model links to the RONI), the rice "
                "loss of 1998Q1–Q3 is 3.07 times the central shock, close to the factor of 3.05 fitted to the total "
                "loss: the rice path is a 1998-type El Niño. The central shock replays 1997–98 under today's "
                "conditions, with the smaller El Niño effect on rice since 2000, so the ratio holds both the model's "
                "under-prediction and that change: the path is a 1998-type El Niño that hits today's rice sector as "
                "hard as it hit the sector of 1998 (Supplementary Report, update of 26 December 2026, Section 6).")


RANGE_ADD = (" For the C3S forecast, each of the 200 draws also uses one of the C3S member paths (each member equally "
             "often), so its range includes the uncertainty of the forecast as well as that of the estimates.")
STRESS_ADD = (" For the C3S forecast, the draws include the spread of the C3S members, so the stress path also "
              "covers a forecast El Niño stronger than the median.")


def _forecast_notes(notes, info):
    """'90% range' and 'Stress paths' notes say that the forecast range includes the C3S members; the
    'Forecast uncertainty' note gives the spread of the members alone."""
    fs = info["forecast_spread"]
    txt = ("The central shocks of the C3S forecast use the median path of the C3S members. With the estimates at "
           f"their central values, the {info['n_member_paths']} member paths give total losses of "
           + "; ".join(f"{c.lower()} {lo * 100:.1f}% to {hi * 100:.1f}%" for c, (lo, hi, _) in fs.items()
                       if c in ("Rice", "Corn (net)", "Vegetables", "Fruits"))
           + " of a year's production (5th to 95th percentiles). The mean over the members differs from the "
           f"central shock by at most {max(abs(m - info['central'][cat]) for cat, (_, _, m) in fs.items()) * 100:.1f} "
           "percentage points, so the forecast spread changes the ranges and stress paths much less than the "
           "uncertainty of the estimates does.")
    rows = {notes.cell(r, 1).value: r for r in range(3, notes.max_row + 1)}
    for topic, add in (("90% range", RANGE_ADD), ("Stress paths", STRESS_ADD)):
        if topic in rows:
            c = notes.cell(rows[topic], 2)
            if add.strip() not in c.value:
                c.value = c.value.rstrip() + add
    if "Forecast uncertainty" in rows:
        notes.cell(rows["Forecast uncertainty"], 2).value = txt
    else:
        r = rows["90% range"] + 1
        notes.insert_rows(r, 1)
        for j, v in ((1, "Forecast uncertainty"), (2, txt)):
            c = notes.cell(r, j, v)
            ref = notes.cell(r - 1, j)
            c.font, c.alignment = copy.copy(ref.font), copy.copy(ref.alignment)
        notes.row_dimensions[r].height = 80


def scenario_text(i):
    peak = ("Its peak is above any value since 1950." if i["peak_q"] > 2.25 else
            "Its peak is below the 1997Q4 peak (2.25), the highest quarterly value since 1950.")
    return (f"The current El Niño. The Relative Oceanic Niño Index (RONI) is observed up to {i['obs_last']}, then "
            f"follows the median of the {i['issue_long']} forecasts of the Copernicus Climate Change Service (C3S), "
            f"the European Union's climate service, using 10 members from each of {i['n_systems']} seasonal "
            f"forecasting systems ({i['n_members']} members in all). At the monthly peak in {i['peak_month']}, the "
            f"members range from about {i['peak_q10']:.1f} to {i['peak_q90']:.1f} (10th to 90th percentiles). The "
            f"path declines to zero by {i['zero_month']}. It starts at the El Niño onset ({i['onset']}): the 2025–26 "
            f"La Niña before it belongs to the baseline. {peak}")


def stress_text(i, tabs):
    def comb(cat):
        r = tabs["Quarterly ranges"]
        return r[r["Food type"] == cat]["90% range, high"].sum() / 4 * 100

    def p95(cat):
        t = tabs["Totals"].set_index("Food type")
        return t.loc[cat, "90% range, high"] * 100
    above = ("is above any value since 1950 (2.25 in 1997Q4). The direct model extrapolates the response of past "
             "episodes, and" if i["peak_q"] > 2.25 else
             "is below the 1997Q4 peak (2.25), the highest since 1950, but")
    return (f"The forecast El Niño peak (quarterly RONI of {i['peak_q']:.1f} in {i['peak_quarter']}) {above} the "
            "validation on all eight El Niño episodes in the data shows errors of 10 points or more in single "
            "episodes, in both directions (1997–98 and 2009–10 under-predicted, 1991–92 over-predicted). For "
            "stress runs, use the 'Stress paths' sheet rather than the central shocks. Do not combine the quarterly 90% ranges of the 'Quarterly ranges' sheet into one path: all "
            "quarters are unlikely to be at the upper end of their range at the same time, and such a path gives a "
            f"total loss well above the 95th percentile (for the C3S forecast, {comb('Rice'):.1f}% against "
            f"{p95('Rice'):.1f}% of a year's production for rice, and {comb('Corn (net)'):.1f}% against "
            f"{p95('Corn (net)'):.1f}% for corn). For a 1998-type drought, use the 1998 stress paths of the "
            "'Sensitivity paths' sheet: past strong El Niños cost more than the direct model gives.")
