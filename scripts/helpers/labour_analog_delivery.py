#!/usr/bin/env python3
"""Labour, analogue stress paths for DEFINE-PH (Alper, 23 Dec 2026), in the format of labour_shocks_define_ph.csv.

The WBGT models capture the average El Nino but underpredict the strong episodes (labour supplementary report,
Section 3.6: 0.09 degC predicted against 0.21 degC observed over 1997-98, 2015-16 and 2023-24). Neither a change of
the response after 2000 nor a non-linear response in RONI is supported by the data (tests of 23 Dec 2026, README),
so the central shocks stay as they are, and these paths give the observed strong episodes as stress scenarios.

An analogue path replays the observed WBGT of a past episode on the path of the forecast, in today's climate
(scripts/helpers/labour_shocks_analog.py, made from labour_shocks.py by .github/scripts/make_analog.py on the branch
labour-analog): in path month d the scenario's WBGT is the model's neutral year at t* plus the observed departure of
the same calendar month of the episode from the model's neutral year of that year, cell by cell, for the median and
the 90th percentile in the sun and in the shade. The onset year of the episode is aligned with 2026. The hours of the
73 historical blocks, the Hothaps functions and the weights are those of the forecast.

Quarters: those of the forecast in the delivery (2026Q2-2028Q2). The analogue carries all the weather of the
episode's years, not only its El Nino, so only the quarters of the El Nino are kept (2026Q4-2027Q4, the quarters in
which the forecast's shock is not zero); the others are set to zero, 2026Q2-Q3 as in the forecast.

Inputs: outputs/labour/analog_<onset year>/ (shocks_quarterly.csv, shocks_by_draw_quarterly.csv).
Writes outputs/delivery/labour_shocks_analog_define_ph.csv and labour_shocks_analog_episode_totals.csv.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import labour as L  # noqa: E402

SECTORS = ["agriculture", "electricity", "other"]
ANALOGS = {1997: "observed 1997-98 on the forecast path", 2015: "observed 2015-16 on the forecast path",
           2023: "observed 2023-24 on the forecast path"}
GRID = [str(p) for p in pd.period_range("2026Q2", periods=9, freq="Q")]
KEEP = ["2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4"]
STATUS = "Analogue stress path: observed WBGT of the episode on the forecast path (Alper, 23 Dec 2026)"
LAB = ROOT / "outputs" / "labour"
OUT = ROOT / "outputs" / "delivery"


def main():
    rows, tots = [], []
    for y, name in ANALOGS.items():
        d = LAB / f"analog_{y}"
        qs = pd.read_csv(d / "shocks_quarterly.csv")
        qs = qs[qs["case"] == "central"]
        bd = pd.read_csv(d / "shocks_by_draw_quarterly.csv")
        for s in SECTORS:
            ds = bd[bd["sector"] == s].copy()
            ds.loc[~ds["quarter"].isin(KEEP), "shock"] = 0.0
            Sq = ds.pivot_table(index="draw", columns="quarter", values="shock").reindex(columns=GRID).fillna(0.0)
            c = qs[qs["sector"] == s].set_index("quarter")["shock_mean"].reindex(GRID).fillna(0.0)
            c[~c.index.isin(KEEP)] = 0.0
            p05, p95 = np.percentile(Sq, 5, axis=0), np.percentile(Sq, 95, axis=0)
            path, keep, total = L.stress_path(ds, GRID, 92.5, 97.5)
            for k, q in enumerate(GRID):
                rows.append(dict(sector=s, path=name, scenario_q=q, q=int(q[-1]), step=k, in_path=q in KEEP,
                                 S=c[q], S_p05=p05[k], S_p95=p95[k], S_stress=path[q],
                                 S_lower=0.0 if s == "agriculture" else p05[k], status=STATUS))
            t05 = 100 * np.percentile(total, 5) / 4
            tots.append(dict(sector=s, path=name, total_loss_pct_of_annual=100 * c.sum() / 4,
                             p05=t05, p95=100 * np.percentile(total, 95) / 4,
                             stress_total_pct_of_annual=100 * path.sum() / 4,
                             lower_bound=0.0 if s == "agriculture" else t05,
                             peak_quarter=c.idxmax(), n_draws=int(ds["draw"].nunique()), status=STATUS))
    D, T = pd.DataFrame(rows), pd.DataFrame(tots)
    D.to_csv(OUT / "labour_shocks_analog_define_ph.csv", index=False, float_format="%.6g")
    T.to_csv(OUT / "labour_shocks_analog_episode_totals.csv", index=False, float_format="%.4g")
    print(T.drop(columns="status").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
