"""Shared pieces of the monthly forecast update (scripts/forecast/).

The bootstrap fits of the direct approach do not depend on the El Nino path, so they are estimated once
(build_fit_cache.py) and reused every month: a new forecast path only needs the shocks recomputed from the
stored fits (update_forecast.py). The cache must be rebuilt whenever the estimation data or the
specification change (new PSA quarters, a new recommended specification).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd  # noqa: E402

import shocks_direct as S  # noqa: E402

CACHE = ROOT / "data/processed/forecast/fit_cache"
# (name, crop of shocks_direct.py, drop): the five series behind the delivery file
CONFIGS = [("rice", "rice", None), ("rice_no_luzon2015", "rice", "luzon2015"),
           ("corn", "corn", None), ("vr", "vr", None), ("pf", "pf", None)]
REPS = 200


def prepare_all(crop, drop):
    spec = S.spec_of(crop)
    return spec, {eco: S.prepare(eco, spec, drop=drop) for eco in S.CONF[crop]["series"]}


def save_fits(name, rep, fits):
    """fits: series -> (params, theta_R, theta_D); rep -1 = central."""
    rows = []
    for eco, (params, tR, tD) in fits.items():
        rows += [(eco, rep, "__theta_R", tR), (eco, rep, "__theta_D", tD)]
        rows += [(eco, rep, k, float(v)) for k, v in params.items()]
    return pd.DataFrame(rows, columns=["series", "rep", "term", "value"]).assign(config=name)


def load_fits(name):
    f = pd.read_csv(CACHE / f"{name}.csv.gz")
    out = {}
    for (rep, eco), g in f.groupby(["rep", "series"], sort=False):
        th = g.set_index("term").value
        params = th.drop(["__theta_R", "__theta_D"])
        out.setdefault(int(rep), {})[eco] = (params, float(th["__theta_R"]), float(th["__theta_D"]))
    return out
