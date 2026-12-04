#!/usr/bin/env python3
"""DMI test for the labour channel: does RONI + DMI predict the WBGT percentiles better than RONI alone, out of
sample? A stand-alone check; it does not change the fit. The rule (27 Nov): keep the DMI only if it improves the
out-of-sample predictions.

The test is the skill part of dmi_analysis.py, applied to the WBGT statistics of step 7 that the shocks use
(median and 90th percentile of the working hours, in the sun and in the shade): the fit's lag set (model.lag_candidates)
with RONI and DMI is compared with the same lag set holding the RONI only, with everything else the fit's own
(predictands, trend, EOF-CCA, (My, Mc) grid, leave-5-years-out CV, and the nested CV of step 7: 5-year July-June
blocks held out, the configuration chosen again on the remaining years). Skill on the 17 regions with population
weights, as for the shocks.

The paired test: for every held-out year, the squared error of the nested hindcast (standardised anomaly) with the
RONI only minus that with RONI + DMI, averaged over the months and regions of a group; a moving-block bootstrap over
years (5-year blocks, model.seed) gives a 90 % interval for the reduction of the MSE. dmi_helps = yes when the whole
interval is above zero.

Each variable-month is saved when done (outputs/shared/work/labour_dmi/), so the run can be stopped and
started again; --combine writes the tables from the saved months.

  python scripts/helpers/analysis/labour_dmi_test.py                     # every month of the four percentiles, then the tables
  python scripts/helpers/analysis/labour_dmi_test.py --vars WBGTSUN_P90 --months 9 10 11
  python scripts/helpers/analysis/labour_dmi_test.py --combine           # only the tables, from the saved months
Writes outputs/shared/analysis/dmi_labour/: skill_summary.csv (by variable and quarter, and the year), skill_regions.csv,
skill_by_region_quarter.csv, mse_by_year.csv, nested_choices.csv and summary.txt.
"""
from __future__ import annotations

import argparse
import importlib.util
import multiprocessing as mp
import pathlib
import pickle
import sys
import time

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402

spec = importlib.util.spec_from_file_location("dmi_analysis", HERE / "dmi_analysis.py")
DA = importlib.util.module_from_spec(spec)
sys.modules["dmi_analysis"] = DA
spec.loader.exec_module(DA)

VARS = ["WBGTSUN_P50", "WBGTSUN_P90", "WBGTSHD_P50", "WBGTSHD_P90"]   # the four models of the shocks (step 8)
WS = "r17_population"


def load(config):
    cfg = C.load(config)
    cfg["model"]["predictors"] = ["roni", "dmi"]       # both menus are built here, whatever the main run uses
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "scripts/helpers/labour_wbgt_hourly.py")
    return cfg, F.Data(cfg, FW["fields"], D0.cwb_clim, D0.weights, D0.P)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--vars", nargs="*", default=VARS)
    ap.add_argument("--months", nargs="*", type=int, default=list(range(1, 13)))
    ap.add_argument("--workers", type=int, default=max(1, mp.cpu_count()))
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--combine", action="store_true", help="only the tables, from the saved months")
    ap.add_argument("--max-minutes", type=float, default=None, help="stop starting new months after this time")
    a = ap.parse_args()
    cfg, D = load(a.config)
    DA.D, DA.WSETS = D, [WS]
    print(f"lag sets: {dict(D.lag_sets)}; predictors {D.predictors}; weights {WS}")
    work = C.work(cfg, "labour_dmi")
    work.mkdir(parents=True, exist_ok=True)
    out = C.out(cfg, "analysis", "dmi_labour", "x").parent
    out.mkdir(parents=True, exist_ok=True)

    if not a.combine:
        todo = [(v, m) for v in a.vars for m in a.months if not (work / f"{v}_{m:02d}.pkl").exists()]
        print(f"{len(todo)} variable-months to run, {a.workers} workers")
        t0 = time.time()
        with mp.get_context("fork").Pool(a.workers) as pool:
            for r in pool.imap_unordered(DA.run_one, todo):
                with open(work / f"{r['var']}_{r['month']:02d}.pkl", "wb") as f:
                    pickle.dump(r, f)
                if a.max_minutes and time.time() - t0 > 60 * a.max_minutes:
                    pool.terminate()
                    print("time limit: stopped; run again to continue")
                    return
    res = []
    for v in VARS:
        for m in range(1, 13):
            p = work / f"{v}_{m:02d}.pkl"
            if p.exists():
                with open(p, "rb") as f:
                    res.append(pickle.load(f))
    missing = 48 - len(res)
    if missing:
        print(f"{missing} variable-months still to run: tables not written")
        return
    R, SUM, RQ = DA.skill_tables(res, cfg, a.boot, cfg["model"].get("seed", 42))
    R.to_csv(out / "skill_regions.csv", index=False)
    SUM.to_csv(out / "skill_summary.csv", index=False)
    RQ.to_csv(out / "skill_by_region_quarter.csv", index=False)
    pd.DataFrame([c for r in res for c in r["choices"]]).to_csv(out / "nested_choices.csv", index=False)
    # squared error of each held-out year, mean over the months and regions of each variable
    rows = []
    for r in res:
        o = r["obs"][WS]
        for mn in DA.MENUS:
            e2 = ((r["pred"][mn][WS] - o) ** 2).mean(axis=1)
            rows += [dict(var=r["var"], month=r["month"], year=int(y), menu=mn, e2=float(e)) for y, e in zip(r["years"], e2)]
    Y = pd.DataFrame(rows).pivot_table(index=["var", "year"], columns="menu", values="e2", aggfunc="mean").reset_index()
    Y["reduction_pct"] = 100 * (Y["roni"] - Y["roni_dmi"]) / Y["roni"]
    Y.to_csv(out / "mse_by_year.csv", index=False)
    cols = ["var", "quarter", "rho_nested_roni", "rho_nested_roni_dmi", "d_rho_nested", "mse_reduction_pct",
            "mse_reduction_p05", "mse_reduction_p95", "dmi_helps", "pct_region_months_better_with_dmi"]
    txt = ("MSE reduction from adding the DMI to the WBGT models (%, nested CV, 17 regions, population weights; "
           "> 0 = the DMI helps; 90 % moving-block bootstrap interval)\n" + SUM[cols].round(3).to_string(index=False))
    (out / "summary.txt").write_text(txt + "\n")
    print("\n" + txt + f"\n\nwrote {out}")


if __name__ == "__main__":
    main()
