#!/usr/bin/env python3
"""Bias and reliability of the C3S El Nino strength in the hindcasts, 1993-2016 (January 2027 revision).

Reads .github/data/c3s_hindcast/hindcast_strength_by_start.csv (c3s/hindcast_strength.py) and writes, for several
groups of starts, the ratio of observed to median strength (90% interval from 2,000 bootstrap draws of the years)
and the share of starts in which the observed strength was above the 85th and 95th percentiles of the members.

  python hindcast_bias.py HINDCAST_DIR OUT_CSV
"""
import pathlib
import sys

import numpy as np
import pandas as pd


def main(hind_dir, out_csv):
    E = pd.read_csv(pathlib.Path(hind_dir) / "hindcast_strength_by_start.csv", parse_dates=["start"]).dropna()
    mo = E.start.dt.month
    groups = [("All", E), ("Median strength 3 or more", E[E["median"] >= 3]),
              ("June to October, median 3 or more", E[mo.between(6, 10) & (E["median"] >= 3)]),
              ("November to January", E[mo.isin([11, 12, 1])]),
              ("November to January, median 3 or more", E[mo.isin([11, 12, 1]) & (E["median"] >= 3)])]
    rows = []
    for name, g in groups:
        y = g.groupby(g.start.dt.year)[["observed", "median"]].sum()
        r = np.random.default_rng(42).integers(0, len(y), (2000, len(y)))
        b = y.observed.to_numpy()[r].sum(1) / y["median"].to_numpy()[r].sum(1)
        rows.append(dict(group=name, starts=len(g), years=g.start.dt.year.nunique(),
                         ratio=g.observed.sum() / g["median"].sum(), ratio_p5=np.percentile(b, 5),
                         ratio_p95=np.percentile(b, 95), below_median=int((g.observed < g["median"]).sum()),
                         above_q85=(g.observed > g.q85).mean(), above_q95=(g.observed > g.q95).mean()))
    o = pd.DataFrame(rows).round(3)
    o.to_csv(out_csv, index=False)
    print(o.to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
