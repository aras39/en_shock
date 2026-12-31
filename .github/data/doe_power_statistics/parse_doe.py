import re,csv,sys,subprocess,collections
# Parses DOE "Monthly Gross Generation in MWh (Separate Grid / Off-Grid)" PDFs into long CSV rows.
names=['Luzon grid','Visayas grid','Mindanao grid','By grid (grid)','Philippines grid','Luzon off-grid','Visayas off-grid','Mindanao off-grid','By grid (off-grid)','Philippines off-grid']
rows=[]
for pdf,year in [a.split(':') for a in sys.argv[1:]]:
    t=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
    blocks=[];cur=None
    for l in t.splitlines():
        s=l.strip()
        if s.startswith('Plant Type') or s.startswith('By Grid'): cur=[];blocks.append(cur);continue
        m=re.match(r'^([A-Za-z][A-Za-z ,/\-]*?)\s+((?:-?[\d,]+\s+){12}[\d,]+)\s+([\d.]+)$',s)
        if m and cur is not None: cur.append((m.group(1).strip(),[int(v.replace(',','')) for v in m.group(2).split()]))
    assert len(blocks)==10,(pdf,len(blocks))
    for n,b in zip(names,blocks):
        d=dict(b); tot=d['Total Generation']
        assert abs(sum(tot[:12])-tot[12])<=2,(year,n)
        if n.startswith('By grid'): continue
        for pt,v in b:
            for i in range(12): rows.append([f'{year}-{i+1:02d}',n,pt,v[i]])
    lz,vs,mn,ph=[dict(blocks[k])['Total Generation'] for k in (0,1,2,4)]
    print(year,"max |L+V+M-PH|",max(abs(lz[i]+vs[i]+mn[i]-ph[i]) for i in range(13)))
    print(year,'ok, Luzon grid total',lz[12])
w=csv.writer(open('doe_monthly_gross_generation.csv','w',newline=''))
w.writerow(['month','area','plant_type','gross_generation_mwh']); w.writerows(rows)
print(len(rows),'rows')
