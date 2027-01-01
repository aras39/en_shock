"""Parse NGCP 'Hourly Demand per Grid' workbook (one sheet per grid) into a long hourly table."""
import re, sys, pandas as pd
src, out = sys.argv[1], sys.argv[2]
x, rows = pd.ExcelFile(src), []
for s in x.sheet_names:
    if "LOAD" not in s:
        continue
    d = x.parse(s, header=None)
    r = [i for i in range(6) if str(d.iloc[i, 0]).strip().upper() == "DATE"][0]
    d = d.iloc[r + 1:, :25]; d.columns = ["date"] + list(range(1, 25))
    d["date"] = pd.to_datetime(d["date"], errors="coerce"); d = d.dropna(subset=["date"])
    l = d.melt(id_vars="date", var_name="hour_ending", value_name="load_mw")
    l["grid"] = re.sub(r" (HOURLY )?LOAD \d{4}-\d{4}", "", s).title()
    l["load_mw"] = pd.to_numeric(l["load_mw"], errors="coerce"); rows.append(l)
L = pd.concat(rows).dropna(subset=["load_mw"]).sort_values(["grid", "date", "hour_ending"])
L["suspect"] = (L.grid == "Mindanao") & (L.load_mw > 4000)
L.to_csv(out, index=False); print(len(L), L.date.min(), L.date.max())
