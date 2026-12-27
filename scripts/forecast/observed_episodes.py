"""Observed production losses of the past El Nino episodes, ALL CAUSES (January 2027 revision; Alper, 27 Dec 2026).

These are NOT El Nino shocks. They are the deviations of national production from its trend in the quarters of each
replayed episode, whatever the cause (El Nino, typhoons, prices, policy). They sit beside the El Nino shocks of the
episodes in the conditions of the time (past_episodes.py) so that the El Nino part and the total observed change are
kept apart, for calibrating DEFINE-PH.

For series s, quarter q of year y:

    T_{q,y} = exp(a_q + b_q * y)     log-linear trend of each quarter of the year, fitted on the trend years W_e
                                     without the episode's own years E_e
    L_{q,y} = (T_{q,y} - Y_{q,y}) / ( (1/4) * sum_{q'=1..4} T_{q',y} )

so that sum_q L / 4 is the loss in % of a year's trend production, as for the delivered shocks (S^D, Eq. 13b).
Positive = production below trend.

    1997-98: W = 1990-2005, E = 1997-1999  (as for the 1998 stress factors, check_1998_stress_rice_corn.py)
    2015-16: W = 2007-2023, E = 2015-2017
    2023-24: W = 2015-2025, E = 2023-2025  (only 2015-2022 left: the least reliable trend)

Sensitivity (column observed_loss_excl_moderate): the other moderate and strong El Nino years of the window (a quarter
of RONI >= 1.0, and the year after) are also left out of the trend. Main and sensitivity differ by about 1.5 to 3.5
points of a year's production (December 2026 data); the main measure keeps more trend years and matches the 1998
stress factors.

Data: PSA quarterly national production of palay and corn (tonnes, from 1987; sum of the regions of
data/processed/crop_region_quarter.csv). Vegetables and fruits: only for 1997-98, the annual FAOSTAT calorie index
against its 1990-2005 trend without 1997-1999 (outputs/tables/faostat_check_vrpf.csv, check_faostat_vrpf.py), for
1997 and 1998; their quarterly PSA data (from 2010) are too short for a reliable trend (see SERIES).

Writes data/processed/forecast/past_episodes_observed.csv.
Run:  python scripts/forecast/observed_episodes.py
"""
import numpy as np
import pandas as pd

from common import ROOT, S

OUT = ROOT / "data/processed/forecast/past_episodes_observed.csv"
WINDOWS = {"1997-98": (range(1990, 2006), (1997, 1998, 1999)),
           "2015-16": (range(2007, 2024), (2015, 2016, 2017)),
           "2023-24": (range(2015, 2026), (2023, 2024, 2025))}
SERIES = {"Rice": ("palay", "production_t"), "Corn": ("corn", "production_t")}
# Vegetables and fruits (quarterly PSA data from 2010) are left out of the quarterly comparison: over 2010-2025 the
# vegetable index rises to 2017 and falls after it, so a log-linear trend on so few years turns the 2015-17 hump
# into an apparent 'gain' of about 19% of a year's production. Their trend is not reliable enough to set beside the
# El Nino shocks; only the 1997-98 annual FAOSTAT comparison (a 1990-2005 trend) is given.
K_AFTER = 4


def national(series, variable):
    c = pd.read_csv(ROOT / "data/processed/crop_region_quarter.csv")
    d = c[(c.series == series) & (c.variable == variable)].groupby("period").value.sum()
    d.index = pd.PeriodIndex(d.index, freq="Q")
    return d


def trend_by_quarter(d, years, exclude):
    out = {}
    for q in (1, 2, 3, 4):
        x = pd.Series({p.year: v for p, v in d.items() if p.quarter == q})
        f = x[x.index.isin(years) & ~x.index.isin(exclude)]
        if len(f) < 5:
            return None, 0
        out[q] = np.polyfit(f.index, np.log(f.values), 1)
    return out, len(f)


def moderate_el_nino_years():
    """Years with a quarter of RONI >= 1.0 (moderate or strong El Nino) and the year after each."""
    r = S.quarterly("roni")
    r.index = pd.PeriodIndex(r.index, freq="Q")
    y = {p.year for p, v in r.items() if v >= 1.0}
    return y | {k + 1 for k in y}


def main():
    rows = []
    mod = moderate_el_nino_years()
    for ep, (a, b) in S.EPISODE_PATHS.items():
        years, exclude = WINDOWS[ep]
        grid = pd.period_range(pd.Period(a, "Q"), pd.Period(b, "Q") + K_AFTER, freq="Q")
        for cat, (series, var) in SERIES.items():
            d = national(series, var)
            coef, n = trend_by_quarter(d, years, exclude)
            if coef is None:
                continue
            # sensitivity: the other moderate and strong El Nino years of the window also left out of the trend
            ex2 = tuple(sorted(set(exclude) | {y for y in mod if y in years}))
            coef2, _ = trend_by_quarter(d, years, ex2)
            n2 = len([y for y in years if y not in ex2])
            used = sorted(y for y in years if y not in exclude and any(p.year == y for p in d.index))
            for p in grid:
                T = {q: float(np.exp(np.polyval(coef[q], p.year))) for q in (1, 2, 3, 4)}
                y = d.get(p)
                if y is None:
                    continue
                T2 = {q: float(np.exp(np.polyval(coef2[q], p.year))) for q in (1, 2, 3, 4)} if coef2 else None
                rows.append({"episode": ep, "food_type": cat, "period": str(p), "basis": "PSA quarterly",
                             "observed_loss": (T[p.quarter] - y) / (sum(T.values()) / 4),
                             "trend_years": f"{used[0]}-{used[-1]} without {exclude[0]}-{exclude[-1]}",
                             "n_trend_years": len(used),
                             "observed_loss_excl_moderate": ((T2[p.quarter] - y) / (sum(T2.values()) / 4)) if T2 else None,
                             "n_trend_years_excl_moderate": n2})
    fao = pd.read_csv(ROOT / "outputs/tables/faostat_check_vrpf.csv").set_index("series")
    for cat, s in (("Vegetables", "vr"), ("Fruits", "pf")):
        for y in (1997, 1998):
            rows.append({"episode": "1997-98", "food_type": cat, "period": str(y), "basis": "FAOSTAT annual",
                         "observed_loss": -fao.loc[s, f"obs_dev_{y}_pct"] / 100,
                         "trend_years": "1990-2005 without 1997-1999", "n_trend_years": 13})
    t = pd.DataFrame(rows)
    t.to_csv(OUT, index=False)
    tot = t[t.basis == "PSA quarterly"].groupby(["episode", "food_type"]).observed_loss.sum() / 4 * 100
    print(tot.round(2).unstack())
    print(t[t.basis == "FAOSTAT annual"].round(4).to_string(index=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
