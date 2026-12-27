"""Observed production losses of the past El Nino episodes, ALL CAUSES (January 2027 revision; Alper, 27 Dec 2026).

These are NOT El Nino shocks. They are the deviations of national production from its trend in the quarters of each
El Nino episode (episodes.py), whatever the cause (El Nino, typhoons, prices, policy). They sit beside the El Nino shocks of the
episodes in the conditions of the time (past_episodes.py) so that the El Nino part and the total observed change are
kept apart, for calibrating DEFINE-PH.

For series s, quarter q of year y:

    T_{q,y} = exp(a_q + b_q * y)     log-linear trend of each quarter of the year, fitted on the trend years W_e
                                     without the episode's own years E_e
    L_{q,y} = (T_{q,y} - Y_{q,y}) / ( (1/4) * sum_{q'=1..4} T_{q',y} )

so that sum_q L / 4 is the loss in % of a year's trend production, as for the delivered shocks (S^D, Eq. 13b).
Positive = production below trend.

Trend years (episodes.py): W = Y0-7 ... Y0+8 within the data, without the episode's years Y0 ... Y1+1
(Y0: first year of the path, Y1: its last year). For 1997-98 this is 1990-2005 without 1997-1999, as for
the 1998 stress factors (check_1998_stress_rice_corn.py).

Sensitivity (column observed_loss_excl_moderate): the other moderate and strong El Nino years of the window (a quarter
of RONI >= 1.0, and the year after) are also left out of the trend. Main and sensitivity differ by about 1.5 to 3.5
points of a year's production (December 2026 data); the main measure keeps more trend years and matches the 1998
stress factors.

Data: PSA quarterly national production of palay and corn (tonnes, from 1987; sum of the regions of
data/processed/crop_region_quarter.csv). Vegetables and fruits: annual, from the FAOSTAT calorie index (the items
and FNRI calorie factors of check_faostat_vrpf.py; bananas = "Bananas" plus, from 2015 when FAOSTAT splits them
off, "Plantains and cooking bananas"), 1990-2024 (calamansi's proxy starts in 1990), with the same trend rule on
years and the loss of a calendar year L_y = (T_y - Y_y) / T_y. Their quarterly PSA data (from 2010) are too short
for a reliable trend (see SERIES). For each calendar year the El Nino shock of the conditions of the time is
set beside it: the sum of that year's quarterly shocks / 4 (past_episodes_then.csv, if present).

Writes data/processed/forecast/past_episodes_observed.csv.
Run:  python scripts/forecast/observed_episodes.py
"""
import numpy as np
import pandas as pd

import sys
import zipfile

from common import ROOT, S
from episodes import episodes, trend_window

OUT = ROOT / "data/processed/forecast/past_episodes_observed.csv"
FAO = ROOT / "data/faostat/Production_Crops_Livestock_E_Asia.zip"
FAO_YEARS = (1990, 2024)
THEN = ROOT / "data/processed/forecast/past_episodes_then.csv"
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


def fao_index():
    """Annual calorie index (billion kcal) of vegetables (vr) and fruits (pf), FAOSTAT, FAO_YEARS."""
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))
    import check_faostat_vrpf as C
    from agriculture.calories import factors
    f = factors()
    kcal = {name: f.loc[name, "kcal_per_kg"] for _, name in C.ITEMS.values() if name != "bananas"}
    kcal["bananas"] = C.banana_kcal(f)
    d = pd.read_csv(zipfile.ZipFile(FAO).open("Production_Crops_Livestock_E_Asia.csv"), encoding="latin-1")
    d = d[(d.Area == "Philippines") & (d.Element == "Production")]
    yrs = range(FAO_YEARS[0], FAO_YEARS[1] + 1)
    out = {}
    for idx in ("vr", "pf"):
        tot = pd.Series(0.0, index=yrs)
        for code, (i, name) in C.ITEMS.items():
            if i != idx:
                continue
            t = pd.Series({y: d.loc[d["Item Code"] == code, f"Y{y}"].iloc[0] for y in yrs})
            if code == 486:
                pl = pd.Series({y: d.loc[d["Item Code"] == 489, f"Y{y}"].iloc[0] for y in yrs}).fillna(0)
                t = t + pl
            assert t.notna().all(), (code, t[t.isna()].index.tolist())
            tot += t * kcal[name] * 1e-6
        out[idx] = tot
    return out


def fao_rows(eps, mod):
    idx = fao_index()
    then = pd.read_csv(THEN) if THEN.exists() else None
    rows = []
    for ep, (a, b) in eps.items():
        years, exclude = trend_window(a, b)
        years = [y for y in years if FAO_YEARS[0] <= y <= FAO_YEARS[1]]
        ex2 = tuple(sorted(set(exclude) | {y for y in mod if y in years}))
        last = pd.Period(b, "Q") + K_AFTER
        for cat, s in (("Vegetables", "vr"), ("Fruits", "pf")):
            e = idx[s]
            fit = e[e.index.isin(years) & ~e.index.isin(exclude)]
            fit2 = e[e.index.isin(years) & ~e.index.isin(ex2)]
            if len(fit) < 5:
                continue
            c1 = np.polyfit(fit.index, np.log(fit.values), 1)
            c2 = np.polyfit(fit2.index, np.log(fit2.values), 1) if len(fit2) >= 5 else None
            # noise of the annual series: SD of the log deviations from the trend on the trend years, %
            sd = float((np.log(fit.values) - np.polyval(c1, fit.index)).std(ddof=2) * 100)
            for y in range(int(a[:4]), last.year + 1):
                if y not in e.index:
                    continue
                T, T2 = np.exp(np.polyval(c1, y)), (np.exp(np.polyval(c2, y)) if c2 is not None else None)
                sh = None
                if then is not None:
                    q = then[(then.episode == ep) & (then.food_type == cat) & then.quarter.str.startswith(str(y))]
                    sh = float(q.shock.sum() / 4) if len(q) else None
                rows.append({"episode": ep, "food_type": cat, "period": str(y), "basis": "FAOSTAT annual",
                             "observed_loss": (T - e[y]) / T,
                             "trend_years": f"{fit.index.min()}-{fit.index.max()} without {exclude[0]}-{exclude[-1]}",
                             "n_trend_years": len(fit),
                             "observed_loss_excl_moderate": ((T2 - e[y]) / T2) if T2 is not None else None,
                             "n_trend_years_excl_moderate": len(fit2), "elnino_then_year": sh,
                             "trend_resid_sd_pct": sd})
    return rows


def main():
    rows = []
    mod = moderate_el_nino_years()
    eps = episodes()
    for ep, (a, b) in eps.items():
        years, exclude = trend_window(a, b)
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
                             "n_trend_years_excl_moderate": n2, "quarters_in_window": len(grid)})
    rows += fao_rows(eps, mod)
    t = pd.DataFrame(rows)
    t.to_csv(OUT, index=False)
    pd.set_option("display.width", 250)
    q = t[t.basis == "PSA quarterly"]
    print((q.groupby(["episode", "food_type"])[["observed_loss", "observed_loss_excl_moderate"]].sum(min_count=1)
           / 4 * 100).round(2).unstack())
    print("quarters observed / in window:", (q.groupby(["episode", "food_type"]).size().unstack().iloc[:, 0].astype(str)
          + "/" + q.groupby("episode").quarters_in_window.first().astype(str)).to_dict())
    a = t[t.basis == "FAOSTAT annual"]
    print((a.set_index(["episode", "food_type", "period"])[["observed_loss", "elnino_then_year", "trend_resid_sd_pct"]]
           .assign(observed_loss=lambda x: x.observed_loss * 100, elnino_then_year=lambda x: x.elnino_then_year * 100))
          .round(1).unstack(1).to_string())
    print("wrote", OUT)


if __name__ == "__main__":
    main()
