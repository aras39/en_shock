#!/usr/bin/env python3
"""Temperature check of the 2026Q3 onset gain of the labour channel (Alper Aras, 6 Dec 2026).

The labour shocks give a gain in work capacity in July-September 2026, because the models cool the onset months.
The WBGT models are not in the repository, so the check uses the temperature model of the labour channel
(outputs/labour/hist_fitted_17regions.csv and T_coefficients_monthly_17regions.csv), whose El Nino effect has the same sign.
Observed temperature: ERA5 monthly means (data/alper_check/, downloaded by .github/workflows/era5-monthly-check-2026.yml),
aggregated to the 17 regions with the population weights of outputs/labour/cell_weights_17regions.csv (reproduces
T_obs of 2024-2025 exactly). Model neutral year: T_fitted minus the RONI effect, extrapolated to 2026 with a linear
trend over 1996-2025 (same result for windows starting 1986, 2006, 2011).
Writes outputs/shared/analysis/onset_T2026/: regions_2026.csv, onset_years.csv, summary.txt.
"""
import glob, pathlib, sys
import numpy as np
import pandas as pd
import xarray as xr
R0=str(__import__('pathlib').Path(__file__).resolve().parents[3])+'/'
w=pd.read_csv(R0+'outputs/labour/cell_weights_17regions.csv')
ds=xr.concat([xr.open_dataset(f) for f in sorted(__import__('glob').glob(R0+'data/alper_check/era5_monthly_t2m_d2m_*.nc'))],dim='valid_time')
tname=[v for v in ds.data_vars if v in('t2m','2t')][0]; timed=[d for d in ds.dims if 'time' in d][0]
t=ds[tname].sel(latitude=xr.DataArray(w.lat.values,dims='c'),longitude=xr.DataArray(w.lon.values,dims='c'),method='nearest').values-273.15
times=pd.to_datetime(ds[timed].values)
T=pd.DataFrame(t,index=times)  # months x cells
reg=[]
for code,g in w.groupby('code'):
    idx=g.index.values; ww=g.w_population_in_region.values
    reg.append(pd.Series((T.iloc[:,idx]*ww).sum(1)/ww.sum(),name=code))
reg=pd.concat(reg,axis=1); reg.index=reg.index.to_period('M').to_timestamp()
h=pd.read_csv(R0+'outputs/labour/hist_fitted_17regions.csv',parse_dates=['date'])
obs=h.pivot(index='date',columns='code',values='T_obs')
common=obs.index.intersection(reg.index)
d=(reg.loc[common,obs.columns]-obs.loc[common])
print('validation 2024-2025: max abs diff', round(d.abs().max().max(),3),'mean',round(d.abs().mean().mean(),4), 'months',len(common))

h=pd.read_csv(R0+'outputs/labour/hist_fitted_17regions.csv',parse_dates=['date'])
c=pd.read_csv(R0+'outputs/labour/T_coefficients_monthly_17regions.csv'); c=c[(c['var']=='T')&(c.weights=='r17_population')]
r=pd.read_csv(R0+'data/indices/roni/roni_nino34_monthly_ersst.csv'); r['month']=pd.to_datetime(r.month); R=r.set_index('month').rel_ssta.copy()
p=pd.read_csv(R0+'outputs/shared/path.csv',parse_dates=['date']).set_index('date')
R.loc[pd.Timestamp('2026-09-01')]=p.loc['2026-09-01','roni']   # observed in path
w=pd.read_csv(R0+'outputs/labour/cell_weights_17regions.csv'); pop=w.groupby('code').population.sum()
h['m']=h.date.dt.month
h=h.merge(c[['month','code','coef_roni','coef_roni_lag6']],left_on=['m','code'],right_on=['month','code'])
eff=lambda d,code_m: None
h['r0']=h.date.map(R); h['r6']=h.date.map(lambda d:R.get(d-pd.DateOffset(months=6)))
h['eff']=h.coef_roni*h.r0+h.coef_roni_lag6*h.r6
h['neutral']=h.T_fitted-h.eff
h['dep']=h.T_obs-h.neutral        # observed departure from model neutral year
# neutral for 2026: linear trend of neutral over 1996-2025 per region-month
rows=[]
for (code,m),g in h.groupby(['code','m']):
    g=g[g.date.dt.year>=1996]; b=np.polyfit(g.date.dt.year,g.neutral,1)
    n26=np.polyval(b,2026)
    if m in (7,8,9):
        d=pd.Timestamp(f'2026-{m:02d}-01'); cc=c[(c.month==m)&(c.code==code)].iloc[0]
        rows.append(dict(code=code,m=m,obs=reg.loc[d,code],neutral=n26,
            model_path=cc.coef_roni*R[d],                                 # lag-6 zero before onset (as in the shocks)
            model_obsRONI=cc.coef_roni*R[d]+cc.coef_roni_lag6*R[d-pd.DateOffset(months=6)]))
x=pd.DataFrame(rows); x['observed_dep']=x.obs-x.neutral
x['pop']=x.code.map(pop)
nat=x.groupby('m').apply(lambda g: pd.Series({k:np.average(g[k],weights=g['pop']) for k in ['observed_dep','model_path','model_obsRONI']}))
print('NATIONAL (population weights), degC'); print(nat.round(2)); print('JAS mean', nat.mean().round(2).to_dict())
reg_jas=x.groupby('code')[['observed_dep','model_path']].mean().round(2)
print('regions: observed departure > 0 in', (reg_jas.observed_dep>0).sum(),'of',len(reg_jas)); print(reg_jas.sort_values('observed_dep').to_string())
# historical check: past onset years JAS: observed departure vs model effect (in sample), and sd of departures in neutral years
on=[]
s=R[R.index>='1950-01-01']; flag=(s>=0.5).astype(int)
for _,seg in s.groupby((flag.diff()!=0).cumsum()):
    if seg.iloc[0]>=0.5 and len(seg)>=5 and 3<=seg.index[0].month<=9: on.append(seg.index[0].year)
on=[y for y in on if y<=2025]
hj=h[h.m.isin([7,8,9])].copy(); hj['y']=hj.date.dt.year; hj['pop']=hj.code.map(pop)
ny=hj.groupby('y').apply(lambda g: pd.Series({'dep':np.average(g.dep,weights=g['pop']),'eff':np.average(g.eff,weights=g['pop'])}))
print('onset years',on); print(ny.loc[on].round(2).T.to_string())
print('mean onset: observed dep',round(ny.loc[on].dep.mean(),2),'model eff',round(ny.loc[on].eff.mean(),2))
resid=(ny.dep-ny.eff); print('sd of (observed dep - model effect), all years 1996-2025:',round(resid.loc[1996:2025].std(),2))
x.to_csv(R0+'outputs/shared/analysis/onset_T2026/regions_2026.csv',index=False); ny.to_csv(R0+'outputs/shared/analysis/onset_T2026/onset_years.csv')
