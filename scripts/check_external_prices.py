"""Check of the external WESM price series (Alper, Azure data/electricity_external/2026-12-30, secondary copies from
public GitHub repositories) against official IEMOP figures, as Alper asked (31 Dec 2026). A check, not a result.

Series (in --dir, default ~/data_tmp/electricity/external): hourly Effective GWAP, Luzon-Visayas, Jan 2015 - Jun 2021;
hourly average market price, system, Dec 2020 - Dec 2024. Each is averaged by billing year and billing month
(26th to 25th), as a plain mean of the hours and weighted by NGCP's hourly load (Luzon + Visayas; + Mindanao from
26 Jan 2023, when Mindanao joined the WESM; Mindanao loads above 4,000 MW dropped as outliers, README).

Official figures (PHP/kWh):
- annual 2016-2022: IEMOP, Electric Power Industry Assessment (special report, 2022), Table 24 (annual averages of
  the WESM monthly average prices);
- annual 2023 and 2024: Philstar, 5 Jan 2026, and Manila Bulletin / PowerPhilippines, Jul 2025, citing IEMOP;
- monthly 2024: IEMOP news releases: March 5.19 and April 6.90 (22 May 2024), October 4.39 and September 3.88
  ("Average electricity prices expected to remain stable in Q4"); July 5.97 (as in the external README).

Run:  python scripts/check_external_prices.py [--dir ~/data_tmp/electricity/external]
Writes outputs/tables/electricity_external_price_check.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_YEAR = {2016: 2.92, 2017: 3.33, 2018: 3.62, 2019: 4.85, 2020: 2.37, 2021: 4.98, 2022: 6.84, 2023: 6.44,
                 2024: 5.58}
OFFICIAL_MONTH = {"2024-03": 5.19, "2024-04": 6.90, "2024-07": 5.97, "2024-09": 3.88, "2024-10": 4.39}
MINDANAO_IN_WESM = pd.Timestamp("2023-01-26")


def averages(s, weights, monthly):
    d = pd.DataFrame({"p": s / 1000, "w": weights.reindex(s.index)})
    shifted = d.index + pd.Timedelta(days=6)  # billing month/year: the 26th starts the next one
    key = shifted.to_period("M").astype(str) if monthly else shifted.year
    g = d.groupby(key)
    return pd.DataFrame({"simple": g.p.mean(), "load_weighted": g.apply(lambda x: (x.p * x.w).sum() / x.w.sum()),
                         "hours": g.p.count()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(Path.home() / "data_tmp/electricity/external"))
    a = ap.parse_args()
    d = Path(a.dir).expanduser()
    load = pd.read_csv(d / "ngcp_hourly_load_per_grid_2013_2025.csv")
    load = load[load.grid.isin(["Luzon", "Visayas", "Mindanao"])].copy()
    load["t"] = pd.to_datetime(load.date) + pd.to_timedelta(load.hour_ending - 1, unit="h")
    w = load.pivot_table(index="t", columns="grid", values="load_mw")
    w.loc[w.Mindanao > 4000, "Mindanao"] = np.nan
    lv = w[["Luzon", "Visayas"]].sum(axis=1, min_count=2)
    lvm = w[["Luzon", "Visayas", "Mindanao"]].sum(axis=1, min_count=3)
    system_w = lv.where(lv.index < MINDANAO_IN_WESM, lvm)
    gwap = pd.read_csv(d / "wesm_hourly_effective_gwap_2015-01_2021-06.csv", parse_dates=["hour_start"]).set_index(
        "hour_start").effective_gwap_php_mwh
    price = pd.read_csv(d / "wesm_hourly_price_2020-12_2024-12.csv", parse_dates=["hour_start"]).set_index(
        "hour_start").price_php_mwh
    rows = []
    for name, s, wt in (("effective_gwap_2015_2021", gwap, lv), ("price_2020_2024", price, system_w)):
        for monthly, off in ((False, OFFICIAL_YEAR), (True, OFFICIAL_MONTH)):
            av = averages(s, wt, monthly)
            for k, v in off.items():
                if k in av.index and av.loc[k, "hours"] >= (650 if monthly else 8000):
                    rows.append({"series": name, "period": "billing month" if monthly else "billing year",
                                 "when": k, "official": v, "simple": av.loc[k, "simple"],
                                 "load_weighted": av.loc[k, "load_weighted"],
                                 "diff_pct_load_weighted": 100 * (av.loc[k, "load_weighted"] / v - 1)})
    t = pd.DataFrame(rows)
    t.to_csv(ROOT / "outputs/tables/electricity_external_price_check.csv", index=False)
    pd.set_option("display.width", 200)
    print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
