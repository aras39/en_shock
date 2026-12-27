"""Worst case and 1998-type paths of the C3S forecast for food production (January 2027 revision, agreed with
Alper on 27 December 2026).

1998-type El Nino: the central shock (median C3S path) times the 1998 factor of the food type (excel.STRESS_K):
the El Nino of the forecast, hitting as hard as the strong El Ninos of the past did (1997-98 for rice and corn,
FAOSTAT 1998 for vegetables and fruits).

Worst case: the same factor applied to the upper C3S members. The members are ranked by the strength of their
El Nino (sum of the positive monthly RONI over the forecast months), and the members between the 85th and 95th
percentiles of that ranking (10 of 100) form the upper band. Each band member's quarterly shock is computed with
the central estimates, the band average is taken quarter by quarter, and the 1998 factor is applied. The same
band is used for labour productivity (Van's scripts/helpers/labour_worst_case.py), so that both channels describe
one El Nino. It is an upper-bound scenario, not a forecast.

Writes outputs/forecast/<YYYY-MM>/worst_case_food.csv: one row per quarter, the S_D of each food type for the
two cases, with the band members in worst_case_band.csv.
"""
import numpy as np
import pandas as pd

from deliver import CATEGORIES, _prep

BAND = (0.85, 0.95)


def band_members(members_file, band=BAND):
    """Members between the band percentiles of El Nino strength: list of 'system member' keys (as in
    update_forecast.member_paths) and the table of strengths."""
    m = pd.read_csv(members_file, parse_dates=["date"])
    f = m[m.forecast.astype(str).str.lower().eq("true")] if m.forecast.dtype == object else m[m.forecast]
    s = (f.assign(pos=f.roni.clip(lower=0)).groupby(["system", "member"]).pos.sum().sort_values())
    rank = np.arange(1, len(s) + 1) / len(s)
    keep = s[(rank > band[0]) & (rank <= band[1])]
    tab = keep.rename("strength").reset_index()
    tab["key"] = tab.system + " " + tab.member.astype(str)
    tab["median_strength_all_members"] = float(s.median())
    return list(tab.key), tab


def food_paths(fc, results, keys, factors):
    """fc: series -> per-member central shocks (compute.joint_shocks); results: series -> (central, draws).
    Returns quarterly S_D of the 1998-type and worst-case paths by food type."""
    rows = {}
    for cat, (name, gross) in CATEGORIES.items():
        if cat.startswith("Rice,"):          # the rice upper bound has no worst case of its own
            continue
        k = factors["Corn (net)"] if cat.startswith("Corn") else factors[cat]
        d = fc[name].rename(columns={"member": "rep"})
        c, d = _prep(results[name][0], d[d.rep.isin(keys)], gross)
        if d.rep.nunique() != len(keys):
            raise SystemExit(f"{cat}: {d.rep.nunique()} of the {len(keys)} band members have shocks")
        band = d.groupby("scenario_q").S_D.mean()
        base = c.set_index("scenario_q")
        rows[cat] = pd.DataFrame({"Quarters from start": base.step.astype(int),
                                  "In El Niño path": np.where(base.in_path, "Yes", "No"),
                                  "central": base.S_D, "1998-type": base.S_D * k,
                                  "worst case": band.reindex(base.index).fillna(0.0) * k, "factor": k})
    return rows


def write(out_dir, fc, results, members_file, factors):
    keys, tab = band_members(members_file)
    paths = food_paths(fc, results, keys, factors)
    long = pd.concat([p.assign(**{"Food type": cat}) for cat, p in paths.items()]).reset_index()
    long = long.rename(columns={"scenario_q": "Quarter"})
    long.round(6).to_csv(out_dir / "worst_case_food.csv", index=False)
    tab.to_csv(out_dir / "worst_case_band.csv", index=False)
    tot = long.groupby("Food type")[["central", "1998-type", "worst case"]].sum() / 4
    return long, tot, tab
