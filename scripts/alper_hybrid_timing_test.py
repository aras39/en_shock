"""Test of a combined path (Alper Aras, 6 December 2026): the total loss of the direct approach spread over
the quarters with the profile of the two-stage approach, out of sample on the eight El Nino episodes.
Reads outputs/alper_timing_validation/quarterly.csv (scripts/alper_timing_validation.py). Where the
two-stage total loss is below 1% of production (or a gain), its profile cannot be scaled and the direct
path is used instead (counted as `fallback`). Writes outputs/alper_timing_validation/hybrid_test.csv."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/alper_timing_validation"
q = pd.read_csv(OUT / "quarterly.csv")
k = ["series", "episode", "period"]
d, t = (q[q.approach == a].set_index(k).sort_index() for a in ("direct", "two-stage"))


def rmse(p, o):
    return float(np.sqrt(((np.asarray(p) - np.asarray(o)) ** 2).mean()))


rows = []
for (s, e), g in d.groupby(level=[0, 1]):
    gd, gt = g.droplevel([0, 1]), t.loc[(s, e)]
    dtot = (gd.reference - gd.predicted).sum() / gd.reference.sum()
    lt = gt.reference - gt.predicted
    ttot = lt.sum() / gt.reference.sum()
    fallback = not ttot > 0.01
    hyb = gd.predicted_loss_pct if fallback else lt * (dtot / ttot) / gt.reference * 100
    rows.append(dict(series=s, episode=e, fallback=fallback,
                     rmse_direct=rmse(gd.predicted_loss_pct, gd.observed_loss_pct),
                     rmse_two_stage=rmse(gt.predicted_loss_pct, gt.observed_loss_pct),
                     rmse_combined=rmse(hyb, gd.observed_loss_pct)))
r = pd.DataFrame(rows)
r.round(3).to_csv(OUT / "hybrid_test.csv", index=False)
strong = ["1997-98", "2015-16", "2023-24"]
print(r.groupby("series")[["rmse_direct", "rmse_two_stage", "rmse_combined"]].mean().round(2))
print(r[r.episode.isin(strong)].groupby("series")[["rmse_direct", "rmse_two_stage", "rmse_combined"]].mean().round(2))
print("fallback:", int(r.fallback.sum()), "of", len(r))
