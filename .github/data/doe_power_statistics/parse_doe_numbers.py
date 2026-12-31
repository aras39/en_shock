import numbers_parser as n, csv, sys
# DOE 2020 workbook: "Monthly Gross Generation in MWh (Grid + Off-Grid)", blocks per grid.
d=n.Document(sys.argv[1]); year=sys.argv[2]
rows=[]; area=None
for r in d.sheets[0].tables[0].rows(values_only=True):
    a=r[0]
    if isinstance(a,str) and 'GRID' in a.upper() and r[1] is None: area=a.strip().replace('  ',' '); continue
    if isinstance(a,str) and a.strip()=='By Grid': area='By grid'; continue
    if area and isinstance(a,str) and isinstance(r[1],(int,float)) and a.strip()!='Plant Type':
        v=[float(x or 0) for x in r[1:14]]
        rows.append((area,a.strip(),v))
out=[];areas=set()
for area,pt,v in rows:
    areas.add(area)
    if area=='By grid': continue
    assert abs(sum(v[:12])-v[12])<2,(area,pt)
    for i in range(12): out.append([f'{year}-{i+1:02d}',area,pt,round(v[i])])
print(sorted(areas), len(out))
tot={a:v for a,pt,v in rows if pt=='Total Generation'}
print({a:round(v[12]) for a,v in tot.items()})
csv.writer(open(sys.argv[3],'w',newline='')).writerows([['month','area','plant_type','gross_generation_mwh']]+out)
