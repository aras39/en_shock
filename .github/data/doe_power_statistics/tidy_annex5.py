import csv, sys
src, out = sys.argv[1], sys.argv[2]
rows=list(csv.reader(open(src)))
years=[int(y) for y in rows[0][2:-1]]
d={}
with open(out,'w',newline='') as f:
    w=csv.writer(f); w.writerow(['grid','item','year','mwh'])
    for r in rows[1:]:
        for y,v in zip(years,r[2:-1]):
            v=int(v.replace(',','')); d[(r[0],r[1],y)]=v; w.writerow([r[0],r[1],y,v])
bad=0
G=['Luzon','Visayas','Mindanao','Philippines']
for g in G:
    for y in years:
        s=sum(d[(g,k,y)] for k in ['Residential','Commercial','Industrial','Others'])
        if abs(s-d[(g,'Electricity Sales',y)])>2: print('sales',g,y,s-d[(g,'Electricity Sales',y)]); bad+=1
        c=d[(g,'Electricity Sales',y)]+d[(g,'Own-Use',y)]+d[(g,'System Loss',y)]
        if abs(c-d[(g,'Electricity Consumption',y)])>2: print('cons',g,y,c-d[(g,'Electricity Consumption',y)]); bad+=1
for k in ['Residential','Commercial','Industrial','Others','Electricity Sales','Own-Use','System Loss','Electricity Consumption']:
    for y in years:
        s=sum(d[(g,k,y)] for g in G[:3])
        if abs(s-d[('Philippines',k,y)])>2: print('grid',k,y,s-d[('Philippines',k,y)]); bad+=1
print('failed checks:',bad)
print('PH consumption 2021-23:',[d[('Philippines','Electricity Consumption',y)] for y in (2021,2022,2023)])
