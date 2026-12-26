#!/usr/bin/env python3
"""The El Nino part of the observed rice loss in past strong El Ninos, quarter by quarter, against the central shock.

For each quarter of the 1997-98 and 2015-16 episodes (national palay), from the two-stage validation
(outputs/tables/validation_two_stage_quarterly.csv), all against the two-stage model's neutral path (RONI = 0):
  El Nino part     the neutral path minus the chain (the weather that the RONI of the episode gives through Stage 1,
                   turned into production by Stage 2): the loss that the El Nino weather explains
  all weather      the neutral path minus Stage 2 run with the observed weather (El Nino, typhoons and the rest)
  observed         the neutral path minus PSA production (all causes, weather or not)
and the central shock of the direct model for the replayed episode (outputs/tables/shocks_rice.csv, S_D).
Unit: share of a quarter-average of the year's neutral production (S_D). The El Nino part is a model estimate: the
weather of the episode that the model links to the RONI, not a measurement.

  python scripts/check_elnino_part_rice.py
Writes outputs/tables/rice_elnino_part_by_quarter.csv and prints the 1998Q1-Q3 ratio of the El Nino part to the
central shock (the factor of the rice 1998 stress path, 3.05, is fitted to the total observed loss).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs/tables"


def main():
    V = pd.read_csv(TAB / "validation_two_stage_quarterly.csv")
    s = pd.read_csv(TAB / "shocks_rice.csv")
    rows = []
    for ep in ("1997-98", "2015-16"):
        v = V[(V.series == "palay") & (V.episode == ep)].copy()
        v["year"] = v.period.str[:4].astype(int)
        qa = v.year.map(v.groupby("year").reference.sum() / 4)
        cen = s[(s.path == ep) & (s.crop == "palay")].set_index("scenario_q").S_D
        for r, q in zip(v.itertuples(), qa):
            rows.append(dict(episode=ep, quarter=r.period, central_shock=100 * cen.get(r.period, 0.0),
                             el_nino_part=100 * (r.reference - r.chain) / q,
                             all_weather=100 * (r.reference - r.stage2_obs) / q,
                             observed=100 * (r.reference - r.actual) / q))
    T = pd.DataFrame(rows).round(1)
    T.to_csv(TAB / "rice_elnino_part_by_quarter.csv", index=False)
    print(T.to_string(index=False))
    for ep, g in T.groupby("episode"):
        print(ep, "episode totals, % of a year:", (g.iloc[:, 2:].sum() / 4).round(1).to_dict())
    g = T[T.quarter.isin(["1998Q1", "1998Q2", "1998Q3"])]
    print("1998Q1-Q3: El Nino part / central shock = %.2f" % (g.el_nino_part.sum() / g.central_shock.sum()))


if __name__ == "__main__":
    main()
