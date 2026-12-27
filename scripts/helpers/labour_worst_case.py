#!/usr/bin/env python3
"""Labour, the 1998-type and worst-case paths of the C3S forecast (January 2027 revision; Alper, 27 Dec 2026).

1998-type El Nino: the observed WBGT of 1997-98, as its departure from that year's neutral weather, kept only in
the El Nino months of 1997-98 (monthly RONI >= 0.5; lag 0) and scaled to the strength of the forecast (the sum of
the positive RONI of the path over the sum of 1997-98's): labour_shocks_analog.py --analog-onset 1997
--enso-lag 0 --scale-to-path, on the median path. The other months take the model's response, which already
carries the lagged effect of the El Nino.

Worst case: the upper C3S members, the same band as food (the members between the 85th and 95th percentiles of
El Nino strength, the sum of the positive monthly RONI over the forecast months; agricultural code
scripts/forecast/worst_case.py). Each band member's path is run through the model (labour_shocks_analog.py, no
analogue) and through the 1998-type analogue scaled to that member; the band average of the two, quarter by
quarter, gives the model's upper path and the worst case.

The delivered rules apply: the onset quarters (delivery.labour_zero of config.yaml) are zero in every path, and in
2027Q1 the members whose January-March RONI is above the median path's take the median path's model value
(labour_march_fix.py; this concerns the model run only, the analogue replays observed weather).

Each run overwrites outputs/labour/shocks_quarterly.csv and its companions; they are restored at the end, and
outputs/shared/path.csv too.

For information only (not an El Nino shock): all the observed heat of 1997-98, El Nino months or not, scaled to the
strength of the forecast in the same way (labour_shocks_analog.py --analog-onset 1997 --scale-to-path), as
S_totalheat.

Writes outputs/delivery/labour_shocks_worst_case_define_ph.csv (sector, quarter: S_central, S_1998type,
S_band_model, S_worst, S_totalheat) and outputs/labour/worst_case_band.csv.

  python scripts/helpers/labour_worst_case.py       # after 09_deliver_labour_shocks.py
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import delivery as DL  # noqa: E402

BAND = (0.85, 0.95)
LAG = 0
MARCH_Q, MARCH_M = "2027Q1", ("2027-01-01", "2027-03-01")
SECTORS = ["agriculture", "electricity", "other"]
MAIN_FILES = ["shocks_quarterly.csv", "shocks_monthly.csv", "shocks_by_draw_quarterly.csv",
              "capacity_regional_monthly.csv", "wbgt_shift_monthly.csv", "employment_shares.csv"]


def band(members: pd.DataFrame) -> pd.DataFrame:
    f = members[members["forecast"].astype(str).str.lower().eq("true")]
    s = f.assign(pos=f["roni"].clip(lower=0)).groupby(["system", "member"])["pos"].sum().sort_values()
    rank = np.arange(1, len(s) + 1) / len(s)
    b = s[(rank > BAND[0]) & (rank <= BAND[1])].rename("strength").reset_index()
    b["median_strength_all_members"] = float(s.median())
    return b


def member_path(base: pd.DataFrame, members: pd.DataFrame, system: str, member: int) -> pd.DataFrame:
    """The median path with the member's forecast months and its own linear decay to zero (as make_path.py)."""
    src = base["roni_source"].astype(str)
    fmask, dmask = src.str.startswith("forecast"), src.str.startswith("decay")
    g = members[(members["system"] == system) & (members["member"] == member)].set_index("date")
    p = base.copy()
    nd = int(dmask.sum())
    for v in ("roni", "dmi"):
        if v in p and v in g:
            p.loc[fmask, v] = g[v].reindex(p.loc[fmask, "date"]).to_numpy()
            last = p.loc[fmask, v].iloc[-1]
            p.loc[dmask, v] = [last * (nd - i) / (nd + 1) for i in range(nd)]
    if p["roni"].isna().any():
        raise SystemExit(f"member {system} {member} lacks forecast months")
    return p


def run(args: list[str]) -> None:
    r = subprocess.run([sys.executable, str(ROOT / "scripts/helpers/labour_shocks_analog.py"), *args],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"labour_shocks_analog.py {' '.join(args)} failed")


def central(folder: pathlib.Path) -> pd.Series:
    q = pd.read_csv(folder / "shocks_quarterly.csv")
    q = q[(q["case"] == "central") & q["sector"].isin(SECTORS)]
    return q.set_index(["sector", "quarter"])["shock_mean"]


def main():
    cfg = C.load()
    lab = pathlib.Path(C.out(cfg, "labour", "x")).parent
    pp = C.out(cfg, "shared", "path.csv")
    ana = lab / f"analog_1997_enso_lag{LAG}_scaled"
    keep = lab / "_worst_case_backup"
    keep.mkdir(exist_ok=True)
    for f in MAIN_FILES:
        if (lab / f).exists():
            shutil.copy(lab / f, keep / f)
    shutil.copy(pp, keep / "path.csv")
    base = pd.read_csv(pp, parse_dates=["date"])
    members = pd.read_csv(C.out(cfg, "shared", "path_members.csv"), parse_dates=["date"])
    b = band(members)
    print(f"band {BAND}: {len(b)} members, strength {b.strength.min():.1f} to {b.strength.max():.1f} "
          f"(median of all members {b.median_strength_all_members.iloc[0]:.1f})")
    fp = next(p for p in cfg["delivery"]["paths"] if p["name"] == "forecast")
    grid = [str(q) for q in pd.period_range(pd.Period(fp["first"], "Q"), periods=fp["quarters"], freq="Q")]
    zero = set(cfg["delivery"]["labour_zero"].get("forecast", []))
    ref_mar = base.set_index("date").loc[MARCH_M[0]:MARCH_M[1], "roni"].mean()
    try:
        med_model = central(keep)                                    # the main run of the median path
        run(["--analog-onset", "1997", "--enso-lag", str(LAG), "--scale-to-path"])
        med_98 = central(ana)
        run(["--analog-onset", "1997", "--scale-to-path"])
        med_tot = central(lab / "analog_1997_scaled")
        mod, wc = [], []
        for _, m in b.iterrows():
            p = member_path(base, members, m.system, int(m.member))
            p.to_csv(pp, index=False)
            run([])
            s = central(lab)
            mar = p.set_index("date").loc[MARCH_M[0]:MARCH_M[1], "roni"].mean()
            if mar > ref_mar + 1e-9:                                  # labour_march_fix.py, on the model run
                for sec in SECTORS:
                    s.loc[(sec, MARCH_Q)] = med_model.loc[(sec, MARCH_Q)]
            mod.append(s)
            run(["--analog-onset", "1997", "--enso-lag", str(LAG), "--scale-to-path"])
            wc.append(central(ana))
            print(f"  {m.system} {m.member}: done", flush=True)
    finally:
        for f in MAIN_FILES:
            if (keep / f).exists():
                shutil.copy(keep / f, lab / f)
        shutil.copy(keep / "path.csv", pp)
    run(["--analog-onset", "1997", "--enso-lag", str(LAG), "--scale-to-path"])   # leave the median path's analogue
    out = pd.DataFrame({"S_central": med_model, "S_1998type": med_98,
                        "S_band_model": pd.concat(mod, axis=1).mean(axis=1),
                        "S_worst": pd.concat(wc, axis=1).mean(axis=1), "S_totalheat": med_tot}).reset_index()
    out = out[out["quarter"].isin(grid)].copy()
    cols = ["S_central", "S_1998type", "S_band_model", "S_worst", "S_totalheat"]
    out.loc[out["quarter"].isin(zero), cols] = 0.0
    out["step"] = out["quarter"].map({q: i for i, q in enumerate(grid)})
    out["in_path"] = out["step"] < fp["in_path"]
    out["path"] = DL.forecast_label(cfg)
    out = out.sort_values(["sector", "step"])[["sector", "path", "quarter", "step", "in_path"] + cols]
    dd = C.path(cfg, "outputs_dir") / "delivery"
    dd.mkdir(parents=True, exist_ok=True)
    out.round(6).to_csv(dd / "labour_shocks_worst_case_define_ph.csv", index=False)
    b.to_csv(lab / "worst_case_band.csv", index=False)
    tot = out.groupby("sector")[cols].sum() / 4
    print((tot * 100).round(2).to_string())


if __name__ == "__main__":
    main()
