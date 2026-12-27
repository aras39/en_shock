#!/usr/bin/env python3
"""Labour-productivity shocks of the past El Nino episodes in the climate of their own time (January 2027 revision).

All El Nino episodes since 1986 (delivery.then_paths of config.yaml, make_episode_paths.py). The replayed episodes
of the delivery (1997-98, 2015-16, 2023-24) shift the hourly WBGT by
D_q = W_hat_q(x^S; t*) - W_hat_q(x_obs(Y_b); Y_b) with t* = 2026, today's climate. For calibrating DEFINE-PH against
the economic outcomes of the episodes, the variants scen_<episode>_then of config.yaml set t* to the episode's first
year, so that the neutral and the El Nino weather are those of the time:

    S_q = 1 - capacity(x^S; t_e) / capacity(0; t_e)

Everything else (draws, Hothaps functions, employment weights) is as for the replayed episodes; the quarters set to
zero are those of delivery.then_paths (the onset-year quarters up to July-September). These results do not depend on
the forecast: they are computed once (python scripts/run_all.py --from 4 --to 6 --then only ..., then this script;
workflow labour-past-episodes) and the stored files are copied into each month's workbook. This script assembles the shocks that step 06 wrote to outputs/shared/scenarios/<episode>_then/roni/labour/
in the format of 09_deliver_labour_shocks.py:

  outputs/delivery/labour_shocks_then_define_ph.csv     sector x episode x quarter: S, range, stress path
  outputs/delivery/labour_shocks_then_episode_totals.csv

  python scripts/helpers/labour_past_episodes.py
"""
import importlib.util
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402

spec = importlib.util.spec_from_file_location("deliver_labour", ROOT / "scripts/09_deliver_labour_shocks.py")
DLS = importlib.util.module_from_spec(spec)
spec.loader.exec_module(DLS)

def main():
    cfg = C.load()
    rows, tots = [], []
    for p in cfg["delivery"]["then_paths"]:
        key = str(p["name"])
        sub = f"scenarios/{key}_then/roni/labour"
        if not (DLS.folder(cfg, sub) / "shocks_quarterly.csv").exists():
            raise SystemExit(f"{sub} is missing: run step 06 with the scenarios (scen_*_then in config.yaml)")
        r, t = DLS.one_path(cfg, key, sub, str(p["first"]), int(p["quarters"]), int(p["in_path"]),
                            tuple(str(q) for q in p.get("labour_zero", ())))
        for x in r + t:
            x["climate_year"] = int(p["climate_year"])
        rows += r
        tots += t
    out = C.path(cfg, "outputs_dir") / "delivery"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "labour_shocks_then_define_ph.csv", index=False)
    T = pd.DataFrame(tots)
    T.to_csv(out / "labour_shocks_then_episode_totals.csv", index=False)
    print(T[["sector", "path", "climate_year", "total_loss_pct_of_annual", "p05", "p95"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
