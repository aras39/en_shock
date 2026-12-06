"""Check of the rice and corn shocks against national annual production since 1961 (Alper Aras, December 2026).
A check of orders of magnitude, as scripts/check_faostat_vrpf.py does for vegetables and fruits; the
delivered shocks are not changed.

Data: FAOSTAT Crops and livestock products (QCL), Philippines, Rice (paddy) and Maize (corn), production
and area harvested, 1961-2024 (data/faostat/faostat_phl_rice_maize.csv, read from the FAOSTAT
Show Data table on 6 Dec 2026). FAOSTAT passes on the figures of PSA and, before it, the Bureau of
Agricultural Statistics; the source check below compares it with PSA from 1987.

Episodes: runs of quarters with quarterly RONI >= 0.5 whose peak is at least 1.0, from 1962. The
episodes before 1987 are outside the estimation sample (out of sample); 1965-66, 1972-73 and 1982-83
peak at about 2, like 1997-98 and 2015-16.

Observed: total loss over the calendar years the scenario window touches (the run and the 4 quarters
after it), in % of a year's production, against two baselines: (trend) a log-linear trend fitted on the
10 years before and after those years (episode years left out); (interp) a straight line in logs from
the year before to the year after. The two differ by up to 20 points for single episodes: national
annual data are noisy and production grew unevenly (the 1970s rice programme, structural shifts in
corn), so single episodes are not informative; averages over episodes are.
Model: the central fit (scripts/shocks_direct.py, RONI only) replays the episode's RONI path; total
loss = sum of S_D over the scenario quarters / 4, in % of a year's production. Rice: under today's
conditions (the effect after 2000) and under the conditions before 2000 (the shift after 2000 set to
zero). Corn has no break.

Run:  python scripts/alper_faostat_long_check.py
Writes outputs/alper_faostat_long/ (source_check.csv, episodes.csv, README.md)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import shocks_direct as sd  # noqa: E402
from climate.indices import quarterly  # noqa: E402
from estimation.direct import THETA_GRID  # noqa: E402

OUT = ROOT / "outputs/alper_faostat_long"
FAO = ROOT / "data/faostat/faostat_phl_rice_maize.csv"
PROC = ROOT / "data/processed"
STRONG = 1.9


def fao():
    f = pd.read_csv(FAO)
    f = f[f.element == "Production"].pivot(index="year", columns="item", values="value")
    return f.rename(columns={"Rice": "palay", "Maize (corn)": "corn"})


def source_check(f):
    r = pd.read_csv(PROC / "rice_region_quarter.csv")
    r = r[r.ecosystem.isin(["irrigated", "rainfed"])]
    r["year"] = r.period.str[:4].astype(int)
    c = pd.read_csv(PROC / "crop_region_quarter.csv")
    c = c[(c.series == "corn") & (c.variable == "production_t")]
    c["year"] = c.period.str[:4].astype(int)
    psa = pd.DataFrame({"palay": r.groupby("year").production_t.sum(), "corn": c.groupby("year").value.sum()})
    psa = psa.loc[1987:2024]
    out = pd.concat({"psa": psa, "faostat": f.loc[1987:2024]}, axis=1)
    for k in ("palay", "corn"):
        out[("ratio", k)] = out[("faostat", k)] / out[("psa", k)]
    return out


def episodes():
    q = quarterly("roni")
    q = q[q.index >= pd.Period("1962Q1", "Q")]
    runs, cur = [], []
    for p, v in q.items():
        if v >= 0.5:
            cur.append(p)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    out = {}
    for r in runs:
        peak = q.loc[r].max()
        if peak >= 1.0 and r[-1] <= pd.Period("2025Q4", "Q"):
            name = f"{r[0].year}-{str(r[-1].year)[2:]}" if r[-1].year != r[0].year else str(r[0].year)
            out[name] = (r[0], r[-1], float(peak))
    return out, q


def observed(f, a, z):
    years = [t for t in range(a.year, (z + 4).year + 1) if t <= f.index.max()]
    rows = {}
    for k in ("palay", "corn"):
        y = np.log(f[k])
        fit = [t for t in range(years[0] - 10, years[-1] + 11) if t in y.index and t not in years]
        b = np.polyfit(fit, y.loc[fit].to_numpy(), 1)
        dev = y.loc[years].to_numpy() - np.polyval(b, years)
        rows[k] = -(np.exp(dev) - 1).sum() * 100
        lo, hi = years[0] - 1, years[-1] + 1
        if hi <= y.index.max():  # straight line (in logs) from the year before to the year after
            base = np.interp(years, [lo, hi], [y[lo], y[hi]])
        else:  # last episode: growth of the 5 years before
            base = y[lo] + (np.array(years) - lo) * (y[lo] - y[lo - 5]) / 5
        rows[k + "_interp"] = -(np.exp(y.loc[years].to_numpy() - base) - 1).sum() * 100
    return rows, years


def model_totals(paths):
    out = {}
    for crop in ("rice", "corn"):
        spec = sd.spec_of(crop)
        data = {e: sd.prepare(e, spec) for e in sd.CONF[crop]["series"]}
        fits = {e: sd.fit_params(*data[e], "ppml", THETA_GRID, spec) for e in data}
        main = sd.CONF[crop]["main"]
        nat, _ = sd.shocks(fits, data, crop, spec, paths)
        out[(crop, "today")] = nat[nat.crop == main].groupby("path").S_D.sum() / 4 * 100
        if crop == "rice":
            pre = {e: (p.where(~p.index.str.endswith("_post"), 0.0), tR, tD) for e, (p, tR, tD) in fits.items()}
            nat, _ = sd.shocks(pre, data, crop, spec, paths)
            out[(crop, "before 2000")] = nat[nat.crop == main].groupby("path").S_D.sum() / 4 * 100
    return pd.DataFrame(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = fao()
    sc = source_check(f)
    sc.round(4).to_csv(OUT / "source_check.csv")
    print("FAOSTAT / PSA, 1987-2024: palay", sc[("ratio", "palay")].describe()[["min", "mean", "max"]].round(4).to_dict(),
          "corn", sc[("ratio", "corn")].describe()[["min", "mean", "max"]].round(4).to_dict())
    eps, q = episodes()
    paths = {n: pd.DataFrame({"roni": q.loc[a:z], "dmi": 0.0}) for n, (a, z, _) in eps.items()}
    mt = model_totals(paths)
    rows = []
    for n, (a, z, peak) in eps.items():
        ob, years = observed(f, a, z)
        rows.append(dict(episode=n, start=str(a), end=str(z), peak_roni=round(peak, 2),
                         sample="out of sample (before 1987)" if a.year < 1987 else "in sample",
                         years=f"{years[0]}-{years[-1]}",
                         palay_observed_trend=ob["palay"], palay_observed_interp=ob["palay_interp"], palay_model_today=mt.loc[n, ("rice", "today")],
                         palay_model_before2000=mt.loc[n, ("rice", "before 2000")],
                         corn_observed_trend=ob["corn"], corn_observed_interp=ob["corn_interp"], corn_model=mt.loc[n, ("corn", "today")]))
    t = pd.DataFrame(rows)
    t.round(2).to_csv(OUT / "episodes.csv", index=False)
    pd.set_option("display.width", 220)
    print(t.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
