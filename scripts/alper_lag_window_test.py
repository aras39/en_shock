"""Shorter lag windows for the direct approach (Alper Aras, 6 Dec 2026): the recommended specification of
scripts/estimate_direct.py with K = 2, 3 and 4 (delivered) quarters of RONI lags; stricter leave-one-episode-out
validation (validate_strict.py, RONI only) and the C3S shocks (DEFINE-scaled, path + K quarters).
Writes outputs/alper_growing_window/validation_lag_window.csv and shocks_lag_window_c3s.csv.
  python scripts/alper_lag_window_test.py
"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT / 'scripts'))
from dataclasses import replace
import pandas as pd, numpy as np
import validate_strict as vs, shocks_direct as sd, estimate_direct as m
from estimation.direct import THETA_GRID
from concurrent.futures import ProcessPoolExecutor
def job(a):
    crop, eco, K, ep = a
    name=f"recommended, no DMI K{K}"
    vs.VARIANTS_ALL[name]=replace(vs.REC, dmi=False, K=K)
    return dict(K=K, **vs.run((crop, eco, name, ep)))
if __name__=='__main__':
    jobs=[(c,e,K,ep) for c,es in (('corn',['corn']),('rice',['irrigated','rainfed'])) for e in es for K in (2,3,4) for ep in vs.EPISODES]
    with ProcessPoolExecutor(2) as ex: t=pd.DataFrame(list(ex.map(job,jobs)))
    t['abs']=t.error_pts.abs()
    OUT = ROOT / 'outputs/alper_growing_window'; OUT.mkdir(parents=True, exist_ok=True)
    t.drop(columns=['ic_by_break']).round(3).to_csv(OUT / 'validation_lag_window.csv', index=False)
    rows = []
    print(t.pivot_table(index=['series','K'],columns='episode',values='error_pts').round(1).assign(MAE=t.groupby(['series','K'])['abs'].mean().round(2)).to_string())
    for crop in ('corn','rice'):
        for K in (2,3,4):
            spec=replace(m.RECOMMENDED_BY_CROP[crop],K=K)
            data={e: sd.prepare(e,spec) for e in sd.CONF[crop]['series']}
            fits={e: sd.fit_params(*data[e],'ppml',THETA_GRID,spec) for e in data}
            nat,_=sd.shocks(fits,data,crop,spec,{sd.FORECAST: sd.forecast_path()})
            main=sd.CONF[crop]['main']; x=nat[nat.crop==main].set_index('scenario_q').S_D*100
            rows += [dict(crop=crop, K=K, scenario_q=str(q), S_D_pct=round(v, 3)) for q, v in x.items()]
            print(crop,K,'theta',{e:fits[e][1] for e in fits},'total',round(x.sum()/4,2), x.round(1).to_dict())
    pd.DataFrame(rows).to_csv(OUT / 'shocks_lag_window_c3s.csv', index=False)
