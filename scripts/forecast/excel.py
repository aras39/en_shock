"""Write the delivery workbook for a new forecast: the workbook delivered on 3 December 2026 is the template;
the rows of the C3S forecast are replaced in every sheet, the other scenarios are kept as they are, and the
texts that describe the forecast are rewritten."""
import copy
import re

import openpyxl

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


def write(template, out, label, tabs, info, version):
    wb = openpyxl.load_workbook(template)
    for name in DATA_SHEETS:
        _replace_rows(wb[name], label, tabs[name].to_dict("records"))
    sc = wb["Scenarios"]
    for r in range(3, sc.max_row + 1):
        if str(sc.cell(r, 1).value or "").startswith("C3S forecast"):
            sc.cell(r, 1).value = label
            sc.cell(r, 2).value = f"{info['peak_q']:.1f} ({info['peak_quarter']})"
            sc.cell(r, 3).value = scenario_text(info)
    notes = wb["Notes"]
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
                          "update recomputes the direct shocks only; the two-stage check is not repeated.")
        elif topic == "Stress paths":
            cell.value = re.sub(r":\s*for rice, the stress path spreads the loss[^.]*\.", ".", cell.value)
        elif topic == "Version":
            cell.value = version
    wb.save(out)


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
            "validation on past episodes shows that severe droughts are understated. For stress scenarios, the "
            "central shocks should therefore be read as lower bounds. For stress runs, use the 'Stress paths' "
            "sheet. Do not combine the quarterly 90% ranges of the 'Quarterly ranges' sheet into one path: all "
            "quarters are unlikely to be at the upper end of their range at the same time, and such a path gives a "
            f"total loss well above the 95th percentile (for the C3S forecast, {comb('Rice'):.1f}% against "
            f"{p95('Rice'):.1f}% of a year's production for rice, and {comb('Corn (net)'):.1f}% against "
            f"{p95('Corn (net)'):.1f}% for corn).")
