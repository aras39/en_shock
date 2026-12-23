#!/usr/bin/env python3
"""Labour, the C3S members: one-sided correction of the January-March 2027 response (Alper, 23 Dec 2026).

In January-March 2027 the lag-6 RONI is the observed July-September 2026, the same for every member, so the members
differ only through the same-month RONI. The model gives a cooler quarter when that RONI is higher, so the members with
the strongest El Nino lose less in 2027Q1 than the median path. The data do not support this after a strong El Nino
(labour supplementary report, Section 3.7: -0.01 degC per unit in the Marches after a strong El Nino, against -0.19 in
the model), and the strong members' March RONI (up to 2.9) is beyond anything observed after a strong September (1.67).

Correction: a member whose mean RONI over January-March 2027 is above the median path's takes, in 2027Q1, the median
path's paired draw of the same block (shocks_by_draw_quarterly_boot.csv) in place of its own. Members at or below the
median path keep their own draws: over all years the data give the model's negative effect, so their larger 2027Q1
loss is supported. The central estimate (the median path) does not change; only the range and the stress path do.

  python scripts/helpers/labour_march_fix.py     # after labour_members.py, before 09_deliver_labour_shocks.py

Rewrites outputs/labour/shocks_by_draw_quarterly_members.csv.gz and keeps the model's draws as
outputs/labour/shocks_by_draw_quarterly_members_unadjusted.csv.gz (running the script again starts from that file).
Writes outputs/labour/march_fix_members.csv: each member's January-March 2027 RONI and whether it was corrected.
"""
from __future__ import annotations

import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402
from stage1.outputs import write_csv  # noqa: E402

QUARTER = "2027Q1"
MONTHS = ("2027-01-01", "2027-03-01")


def main():
    cfg = C.load()
    lab = pathlib.Path(C.out(cfg, "labour", "x")).parent
    cur, raw = lab / "shocks_by_draw_quarterly_members.csv.gz", lab / "shocks_by_draw_quarterly_members_unadjusted.csv.gz"
    if not raw.exists() or cur.stat().st_mtime > raw.stat().st_mtime:   # new draws from labour_members.py
        cur.replace(raw)
    M = pd.read_csv(raw)

    path = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"]).set_index("date")
    ref = path.loc[MONTHS[0]:MONTHS[1], "roni"].mean()
    mem = pd.read_csv(C.out(cfg, "shared", "path_members.csv"), parse_dates=["date"])
    mem["key"] = mem["system"] + " #" + mem["member"].astype(str)
    r = mem[(mem["date"] >= MONTHS[0]) & (mem["date"] <= MONTHS[1])].groupby("key")["roni"].mean()
    if r.index.nunique() != M["member"].nunique() or not set(M["member"]) <= set(r.index):
        raise SystemExit("the members of path_members.csv and of the member draws do not match")
    above = set(r.index[r > ref + 1e-9])

    base = pd.read_csv(C.out(cfg, "labour", "shocks_by_draw_quarterly_boot.csv"))
    base = base[base["quarter"] == QUARTER].set_index(["sector", "draw"])["shock"]
    sel = (M["quarter"] == QUARTER) & M["member"].isin(above)
    new = base.reindex(pd.MultiIndex.from_frame(M.loc[sel, ["sector", "draw"]])).to_numpy()
    if pd.isna(new).any():
        raise SystemExit("a member draw has no median-path draw of the same block")
    M.loc[sel, "shock"] = new
    write_csv(M, cur)

    info = pd.DataFrame({"member": r.index, "roni_jan_mar_2027": r.round(4).values,
                         "median_path_roni_jan_mar_2027": round(ref, 4), "corrected": r.index.isin(above)})
    write_csv(info, lab / "march_fix_members.csv")
    print(f"median path RONI Jan-Mar 2027 {ref:.3f}; {len(above)} of {len(r)} members above it take the median "
          f"path's {QUARTER} draws ({sel.sum():,} rows)")


if __name__ == "__main__":
    main()
