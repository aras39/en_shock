"""Test B check (27 Dec 2026), month by month: the observed heat shock of each month of 2026 against the model's
El Nino effect with the observed RONI, for the WBGT model in config.yaml. Adapted from monitoring/labour_realised.py:
months instead of quarters, from FIRST_MONTH to the last month with stored hourly WBGT.

Original description: the heat shock that the observed hours give, quarter by quarter, for the current El Nino
(monitoring only). Generalises Van's July-September 2026 check (scripts/helpers/analysis/jas2026_check.py, same
method and central case) to every quarter of the forecast path whose three months of hourly WBGT are stored.

For each quarter:
  realised        the observed hours against the same hours moved to the model's neutral year (RONI = 0): the
                  departure from the neutral year in shock units. All weather, not only El Nino.
  model_path      the model's shock on the forecast path (path.csv), in the hours of that year
  model_obs_roni  the model's shock with the observed RONI (path.csv's observed part is the same up to its last
                  observed month)
Shares of the quarter's labour productivity lost; positive = loss. Central case (Table 2a), 2023 employment.

Usage (in Van's repository, after scripts/helpers/labour_wbgt_hourly.py --months FIRST LAST --no-tables):
  python labour_realised.py VAN_REPO FIRST_QUARTER(YYYYQn) OUT_CSV
"""
import pathlib
import sys

import numpy as np
import pandas as pd

van = pathlib.Path(sys.argv[1]).resolve()
arg = sys.argv[2]
if arg.endswith(".txt"):                       # a file with one month (YYYY-MM) per line
    month_list = [pd.Period(x.strip(), "M") for x in open(arg) if x.strip()]
else:
    month_list = None
    first_m = pd.Period(arg, "M")
out_csv = pathlib.Path(sys.argv[3])
sys.path.insert(0, str(van / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import simulate as SIM  # noqa: E402
from stage1 import wbgt as WB  # noqa: E402

WS = "r17_population"
RUNS = ("neutral", "path", "obs_roni")
SECTORS = ["agriculture", "electricity", "other"]


def prank(V):
    n = V.shape[0]
    return (np.argsort(np.argsort(V, axis=0, kind="stable"), axis=0) + 0.5) / n * 100.0


def main():
    cfg = C.load(str(van / "config.yaml"))
    S_ = WB.settings(cfg)
    q50, q90 = (float(p) for p in S_["percentiles"])
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    P = D0.P
    MW = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    Mf = C.load_pickle(C.work(cfg, "fields_monthly.pkl"), "scripts/01_prepare_inputs.py")
    cells = Mf["cells"]
    W = D0.W(WS)
    _, codes = D0.regions(WS)
    lc = cfg["labour"]
    ld = C.path(cfg, "labour_dir")
    emp, _ = L.read_regional_employment(ld / lc["regional_employment_table"], lc.get("employment_year", "latest"))
    emp = emp.loc[codes]
    svc = L.read_services_table(ld / lc["services_table"])
    path = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"]).set_index("date")
    store = C.work(cfg, "wbgt_hourly")
    wvars = [f"WBGT{e}_P{int(q)}" for e in WB.ENVS for q in (q50, q90)]

    def xvec(var, d, which):
        mdl = MW[(var, d.month)]
        if which == "neutral":
            return np.zeros(len(mdl.x_names()))
        return SIM.x_vector(mdl, path if (which == "path" and d in path.index) else P, d)

    def cellpred(var, d, which):
        mdl = MW[(var, d.month)]
        return mdl.physical(np.atleast_2d(xvec(var, d, which)), np.atleast_1d(float(d.year)))[0]

    rows = []
    mit = iter(month_list) if month_list is not None else None
    q = next(mit) if mit else first_m
    while True:
        months = [q.to_timestamp()]
        if mit is not None and not WB.store_path(store, months[0]).exists():
            print(f"{q}: no hourly WBGT"); q = next(mit, None)
            if q is None: break
            continue
        if not all(WB.store_path(store, d).exists() for d in months):
            break
        targets = [{v: [cellpred(v, d, k) for d in months] for v in wvars} for k in RUNS]
        Cr = np.empty((1 + len(targets), 1, len(WB.ENVS), len(WB.INTENSITIES), len(codes)))
        days, ok = [], True
        for jm, d in enumerate(months):
            Wh = WB.load_month(WB.store_path(store, d), cells)
            st, nd = WB.month_stats(Wh, S_)
            if not st:
                print(f"{d:%Y-%m}: incomplete hourly WBGT ({nd} complete days)")
                ok = False
                break
            Wh = Wh[:, np.isfinite(Wh).all(axis=(0, 2, 3))]
            days.append(d.days_in_month)
            for ke, e in enumerate(WB.ENVS):
                V = Wh[ke].reshape(-1, len(cells)).astype(float)
                r = (prank(V) - q50) / (q90 - q50)
                v50, v90 = f"WBGT{e}_P{int(q50)}", f"WBGT{e}_P{int(q90)}"
                runs = [V]
                for tg in targets:
                    d50, d90 = tg[v50][jm] - st[v50], tg[v90][jm] - st[v90]
                    runs.append(V + d50 + (d90 - d50) * r)
                for kr, Vs in enumerate(runs):
                    for ki, it in enumerate(WB.INTENSITIES):
                        Cr[kr, jm, ke, ki] = WB.hothaps(Vs, it).mean(axis=0) @ W.T
        if not ok:
            if mit is None: break
            q = next(mit, None)
            if q is None: break
            continue
        days = np.array(days, float)
        cap = L.sector_capacity(Cr, emp, svc, "central")
        for s in SECTORS:
            obs, neu, pth, orn = (cap[s] * days).sum(-1) / days.sum()
            rows.append(dict(sector=s, period=str(q), realised=1 - obs / neu, model_path=1 - pth / neu,
                             model_obs_roni=1 - orn / neu))
        if mit is None:
            q += 1
        else:
            q = next(mit, None)
            if q is None: break
    res = pd.DataFrame(rows, columns=["sector", "period", "realised", "model_path", "model_obs_roni"])
    res.to_csv(out_csv, index=False)
    print(res.round(4).to_string(index=False) if len(res) else "no month of hourly WBGT")


if __name__ == "__main__":
    main()
