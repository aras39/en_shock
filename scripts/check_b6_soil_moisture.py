"""Check of change log B6 (Stage 1 fixed lags, dev_Van 40db708 vs month-by-month lags, f6ddf65)
requested by Alper (2 Dec 2026): is dry-season root-zone soil moisture (Mar-Apr) underestimated with
the fixed lags in a way that lowers the dry-season rice losses of stage 2? Diagnostic, not a deliverable.

A. El Nino effect on SM_RZ (scenario - neutral, mean over Van's draws), palay-weighted (2016-2025
   production shares), Feb-May of each episode, both versions.
B. Out-of-sample (nested) prediction vs observed SM_RZ anomaly (vs the 1991-2020 monthly mean),
   Mar-Apr, palay-weighted, both versions.
C. Two-stage rice (palay) shocks, main variant, in the dry-season harvest quarters (Q1, Q2): the run
   with f6ddf65 (commit 87e8ea7) against the current run with 40db708.

Run:  python scripts/check_b6_soil_moisture.py > outputs/check_b6_soil_moisture.txt
"""
import pandas as pd, numpy as np, subprocess, io
V="data/reference/van/"
rq=pd.read_csv("data/processed/rice_region_quarter.csv")
rq=rq[rq.period.str[:4].astype(int).between(2016,2025)]
W={e:(g.groupby("region_code").production_t.sum()/g.production_t.sum()) for e,g in rq.groupby("ecosystem")}
print("== A. El Nino effect on root-zone soil moisture (scenario - neutral, mean over draws), rice-weighted (palay), m3/m3")
rows=[]
for ver in ("f6ddf65","40db708"):
    for ep,months in {"1997-98":["1998-02","1998-03","1998-04","1998-05"],"2015-16":["2016-02","2016-03","2016-04","2016-05"],"2023-24":["2024-02","2024-03","2024-04","2024-05"]}.items():
        e=pd.read_csv(f"{V}{ver}/scenarios/{ep}/roni/effects_16regions.csv")
        e=e[e["var"]=="SM_RZ"]; e["m"]=e.date.str[:7]
        for m in months:
            x=e[e.m==m].set_index("code")
            for eco in ("total","rainfed","irrigated"):
                w=W[eco].reindex(x.index).fillna(0); w=w/w.sum()
                rows.append(dict(version=ver,episode=ep,month=m[5:],eco=eco,effect=(x.effect_mean*w).sum(),det=(x.effect_deterministic*w).sum()))
A=pd.DataFrame(rows)
p=A[A.eco=="total"].pivot_table(index=["episode","month"],columns="version",values="effect").round(4)
p["ratio new/old"]=(p["40db708"]/p["f6ddf65"]).round(2); print(p.to_string())
pr=A[A.eco=="rainfed"].pivot_table(index=["episode","month"],columns="version",values="effect").round(4)
print("rainfed-weighted:"); print(pr.to_string())

print("\n== B. Out-of-sample (nested) prediction vs observed, SM_RZ anomaly vs monthly 1991-2020 mean, rice-weighted, Mar-Apr")
out=[]
for ver in ("f6ddf65","40db708"):
    h=pd.read_csv(f"{V}{ver}/agriculture/hist_fitted_16regions.csv",usecols=["date","code","SM_RZ_obs","SM_RZ_nested"])
    h["y"]=h.date.str[:4].astype(int); h["mo"]=h.date.str[5:7].astype(int)
    clim=h[h.y.between(1991,2020)].groupby(["code","mo"])[["SM_RZ_obs","SM_RZ_nested"]].mean()
    h=h.join(clim,on=["code","mo"],rsuffix="_clim")  # noqa
    h["obs"]=h.SM_RZ_obs-h.SM_RZ_obs_clim; h["pred"]=h.SM_RZ_nested-h.SM_RZ_nested_clim
    w=W["total"]; h["w"]=h.code.map(w).fillna(0)
    for y in (1983,1992,1998,2010,2016,2024):
        s=h[(h.y==y)&h.mo.isin([3,4])]
        out.append(dict(version=ver,year=y,observed=(s.obs*s.w).sum()/s.w.sum(),predicted=(s.pred*s.w).sum()/s.w.sum()))
    # all dry-season Mar-Apr: regression of observed on predicted anomalies (slope<1 = predictions too small)
    s=h[h.mo.isin([3,4])&(h.y>=1951)]
    g=s.groupby("y").apply(lambda d: pd.Series({"o":(d.obs*d.w).sum()/d.w.sum(),"p":(d.pred*d.w).sum()/d.w.sum()}))
    print(ver,"Mar-Apr national: corr %.3f, slope obs on pred %.2f, sd pred/sd obs %.2f"%(g.o.corr(g.p),np.polyfit(g.p,g.o,1)[0],g.p.std()/g.o.std()))
B=pd.DataFrame(out).pivot_table(index="year",columns="version",values=["observed","predicted"]).round(4)
print(B.to_string())

print("\n== C. Two-stage rice losses (main variant), share of quarter lost x100, dry-season harvest quarters")
def load(rev):
    t=pd.read_csv(io.StringIO(subprocess.run(["git","show",f"{rev}:outputs/tables/two_stage_shocks.csv"],capture_output=True,text=True).stdout))
    return t[t.variant=="main (from 2000)"]
o=load("87e8ea7"); n=pd.read_csv("outputs/tables/two_stage_shocks.csv"); n=n[n.variant=="main (from 2000)"]
print("crops:",sorted(n.crop.unique()))
for crop in sorted(n.crop.unique()):
    if crop=="corn": continue
    for ep in ("1997-98","2015-16","2023-24"):
        a=o[(o.crop==crop)&(o.path==ep)].set_index("scenario_q").S*100; b=n[(n.crop==crop)&(n.path==ep)].set_index("scenario_q").S*100
        d=pd.DataFrame({"old (month-by-month)":a,"new (fixed lags)":b}).round(1)
        d=d[[q.endswith(("Q1","Q2")) for q in d.index]]
        print(crop,ep); print(d.T.to_string())
