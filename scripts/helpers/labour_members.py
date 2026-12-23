#!/usr/bin/env python3
"""Labour, the C3S members: the forecast's shocks for every member of the C3S ensemble, each member with every
weather draw and that draw's replicate of the WBGT models, so that the ranges and the stress path of the forecast
include both the spread of the forecast and the model uncertainty.

Draw (m, b) has
  * the path of member m: the median path (outputs/shared/path.csv) with member m's RONI from the first month the
    members differ (October 2026, the first centred mean with a forecast month), then member m's own tail, a linear
    decay from its last forecast month to zero (path.tail of config.yaml);
  * the historical weather of block b and the replicate of the WBGT models of block b's year: the paired weather +
    parameter draws of labour_shocks.py --bootstrap.
With 100 members and 73 blocks this gives 7,300 draws. The shift of draw (m, b) in month d is
    D_q = Wr_b(x^m; t*) - Wr_b(x_obs(Y_b); Y_b),   q = P50, P90,
and the hours are shifted and passed through the Hothaps functions exactly as in labour_shocks.py (central case of
Table 2a, the employment weights of the main run). Only the months whose predictors differ between members are
computed (with the lag of 6 months: October 2026 to December 2027, whole quarters); in every other quarter a
member's draw equals the median path's paired draw of the same block, taken from shocks_by_draw_quarterly_boot.csv.

Stages (each can be run alone; the first can be stopped and run again, it keeps every finished month):
  months    the capacities of the member draws, month by month -> outputs/shared/work/labour_members/<YYYY-MM>.npz
  tables    outputs/labour/shocks_by_draw_quarterly_members.csv.gz   sector, quarter, member, draw: the shock
            outputs/labour/shocks_quarterly_members.csv               by sector and quarter: mean, quantiles

  python scripts/helpers/labour_members.py                         # everything (about 10 minutes on 4 cores)
  python scripts/helpers/labour_members.py --max-minutes 2.5       # part of the months; run again to go on
  python scripts/helpers/labour_members.py --check                 # adds the median path as a member: its draws must
                                                                   # equal shocks_by_draw_quarterly_boot.csv
Needs the main run of labour_shocks.py --bootstrap (forecast path) first.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from stage1 import bootstrap as BS  # noqa: E402
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import paths, simulate  # noqa: E402
from stage1 import wbgt as WB  # noqa: E402
from stage1.outputs import update_metadata, write_csv  # noqa: E402

SECTORS = ["agriculture", "electricity", "other", "construction", "industry", "services"]
CHUNK = 20                                   # members per Hothaps call (memory)
G = {}                                       # state shared with the worker processes (fork)


def member_paths(cfg: dict, path: pd.DataFrame, members: pd.DataFrame, check: bool) -> dict[str, pd.DataFrame]:
    """Full monthly path of every member: path.csv with the member's values in the months where the members
    differ, then the member's own tail (linear decay from its last forecast month, path.tail)."""
    tail = cfg["path"].get("tail") or {}
    dec, zer = int(tail.get("decay_months") or 0), int(tail.get("zero_months") or 0)
    M = members.copy()
    M["key"] = M["system"] + " #" + M["member"].astype(str)
    piv = {v: M.pivot(index="date", columns="key", values=v).sort_index() for v in ("roni", "dmi")}
    differ = piv["roni"].index[(piv["roni"].max(axis=1) - piv["roni"].min(axis=1)) > 1e-9]
    first, last = differ.min(), piv["roni"].index.max()
    out = {}
    for k in piv["roni"].columns:
        c = pd.DataFrame({v: piv[v][k] for v in ("roni", "dmi")}).loc[first:last]
        c, _, _ = paths.add_tail(c, dec, zer)
        p = path.copy()
        common = p.index.intersection(c.index)
        common = common[common >= first]
        p.loc[common, ["roni", "dmi"]] = c.loc[common, ["roni", "dmi"]].to_numpy()
        out[k] = p
    if check:
        out["median path (check)"] = path.copy()
    return out


def work_month(job):
    """Capacities of every member draw and of the neutral path for path month j and block b:
    scenario (members, env, intensity, region), neutral (env, intensity, region)."""
    j, b = job
    g = G
    d = g["dates"][j]
    sh, by = int(g["blocks"]["shift_years"].iloc[b]), int(g["blocks"]["block_year"].iloc[b])
    hy = d.year - sh
    W = WB.load_month(WB.store_path(g["store"], pd.Timestamp(hy, d.month, 1)), g["cells"])
    W = W[:, np.isfinite(W).all(axis=(0, 2, 3))]
    CR, keys, Wm = g["CR"], g["keys"], g["Wm"]
    nM = len(keys)
    S = np.empty((nM, len(WB.ENVS), len(WB.INTENSITIES), Wm.shape[0]), np.float32)
    N = np.empty((len(WB.ENVS), len(WB.INTENSITIES), Wm.shape[0]), np.float32)
    for ke, e in enumerate(WB.ENVS):
        V = W[ke].reshape(-1, len(g["cells"])).astype(float)
        r = (percentile_rank(V) - g["q50"]) / (g["q90"] - g["q50"])
        v50, v90 = f"WBGT{e}_P{int(g['q50'])}", f"WBGT{e}_P{int(g['q90'])}"
        f50, f90 = CR.fitted(by, v50, d.month, hy), CR.fitted(by, v90, d.month, hy)
        n50 = CR.response(by, v50, d, g["path"], g["t_star"], True) - f50
        n90 = CR.response(by, v90, d, g["path"], g["t_star"], True) - f90
        Vs = V + n50 + (n90 - n50) * r
        for ki, it in enumerate(WB.INTENSITIES):
            N[ke, ki] = WB.hothaps(Vs, it).mean(axis=0) @ Wm.T
        D50 = np.stack([CR.response(by, v50, d, g["mpaths"][k], g["t_star"], False) for k in keys]) - f50
        D90 = np.stack([CR.response(by, v90, d, g["mpaths"][k], g["t_star"], False) for k in keys]) - f90
        for a in range(0, nM, CHUNK):
            Vs = V[None] + D50[a:a + CHUNK, None, :] + (D90 - D50)[a:a + CHUNK, None, :] * r[None]
            for ki, it in enumerate(WB.INTENSITIES):
                S[a:a + CHUNK, ke, ki] = WB.hothaps(Vs, it).mean(axis=1) @ Wm.T
    return j, b, S, N


def percentile_rank(V: np.ndarray) -> np.ndarray:
    """Percentile (0-100) of every hour within its cell (as in labour_shocks.py)."""
    n = V.shape[0]
    return (np.argsort(np.argsort(V, axis=0, kind="stable"), axis=0) + 0.5) / n * 100.0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--only", nargs="+", choices=["months", "tables"], default=["months", "tables"])
    ap.add_argument("--max-minutes", type=float, help="months: stop after this many minutes (run again to go on)")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--check", action="store_true", help="add the median path as a member and compare its draws")
    a = ap.parse_args(argv)
    cfg = C.load(a.config)
    t0 = time.time()
    S_ = WB.settings(cfg)
    q50, q90 = (float(p) for p in S_["percentiles"])
    models = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    C.check_models(cfg, models, "models_wbgt.pkl")
    FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "scripts/helpers/labour_wbgt_hourly.py")
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    D = F.Data(cfg, FW["fields"], D0.cwb_clim, D0.weights, D0.P)
    path = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"]).set_index("date")
    members = pd.read_csv(C.out(cfg, "shared", "path_members.csv"), parse_dates=["date"])
    dates = path.index[~path["lead_in"].to_numpy()]
    t_star = float(cfg["period"]["t_star"])
    qvars = [f"WBGT{e}_P{int(q)}" for e in WB.ENVS for q in (q50, q90)]
    mpaths = member_paths(cfg, path, members, a.check)
    keys = list(mpaths)

    # months whose predictors differ between members, extended to whole quarters
    diff = [any(not np.allclose(simulate.x_vector(models[(v, d.month)], mpaths[k], d),
                                simulate.x_vector(models[(v, d.month)], path, d)) for k in keys for v in qvars)
            for d in dates]
    qlab, qpos, days = L.quarters_of(dates)
    qsel = [k for k, ix in enumerate(qpos) if any(diff[i] for i in ix)]
    jsel = sorted(i for k in qsel for i in qpos[k])
    print(f"{len(keys)} member paths; months computed: {dates[jsel[0]]:%Y-%m} to {dates[jsel[-1]]:%Y-%m} "
          f"({len(jsel)} months, quarters {qlab[qsel[0]]}-{qlab[qsel[-1]]}); the other quarters are the median path's")

    # draws: the blocks and replicates of the paired draws of the main run
    bd = pd.read_csv(C.out(cfg, "labour", "shocks_by_draw_quarterly_boot.csv"))
    blocks_all = pd.read_csv(C.out(cfg, "shared", "blocks.csv"))
    used = bd.groupby("draw")["block_year"].first()
    blocks = blocks_all[blocks_all["draw"].isin(used.index)].set_index("draw").loc[used.index].reset_index()
    if not (blocks["block_year"].to_numpy() == used.to_numpy()).all():
        raise SystemExit("blocks.csv does not match the draws of shocks_by_draw_quarterly_boot.csv: rerun labour_shocks.py --bootstrap")
    nb = len(blocks)
    ws_main = F.weight_sets(cfg)["labour"][0]
    regions, codes = D.regions(ws_main)
    Wm = D.W(ws_main)
    wdir = C.work(cfg, "labour_members")
    wdir.mkdir(parents=True, exist_ok=True)
    stamp = dict(models=os.path.getmtime(C.work(cfg, "models_wbgt.pkl")),
                 members=float(pd.util.hash_pandas_object(members[["system", "member", "date", "roni"]]).sum() % 10**12),
                 keys="|".join(keys), blocks="|".join(map(str, blocks["block_year"])))

    def fresh(p):
        if not p.exists():
            return False
        with np.load(p, allow_pickle=True) as z:
            return z["stamp"].item() == stamp

    if "months" in a.only:
        todo = [j for j in jsel if not fresh(wdir / f"{dates[j]:%Y-%m}.npz")]
        print(f"months to compute: {len(todo)} of {len(jsel)}; {nb} blocks x {len(keys)} members; {a.jobs} processes")
        G.update(dates=dates, blocks=blocks, store=C.work(cfg, "wbgt_hourly"), cells=D.cells,
                 CR=BS.CellReplicates(D, models, BS.replicates(cfg)), keys=keys, Wm=Wm, q50=q50, q90=q90,
                 path=path, mpaths=mpaths, t_star=t_star)
        import multiprocessing as mp
        ctx = mp.get_context("fork")
        for j in todo:
            if a.max_minutes and (time.time() - t0) / 60 > a.max_minutes:
                print(f"stopped after {a.max_minutes} minutes; run again to go on")
                return 0
            Sm = np.empty((len(keys), nb, len(WB.ENVS), len(WB.INTENSITIES), len(codes)), np.float32)
            Nm = np.empty((nb, len(WB.ENVS), len(WB.INTENSITIES), len(codes)), np.float32)
            with ctx.Pool(a.jobs) as pool:
                for _, b, Sb, Nb in pool.imap_unordered(work_month, [(j, b) for b in range(nb)]):
                    Sm[:, b], Nm[b] = Sb, Nb
            np.savez_compressed(wdir / f"{dates[j]:%Y-%m}.npz", scenario=Sm, neutral=Nm, stamp=np.array(stamp, dtype=object))
            print(f"  {dates[j]:%Y-%m} done ({(time.time() - t0) / 60:.1f} min)", flush=True)

    if "tables" in a.only:
        missing = [f"{dates[j]:%Y-%m}" for j in jsel if not fresh(wdir / f"{dates[j]:%Y-%m}.npz")]
        if missing:
            raise SystemExit(f"months not computed yet: {missing}; run --only months")
        lc = cfg["labour"]
        ld = C.path(cfg, "labour_dir")
        emp, emp_year = L.read_regional_employment(ld / lc["regional_employment_table"], lc.get("employment_year", "latest"))
        emp = emp.loc[codes]
        svc = L.read_services_table(ld / lc["services_table"])
        Sc = np.stack([np.load(wdir / f"{dates[j]:%Y-%m}.npz", allow_pickle=True)["scenario"] for j in jsel], axis=2)
        Nc = np.stack([np.load(wdir / f"{dates[j]:%Y-%m}.npz", allow_pickle=True)["neutral"] for j in jsel], axis=1)
        # [member, block, month, env, int, region] and [block, month, env, int, region]
        capS = L.sector_capacity(Sc, emp, svc, "central")
        capN = L.sector_capacity(Nc, emp, svc, "central")
        pos = {j: i for i, j in enumerate(jsel)}
        rows = []
        base = bd.set_index(["sector", "quarter", "draw"])
        for s in SECTORS:
            for k, ql in enumerate(qlab):
                if k in qsel:
                    ix = [pos[i] for i in qpos[k]]
                    w = days[qpos[k]]
                    cs = (capS[s][..., ix] * w).sum(-1) / w.sum()          # [member, block]
                    cn = (capN[s][..., ix] * w).sum(-1) / w.sum()          # [block]
                    sq = 1 - cs / cn[None]
                else:
                    sq = np.tile(base.loc[(s, ql)].loc[blocks["draw"], "shock"].to_numpy(), (len(keys), 1))
                for mi, key in enumerate(keys):
                    rows.append(pd.DataFrame({"sector": s, "quarter": ql, "member": key, "draw": blocks["draw"].to_numpy(),
                                              "block_year": blocks["block_year"].to_numpy(), "shock": sq[mi],
                                              "computed": k in qsel}))
        R = pd.concat(rows, ignore_index=True)
        if a.check:
            ck = R[R["member"] == "median path (check)"].set_index(["sector", "quarter", "draw"])["shock"]
            ref = base["shock"].reindex(ck.index)
            print(f"check: the median path's draws against shocks_by_draw_quarterly_boot.csv, max |difference| = "
                  f"{(ck - ref).abs().max():.2e}")
            R = R[R["member"] != "median path (check)"]
        R["replicate"] = R["block_year"].map(BS.replicates(cfg)["replicate"])
        write_csv(R.drop(columns="computed"), C.out(cfg, "labour", "shocks_by_draw_quarterly_members.csv.gz"))
        stale = C.out(cfg, "labour", "shocks_by_draw_quarterly_members_unadjusted.csv.gz")
        if stale.exists():                      # the March correction (labour_march_fix.py) must start from these new draws
            stale.unlink()
        cen = pd.read_csv(C.out(cfg, "labour", "shocks_quarterly.csv"))
        cen = cen[cen["case"] == "central"].set_index(["sector", "quarter"])["shock_mean"]
        summ = R.groupby(["sector", "quarter"])["shock"].agg(
            shock_mean_members="mean", shock_q05=lambda x: np.quantile(x, 0.05), shock_q50="median",
            shock_q95=lambda x: np.quantile(x, 0.95), n_draws="size").reset_index()
        summ.insert(2, "shock_mean_median_path", [cen.get((s, q), np.nan) for s, q in zip(summ["sector"], summ["quarter"])])
        write_csv(summ, C.out(cfg, "labour", "shocks_quarterly_members.csv"))
        o = summ[summ["sector"].isin(["agriculture", "electricity", "other"])]
        pd.set_option("display.width", 200)
        print((100 * o.pivot(index="quarter", columns="sector", values="shock_q95")).round(2).to_string())
        update_metadata(cfg, "08_labour_members", dict(members=len(keys) - int(a.check), blocks=nb, n_draws=len(keys) * nb,
                                                       months_computed=[f"{dates[j]:%Y-%m}" for j in jsel]))
    print(f"done in {(time.time() - t0) / 60:.1f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
