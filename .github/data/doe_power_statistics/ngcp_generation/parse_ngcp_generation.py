"""Parse NGCP 'Gross Energy Generation Per Plant Type' workbook (one sheet per year) into a long monthly table."""
import csv, sys, openpyxl
src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, data_only=True)
rows, notes = [], {}
GRIDS = {"Luzon", "Visayas", "Mindanao", "Total Philippines"}
for ws in wb.worksheets:
    if not ws.title.isdigit():
        continue
    y, grid = int(ws.title), None
    for r in ws.iter_rows(values_only=True):
        lab = r[0].strip() if isinstance(r[0], str) else None
        if not lab:
            continue
        if lab.lower().startswith("note"):
            notes[y] = " ".join(str(c) for c in r if c).strip(); continue
        if lab in GRIDS:
            grid = lab.replace("Total ", ""); ptype = "Total"
        elif grid in ("Luzon", "Visayas", "Mindanao"):
            ptype = "Bio-Gas" if lab.lower() == "bio-gas" else lab
        else:
            continue
        for m in range(1, 13):
            v = r[m] if m < len(r) else None
            if v in (None, ""):
                continue
            rows.append(dict(month=f"{y}-{m:02d}", grid=grid, plant_type=ptype, gross_generation_mwh=round(float(v), 3)))
# months with a zero grid total are not yet reported (2026 Oct-Dec): drop every row of such grid-months
zero = {(x["month"], x["grid"]) for x in rows if x["plant_type"] == "Total" and x["gross_generation_mwh"] == 0}
rows = [x for x in rows if (x["month"], x["grid"]) not in zero]
rows.sort(key=lambda x: (x["month"], x["grid"], x["plant_type"]))
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for y in sorted(notes): print(y, notes[y][:110])
print(len(rows), "rows", rows[0]["month"], "to", rows[-1]["month"])
