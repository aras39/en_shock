"""Months of every El Nino since 1951 for the test B shock check (27 Dec 2026): onset years with monthly RONI >= 0.5
for at least 5 consecutive months starting March-September; months from June of the onset year to December of the
next year. Usage: python elnino_months.py RONI_MONTHLY_CSV OUT_TXT"""
import sys
import pandas as pd
r = pd.read_csv(sys.argv[1], parse_dates=["month"]).set_index("month")["rel_ssta"]
r = r[(r.index >= "1951-01-01") & (r.index <= "2025-12-01")]
on, years = r >= 0.5, []
run = 0
for t, v in on.items():
    run = run + 1 if v else 0
    if run == 5:
        start = t - pd.DateOffset(months=4)
        if 3 <= start.month <= 9 and start.year not in years:
            years.append(start.year)
months = sorted({p for y in years for p in pd.period_range(f"{y}-06", f"{y + 1}-12", freq="M")})
open(sys.argv[2], "w").write("\n".join(str(p) for p in months if p <= pd.Period("2025-12", "M")))
print("onset years:", years, "months:", len(months))
