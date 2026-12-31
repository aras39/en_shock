# DOE "Rates per Customer Class, Per DU, Per Region" (Google Sheet linked from doe.gov.ph Electricity Rates page):
# monthly residential, commercial and industrial rates and blended generation charge (PHP/kWh) per distribution
# utility, 2018-2026 -> long CSV. "NDA" (no data available) and blanks are left out.
import openpyxl, datetime, csv, collections
wb = openpyxl.load_workbook('DOE_rates_per_customer_class_DU_region.xlsx', read_only=True, data_only=True)
item = {0: 'residential_rate', 1: 'commercial_rate', 2: 'industrial_rate', 3: 'blended_generation_charge'}
out = []
for k, ws in enumerate(wb.worksheets[:4]):
    dates = None
    for r in ws.iter_rows(values_only=True):
        if r and r[0] == 'DU Name':
            dates = {j: v for j, v in enumerate(r) if isinstance(v, datetime.datetime)}; continue
        if not dates or not r or not r[0] or r[1] not in ('ONGRID', 'OFFGRID', 'ON-GRID', 'OFF-GRID'): continue
        for j, d in dates.items():
            v = r[j] if j < len(r) else None
            if isinstance(v, (int, float)):
                out.append([d.strftime('%Y-%m'), item[k], r[0], r[1], r[2], r[3], r[4], round(float(v), 4)])
w = csv.writer(open('doe_monthly_electricity_rates_by_du_2018_2026.csv', 'w', newline=''))
w.writerow(['month', 'item', 'du', 'grid_status', 'region', 'island', 'du_type', 'php_per_kwh']); w.writerows(out)
c = collections.Counter((o[1]) for o in out); print(len(out), dict(c))
print('months', min(o[0] for o in out), max(o[0] for o in out), 'DUs', len({o[2] for o in out}))
