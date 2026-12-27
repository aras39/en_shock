#!/usr/bin/env python3
"""Correction of the El Nino amplitude of the C3S forecast from the C3S hindcasts (January 2027 revision).

In strong El Ninos the C3S multi-system median overstates the El Nino of the next six months when the forecast is
issued near the peak: over the hindcast starts of 1993-2016 the observed strength is below the median strength
(.github/data/c3s_hindcast, from c3s/hindcast_strength.py). The forecast months of every member and of the median
path are scaled by the ratio of observed to median strength in comparable hindcast starts:

  S_m = sum over the forecast months t of max(RONI_m,t, 0)           (strength of member m)
  S_med = median of S_m over the members of the forecast
  H = {hindcast starts h : the start month of h is within one month of the issue month, and S_med,h >= 3}
  k = sum over h in H of S_obs,h / sum over h in H of S_med,h        (if S_med >= 3 and |H| >= 10; otherwise k = 1)
  RONI'_m,t = k x RONI_m,t for the forecast months t where RONI_m,t > 0; the other months are unchanged.

The months after the forecast (path.tail) decay linearly from the corrected last forecast month, as before.
Also gives a 90% interval for k (2,000 bootstrap draws of the hindcast years) and, for the upper band of the
worst case (members between the 85th and 95th percentile of S), how often the observed strength exceeded the 85th
and 95th percentiles of the corrected hindcast members (k left out year by year), over the starts in H.

  python amplitude_correction.py PATH_CSV MEMBERS_CSV HINDCAST_DIR OUT_JSON
Rewrites PATH_CSV and MEMBERS_CSV (the originals are kept as *_uncorrected.csv) and writes OUT_JSON.
"""
import json
import pathlib
import shutil
import sys

import numpy as np
import pandas as pd

THRESHOLD, MIN_STARTS = 3.0, 10


def scale(s, k):
    return s.where(s <= 0, s * k)


def main(path_csv, members_csv, hind_dir, out_json):
    path_csv, members_csv = pathlib.Path(path_csv), pathlib.Path(members_csv)
    p = pd.read_csv(path_csv, parse_dates=["date"])
    M = pd.read_csv(members_csv, parse_dates=["date"])
    fc = M[M.forecast.astype(str).str.lower().eq("true")]
    issue = fc.date.min()
    S = fc.assign(pos=fc.roni.clip(lower=0)).groupby(["system", "member"]).pos.sum()
    s_med = float(S.median())
    E = pd.read_csv(pathlib.Path(hind_dir) / "hindcast_strength_by_start.csv", parse_dates=["start"])
    H = pd.read_csv(pathlib.Path(hind_dir) / "hindcast_member_strength.csv", parse_dates=["start"])
    dm = (E.start.dt.month - issue.month) % 12
    sel = E[dm.isin([0, 1, 11]) & (E["median"] >= THRESHOLD)].dropna(subset=["observed"])
    applies = s_med >= THRESHOLD and len(sel) >= MIN_STARTS
    k = float(sel.observed.sum() / sel["median"].sum()) if applies else 1.0
    allr = E.dropna(subset=["observed"])
    print(f"amplitude correction: issue {issue:%Y-%m}, {len(S)} members, median strength {s_med:.2f}", flush=True)

    def year_boot(df, seed, n=2000):
        """ratio of observed to median strength over 2,000 bootstrap draws of the years (vectorised)"""
        g = df.groupby(df.start.dt.year)[["observed", "median"]].sum()
        r = np.random.default_rng(seed).integers(0, len(g), (n, len(g)))
        return g.observed.to_numpy()[r].sum(1) / g["median"].to_numpy()[r].sum(1)
    ra = year_boot(allr, 42)
    info = dict(all_starts=int(len(allr)), all_starts_ratio=round(float(allr.observed.sum() / allr["median"].sum()), 3),
                all_starts_ratio_90pct=[round(float(v), 3) for v in np.percentile(ra, [5, 95])],
                starts_below_median=int((sel.observed < sel["median"]).sum()), issue=f"{issue:%Y-%m}", median_strength=round(s_med, 3), threshold=THRESHOLD,
                hindcast_starts=int(len(sel)), hindcast_years=int(sel.start.dt.year.nunique()), applies=bool(applies),
                k=round(k, 4), starts_used=[f"{t:%Y-%m}" for t in sel.start])
    if applies:
        ks = year_boot(sel, 42)
        info["k_90pct"] = [round(float(v), 3) for v in np.percentile(ks, [5, 95])]
        # reliability of the corrected upper band: k re-estimated without the year of each start
        hit85 = hit95 = 0
        for _, r in sel.iterrows():
            rest = sel[sel.start.dt.year != r.start.year]
            kk = rest.observed.sum() / rest["median"].sum()
            mem = H.loc[H.start == r.start, "strength"] * kk
            hit85 += r.observed > np.quantile(mem, .85)
            hit95 += r.observed > np.quantile(mem, .95)
        info["share_observed_above_q85_corrected"] = round(hit85 / len(sel), 3)
        info["share_observed_above_q95_corrected"] = round(hit95 / len(sel), 3)
        info["share_observed_above_q85_uncorrected"] = round(float((sel.observed > sel.q85).mean()), 3)
        info["share_observed_above_q95_uncorrected"] = round(float((sel.observed > sel.q95).mean()), 3)
        shutil.copy(path_csv, path_csv.with_name(path_csv.stem + "_uncorrected.csv"))
        shutil.copy(members_csv, members_csv.with_name(members_csv.stem + "_uncorrected.csv"))
        mf = M.forecast.astype(str).str.lower().eq("true")
        M.loc[mf, "roni"] = scale(M.loc[mf, "roni"], k)
        pf = p.roni_source.astype(str).eq("forecast")
        for c in ("roni", "roni_q10", "roni_q90"):
            if c in p:
                p.loc[pf, c] = scale(p.loc[pf, c], k)
        tail = p.roni_source.astype(str).eq("decay to zero (path.tail)")
        if tail.any():
            last, n = float(p.loc[pf, "roni"].iloc[-1]), int(tail.sum())
            p.loc[tail, "roni"] = [last * (n - j) / (n + 1) for j in range(n)]
        p.to_csv(path_csv, index=False, date_format="%Y-%m-%d")
        M.to_csv(members_csv, index=False, date_format="%Y-%m-%d")
    pathlib.Path(out_json).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(out_json).write_text(json.dumps(info, indent=1))
    print(json.dumps({k_: v for k_, v in info.items() if k_ != "starts_used"}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
