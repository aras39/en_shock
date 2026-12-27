#!/usr/bin/env python3
"""Monthly path files of all El Nino episodes since 1986, for the variants scen_<episode>_then of config.yaml (the past
episodes in the climate of their own time; January 2027 revision, Alper 27 Dec 2026).

Episodes (the rule of the agricultural side, scripts/forecast/episodes.py on forecast-auto): runs of consecutive
quarters with quarterly RONI >= 0.5, kept if they last two quarters or more or peak at 0.9 or more. Each file is, as
for the replayed episodes (make_stage1_paths.py): 6 zero months, the months of the episode's quarters with the
model's RONI (centred 3-month means, data/indices/roni/roni_nino34_seasonal_ersst.csv) and DMI (centred 3-month mean
of data/indices/dmi/dmi_had.csv), then 12 zero months.

Writes data/shared/paths/path_<episode>_then.csv and prints the config.yaml lines (variants and delivery.then_paths).
  python scripts/helpers/make_episode_paths.py
"""
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data/shared/paths"
SEASON_MID = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6, "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10,
              "OND": 11, "NDJ": 12}
PAD_BEFORE, PAD_AFTER = 6, 12
THRESHOLD, MIN_QUARTERS, MIN_PEAK, FIRST, LAST = 0.5, 2, 0.9, "1986Q1", "2025Q4"   # the current episode is the forecast


def monthly_roni():
    s = pd.read_csv(ROOT / "data/indices/roni/roni_nino34_seasonal_ersst.csv")
    y = s.season.str[:4].astype(int)
    m = s.season.str[5:].map(SEASON_MID)
    # NDJ of year y is centred on December of y; DJF of year y on January of y
    idx = pd.to_datetime(dict(year=y, month=m, day=1))
    return pd.Series(s.rel_ssta.to_numpy(), index=idx).sort_index()


def monthly_dmi():
    d = pd.read_csv(ROOT / "data/indices/dmi/dmi_had.csv")
    s = pd.Series(pd.to_numeric(d.DMI, errors="coerce").to_numpy(), index=pd.to_datetime(d.Date))
    s = s[s > -90]
    return s.rolling(3, center=True).mean()


def quarterly_roni():
    s = pd.read_csv(ROOT / "data/indices/roni/roni_nino34_monthly_ersst.csv")
    r = pd.Series(s.rel_ssta.to_numpy(), index=pd.PeriodIndex(s.month, freq="M"))
    return r.groupby(r.index.asfreq("Q")).mean()


def label(a, b):
    return f"{a.year}" if a.year == b.year else f"{a.year}-{str(b.year)[2:]}"


def episodes():
    r = quarterly_roni().loc[pd.Period(FIRST, "Q"):pd.Period(LAST, "Q")]
    out, run = {}, []
    for p, v in list(r.items()) + [(None, -9)]:
        if v >= THRESHOLD:
            run.append((p, v))
            continue
        if run and (len(run) >= MIN_QUARTERS or max(x for _, x in run) >= MIN_PEAK):
            out[label(run[0][0], run[-1][0])] = (run[0][0], run[-1][0])
        run = []
    return out


def frame(a, b, roni, dmi):
    start, end = a.start_time, b.end_time.normalize().replace(day=1)
    months = pd.date_range(start - pd.DateOffset(months=PAD_BEFORE), end + pd.DateOffset(months=PAD_AFTER), freq="MS")
    d = pd.DataFrame({"date": months, "roni": 0.0, "dmi": 0.0})
    inside = d.date.between(start, end)
    d.loc[inside, "roni"] = roni.reindex(d.date[inside]).to_numpy()
    d.loc[inside, "dmi"] = dmi.reindex(d.date[inside]).to_numpy()
    if d[["roni", "dmi"]].isna().any().any():
        raise ValueError(f"missing index values in {a}-{b}")
    return d


def main():
    roni, dmi = monthly_roni(), monthly_dmi()
    eps = episodes()
    for name, (a, b) in eps.items():
        d = frame(a, b, roni, dmi)
        d.assign(date=d.date.dt.strftime("%Y-%m-%d")).round(3).to_csv(OUT / f"path_{name}_then.csv", index=False)
    print("variants:")
    for name, (a, b) in eps.items():
        k = name.replace("-", "_")
        print(f"  scen_{k}_then: {{models_from: main, period: {{t_star: {a.year}}}, path: {{source: csv, "
              f"csv: data/shared/paths/path_{name}_then.csv, lead_in: zero}}}}")
    print("then_paths:")
    for name, (a, b) in eps.items():
        n = (b - a).n + 1
        print(f'    - {{name: "{name}", first: "{a}", quarters: {n + 4}, in_path: {n}, climate_year: {a.year}}}')
    return eps


if __name__ == "__main__":
    main()
