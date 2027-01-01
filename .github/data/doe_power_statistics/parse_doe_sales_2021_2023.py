"""Parse DOE 'Monthly Electricity Sales and Power Consumption by Sector' PDFs (2021-2023 layouts; the 2021 file has an extra %SHARE column) into a long table."""
import csv, re, subprocess, sys
out = sys.argv[1]; rows = []; dev = []
for year, pdf in zip(sys.argv[2::2], sys.argv[3::2]):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    grid = None
    for line in txt.splitlines():
        m = re.match(r"^(Luzon|Visayas|Mindanao|Philippines)\s+Jan\b", line.strip())
        if m:
            grid = m.group(1); continue
        m = re.match(r"^\s*(Residential|Commercial|Industrial|Others|Total Sales|Own-Use|System Loss|Total Consumption)\s+([\d,\s]+?)(?:\s+[\d.]+%)?\s*$", line)
        if grid and m:
            v = [int(x.replace(",", "")) for x in m.group(2).split()]
            assert len(v) == 13, (year, grid, m.group(1), v)
            for i, x in enumerate(v[:12]):
                rows.append(dict(month=f"{year}-{i+1:02d}", grid=grid, item=m.group(1), mwh=x))
            dev.append(abs(sum(v[:12]) - v[12]))
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["month", "grid", "item", "mwh"]); w.writeheader(); w.writerows(rows)
print(len(rows), "rows; months vs printed annual total, max abs diff (MWh):", max(dev))
