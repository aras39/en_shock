"""Monthly fuel prices (nominal USD) from the World Bank Pink Sheet workbook, 2000 onward."""
import csv, sys, openpyxl
src, out = sys.argv[1], sys.argv[2]
rows = list(openpyxl.load_workbook(src, read_only=True, data_only=True)["Monthly Prices"].iter_rows(values_only=True))
hdr = rows[4]
want = {"Crude oil, average": "crude_oil_avg_usd_bbl", "Crude oil, Brent": "brent_usd_bbl", "Crude oil, Dubai": "dubai_usd_bbl",
        "Crude oil, WTI": "wti_usd_bbl", "Coal, Australian": "coal_australia_usd_mt", "Coal, South African **": "coal_south_africa_usd_mt",
        "Natural gas, US": "natgas_us_usd_mmbtu", "Natural gas, Europe": "natgas_europe_usd_mmbtu",
        "Liquefied natural gas, Japan": "lng_japan_usd_mmbtu"}
idx = {want[h]: i for i, h in enumerate(hdr) if h in want}
assert len(idx) == len(want), idx
cols = list(want.values())
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["month"] + cols)
    for r in rows:
        if isinstance(r[0], str) and len(r[0]) == 7 and r[0][4] == "M" and r[0][:4].isdigit() and int(r[0][:4]) >= 2000:
            vals = [r[idx[c]] for c in cols]
            w.writerow([f"{r[0][:4]}-{r[0][5:]}"] + ["" if not isinstance(v, (int, float)) else v for v in vals])
