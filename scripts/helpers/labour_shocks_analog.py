#!/usr/bin/env python3
"""Labour, shocks (scripts/06_labour.py runs it): labour-productivity shocks of the scenario path, by simulation (labour note, Sections 6-12).

For every historical block Y_b (the blocks of scripts/04_simulate.py when it has been run, so that the three channels share
one weather path per draw) and every month d of the path:

  1. take the hourly WBGT of the working hours of the block's month, at every cell, in the sun and in the shade;
  2. shift every hour by  D(r) = D50 + (D90 - D50) (r - 50) / 40, where r is the hour's percentile within the
     cell and month, and D50 and D90 are the shifts of the median and of the 90th percentile from the WBGT
     EOF-CCA of step 7:  Dq = W_hat_q(x; t*) - W_hat_q(x_obs(Y_b); Y_b).  This removes the effect of the block's
     own RONI, DMI and trend and adds that of the scenario path (x = x^S) or of the neutral path (x = 0) in
     today's climate t* (Section 11.1);
  3. apply the Hothaps capacity function (pythermalcomfort) to every hour and average over the hours of the
     month (Eq. 8), for heavy, moderate and light work;
  4. average the cells to the 17 regions, combine the regions with the employment of each sector and the
     services assumptions of Table 2a (Eqs. 17a-19a), and average the months of each quarter.

The shock of a draw is 1 - capacity(scenario) / capacity(neutral) (Eqs. 3, 12, 13 and 19).

Cases (column case): central; the Table 2a ranges (outdoor_low/high, aircon_low/high, aircon_all_indoor, aircon_none);
the data sensitivity cases of labour.data_sensitivity in config.yaml (data_2021: the 2021 employment weights and
occupation mix in place of 2023); and the two alternative spatial weightings.

Writes in outputs/labour/:
  shocks_quarterly.csv            sector x quarter x case: mean and quantiles of the shock across draws
  shocks_monthly.csv              the same by month (central case)
  shocks_by_draw_quarterly.csv    the central case for every draw
  capacity_regional_monthly.csv   regional capacity by environment and intensity, neutral and scenario
  wbgt_shift_monthly.csv          the shifts D50 and D90 of the scenario against neutral, by region
  employment_shares.csv           the employment figures and shares used (central and the data sensitivity cases)

  python scripts/helpers/labour_shocks.py
  python scripts/helpers/labour_shocks.py --bootstrap                 # also the paired weather + parameter draws
  python scripts/helpers/labour_shocks.py --variant scen_1997_98      # a scenario of the direct approach

Bootstrap (--bootstrap): each draw also gets its own replicate of the four WBGT models (sun and shade, P50 and P90),
refitted on the resampled years of outputs/shared/bootstrap_replicates.csv that belong to the draw's block year
(src/stage1/bootstrap.py), the same replicate that electricity uses for that draw. D50 and D90 of draw d are then
that replicate's W_hat_q(x; t*) - W_hat_q(x_obs(Y_d); Y_d), cell by cell, and the same hours are shifted. The paired
draws are computed in the same pass over the hourly WBGT and written with the suffix _boot (shocks_quarterly_boot.csv,
shocks_monthly_boot.csv, shocks_by_draw_quarterly_boot.csv); the central tables are unchanged. Deliver shock_mean of
shocks_quarterly.csv with the quantiles of shocks_quarterly_boot.csv.

Scenarios: with a scenario variant (scen_<name>, scen_<name>_dmi) the tables go to
outputs/shared/scenarios/<scenario>/<model>/labour/, next to the scenario's agriculture and electricity outputs.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import paths, simulate  # noqa: E402
from stage1 import wbgt as WB  # noqa: E402
from stage1.outputs import update_metadata, write_csv  # noqa: E402

SECTORS = ["agriculture", "electricity", "other", "construction", "industry", "services"]
NOTE = {"agriculture": "input to DEFINE-PH: the full shock is the upper bound, zero the lower bound (Section 9)",
        "electricity": "input to DEFINE-PH", "other": "input to DEFINE-PH",
        "construction": "part of other", "industry": "part of other", "services": "part of other"}


def percentile_rank(V: np.ndarray) -> np.ndarray:
    """Percentile (0-100) of every hour within its cell: V is (hours, cells)."""
    n = V.shape[0]
    return (np.argsort(np.argsort(V, axis=0, kind="stable"), axis=0) + 0.5) / n * 100.0


def scenario_dest(cfg: dict) -> pathlib.Path | None:
    """outputs/shared/scenarios/<scenario>/<model>/labour/ for a scenario variant (scen_*, a csv path), else None."""
    if not str(cfg.get("_variant") or "").startswith("scen_") or cfg["path"].get("source") != "csv":
        return None
    scenario = pathlib.Path(cfg["path"]["csv"]).stem.removeprefix("path_")
    return C.path(cfg, "outputs_dir") / "shared" / "scenarios" / scenario / "_".join(C.predictors(cfg)) / "labour"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--variant", help="a variant of config.yaml (e.g. roni_dmi, scen_1997_98): its own models and outputs")
    ap.add_argument("--bootstrap", action="store_true",
                    help="also the paired weather + parameter draws (each draw with its own replicate of the WBGT models)")
    ap.add_argument("--analog-onset", type=int, help="onset year of the past El Nino to replay as the scenario")
    ap.add_argument("--path-onset", type=int, default=2026, help="onset year of the path (default 2026)")
    ap.add_argument("--enso-lag", type=int, default=None,
                    help="El Nino part of the analogue (27 Dec 2026): keep the observed departure only in the months of "
                         "the analogue whose RONI, or that of one of the LAG months before, is 0.5 or more; in the other "
                         "months the scenario is the model's response to the forecast path")
    ap.add_argument("--scale-to-path", action="store_true",
                    help="scale the kept departures by the ratio of the forecast path's El Nino (sum of positive RONI over "
                         "the path months) to the analogue's over the same months")
    a = ap.parse_args(argv)
    cfg = C.load(a.config, a.variant)
    scen = scenario_dest(cfg)

    def out(name: str) -> pathlib.Path:
        if a.analog_onset:
            tag = f"analog_{a.analog_onset}"
            if a.enso_lag is not None:
                tag += f"_enso_lag{a.enso_lag}"
            if a.scale_to_path:
                tag += "_scaled"
            dd = C.out(cfg, "labour", name).parent / tag
            dd.mkdir(parents=True, exist_ok=True)
            return dd / name
        if scen is None:
            return C.out(cfg, "labour", name)
        scen.mkdir(parents=True, exist_ok=True)
        return scen / name
    S = WB.settings(cfg)
    q50, q90 = (float(p) for p in S["percentiles"])
    models = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    C.check_models(cfg, models, "models_wbgt.pkl")
    print(f"labour shocks, {C.label(cfg)}")
    FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "scripts/helpers/labour_wbgt_hourly.py")
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    D = F.Data(cfg, FW["fields"], D0.cwb_clim, D0.weights, D0.P)
    cells, lat, lon = D.cells, D.weights["lat"], D.weights["lon"]
    pp = C.out_in(cfg, "shared", "path.csv")
    if not pp.exists():
        raise SystemExit("outputs/shared/path.csv is missing: run python scripts/04_simulate.py first")
    path = pd.read_csv(pp, parse_dates=["date"]).set_index("date")
    dates = path.index[~path["lead_in"].to_numpy()]
    t_star = float(cfg["period"]["t_star"])
    store = C.work(cfg, "wbgt_hourly")
    keep, scale = {}, 1.0
    if a.analog_onset and (a.enso_lag is not None or a.scale_to_path):
        rr = pd.read_csv(pathlib.Path(__file__).resolve().parents[2] / "data/indices/roni/roni_nino34_monthly_ersst.csv")
        roni = pd.Series(rr["rel_ssta"].to_numpy(float), index=pd.to_datetime(rr["month"]))
        lag = a.enso_lag if a.enso_lag is not None else 0
        for d in dates:
            ya = pd.Timestamp(d.year - a.path_onset + a.analog_onset, d.month, 1)
            win = [ya - pd.DateOffset(months=k) for k in range(lag + 1)]
            keep[d] = (a.enso_lag is None) or bool(max(roni.get(w, -9) for w in win) >= 0.5)
        if a.scale_to_path:
            fc = sum(max(0.0, float(path.loc[d, "roni"])) for d in dates)
            an = sum(max(0.0, float(roni.get(pd.Timestamp(d.year - a.path_onset + a.analog_onset, d.month, 1), 0.0)))
                     for d in dates)
            scale = fc / an if an > 0 else 1.0
        print(f"El Nino part of the analogue: lag {a.enso_lag}, months kept "
              f"{[f'{d:%Y-%m}' for d in dates if keep[d]]}; scale {scale:.3f}", flush=True)
    qvars = [f"WBGT{e}_P{int(q)}" for e in WB.ENVS for q in (q50, q90)]

    # ---------------------------------------------------------------- blocks: those of step 5 when available
    bp = C.out_in(cfg, "shared", "blocks.csv")
    cand = paths.blocks(models, dates, qvars)
    if bp.exists():
        shared = pd.read_csv(bp)
        blocks = shared[shared["shift_years"].isin(cand["shift_years"])].reset_index(drop=True)
        src = "the blocks of step 5 (outputs/shared/blocks.csv)"
    else:
        blocks, src = cand, "blocks from the WBGT models (step 5 has not been run)"
    ok = [all(WB.store_path(store, pd.Timestamp(d.year - int(s), d.month, 1)).exists() for d in dates) for s in blocks["shift_years"]]
    blocks = blocks[ok].reset_index(drop=True)
    if not len(blocks):
        raise SystemExit("no historical block has hourly WBGT for every month of the path (step 6)")
    nb = len(blocks)
    print(f"path {dates[0]:%Y-%m} to {dates[-1]:%Y-%m} ({len(dates)} months); {nb} draws, {src}; t* = {t_star:g}")

    # ---------------------------------------------------------------- weights and tables
    ws_main, *ws_alt = F.weight_sets(cfg)["labour"]
    regions, codes = D.regions(ws_main)
    Wsets = {"employment, " + ws_main.split("_", 1)[1] + " weights within regions": D.W(ws_main)}
    if ws_alt:
        Wsets["employment, " + ws_alt[0].split("_", 1)[1] + " weights within regions"] = D.W(ws_alt[0])
    cosw = np.cos(np.deg2rad(lat[cells // len(lon)]))
    Wsets["national area average of the cells (Eq. 9, no regional employment)"] = np.tile(cosw / cosw.sum(), (len(codes), 1))
    wnames = list(Wsets)
    ld = C.path(cfg, "labour_dir")
    lc = cfg["labour"]
    emp, emp_year = L.read_regional_employment(ld / lc["regional_employment_table"], lc.get("employment_year", "latest"))
    emp = emp.loc[codes]
    svc = L.read_services_table(ld / lc["services_table"])
    print(f"employment: {lc['regional_employment_table']} ({emp_year}); services assumptions: {lc['services_table']}")
    sens = {}                                                         # data sensitivity cases: name -> (employment, Table 2a, year)
    for name, sd in (lc.get("data_sensitivity") or {}).items():
        e2, y2 = L.read_regional_employment(ld / sd.get("regional_employment_table", lc["regional_employment_table"]),
                                            sd.get("employment_year", lc.get("employment_year", "latest")))
        sens[name] = (e2.loc[codes], L.read_services_table(ld / sd.get("services_table", lc["services_table"])), y2)
        print(f"  case {name}: employment {y2}, services assumptions {sd.get('services_table', lc['services_table'])}")

    hist = {}                                                         # fitted response to the observed indices, by year
    for k in models:
        if k[0] in qvars:
            yy, ph = F.historical_fitted(D, models[k])
            hist[k] = dict(zip(yy.astype(int), ph))
    nE, nI, nR, nL = len(WB.ENVS), len(WB.INTENSITIES), len(codes), len(dates)
    Creg = np.empty((len(wnames), 2, nb, nL, nE, nI, nR))            # weights, path (scenario, neutral), draw, month
    shift = np.zeros((2, nL, nE, nR))                                 # D50, D90 of scenario minus neutral, regional
    Wm = Wsets[wnames[0]]
    CR, Creg_b = None, None
    if a.bootstrap:
        from stage1 import bootstrap as BS
        CR = BS.CellReplicates(D, models, BS.replicates(cfg))
        Creg_b = np.empty_like(Creg)
        print("bootstrap: each draw with the replicate of its block year (outputs/shared/bootstrap_replicates.csv)")

    with C.Timer("simulating the hourly WBGT and the work capacity"):
        for j, d in enumerate(dates):
            resp = {}
            for ke, e in enumerate(WB.ENVS):
                for q in (q50, q90):
                    mdl = models[(f"WBGT{e}_P{int(q)}", d.month)]
                    resp[(ke, q)] = [mdl.physical(simulate.x_vector(mdl, path, d, neutral), t_star)[0] for neutral in (False, True)]
                    if a.analog_onset and keep.get(d, True):
                        ya = d.year - a.path_onset + a.analog_onset
                        obs = D.fields[f"WBGT{e}_P{int(q)}"].loc[pd.Timestamp(ya, d.month, 1)].to_numpy(float)
                        neu = mdl.physical(simulate.x_vector(mdl, path, d, True), float(ya))[0]
                        resp[(ke, q)][0] = resp[(ke, q)][1] + scale * (obs - neu)
                shift[0, j, ke] = (resp[(ke, q50)][0] - resp[(ke, q50)][1]) @ Wm.T
                shift[1, j, ke] = (resp[(ke, q90)][0] - resp[(ke, q90)][1]) @ Wm.T
            for b, sh in enumerate(blocks["shift_years"].to_numpy()):
                hy = d.year - int(sh)
                W = WB.load_month(WB.store_path(store, pd.Timestamp(hy, d.month, 1)), cells)
                W = W[:, np.isfinite(W).all(axis=(0, 2, 3))]
                for ke, e in enumerate(WB.ENVS):
                    V = W[ke].reshape(-1, len(cells)).astype(float)
                    r = (percentile_rank(V) - q50) / (q90 - q50)
                    v50, v90 = f"WBGT{e}_P{int(q50)}", f"WBGT{e}_P{int(q90)}"
                    h50, h90 = hist[(v50, d.month)][hy], hist[(v90, d.month)][hy]
                    by = int(blocks["block_year"].iloc[b])
                    for p in range(2):
                        runs = [(Creg, resp[(ke, q50)][p] - h50, resp[(ke, q90)][p] - h90)]
                        if CR is not None:                                         # the draw's own replicate
                            runs.append((Creg_b,
                                         CR.response(by, v50, d, path, t_star, p == 1) - CR.fitted(by, v50, d.month, hy),
                                         CR.response(by, v90, d, path, t_star, p == 1) - CR.fitted(by, v90, d.month, hy)))
                        for Carr, d50, d90 in runs:
                            Vs = V + d50 + (d90 - d50) * r
                            for ki, it in enumerate(WB.INTENSITIES):
                                c = WB.hothaps(Vs, it).mean(axis=0)                 # Eq. 8, equal weights
                                for kw, name in enumerate(wnames):
                                    Carr[kw, p, b, j, ke, ki] = c @ Wsets[name].T
            if (j + 1) % 4 == 0 or j + 1 == nL:
                print(f"  {d:%Y-%m}", flush=True)

    # ---------------------------------------------------------------- sectors, quarters, shocks
    qlab, qpos, days = L.quarters_of(dates)
    quant = [float(x) for x in cfg["labour"].get("quantiles", [0.05, 0.5, 0.9, 0.95])]

    def summarise(sc, cs, cn):
        out = dict(shock_mean=sc.mean(), capacity_neutral=cn.mean(), capacity_scenario=cs.mean())
        out.update({f"shock_q{int(round(100 * x)):02d}": np.quantile(sc, x) for x in quant})
        return out

    def quarterly(X):                                                  # [..., month] -> [..., quarter], day weights
        return np.stack([(X[..., ix] * days[ix]).sum(-1) / days[ix].sum() for ix in qpos], axis=-1)

    def shock_tables(Creg, sfx=""):
        rows_q, rows_m, rows_d = [], [], []
        for kw, wn in enumerate(wnames):
            for case in (L.CASES + list(sens) if kw == 0 else ["central"]):
                e_, s_, c_ = (sens[case][0], sens[case][1], "central") if case in sens else (emp, svc, case)
                cap = L.sector_capacity(Creg[kw], e_, s_, c_)              # sector -> [path, draw, month]
                label = case if kw == 0 else ("area_weights_in_regions" if "area weights within" in wn else "national_area_average")
                for sct in SECTORS:
                    Cq = quarterly(cap[sct])
                    sq = 1 - Cq[0] / Cq[1]                                 # [draw, quarter]
                    for k, ql in enumerate(qlab):
                        rows_q.append(dict(sector=sct, quarter=ql, case=label, **summarise(sq[:, k], Cq[0][:, k], Cq[1][:, k]),
                                           n_draws=nb, use=NOTE[sct]))
                    if label == "central":
                        sm = 1 - cap[sct][0] / cap[sct][1]
                        for jm, dm in enumerate(dates):
                            rows_m.append(dict(sector=sct, date=dm, **summarise(sm[:, jm], cap[sct][0][:, jm], cap[sct][1][:, jm])))
                        for b in range(nb):
                            for k, ql in enumerate(qlab):
                                rows_d.append(dict(sector=sct, quarter=ql, draw=int(blocks["draw"].iloc[b]),
                                                   block_year=int(blocks["block_year"].iloc[b]), shock=sq[b, k],
                                                   capacity_scenario=Cq[0][b, k], capacity_neutral=Cq[1][b, k]))
        SQ = pd.DataFrame(rows_q)
        write_csv(SQ, out(f"shocks_quarterly{sfx}.csv"))
        write_csv(pd.DataFrame(rows_m), out(f"shocks_monthly{sfx}.csv"))
        RD = pd.DataFrame(rows_d)
        if sfx:
            RD.insert(4, "replicate", RD["block_year"].map(CR.replicate))
        write_csv(RD, out(f"shocks_by_draw_quarterly{sfx}.csv"))
        return SQ

    SQ = shock_tables(Creg)
    SQB = shock_tables(Creg_b, "_boot") if CR is not None else None

    mean_c = Creg[0].mean(axis=1)                                      # [path, month, env, intensity, region]
    rows = []
    for jm, dm in enumerate(dates):
        for ke, e in enumerate(WB.ENVS):
            for ki, it in enumerate(WB.INTENSITIES):
                for kr, cd in enumerate(codes):
                    rows.append(dict(date=dm, code=cd, region=regions[kr], environment=WB.ENV_NAME[e], intensity=it,
                                     capacity_neutral=mean_c[1, jm, ke, ki, kr], capacity_scenario=mean_c[0, jm, ke, ki, kr],
                                     shock=1 - mean_c[0, jm, ke, ki, kr] / mean_c[1, jm, ke, ki, kr]))
    write_csv(pd.DataFrame(rows), out("capacity_regional_monthly.csv"))
    rows = [dict(date=dm, code=cd, region=regions[kr], environment=WB.ENV_NAME[e],
                 shift_median=shift[0, jm, ke, kr], shift_p90=shift[1, jm, ke, kr])
            for jm, dm in enumerate(dates) for ke, e in enumerate(WB.ENVS) for kr, cd in enumerate(codes)]
    write_csv(pd.DataFrame(rows), out("wbgt_shift_monthly.csv"))
    es = [L.employment_shares(emp).assign(case="central", year=emp_year)]
    es += [L.employment_shares(e2).assign(case=nm, year=y2) for nm, (e2, _, y2) in sens.items()]
    es = pd.concat(es, ignore_index=True)
    write_csv(es[["case", "year"] + [c for c in es.columns if c not in ("case", "year")]], out("employment_shares.csv"))

    pd.set_option("display.width", 200)
    cen = SQ[SQ["case"] == "central"]
    print("\nShock by quarter, central case, mean across draws (per cent of baseline productivity):")
    print((100 * cen.pivot(index="sector", columns="quarter", values="shock_mean").reindex(SECTORS)).round(3).to_string())
    print("\nOther sector, by case (per cent):")
    print((100 * SQ[SQ["sector"] == "other"].pivot(index="case", columns="quarter", values="shock_mean")).round(3).to_string())
    if SQB is not None:
        print("\nOther sector, central case, 90% range (per cent): weather draws | paired weather + parameter draws")
        w = SQ[(SQ["sector"] == "other") & (SQ["case"] == "central")].set_index("quarter")
        pb = SQB[(SQB["sector"] == "other") & (SQB["case"] == "central")].set_index("quarter")
        print((100 * pd.DataFrame({"mean": w["shock_mean"], "weather_q05": w["shock_q05"], "weather_q95": w["shock_q95"],
                                   "paired_q05": pb["shock_q05"], "paired_q95": pb["shock_q95"]})).round(3).to_string())
    update_metadata(cfg, "08_labour_shocks", dict(path=f"{dates[0]:%Y-%m} to {dates[-1]:%Y-%m}", quarters=qlab, n_draws=nb,
                                                  blocks=src, t_star=t_star, employment_year=emp_year,
                                                  employment_table=lc["regional_employment_table"],
                                                  services_table=lc["services_table"],
                                                  data_sensitivity={k: v[2] for k, v in sens.items()}, weights=wnames,
                                                  wbgt=S))


if __name__ == "__main__":
    main()
