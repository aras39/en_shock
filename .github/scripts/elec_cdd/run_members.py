#!/usr/bin/env python3
"""Electricity, the worst-case band members of the C3S forecast of December 2026 (main draws, RONI model).

For each member of the upper band (members between the 85th and 95th percentile of El Nino strength, after the
amplitude correction; the same band as food and labour): its path (the corrected median path with the member's
forecast months and their decay, as labour_worst_case.py builds it) goes to outputs/shared/path.csv, step 4
simulates it with the models of the main run (--skip-path), and the electricity daily simulation runs for the
forecast path only, without the bootstrap. The outputs are copied to OUT/<system>_<member>/; at the end the
corrected median path is put back.

  python run_members.py VAN_DIR MEMBERS_CSV BAND_CSV OUT_DIR [VARIANT]
With VARIANT (e.g. elec_racc), step 4 and the simulation use that variant's models (path name forecast_racc).
"""
import pathlib
import shutil
import subprocess
import sys

import pandas as pd

van, members_csv, band_csv, out = (pathlib.Path(a).resolve() for a in sys.argv[1:5])
variant = sys.argv[5] if len(sys.argv) > 5 else None
sys.path.insert(0, str(van / "scripts" / "helpers"))
sys.path.insert(0, str(van / "src"))
from labour_worst_case import member_path  # noqa: E402

pp = van / "outputs/shared/path.csv"
keep = out / "_median_path.csv"
out.mkdir(parents=True, exist_ok=True)
shutil.copy(pp, keep)
base = pd.read_csv(pp, parse_dates=["date"])
members = pd.read_csv(members_csv, parse_dates=["date"])
band = pd.read_csv(band_csv)
FILES = ["effect_quarterly_3grids.csv", "simulated_daily_3grids.csv.gz", "shift_by_block_3grids.csv",
         "path_response_17regions.csv", "shift_by_block_17regions.csv"]


def sh(args):
    print("  $", " ".join(args), flush=True)
    r = subprocess.run([sys.executable, *args], cwd=van, capture_output=True, text=True)
    print("\n".join(r.stdout.splitlines()[-8:]), flush=True)
    if r.returncode:
        print(r.stderr[-3000:], flush=True)
        raise SystemExit(f"failed: {' '.join(args)}")


try:
    for i, m in enumerate(band.itertuples(), 1):
        key = f"{m.system.replace(' ', '_').replace('.', '')}_{int(m.member)}"
        print(f"[{i}/{len(band)}] {m.system} member {int(m.member)} (strength {m.strength:.2f})", flush=True)
        p = member_path(base, members, m.system, int(m.member))
        p.to_csv(pp, index=False)
        if variant:
            sh(["scripts/04_simulate.py", "--variant", variant, "--skip-path", "--no-refresh"])
            sh(["scripts/helpers/electricity_daily.py", "--only", "simulate", "--with-racc", "--paths", "forecast_racc"])
        else:
            sh(["scripts/04_simulate.py", "--skip-path", "--no-refresh"])
            sh(["scripts/helpers/electricity_daily.py", "--only", "simulate", "--paths", "forecast"])
        d = out / key
        d.mkdir(parents=True, exist_ok=True)
        p.to_csv(d / "path.csv", index=False)
        edir = van / ("outputs/shared/variants/" + variant + "/electricity" if variant else "outputs/electricity")
        for f in FILES:
            src = edir / f
            if src.exists():
                shutil.copy(src, d / f)
finally:
    shutil.copy(keep, pp)
    keep.unlink()
band.to_csv(out / "worst_case_band.csv", index=False)
print("members done:", len(band))
