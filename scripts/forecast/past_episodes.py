"""Food shocks of the past El Nino episodes under the conditions of the time (January 2027 revision).

All El Nino episodes since 1986 (episodes.py: runs of quarterly RONI >= 0.5). The replayed episodes of the
delivery file (1997-98, 2015-16, 2023-24) apply each episode's RONI path to
today's conditions: the El Nino effect of today (after 2000 for rice) and neutral production of 2025. For
calibrating DEFINE-PH against the economic outcomes of the episodes, the shocks must instead describe the
conditions of the time. Here the scenario rows are set to the episode's first year Y_e (so that the effect of
that year applies, e.g. the rice effect before 2000 for 1997-98) and neutral production is that of Y_e:

    S_{r,q} = 1 - exp( sum_k beta_k(Y_e) * x_{r,q,k} ),   y0_{r,q} = y_hat(x = 0; Y_e)

with the same stored fits (central and 200 block-bootstrap draws) as the monthly forecast update. Where the
data start after Y_e (vegetables and fruits, from 2010), neutral production is that of the first data year and
the effect is the one estimated on the data (no change over time is estimated for these series).

For each episode the replay under today's conditions (the delivery file's method) is also computed, in the
columns total_today, total_today_p05, total_today_p95.

These results do not depend on the monthly forecast: they are computed once and stored, and the monthly update
only copies them into the workbook (recompute when the fits or the data change).

Writes data/processed/forecast/past_episodes_then.csv (quarterly central, 90% range and totals by series and
episode) for build_define_ph_workbook.py.
Run:  python scripts/forecast/past_episodes.py
"""
import dataclasses
import functools

import pandas as pd

from common import ROOT, CONFIGS, S, load_fits, prepare_all
from compute import MAIN
from deliver import CATEGORIES, tables
from episodes import episodes, path as ep_path
import estimation.shocks as ES

OUT = ROOT / "data/processed/forecast/past_episodes_then.csv"


def first_year(data):
    return min(int(d[0].period.astype(str).str[:4].min()) for d in data.values())


def shocks_then(path_name, path, year):
    """results (name -> (central, draws)) for one episode with the conditions of `year`
    (year None: today's conditions, the delivery file's replay)."""
    res, used = {}, {}
    orig_np, orig_T = S.neutral_production, ES.T_STAR_YEAR
    try:
        for name, crop, drop in CONFIGS:
            spec, data = prepare_all(crop, drop)
            if year is None:
                spec_y, used[name] = spec, None
            else:
                y = max(year, first_year(data))
                used[name] = y
                spec_y = dataclasses.replace(spec, t_today=(y - 2006) / 10)
                ES.T_STAR_YEAR = y
                S.neutral_production = functools.partial(orig_np, year=y)
            fits = load_fits(name)

            def one(f):
                d, _ = S.shocks(f, data, crop, spec_y, {path_name: path})
                return d[d.crop == MAIN[name]]
            central = one(fits[-1])
            draws = pd.concat([one(fits[r]).assign(rep=r) for r in sorted(r for r in fits if r >= 0)],
                              ignore_index=True)
            res[name] = (central, draws)
    finally:
        S.neutral_production, ES.T_STAR_YEAR = orig_np, orig_T
    return res, used


def main(only=None):
    eps = episodes()
    rows = []
    for ep, (a, b) in eps.items():
        if only and ep not in only:
            continue
        path = ep_path(a, b)
        res, used = shocks_then(ep, path, int(a[:4]))
        tabs = tables(res)
        tod = tables(shocks_then(ep, path, None)[0])["Totals"].set_index("Food type")
        qs, rg, tot = tabs["Quarterly shocks"], tabs["Quarterly ranges"], tabs["Totals"].set_index("Food type")
        for cat, (name, _) in CATEGORIES.items():
            r = rg[rg["Food type"] == cat].set_index("Quarter")
            for _, q in qs.iterrows():
                rows.append({"episode": ep, "path": f"{a}-{b}", "conditions_year": used[name], "food_type": cat,
                             "quarter": str(q.Quarter), "step": int(q["Quarters from start"]),
                             "in_path": q["In El Niño path"], "shock": q[cat],
                             "p05": r.loc[q.Quarter, "90% range, low"], "p95": r.loc[q.Quarter, "90% range, high"],
                             "total": tot.loc[cat, "Total loss"], "total_p05": tot.loc[cat, "90% range, low"],
                             "total_p95": tot.loc[cat, "90% range, high"],
                             "total_today": tod.loc[cat, "Total loss"], "total_today_p05": tod.loc[cat, "90% range, low"],
                             "total_today_p95": tod.loc[cat, "90% range, high"]})
        print(ep, {k: (round(v * 100, 2), round(tod.loc[k, "Total loss"] * 100, 2)) for k, v in tot["Total loss"].items()},
              flush=True)
    out = pd.DataFrame(rows)
    if only:
        return out
    out.to_csv(OUT, index=False)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
