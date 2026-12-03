"""Estimate and store the fits of the direct approach (central and the 200 block-bootstrap draws) for the
five series of the delivery file, exactly as scripts/shocks_direct.py does (same grids, same seeds).

Run once, and again whenever the estimation data or the specification change:
    python scripts/forecast/build_fit_cache.py [--workers 4] [--only rice]
Writes data/processed/forecast/fit_cache/<name>.csv.gz (columns series, rep, term, value; rep -1 = central).
"""
import argparse
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from concurrent.futures import ProcessPoolExecutor  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import CACHE, CONFIGS, REPS, S, prepare_all, save_fits  # noqa: E402
from estimation.direct import THETA_GRID  # noqa: E402


def boot_fits(job):
    """Same draw and fit as shocks_direct.boot, returning the fits instead of the shocks."""
    name, crop, drop, rep = job
    spec, data = prepare_all(crop, drop)
    rng = np.random.default_rng(1000 + rep)
    first = min(int(data[e][0].period.str[:4].min()) for e in S.CONF[crop]["series"])
    years = np.arange(first, 2026)
    draw = rng.choice(years, size=len(years), replace=True)
    fits = {}
    for eco in S.CONF[crop]["series"]:
        d, y, LR, LD, base = data[eco]
        yr = d.period.str[:4].astype(int).to_numpy()
        idx = np.concatenate([np.flatnonzero(yr == v) for v in draw])
        fits[eco] = S.fit_params(d.iloc[idx].reset_index(drop=True), y[idx], LR[idx], LD[idx],
                                 base.iloc[idx].reset_index(drop=True), "ppml", S.BOOT_GRID, spec)
    return save_fits(name, rep, fits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--only")
    ap.add_argument("--reps", type=int, default=REPS)
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, crop, drop in CONFIGS:
        if a.only and a.only != name:
            continue
        spec, data = prepare_all(crop, drop)
        central = {eco: S.fit_params(*data[eco], "ppml", THETA_GRID, spec) for eco in S.CONF[crop]["series"]}
        parts = [save_fits(name, -1, central)]
        with ProcessPoolExecutor(a.workers) as ex:
            parts += list(ex.map(boot_fits, [(name, crop, drop, r) for r in range(a.reps)]))
        out = pd.concat(parts, ignore_index=True)
        out.to_csv(CACHE / f"{name}.csv.gz", index=False, float_format="%.17g")
        print(f"{name}: central + {a.reps} draws -> {CACHE / (name + '.csv.gz')}", flush=True)


if __name__ == "__main__":
    main()
