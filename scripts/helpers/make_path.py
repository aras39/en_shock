#!/usr/bin/env python3
"""The scenario path of step 4 (scripts/04_simulate.py runs it first): the path x^S (monthly RONI and DMI) from the latest C3S forecast.

The path runs from January of the forecast's year (config path.start) to the end of the tail: observed
indices up to the forecast, then the median of the C3S members (10 per system), then a linear decay to zero and
zero months (config path.tail; e.g. after the November 2026 forecast, May 2027 1.07, June 0.54, zero from July 2027
to June 2028). Writes
outputs/shared/path.csv, path_members.csv and path_systems.csv.

  python scripts/helpers/make_path.py                         # the forecast issued this month (from the 11th)
  python scripts/helpers/make_path.py --forecast-start 2026-11

January 2027 revision: if the environment variables AMP_SCRIPT (the amplitude correction script,
.github/scripts/amplitude_correction.py of main), AMP_HINDCAST_DIR (its hindcast data) and AMP_JSON (its report)
are set, the El Nino amplitude of the forecast months of path.csv and path_members.csv is corrected right after
they are written (main run only, not for variants), so every step that rebuilds the path uses the corrected one.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import indices as I  # noqa: E402
from stage1 import paths  # noqa: E402
from stage1.outputs import update_metadata, write_csv  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--variant", help="a variant of config.yaml (e.g. roni_dmi): its own path, e.g. a stress scenario")
    ap.add_argument("--forecast-start", help="YYYY-MM of the forecast issue")
    ap.add_argument("--no-refresh", action="store_true", help="use the cached RONI and DMI")
    a = ap.parse_args(argv)
    cfg = C.load(a.config, a.variant)
    idx, info = I.model_indices(cfg, False if a.no_refresh else None)
    raw_dmi = info.pop("raw_dmi")
    print(f"observed: RONI to {info['roni_last']}, DMI to {info['dmi_raw_last']} (smoothed to {info['dmi_smoothed_last']})")
    path, members, meta = paths.build_path(cfg, idx, raw_dmi, a.forecast_start)
    out = path.reset_index()
    write_csv(out, C.out(cfg, "shared", "path.csv"))
    if members is not None:
        write_csv(members, C.out(cfg, "shared", "path_members.csv"))
        write_csv(pd.DataFrame(meta["systems"]), C.out(cfg, "shared", "path_systems.csv"))
        amp = [os.environ.get(k) for k in ("AMP_SCRIPT", "AMP_HINDCAST_DIR", "AMP_JSON")]
        if all(amp) and not a.variant:
            subprocess.run([sys.executable, amp[0], str(C.out(cfg, "shared", "path.csv")),
                            str(C.out(cfg, "shared", "path_members.csv")), amp[1], amp[2]], check=True)
            out = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"])
    show = out[["date", "roni", "roni_source", "dmi", "dmi_source"]].copy()
    show["date"] = show["date"].dt.strftime("%Y-%m")
    print(show.round(2).to_string(index=False))
    update_metadata(cfg, "04_make_path", {**meta, "indices": info})


if __name__ == "__main__":
    main()
