#!/usr/bin/env python3
"""The main run, steps 00-10 in order: every hand-off file and both deliveries, end to end.

  00  download_inputs            inputs that are not in the repository (only with --from 0; --download-c3s for the
                                 monthly C3S forecast)
  01  prepare_inputs             ERA5 land cells, section weights, Table 2 fields at the cells, observed tables
  02  hourly_metrics      [h]    hourly rows of Table 2 (EDD, TMAX, ...) from the hourly ERA5 files
  03  fit_climate_model          EOF-CCA from the RONI to the weather, cross-validated; then the RONI + DMI variant
  04  simulate                   the C3S path and its simulated weather (RONI, then RONI + DMI on the same path); the
                                 El Nino scenarios of the direct approach
  05  agriculture                hand-off check of the agriculture files, both models
  06  labour              [h]    hourly WBGT, its EOF-CCA, the shocks (paired draws, scenarios) and the C3S members
  07  electricity         [h]    daily CDD and temperatures by grid (both models, paired draws), then the hand-off
                                 check, both models
  08  prices                     world rice price shock, ban risk, F8 pass-through
  09  deliver_labour_shocks      outputs/delivery/labour_shocks_*      (SOAS)
  10  deliver_world_rice_shocks  outputs/delivery/world_rice_shocks_*  (SOAS)

[h] needs the hourly ERA5 files (paths.era5_hourly_dir, or --azure to download what is missing). --no-hourly leaves
out step 02, step 06 and the daily tables of step 07; steps 09-10 then repackage the labour outputs already there.

  python scripts/run_all.py                              # steps 01-10, everything (hours the first time: hourly WBGT)
  python scripts/run_all.py --no-hourly                  # without the hourly steps
  python scripts/run_all.py --from 0                     # download the inputs first (00_download_inputs.py --all)
  python scripts/run_all.py --download-c3s --from 4 --labour-from shocks --no-scenarios
                                                         # each month, a new C3S forecast: refits nothing (update
                                                         # delivery: in config.yaml before steps 09-10)
  python scripts/run_all.py --from 8                     # prices and the two deliveries
  python scripts/run_all.py --variant lags_menu --from 3 --to 7   # one variant alone (steps 03, 04, 05, 07)
  python scripts/run_all.py --quick --to 3               # trial fit: 3 months x 3 variables
  python scripts/run_all.py --dry-run                    # list the steps and their options, run nothing

The run stops at the first step that fails. Every step also runs on its own: python scripts/<NN>_<name>.py --help.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from stage1 import config as C  # noqa: E402

STEPS = {0: "00_download_inputs.py", 1: "01_prepare_inputs.py", 2: "02_hourly_metrics.py",
         3: "03_fit_climate_model.py", 4: "04_simulate.py", 5: "05_agriculture.py", 6: "06_labour.py",
         7: "07_electricity.py", 8: "08_prices.py", 9: "09_deliver_labour_shocks.py",
         10: "10_deliver_world_rice_shocks.py"}
HOURLY = {2, 6}                    # and the daily tables of step 7
VARIANT_STEPS = {3, 4, 5, 7}       # the steps that run for one variant alone (--variant)
DMI = "roni_dmi"                   # the RONI + DMI variant, run next to the main model
LABOUR_STAGES = ("hourly", "tables", "fit", "shocks", "members")


def plan(a) -> list[tuple[int, pathlib.Path, list[str]]]:
    """(step, script, arguments) in the order they run."""
    common = ["--config", a.config] if a.config else []
    dmi = not a.no_dmi
    fs = ["--forecast-start", a.forecast_start] if a.forecast_start else []
    first, last = a.first, a.last
    if a.quick and last > 3:
        print("(--quick fits part of the models only: the run stops after step 03)")
        last = 3
    out = []

    def add(k, args, script=None):
        out.append((k, script or HERE / STEPS[k], common + args))

    if a.download_c3s and first > 0:
        add(0, ["--c3s"] + (["--c3s-start", a.forecast_start] if a.forecast_start else []))
    for k in range(first, last + 1):
        if a.variant:
            if k not in VARIANT_STEPS:
                continue
            v = ["--variant", a.variant]
            if k == 3:
                add(3, v + (["--quick"] if a.quick else []))
            elif k == 4:
                add(4, v + fs)
            elif k == 5:
                add(5, v)
            elif k == 7:
                add(7, v + ["--check-only"])
            continue
        if k in HOURLY and a.no_hourly:
            continue
        if k == 0:
            add(0, ["--all"])
        elif k == 1:
            add(1, [])
        elif k == 2:
            if a.azure:
                add(2, ["--azure", "--only", "edd", "--tables"] + (["--delete-raw"] if a.delete_raw else [])
                    + (["--allow-incomplete"] if a.allow_incomplete else []), HERE / "helpers" / "hourly_wbgt_edd.py")
            else:
                add(2, [])
            if a.delete_raw and last >= 7:
                # the electricity store reads the raw hourly files, which step 06 removes with --delete-raw
                add(7, ["--daily-only", "store"])
        elif k == 3:
            add(3, ["--quick"] if a.quick else [])
            if dmi and not a.quick:
                add(3, ["--variant", DMI])
        elif k == 4:
            if a.then != "only":
                add(4, fs)
                if dmi:
                    add(4, ["--variant", DMI, "--skip-path"])     # the RONI + DMI models on the main run's path
            if not a.no_scenarios:
                scen = [v for v in (C.load(a.config).get("variants") or {}) if v.startswith("scen_")
                        and (dmi or not v.endswith("_dmi"))
                        and not v.endswith("_racc")]   # electricity only: helpers/electricity_daily.py --with-racc
                scen = [v for v in scen if {"include": True, "exclude": not v.endswith("_then"),
                                            "only": v.endswith("_then")}[a.then]]
                add(4, ["--scenarios-only", "--only", *scen])
        elif k == 5:
            add(5, [])
            if dmi:
                add(5, ["--variant", DMI])
        elif k == 6:
            add(6, ["--from", a.labour_from] + ([] if a.azure else ["--local"])
                + (["--delete-raw"] if a.delete_raw else []) + (["--allow-incomplete"] if a.allow_incomplete else [])
                + (["--no-dmi"] if not dmi else []) + (["--no-scenarios"] if a.no_scenarios else [])
                + ["--then", a.then])
        elif k == 7:
            flags = ["--no-dmi"] if not dmi else []
            if a.no_hourly:
                add(7, ["--check-only"])
                if dmi:
                    add(7, ["--check-only", "--variant", DMI])
            else:
                add(7, flags)
        elif k == 8:
            add(8, ["--reps", str(a.reps)])
        else:
            add(k, [])
    return out


def run(f: pathlib.Path, args: list[str]):
    spec = importlib.util.spec_from_file_location(f"_run_{f.stem}", f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod   # registered, so that multiprocessing can pickle its functions
    spec.loader.exec_module(mod)
    return mod.main(args)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="first", type=int, default=1, choices=range(0, 11), metavar="0-10")
    ap.add_argument("--to", dest="last", type=int, default=10, choices=range(0, 11), metavar="0-10")
    ap.add_argument("--config")
    ap.add_argument("--no-hourly", action="store_true", help="leave out step 02, step 06 and the daily tables of 07")
    ap.add_argument("--no-dmi", action="store_true", help="the RONI-alone model only (no roni_dmi variant)")
    ap.add_argument("--no-scenarios", action="store_true", help="without the scenarios of the direct approach")
    ap.add_argument("--then", choices=("include", "exclude", "only"), default="include",
                    help="steps 04 and 06: the past episodes in the climate of their time (scen_*_then): with the "
                         "other scenarios, left out (monthly update), or alone (scripts/helpers/labour_past_episodes.py)")
    ap.add_argument("--labour-from", choices=LABOUR_STAGES, default="hourly",
                    help="step 06: start at this stage (e.g. shocks, after a new forecast: no refit of the WBGT models)")
    ap.add_argument("--quick", action="store_true", help="step 03 on 3 months x 3 variables (the run stops after it)")
    ap.add_argument("--download-c3s", action="store_true", help="download this month's C3S forecast first")
    ap.add_argument("--forecast-start", help="step 04: YYYY-MM of the C3S forecast")
    ap.add_argument("--variant", help="steps 03, 04, 05, 07 for this variant of config.yaml alone")
    ap.add_argument("--azure", action="store_true", help="steps 02 and 06: download the hourly files that are not here")
    ap.add_argument("--delete-raw", action="store_true", help="steps 02 and 06 with --azure: remove raw files once used")
    ap.add_argument("--allow-incomplete", action="store_true", help="steps 02 and 06: go on if hourly months are missing")
    ap.add_argument("--reps", type=int, default=1000, help="step 08: bootstrap replications")
    ap.add_argument("--dry-run", action="store_true", help="list the steps and their options, run nothing")
    a = ap.parse_args(argv)
    if a.first > a.last:
        raise SystemExit(f"--from {a.first} is after --to {a.last}")
    steps = plan(a)
    if a.dry_run:
        for k, f, args in steps:
            print(f"{k:02d}  python {f.relative_to(HERE.parent)} {' '.join(args)}".rstrip())
        return 0
    for k, f, args in steps:
        print(f"\n{'=' * 100}\n{f.relative_to(HERE.parent)} {' '.join(args)}\n{'=' * 100}", flush=True)
        rc = run(f, args)
        if isinstance(rc, int) and rc != 0:
            raise SystemExit(f"Stopped after {f.name} (exit code {rc}).")
    print("\nDone: every step ran.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
