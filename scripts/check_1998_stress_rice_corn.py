"""1998 stress factors for rice and corn (Alper Aras, 25 December 2026), the counterpart of the vegetable and fruit
factors of scripts/check_faostat_vrpf.py.

Why: replayed through the direct model, past strong El Ninos give national losses well below those observed. Against
the FAOSTAT national annual data (1961 on), the model's two-year loss is below the observed one in most strong
episodes (1965-66, 1972-73, 1982-83 for corn, 1991-92, 1997-98), for rice and corn alike. A 1998-type drought is
therefore given as a stress path, as for vegetables and fruits.

Factor K = observed 1998 loss / model 1998 loss, both in % of a year's production:
  observed: national PSA quarterly production (data/processed/crop_region_quarter.csv, sum of the regions) in
            1998Q1-Q3 against a log-linear trend of each quarter over 1990-2005 without 1997-1999 (the trend years
            of the vegetable and fruit check), as a share of the year's trend production. 1998Q4 is left out: the
            typhoons of October-November 1998 (Babs, Loleng) hit the wet-season harvest, and a weather shock
            outside El Nino should not enter an El Nino stress factor.
  model:    the shock of the replayed 1997-98 path (outputs/tables/shocks_{rice,corn}.csv, palay and corn) in
            1998Q1-Q3, sum of S_D / 4 (% of a year's production).
The full year 1998 (with Q4) is reported as an upper sensitivity.

Run:  python scripts/check_1998_stress_rice_corn.py
Writes outputs/tables/stress_1998_rice_corn.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs/tables"
TREND_YEARS = range(1990, 2006)
EXCLUDE = (1997, 1998, 1999)
CROPS = {"rice": ("palay", "palay"), "corn": ("corn", "corn")}   # shock file: (panel series, shock series)


def trend(x, year):
    f = x[x.index.isin(TREND_YEARS) & ~x.index.isin(EXCLUDE)]
    b = np.polyfit(f.index, np.log(f.values), 1)
    return float(np.exp(np.polyval(b, year)))


def main():
    c = pd.read_csv(ROOT / "data/processed/crop_region_quarter.csv")
    c = c[c.variable == "production_t"]
    rows = []
    for crop, (series, shock_series) in CROPS.items():
        d = c[c.series == series].groupby("period").value.sum()
        d.index = pd.PeriodIndex(d.index, freq="Q")
        byq = {q: pd.Series({p.year: v for p, v in d.items() if p.quarter == q}) for q in (1, 2, 3, 4)}
        trend_q = {q: trend(byq[q], 1998) for q in (1, 2, 3, 4)}
        year_trend = sum(trend_q.values())
        s = pd.read_csv(TAB / f"shocks_{crop}.csv")
        s = s[(s.path == "1997-98") & (s.crop == shock_series)].set_index("scenario_q")
        for label, qs in (("1998Q1-Q3 (main)", (1, 2, 3)), ("1998, full year (sensitivity)", (1, 2, 3, 4))):
            obs = sum(trend_q[q] - byq[q][1998] for q in qs) / year_trend * 100
            mod = s.reindex([f"1998Q{q}" for q in qs]).S_D.fillna(0).sum() / 4 * 100
            rows.append({"crop": crop, "window": label, "observed_loss_pct_of_year": obs,
                         "model_loss_pct_of_year": mod, "factor": obs / mod})
    t = pd.DataFrame(rows).round(3)
    t.to_csv(TAB / "stress_1998_rice_corn.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
