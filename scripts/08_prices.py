#!/usr/bin/env python3
"""Step 8, prices: the world rice price shock (price note of the methodology, Section 2, Eqs. 1-2), the ban risk and
the pass-through of import prices to the rice CPI (framework Eq. F8).

  1 estimate     helpers/prices_estimate_rice.py   Eq. (1) on the real Thai 5% export price, 1960-2025, its checks and
                                                    the episode validation (a few seconds)
  2 shocks       helpers/prices_shocks_rice.py     the central shock (S = 0) and the export ban stress scenario for the
                                                    El Nino paths, with the block-bootstrap range (about a minute)
  3 ban_risk     helpers/prices_ban_risk.py        does El Nino raise the probability of an export ban? (the ban table
                                                    of the world rice delivery, step 10)
  4 passthrough  helpers/prices_passthrough_f8.py  pass-through of the rice import price to the rice CPI, Eq. F8, for
                                                    SOAS's calibration (outputs/prices/f8_passthrough/)

Inputs in data/prices/ and data/indices/ (paths.prices_dir, paths.roni_monthly_file, paths.dmi_file); outputs in
outputs/prices/ (world_rice/shocks.csv is the hand-off). Stages 1-3 use the RONI directly (no Stage 1 weather); the
shocks include the C3S forecast path of step 04 (outputs/shared/path.csv) when it is there. See src/prices/README.md.

  python scripts/08_prices.py
  python scripts/08_prices.py --reps 200                      # a quicker bootstrap
  python scripts/08_prices.py --only shocks ban_risk          # some stages only
  python scripts/08_prices.py --ban-form both                 # also the ban variable as the share of the quarter's
                                                              # days (outputs/prices/world_rice_ban_share/)
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import sys

HELPERS = pathlib.Path(__file__).resolve().parent / "helpers"
STAGES = ("estimate", "shocks", "ban_risk", "passthrough")


def helper(name: str):
    f = HELPERS / name
    spec = importlib.util.spec_from_file_location(f"_prices_{f.stem}", f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod   # registered, so that multiprocessing can pickle its functions
    spec.loader.exec_module(mod)
    return mod.main


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--only", nargs="+", choices=STAGES, help="stages to run (default: all four)")
    ap.add_argument("--reps", type=int, default=1000, help="bootstrap replications (default 1000)")
    ap.add_argument("--block-years", type=int, default=5, help="length of the bootstrap blocks in years (default 5)")
    ap.add_argument("--skip-estimate", action="store_true", help="the same as --only shocks ban_risk passthrough")
    ap.add_argument("--ban-form", choices=("any", "share", "both"), default="any",
                    help="ban variable of stages 1-2: any (1 in a quarter with a ban, main; outputs/prices/world_rice), "
                         "share (share of the quarter's days; outputs/prices/world_rice_ban_share), or both runs")
    a = ap.parse_args(argv)
    stages = a.only or [s for s in STAGES if not (a.skip_estimate and s == "estimate")]
    common = ["--config", a.config] if a.config else []
    for form in (("any", "share") if a.ban_form == "both" else (a.ban_form,)):
        if "estimate" in stages:
            print(f"=== world rice price: estimation (Eq. 1), ban variable: {form}")
            helper("prices_estimate_rice.py")(common + ["--ban-form", form])
        if "shocks" in stages:
            print(f"\n=== world rice price: shocks (Eq. 2), ban variable: {form}")
            helper("prices_shocks_rice.py")(common + ["--reps", str(a.reps), "--block-years", str(a.block_years),
                                                      "--ban-form", form])
    if "ban_risk" in stages:
        print("\n=== world rice price: ban risk")
        helper("prices_ban_risk.py")(common)
    if "passthrough" in stages:
        print("\n=== pass-through of import prices to the rice CPI (Eq. F8)")
        helper("prices_passthrough_f8.py")(common)
    return 0


if __name__ == "__main__":
    sys.exit(main())
