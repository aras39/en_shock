"""Monthly PHP per USD rate (BSP reference rate: monthly average and end-of-period), 2000 onward."""
import csv, sys, openpyxl
src, out = sys.argv[1], sys.argv[2]
rows = list(openpyxl.load_workbook(src, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
M = ["January","February","March","April","May","June","July","August","September","October","November","December"]
y, res = None, []
for r in rows:
    if isinstance(r[1], int):
        y = r[1]
    if y and y >= 2000 and isinstance(r[2], str) and r[2].strip() in M and isinstance(r[3], (int, float)):
        res.append([f"{y}-{M.index(r[2].strip()) + 1:02d}", round(r[3], 4), r[4] if isinstance(r[4], (int, float)) else ""])
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["month", "php_per_usd_avg", "php_per_usd_end"]); w.writerows(res)
print(len(res), res[0], res[-1])
