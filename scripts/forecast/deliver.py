"""Delivery tables of the C3S forecast path (the rows of the Excel file), from the central shocks and the
bootstrap draws of each series: totals, quarterly shocks, quarterly ranges and stress paths, with the same
definitions as the file delivered on 3 December 2026."""
import numpy as np
import pandas as pd

from common import ROOT  # noqa: F401  (sets sys.path)
from deliver_food_shocks import timing_adjusted

# Excel food type -> (series of compute.CONFIGS, timing-adjusted gross effect)
CATEGORIES = {"Rice": ("rice", False), "Corn (net)": ("corn", False), "Vegetables": ("vr", False),
              "Fruits": ("pf", False), "Corn, gross (timing-adjusted)": ("corn", True),
              "Rice, upper bound (without Luzon 2015)": ("rice_no_luzon2015", False)}


def _prep(central, draws, gross):
    c = central[["scenario_q", "step", "in_path", "S", "S_D"]].copy()
    d = draws[["rep", "scenario_q", "S", "S_D"]].copy()
    c["scenario_q"], d["scenario_q"] = c.scenario_q.astype(str), d.scenario_q.astype(str)
    if gross:
        c = timing_adjusted(c.assign(path="x"), ["path"]).drop(columns="path")
        d = timing_adjusted(d.assign(path="x"), ["path", "rep"]).drop(columns="path")
    return c.sort_values("scenario_q").reset_index(drop=True), d


def stress_path(d):
    """Average quarterly path of the draws whose total loss lies between the 92.5th and 97.5th
    percentiles of the totals (10 of 200 draws)."""
    tot = d.groupby("rep").S_D.sum()
    lo, hi = tot.quantile(0.925), tot.quantile(0.975)
    reps = tot[(tot >= lo) & (tot <= hi)].index
    return d[d.rep.isin(reps)].groupby("scenario_q").S_D.mean(), len(reps)


def tables(results):
    """results: series name -> (central, draws). Returns dict of DataFrames keyed by sheet."""
    totals, quarterly, ranges, stress, n_stress = [], {}, [], {}, {}
    for cat, (name, gross) in CATEGORIES.items():
        c, d = _prep(*results[name], gross)
        t = d.groupby("rep").S_D.sum() / 4
        totals.append({"Food type": cat, "Total loss": c.S_D.sum() / 4,
                       "90% range, low": t.quantile(0.05), "90% range, high": t.quantile(0.95)})
        quarterly[cat] = c.set_index("scenario_q").S_D
        q = d.groupby("scenario_q").S_D.quantile([0.05, 0.95]).unstack()
        for _, r in c.iterrows():
            ranges.append({"Quarter": r.scenario_q, "Quarters from start": int(r.step), "Food type": cat,
                           "Shock": r.S_D, "90% range, low": q.loc[r.scenario_q, 0.05],
                           "90% range, high": q.loc[r.scenario_q, 0.95]})
        stress[cat], n_stress[cat] = stress_path(d)
    base = c[["scenario_q", "step", "in_path"]].rename(columns={
        "scenario_q": "Quarter", "step": "Quarters from start", "in_path": "In El Niño path"})
    base["In El Niño path"] = np.where(base["In El Niño path"], "Yes", "No")
    qs = base.copy()
    st = base.copy()
    for cat in CATEGORIES:
        qs[cat] = quarterly[cat].reindex(base.Quarter).to_numpy()
        st[cat] = stress[cat].reindex(base.Quarter).fillna(0.0).to_numpy()
    order = {c: i for i, c in enumerate(CATEGORIES)}
    rg = pd.DataFrame(ranges)
    rg = rg.sort_values(["Quarters from start", "Food type"], key=lambda s: s.map(order) if s.name == "Food type" else s)
    return {"Totals": pd.DataFrame(totals), "Quarterly shocks": qs,
            "Quarterly ranges": rg.reset_index(drop=True), "Stress paths": st, "n_stress": n_stress}
