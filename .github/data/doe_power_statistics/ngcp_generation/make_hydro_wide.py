"""Monthly hydro generation (GWh) by grid, wide format, from the long NGCP table."""
import csv, sys
src, out = sys.argv[1], sys.argv[2]
h = {}
for x in csv.DictReader(open(src)):
    if x["plant_type"] == "Hydro":
        h.setdefault(x["month"], {})[x["grid"]] = float(x["gross_generation_mwh"]) / 1000
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["month", "hydro_gwh_luzon", "hydro_gwh_visayas", "hydro_gwh_mindanao", "hydro_gwh_total"])
    for m in sorted(h):
        v = [h[m].get(g) for g in ("Luzon", "Visayas", "Mindanao")]
        w.writerow([m] + [f"{x:.3f}" for x in v] + [f"{sum(v):.3f}"])
