# Builds doe_compendium_electricity_1990_2021.csv (long format) from section 5 of the DOE Compendium, with checks.
import csv, sys
sys.path.insert(0, '.')
import pdfplumber
from parse_compendium_extract import page_matrix
PDF = 'DOE_Compendium_Energy_Statistics_1990_2021.pdf'
G = ['total','coal','oil','natural_gas','renewable','hydro','geothermal','wind','solar','biomass']
spec = {  # page: (table, unit, grid, column names; None = skip column)
 66: ('generation_by_source','GWh','Philippines',['total',None,'coal','natural_gas','oil','oil_thermal','diesel','gas_turbine']),
 67: ('generation_by_source','GWh','Philippines',['combined_cycle','renewable','hydro','geothermal','solar','wind','biomass']),
 70: ('generation_by_grid','GWh','Philippines',G),
 71: ('generation_by_grid','GWh','Luzon',G),
 72: ('generation_by_grid','GWh','Visayas',G+['__mindanao_total']),
 73: ('generation_by_grid','GWh','Mindanao',G[1:]+[None,None,None]),
 74: ('installed_capacity','MW','Philippines',['total',None,'coal','natural_gas','oil','renewable','hydro','geothermal','solar','wind']),
 75: ('installed_capacity','MW','Philippines',['biomass']+[None]*9),
 76: ('consumption_by_sector','GWh','Philippines',['total_sales',None,'total_consumption',None,'transport','transport_rail','industry','manufacturing']),
 77: ('consumption_by_sector','GWh','Philippines',['mfg_food_beverages_tobacco','mfg_textile_leather','mfg_wood_products','mfg_pulp_paper_print','mfg_chemical_petrochemical','mfg_non_metallic_minerals','mfg_iron_steel','mfg_machinery','mfg_not_elsewhere_specified']),
 78: ('consumption_by_sector','GWh','Philippines',['mining_construction','household','services','agriculture','utilities_own_use','power_losses']),
 80: ('fuel_input_to_generation','kTOE','Philippines',['total',None,'coal','natural_gas','oil']),
 81: ('fuel_input_to_generation','kTOE','Philippines',['hydro','geothermal','solar','wind','biomass']),
}
rows = []
with pdfplumber.open(PDF) as pdf:
    for p, (tab, unit, grid, names) in spec.items():
        _, M = page_matrix(pdf, p)
        first = 1998 if p == 73 else 1990
        assert len(M) == 2021 - first + 1, (p, len(M))
        assert all(len(r) == len(names) for r in M), (p, {len(r) for r in M}, len(names))
        for i, r in enumerate(M):
            for n, v in zip(names, r):
                if n is None: continue
                g = grid
                if n == '__mindanao_total': n, g = 'total', 'Mindanao'
                if tab == 'generation_by_grid' and first + i < 1998: continue   # not available before 1998
                rows.append([first + i, tab, unit, g, n, '' if v is None else v])
w = csv.writer(open('doe_compendium_electricity_1990_2021.csv', 'w', newline=''))
w.writerow(['year','table','unit','grid','item','value']); w.writerows(rows)
# checks
import pandas as pd
d = pd.DataFrame(rows, columns=['year','table','unit','grid','item','value']); d['value'] = pd.to_numeric(d.value, errors='coerce')
def piv(t, g): return d[(d.table==t)&(d.grid==g)].pivot(index='year', columns='item', values='value').fillna(0)
t1 = piv('generation_by_source','Philippines')
print('T1 total-parts', (t1.total-(t1.coal+t1.natural_gas+t1.oil+t1.renewable)).abs().max(),
      'oil-subtypes', (t1.oil-(t1.oil_thermal+t1.diesel+t1.gas_turbine+t1.combined_cycle)).abs().max(),
      'RE-subtypes', (t1.renewable-(t1.hydro+t1.geothermal+t1.solar+t1.wind+t1.biomass)).abs().max())
tg = {g: piv('generation_by_grid', g) for g in ['Philippines','Luzon','Visayas','Mindanao']}
for g, t in tg.items():
    parts = t.coal+t.oil+t.natural_gas+t.renewable
    tot = t.total if 'total' in t else None
    print(g, 'RE-subtypes', (t.renewable-(t.hydro+t.geothermal+t.wind+t.solar+t.biomass)).abs().max(),
          'total-parts', (t.total-parts).abs().max() if tot is not None else '')
s = sum(tg[g].loc[1998:] for g in ['Luzon','Visayas','Mindanao'])
print('grids vs Philippines, by item:', (s - tg['Philippines'].loc[1998:]).abs().max().round(0).to_dict())
print('T1 vs T2 Philippines total', (t1.total.loc[1998:] - tg['Philippines'].total).abs().max())
t3 = piv('installed_capacity','Philippines'); print('T3 total-parts', (t3.total-(t3.coal+t3.natural_gas+t3.oil+t3.renewable)).abs().max(), 'RE', (t3.renewable-(t3.hydro+t3.geothermal+t3.solar+t3.wind+t3.biomass)).abs().max())
t5 = piv('fuel_input_to_generation','Philippines'); print('T5 total-parts', (t5.total-t5[[c for c in t5 if c!='total']].sum(axis=1)).abs().max())
t4 = piv('consumption_by_sector','Philippines')
print('T4 consumption-sectors', (t4.total_consumption-(t4.transport+t4.industry+t4.household+t4.services+t4.agriculture)).abs().max(),
      'industry-parts', (t4.industry-(t4.manufacturing+t4.mining_construction)).abs().max(),
      'sales=cons+own+losses', (t4.total_sales-(t4.total_consumption+t4.utilities_own_use+t4.power_losses)).abs().max())
print(len(rows), 'rows')
