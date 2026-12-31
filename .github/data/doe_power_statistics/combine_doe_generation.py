# Combines the DOE monthly gross generation tables (2020 workbook; 2021-2023 and 2025 PDFs) into one long CSV.
# grid + off-grid = sum of the grid and off-grid rows (2021 on); DOE gives only grid + off-grid for 2020.
import pandas as pd
a = pd.read_csv('doe_monthly_gross_generation.csv')   # from parse_doe.py
b = pd.read_csv('doe_2020_tmp.csv')                    # from parse_doe_numbers.py
a['grid'] = a.area.str.split().str[0]; a['coverage'] = a.area.str.replace(r'^\w+ ', '', regex=True)
b['grid'] = b.area.str.split().str[0].str.title(); b['coverage'] = 'grid + off-grid'
s = a.groupby(['month', 'grid', 'plant_type'], as_index=False).gross_generation_mwh.sum(); s['coverage'] = 'grid + off-grid'
ph20 = b.groupby(['month', 'plant_type'], as_index=False).gross_generation_mwh.sum(); ph20['grid'] = 'Philippines'; ph20['coverage'] = 'grid + off-grid'
cols = ['month', 'grid', 'coverage', 'plant_type', 'gross_generation_mwh']
df = pd.concat([b[cols], ph20[cols], a[cols], s[cols]]).sort_values(['month', 'grid', 'coverage', 'plant_type'])
df.to_csv('doe_monthly_gross_generation_2020_2025.csv', index=False)
t = df[(df.plant_type == 'Total Generation') & (df.coverage == 'grid + off-grid')]
print(t.pivot_table(index=t.month.str[:4], columns='grid', values='gross_generation_mwh', aggfunc='sum').round(0))
