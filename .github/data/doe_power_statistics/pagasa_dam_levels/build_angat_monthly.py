"""Angat: one reading per month (the last one available in the month), from news, PAGASA Wayback tables and the Aug 2016 image."""
import csv, sys
base = sys.argv[1]  # folder that holds the three source tables
rows = []
for fn, src in [("dam_levels_news_1998_2026.csv", "news"),
                ("pagasa_dam_levels_wayback_2023_2025.csv", "pagasa_wayback"),
                ("pagasa_dam_levels_image_2016.csv", "pagasa_image_2016")]:
    for r in csv.DictReader(open(f"{base}/{fn}")):
        if r["dam"] == "Angat" and len(r["date"]) == 10:
            rows.append((r["date"], float(r["rwl_m"]), src, r.get("source_url", r.get("source_file", "")), r.get("episode", "")))
best = {}
for d, v, s, u, e in sorted(rows):
    best[d[:7]] = (d, v, s, u)          # later dates overwrite: last reading of the month
out = csv.writer(open(f"{base}/angat_monthly_last_reading_1998_2026.csv", "w", newline=""))
out.writerow(["month", "date", "rwl_m", "source_type", "source", "below_180m", "below_160m"])
for m in sorted(best):
    d, v, s, u = best[m]
    out.writerow([m, d, f"{v:.2f}", s, u, int(v < 180), int(v < 160)])
print(len(best), "months")
