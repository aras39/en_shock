#!/usr/bin/env python3
"""El Nino strength of every C3S hindcast member and of the observed RONI, for each start 1993-2016 (January 2027
revision). Input: the Nino-3.4 and tropical means of each system (branch c3s-sst-hindcast-results,
*_sst_indices.csv) and the observed RONI (CPC, seasonal file of the Stage 1 code). Each member path is built as the
forecast paths are (src/stage1/c3s.py of the Stage 1 code):
  RONI_raw(t) = a(month t) x [Nino-3.4 anomaly - 20S-20N anomaly] + mean observed RONI 1993-2016 (month t),
anomalies against each system's 1993-2016 hindcast mean for the same start month and lead; 10 members per system
(evenly spaced); the six observed months before the start lead in, and the path is the centred 3-month mean.
Strength S = sum over the six forecast months of max(RONI, 0); observed strength with the observed RONI.

  python hindcast_strength.py INDICES_DIR RONI_SEASONAL_CSV OUT_DIR
Writes OUT_DIR/hindcast_strength_by_start.csv (start, median, 85th and 95th percentile of the member strengths,
observed strength) and OUT_DIR/hindcast_member_strength.csv.
"""
import glob
import pathlib
import sys

import numpy as np
import pandas as pd

A = {1: 1.211, 2: 1.232, 3: 1.284, 4: 1.256, 5: 1.165, 6: 1.133, 7: 1.062, 8: 1.054, 9: 1.127, 10: 1.172,
     11: 1.182, 12: 1.203}
SC = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6, "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10,
      "OND": 11, "NDJ": 12}


def pick(n, k):
    return np.round(np.linspace(0, n - 1, k)).astype(int) if n >= k else np.arange(k) % n


def centred3(vals):
    out = {}
    for t in pd.date_range(min(vals), max(vals), freq="MS"):
        w = [vals.get(t + pd.DateOffset(months=k)) for k in (-1, 0, 1)]
        w = [v for v in w if v is not None and np.isfinite(v)]
        if len(w) >= 2:
            out[t] = float(np.mean(w))
    return out


def main(ind_dir, roni_file, out_dir):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    o = pd.read_csv(roni_file)
    obs = pd.Series(o.rel_ssta.values, index=pd.to_datetime(dict(year=o.season.str[:4].astype(int),
                    month=o.season.str[5:].str.upper().map(SC), day=1))).sort_index()
    ref = obs["1993":"2016"]
    off = ref.groupby(ref.index.month).mean().to_dict()
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{ind_dir}/*_sst_indices.csv"))], ignore_index=True)
    d["sys"] = d.centre + "_" + d.system.astype(str)
    d["start"] = pd.to_datetime(d.start).dt.to_period("M").dt.to_timestamp()
    d["sm"] = d.start.dt.month
    for c in ("nino34", "tropics"):
        d[c + "_a"] = d[c] - d.groupby(["sys", "sm", "lead"])[c].transform("mean")
    d["valid"] = pd.to_datetime(d.valid)
    d["raw"] = d.valid.dt.month.map(A) * (d.nino34_a - d.tropics_a) + d.valid.dt.month.map(off)
    P = d.pivot_table(index=["sys", "start", "member"], columns="lead", values="raw").dropna()
    rows = []
    for (s, st), g in P.groupby(level=[0, 1]):
        g = g.droplevel([0, 1])
        fc = [st + pd.DateOffset(months=k) for k in range(6)]
        lead_in = {st - pd.DateOffset(months=b): float(obs[st - pd.DateOffset(months=b)]) for b in range(1, 7)
                   if st - pd.DateOffset(months=b) in obs.index}
        for km, j in enumerate(pick(len(g), 10)):
            v = dict(lead_in)
            v.update({fc[k]: g.iloc[j][k + 1] for k in range(6)})
            sm = centred3(v)
            rows.append(dict(system=s, start=st, member=km, strength=sum(max(sm[t], 0) for t in fc)))
    M = pd.DataFrame(rows)
    so = {st: (sum(max(obs[t], 0) for t in [st + pd.DateOffset(months=k) for k in range(6)])
               if all(st + pd.DateOffset(months=k) in obs.index for k in range(6)) else np.nan) for st in M.start.unique()}
    E = M.groupby("start").strength.agg(median="median", q85=lambda x: np.quantile(x, .85),
                                        q95=lambda x: np.quantile(x, .95), members="size")
    E["observed"] = pd.Series(so)
    M.round(4).to_csv(out / "hindcast_member_strength.csv", index=False)
    E.round(4).reset_index().to_csv(out / "hindcast_strength_by_start.csv", index=False)
    print(f"{len(E)} starts, {M.system.nunique()} systems, {len(M)} member paths")


if __name__ == "__main__":
    main(*sys.argv[1:4])
