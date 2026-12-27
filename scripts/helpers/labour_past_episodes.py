#!/usr/bin/env python3
"""Labour-productivity shocks of the past El Nino episodes in the climate of their own time (January 2027 revision).

The replayed episodes of the delivery (1997-98, 2015-16, 2023-24) shift the hourly WBGT by
D_q = W_hat_q(x^S; t*) - W_hat_q(x_obs(Y_b); Y_b) with t* = 2026, today's climate. For calibrating DEFINE-PH against
the economic outcomes of the episodes, the variants scen_<episode>_then of config.yaml set t* to the episode's first
year (1997, 2015, 2023), so that the neutral and the El Nino weather are those of the time:

    S_q = 1 - capacity(x^S; t_e) / capacity(0; t_e)

Everything else (draws, Hothaps functions, employment weights, the onset quarters set to zero) is as for the replayed
episodes. This script assembles the shocks that step 06 wrote to outputs/shared/scenarios/<episode>_then/roni/labour/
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
from stage1 import delivery as DL  # noqa: E402

spec = importlib.util.spec_from_file_location("deliver_labour", ROOT / "scripts/09_deliver_labour_shocks.py")
DLS = importlib.util.module_from_spec(spec)
spec.loader.exec_module(DLS)

EPISODES = {"1997-98": 1997, "2015-16": 2015, "2023-24": 2023}


def main():
    cfg = C.load()
    zero = (cfg["delivery"].get("labour_zero") or {})
    rows, tots = [], []
    for p in DL.paths(cfg):
        if p["key"] not in EPISODES:
            continue
        sub = f"scenarios/{p['key']}_then/roni/labour"
        if not (DLS.folder(cfg, sub) / "shocks_quarterly.csv").exists():
            raise SystemExit(f"{sub} is missing: run step 06 with the scenarios (scen_*_then in config.yaml)")
        r, t = DLS.one_path(cfg, p["label"], sub, p["first"], p["quarters"], p["in_path"],
                            tuple(str(q) for q in zero.get(p["key"], ())))
        for x in r + t:
            x["climate_year"] = EPISODES[p["key"]]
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
