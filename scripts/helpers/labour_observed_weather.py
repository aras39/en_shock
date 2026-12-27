#!/usr/bin/env python3
"""Heat-stress loss of labour productivity under the OBSERVED weather of each past El Nino episode (January 2027
revision; Alper, 27 Dec 2026).

NOT an observed productivity loss, and NOT an El Nino shock. It is the labour model run on the weather that actually
happened: the observed hourly WBGT of the episode's months against the normal weather of the same year, with the same
Hothaps functions, employment weights and services assumptions as the El Nino shocks. It contains every weather cause
(El Nino, other heat, rain and cloud), not the economy. It sits beside the El Nino shocks of the climate of the time
(labour_past_episodes.py) as the labour counterpart of the observed food losses from all causes, and as a check of the
simulated El Nino weather.

For every month d (year y) of an episode's quarters and every cell:

  observed:  the hourly WBGT V of the working hours of month d, sun and shade (step 06's hourly store)
  normal:    the same hours shifted so that the month's median and 90th percentile equal the model's neutral values of
             year y:  D_q = W_hat_q(x = 0; y) - O_q(y),  q = P50, P90, with O_q(y) the observed P50 and P90 of the month
             (the fields of the WBGT models), and every hour shifted by D(r) = D50 + (D90 - D50)(r - 50)/40, r = the
             hour's percentile (as in labour_shocks.py)

  S_q = 1 - capacity(V) / capacity(V + D)      (Eq. 8 averaged over hours, regions, sectors and the months of quarter q)

so that S_q > 0 when the observed weather was hotter than normal for that year. W_hat(0; y) includes the trend of year
y (global temperature), so the loss is measured against the climate of the time. One realisation: no draws, no range.
The quarters set to zero in the El Nino shocks of the onset year are not set to zero here (this is the weather as it
was).

Reads delivery.then_paths of config.yaml. Writes, in outputs/delivery/:
  labour_observed_weather_define_ph.csv      sector x episode x quarter: S (agriculture, electricity, other)
  labour_observed_weather_episode_totals.csv sector x episode: sum of S over the quarters / 4 (% of a year)

  python scripts/helpers/labour_observed_weather.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import simulate  # noqa: E402
from stage1 import wbgt as WB  # noqa: E402

SECT = ("agriculture", "electricity", "other")


def percentile_rank(V: np.ndarray) -> np.ndarray:
    n = V.shape[0]
    return (np.argsort(np.argsort(V, axis=0, kind="stable"), axis=0) + 0.5) / n * 100.0


def main():
    cfg = C.load()
    S = WB.settings(cfg)
    q50, q90 = (float(p) for p in S["percentiles"])
    models = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "scripts/helpers/labour_wbgt_hourly.py")
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    D = F.Data(cfg, FW["fields"], D0.cwb_clim, D0.weights, D0.P)
    cells = D.cells
    store = C.work(cfg, "wbgt_hourly")
    ws_main = F.weight_sets(cfg)["labour"][0]
    regions, codes = D.regions(ws_main)
    Wm = D.W(ws_main)
    lc = cfg["labour"]
    ld = C.path(cfg, "labour_dir")
    emp, emp_year = L.read_regional_employment(ld / lc["regional_employment_table"], lc.get("employment_year", "latest"))
    emp = emp.loc[codes]
    svc = L.read_services_table(ld / lc["services_table"])
    fields = FW["fields"]
    print(f"labour heat-stress loss under the observed weather; employment {emp_year}; {len(cells)} cells")

    rows, tots = [], []
    for p in cfg["delivery"]["then_paths"]:
        ep = str(p["name"])
        qs = pd.period_range(pd.Period(str(p["first"]), "Q"), periods=int(p["quarters"]), freq="Q")
        months = pd.date_range(qs[0].start_time, qs[-1].end_time.normalize().replace(day=1), freq="MS")
        months = pd.DatetimeIndex([d for d in months if WB.store_path(store, d).exists()])
        if not len(months):
            print(f"{ep}: no hourly WBGT for its months; skipped")
            continue
        nE, nI, nR = len(WB.ENVS), len(WB.INTENSITIES), len(codes)
        Creg = np.empty((2, 1, len(months), nE, nI, nR))              # observed, normal
        dmean = np.zeros((len(months), nE))
        for j, d in enumerate(months):
            W = WB.load_month(WB.store_path(store, d), cells)
            W = W[:, np.isfinite(W).all(axis=(0, 2, 3))]                  # complete days, as in labour_shocks.py
            for ke, e in enumerate(WB.ENVS):
                V = W[ke].reshape(-1, len(cells)).astype(float)
                r = (percentile_rank(V) - q50) / (q90 - q50)
                sh = {}
                for q in (q50, q90):
                    v = f"WBGT{e}_P{int(q)}"
                    mdl = models[(v, d.month)]
                    normal = mdl.physical(np.zeros(len(mdl.x_names())), float(d.year))[0]
                    f = fields[v]
                    obs = f.loc[(f.index.year == d.year) & (f.index.month == d.month)]
                    o = obs.to_numpy()[0] if len(obs) else np.percentile(V, q, axis=0)
                    sh[q] = normal - o
                Vn = V + sh[q50] + (sh[q90] - sh[q50]) * r
                dmean[j, ke] = float(np.nanmean(((sh[q50]) @ Wm.T)))
                for ki, it in enumerate(WB.INTENSITIES):
                    for k, X in enumerate((V, Vn)):
                        c = WB.hothaps(X, it).mean(axis=0)            # Eq. 8, equal weights
                        Creg[k, 0, j, ke, ki] = c @ Wm.T
        qlab, qpos, days = L.quarters_of(months)
        cap = L.sector_capacity(Creg, emp, svc, "central")            # sector -> [path, draw, month]
        for sct in SECT:
            Cq = np.stack([(cap[sct][..., ix] * days[ix]).sum(-1) / days[ix].sum() for ix in qpos], axis=-1)
            s = 1 - Cq[0, 0] / Cq[1, 0]
            for k, ql in enumerate(qlab):
                rows.append(dict(sector=sct, path=ep, scenario_q=ql, S=float(s[k]),
                                 capacity_observed=float(Cq[0, 0, k]), capacity_normal=float(Cq[1, 0, k]),
                                 wbgt_sun_median_above_normal=float(-np.mean(dmean[qpos[k], 0])),
                                 climate_year=int(p["climate_year"])))
            tots.append(dict(sector=sct, path=ep, quarters=len(qlab), quarters_in_window=int(p["quarters"]),
                             total_loss_pct_of_annual=float(s.sum() / 4 * 100), climate_year=int(p["climate_year"])))
        print(ep, {r_["sector"]: round(r_["total_loss_pct_of_annual"], 3) for r_ in tots[-3:]}, flush=True)
    out = C.path(cfg, "outputs_dir") / "delivery"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "labour_observed_weather_define_ph.csv", index=False)
    pd.DataFrame(tots).to_csv(out / "labour_observed_weather_episode_totals.csv", index=False)
    print("wrote", out / "labour_observed_weather_define_ph.csv")


if __name__ == "__main__":
    main()
