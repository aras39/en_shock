#!/usr/bin/env python3
"""Labour, analogue stress paths for DEFINE-PH, in the format of labour_shocks_define_ph.csv (Alper, 23 Dec 2026;
global-temperature trend and the strong El Ninos since 1950, 25 Dec 2026).

Until December 2026 the WBGT models (RONI of the month and six months before) captured the average El Nino but
underpredicted the strong ones: over the five strong El Ninos since 1970 (monthly RONI peak >= 2: 1972-73, 1982-83,
1991-92, 1997-98, 2015-16) the national outdoor WBGT (median hour, agricultural employment weights, Q2 of the onset year
to Q4 of the next) rose 0.22 degC above the model's neutral year, against 0.12 degC predicted by the model estimated
without the episode. Since the January 2027 revision the WBGT models use the positive RONI accumulated over 12 months
(racc): 0.30 degC observed against 0.27 predicted (outputs/labour/strong_episodes_summary.csv; the earlier values are
in strong_episodes_summary_roni_lags_2026-12-25.csv; scripts/helpers/analysis/wbgt_episodes.py). These paths give the
observed strong episodes as stress scenarios.

An analogue path replays the observed WBGT of a past episode on the path of the forecast, in today's climate
(scripts/helpers/labour_shocks_analog.py): in path month d the scenario's WBGT is the model's neutral year at t* plus
the observed departure of the same calendar month of the episode from the model's neutral year of that year, cell by
cell, for the median and the 90th percentile in the sun and in the shade. The onset year of the episode is aligned
with 2026. The hours of the 73 historical blocks, the Hothaps functions and the weights are those of the forecast.

Delivered: 1997-98 (upper stress scenario) and 2015-16 (middle). 1972-73 gives almost the same loss as 1997-98 and
1982-83 one close to 2015-16, which supports the two. The other analogues are computed for the annex only
(analog_totals_all.csv): 1957-58 and 1965-66 come before satellite data (ERA5 rests on few observations over the
Philippines then; 1965-66 shows a national cooling of 0.6 degC), 1991-92 follows the Pinatubo eruption (volcanic
cooling), and 2023-24 is a moderate El Nino by RONI (peak 1.55) whose heat the global-temperature trend attributes
mostly to warming.

Quarters: those of the forecast in the delivery (2026Q2-2028Q2). The analogue carries all the weather of the
episode's years, not only its El Nino, so only the quarters of the El Nino are kept (2026Q4-2027Q4, the quarters in
which the forecast's shock is not zero); the others are set to zero, 2026Q2-Q3 as in the forecast.

Inputs: outputs/labour/analog_<onset year>/ (shocks_quarterly.csv, shocks_by_draw_quarterly.csv).
Writes outputs/delivery/labour_shocks_analog_define_ph.csv, labour_shocks_analog_episode_totals.csv and
outputs/labour/analog_totals_all.csv.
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
ANALOGS = {1997: "observed 1997-98 on the forecast path", 2015: "observed 2015-16 on the forecast path"}
ANNEX = [1957, 1965, 1972, 1982, 1991, 1997, 2015, 2023]
GRID = [str(p) for p in pd.period_range("2026Q2", periods=9, freq="Q")]
KEEP = ["2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4"]
STATUS = "Analogue stress path: observed WBGT of the episode on the forecast path (Alper, 25 Dec 2026)"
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
    ann = []
    for y in ANNEX:
        qs = pd.read_csv(LAB / f"analog_{y}" / "shocks_quarterly.csv")
        qs = qs[(qs["case"] == "central") & qs["quarter"].isin(KEEP)]
        t = qs.groupby("sector")["shock_mean"].sum() / 4 * 100
        ann.append(dict(episode=f"{y}-{str(y + 1)[2:]}", delivered=y in ANALOGS,
                        **{f"{s}_total_pct_of_annual": t.get(s, np.nan) for s in SECTORS}))
    pd.DataFrame(ann).to_csv(LAB / "analog_totals_all.csv", index=False, float_format="%.3f")
    D.to_csv(OUT / "labour_shocks_analog_define_ph.csv", index=False, float_format="%.6g")
    T.to_csv(OUT / "labour_shocks_analog_episode_totals.csv", index=False, float_format="%.4g")
    print(T.drop(columns="status").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
