# DOE "2025 Monthly Electricity Sales and Power Consumption Data" (by grid and sector, MWh) -> long CSV, with checks.
import re, subprocess, csv
t = subprocess.run(['pdftotext', '-layout', 'DOE_2025_monthly_electricity_sales_consumption.pdf', '-'], capture_output=True, text=True).stdout
rows, grid, blocks = [], None, {}
for l in t.splitlines():
    m = re.match(r'^(Luzon|Visayas|Mindanao|Philippines)\s+Jan', l)
    if m: grid = m.group(1); blocks[grid] = {}; continue
    m = re.match(r'^\s*([A-Za-z][A-Za-z ()\-]*?)\s+((?:[\d,]+\s+){12}[\d,]+)\s*$', l)
    if m and grid:
        v = [int(x.replace(',', '')) for x in m.group(2).split()]
        assert abs(sum(v[:12]) - v[12]) <= 3, (grid, m.group(1), sum(v[:12]) - v[12])
        name = 'Others' if m.group(1).strip().startswith('Others') else m.group(1).strip()
        blocks[grid][name] = v
        for i in range(12): rows.append([f'2025-{i+1:02d}', grid, name, v[i]])
for g, b in blocks.items():
    assert all(abs(b["Total Sales"][i] - sum(b[k][i] for k in ['Residential', 'Commercial', 'Industrial', 'Others']) ) <= 3 for i in range(13)), g
    assert all(abs(b['Total Consumption'][i] - b['Total Sales'][i] - b['Own-Use'][i] - b['System Loss'][i]) <= 3 for i in range(13)), g
for k in blocks['Philippines']:
    d = max(abs(blocks['Philippines'][k][i] - sum(blocks[g][k][i] for g in ['Luzon', 'Visayas', 'Mindanao'])) for i in range(13))
    assert d <= 3, (k, d)
w = csv.writer(open('doe_monthly_electricity_sales_consumption_2025.csv', 'w', newline=''))
w.writerow(['month', 'grid', 'item', 'mwh']); w.writerows(rows)
print(len(rows), 'rows; sectors add to sales, sales + own use + losses = consumption, grids add to Philippines')
