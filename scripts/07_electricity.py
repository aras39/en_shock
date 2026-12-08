#!/usr/bin/env python3
"""Step 7, electricity: the daily cooling degree days and temperatures by grid (electricity note, Eqs. 1-3), then
the hand-off check of the electricity files.

  1 daily   helpers/electricity_daily.py   store -> observed -> simulate -> check: the hourly 2 m temperature of the
                                            model cells (from the hourly ERA5 files, paths.era5_hourly_dir), the daily
                                            CDD and temperatures by grid, observed and simulated for the forecast path
                                            and the scenarios (both models, with the paired weather + parameter draws),
                                            and the Section 3.2 checks
  2 check   src/stage1/handoff.py           every electricity file (Stage 1's and the daily tables) is there, is newer
                                            than the model it comes from and covers the months it should; the electricity
                                            model (Eqs. 2-3 of the electricity note) runs from here once its code is in
                                            this repository

  python scripts/07_electricity.py                         # both stages (the main run and the RONI + DMI variant)
  python scripts/07_electricity.py --check-only            # only the hand-off check (no hourly files needed)
  python scripts/07_electricity.py --check-only --variant roni_dmi   # the check of the RONI + DMI variant
  python scripts/07_electricity.py --daily-only store      # stages of electricity_daily.py only (here: the store)

The daily stage needs the scenario paths of step 04 (--scenarios) and both models (step 03 and --variant roni_dmi).
Exits with 1 if a file is missing or stale.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import handoff  # noqa: E402

DAILY_STAGES = ("store", "observed", "simulate", "check")


def daily(argv: list[str]) -> int:
    f = HERE / "helpers" / "electricity_daily.py"
    spec = importlib.util.spec_from_file_location(f"_electricity_{f.stem}", f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod   # registered, so that multiprocessing can pickle its functions
    spec.loader.exec_module(mod)
    return mod.main(argv) or 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--variant", help="with --check-only: check a variant's outputs (e.g. roni_dmi)")
    ap.add_argument("--check-only", action="store_true", help="only the hand-off check (stage 2)")
    ap.add_argument("--daily-only", nargs="*", choices=DAILY_STAGES, metavar="STAGE",
                    help="only the daily tables: all their stages, or these (store, observed, simulate, check)")
    ap.add_argument("--no-dmi", action="store_true", help="daily: the RONI-alone model only")
    ap.add_argument("--no-bootstrap", action="store_true", help="daily: without the paired weather + parameter draws")
    ap.add_argument("--max-minutes", type=float, help="daily, store: stop after this many minutes (run again to go on)")
    a = ap.parse_args(argv)
    if a.variant and not a.check_only:
        raise SystemExit("--variant goes with --check-only: the daily tables of the RONI + DMI models are made by the "
                         "main run (--with-dmi of helpers/electricity_daily.py)")
    common = ["--config", a.config] if a.config else []
    if not a.check_only:
        args = common + ([] if a.no_dmi else ["--with-dmi"]) + ([] if a.no_bootstrap else ["--bootstrap"]) \
            + (["--only", *a.daily_only] if a.daily_only else []) \
            + (["--max-minutes", str(a.max_minutes)] if a.max_minutes else [])
        print("=== daily CDD and temperatures by grid (helpers/electricity_daily.py)", flush=True)
        rc = daily(args)
        if rc:
            return rc
        if a.daily_only is not None:
            return 0
    bad = 0
    for v in ([a.variant] if a.check_only else [None] + ([] if a.no_dmi else ["roni_dmi"])):
        print(f"\n=== hand-off check{f' ({v})' if v else ''}", flush=True)
        bad += handoff.check(C.load(a.config, v), "electricity")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
