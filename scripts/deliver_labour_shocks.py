#!/usr/bin/env python3
"""Labour-productivity shocks for DEFINE-PH, in the format of the agricultural delivery (scripts/deliver_food_shocks.py
on the branch ginevra-agriculture): one row per sector, path and quarter, on the same paths and quarters.

Inputs: the shocks of step 06, RONI only (the DMI does not improve the out-of-sample WBGT predictions;
scripts/helpers/analysis/labour_dmi_test.py):
  C3S forecast   outputs/labour/
  past episodes  outputs/shared/scenarios/<name>/roni/labour/
each with shocks_quarterly.csv (central estimate: shock_mean, case central), shocks_quarterly_boot.csv (the 90 % range
of the paired weather + parameter draws) and shocks_by_draw_quarterly_boot.csv (the same draws one by one).

Sectors: the three of DEFINE-PH: agriculture, electricity and other (construction, industry and services).

Bounds (labour note, Sections 9 and 9.1; Alper, 1 and 2 Dec 2026): S, the full productivity loss, is the upper bound
on the extra labour cost and zero the lower bound (S_lower); SOAS run both. For agriculture the lower bound also means
that the heat effect on farm work is already in the production shock, and the upper bound adds the cost of working
longer or hiring help.

Stress path (Alper, 4 Dec 2026): for each sector and path, the mean quarterly path of the draws whose total loss over
the delivered quarters lies between the 92.5th and 97.5th percentiles of the totals (src/stage1/labour.py,
stress_path). Combining the upper ends of the quarterly ranges into one path would overstate the stress.

Run:  python scripts/deliver_labour_shocks.py
Writes outputs/delivery/labour_shocks_define_ph.csv (path x sector x quarter),
outputs/delivery/labour_shocks_episode_totals.csv and outputs/delivery/README_labour_shocks.md.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import labour as L  # noqa: E402

# The paths and quarters of the agricultural delivery (outputs/delivery/food_shocks_define_ph.csv, 3 Dec 2026):
# name, folder of the labour outputs, first quarter, number of quarters, quarters inside the El Nino path.
PATHS = [
    ("1997-98", "scenarios/1997-98/roni/labour", "1997Q2", 8, 4),
    ("2015-16", "scenarios/2015-16/roni/labour", "2015Q2", 8, 4),
    ("2023-24", "scenarios/2023-24/roni/labour", "2023Q3", 7, 3),
    ("C3S forecast (Nov 2026)", None, "2026Q2", 9, 5),
    ("unit RONI +1 (4 quarters from Q3)", "scenarios/unit/roni/labour", "2001Q3", 8, 4),
]
SECTORS = ["agriculture", "electricity", "other"]
STATUS = "Hothaps capacity on hourly WBGT, RONI only (labour note in methodology v5, updated December 2026)"
STRESS = (92.5, 97.5)
TOL = 1e-6                      # a shock outside the delivered quarters must be zero


def folder(cfg, sub):
    return C.out(cfg, "labour", "x").parent if sub is None else C.out(cfg, "shared", "x").parent / sub


def one_path(cfg, name, sub, first, n, n_in):
    d = folder(cfg, sub)
    grid = [str(p) for p in pd.period_range(pd.Period(first, "Q"), periods=n, freq="Q")]
    qs = pd.read_csv(d / "shocks_quarterly.csv")
    qb = pd.read_csv(d / "shocks_quarterly_boot.csv")
    bd = pd.read_csv(d / "shocks_by_draw_quarterly_boot.csv")
    qs, qb = qs[qs["case"] == "central"], qb[qb["case"] == "central"]
    outside = qs[~qs["quarter"].isin(grid) & qs["sector"].isin(SECTORS)]["shock_mean"].abs().max()
    if outside > TOL:
        raise SystemExit(f"{name}: a shock of {outside:.2e} lies outside the delivered quarters {grid[0]}-{grid[-1]}")
    rows, tots = [], []
    for s in SECTORS:
        c = qs[qs["sector"] == s].set_index("quarter").reindex(grid)
        b = qb[qb["sector"] == s].set_index("quarter").reindex(grid)
        path, keep, total = L.stress_path(bd[bd["sector"] == s], grid, *STRESS)
        blocks = bd[(bd["sector"] == s) & bd["draw"].isin(keep)].groupby("draw")["block_year"].first()
        for k, q in enumerate(grid):
            rows.append(dict(sector=s, path=name, scenario_q=q, q=int(q[-1]), step=k, in_path=k < n_in,
                             S=c.loc[q, "shock_mean"], S_p05=b.loc[q, "shock_q05"], S_p95=b.loc[q, "shock_q95"],
                             S_stress=path[q], S_lower=0.0, status=STATUS))
        tots.append(dict(sector=s, path=name,
                         total_loss_pct_of_annual=100 * c["shock_mean"].fillna(0).sum() / 4,
                         p05=100 * np.percentile(total, 5) / 4, p95=100 * np.percentile(total, 95) / 4,
                         stress_total_pct_of_annual=100 * path.sum() / 4, lower_bound=0.0,
                         stress_draws=len(keep), stress_block_years=" ".join(str(int(y)) for y in sorted(blocks)),
                         n_draws=int(bd["draw"].nunique()), status=STATUS))
    return rows, tots


def pct(x):
    return f"{100 * x:.1f}%"


def readme(cfg, D, T) -> str:
    f = T[T["path"] == "C3S forecast (Nov 2026)"].set_index("sector")
    e97 = T[T["path"] == "1997-98"].set_index("sector")
    q3 = D[(D["path"] == "C3S forecast (Nov 2026)") & (D["scenario_q"] == "2026Q3")].set_index("sector")
    nd = int(T["n_draws"].iloc[0])
    ns = int(T["stress_draws"].median())
    oc = C.out(cfg, "analysis", "onset_check", "composite.csv")
    onset = ""
    if oc.exists():
        o = pd.read_csv(oc)
        o = o[o["set"].str.startswith("12") & (o["var"] == "WBGTSUN_P50") & (o["season"] == "JAS")].iloc[0]
        onset = (f" In July–September of the 12 El Niño onset years since 1950, outdoor WBGT was "
                 f"{abs(o['observed_agri_employment']):.2f} °C below the model's neutral year (90% interval "
                 f"{abs(o['observed_agri_employment_p95']):.2f} to {abs(o['observed_agri_employment_p05']):.2f} °C) "
                 f"and the model gives {abs(o['effect_agri_employment']):.2f} °C, so the gain is supported on average, "
                 f"but the three most recent onsets (1997, 2015, 2023) cooled less than the model "
                 f"(scripts/helpers/analysis/onset_check.py).")

    def tot(s, row):
        return (f"{row.loc[s, 'total_loss_pct_of_annual']:.2f}% ({row.loc[s, 'p05']:.2f} to {row.loc[s, 'p95']:.2f}), "
                f"stress path {row.loc[s, 'stress_total_pct_of_annual']:.2f}%")

    return f"""# El Niño labour-productivity shocks for DEFINE-PH, by sector

Built by `scripts/deliver_labour_shocks.py` (labour note in methodology v5, Sections 9 to 12). Hourly WBGT, shifted
by the El Niño effect of the WBGT EOF-CCA (RONI only), through the Hothaps capacity functions, aggregated to
regions, sectors and quarters. All shocks are national, quarterly, against the neutral path (RONI = 0), under
today's climate. Same paths and quarters as the agricultural delivery (`food_shocks_define_ph.csv`).

## Files
- `labour_shocks_define_ph.csv`: one row per sector, path and quarter.
  - `S`: the share of labour productivity lost in the quarter, 1 − capacity(El Niño) / capacity(neutral)
    (positive = loss, negative = gain). DEFINE-PH applies it as λ = λ_N (1 − S) (equations of November 2026,
    Eqs. 39 and 40), in its own quarter only, so no adjustment for persistence (Eq. 13a) is needed.
  - `S_p05`, `S_p95`: 90% range of the {nd} paired draws: each draw has the weather of one historical year and
    its own refit of the WBGT models on a bootstrap resample of the years (the draws of the electricity channel).
  - `S_stress`: the stress path (below).
  - `S_lower`: the lower bound, zero (below).
  - `step`: quarters since the start of the path; `in_path`: quarter inside the El Niño path.
- `labour_shocks_episode_totals.csv`: total loss over the delivered quarters, % of one year's labour
  productivity (Σ S / 4), with the 90% range of the draws, the stress path's total and the historical years of the
  draws that make up the stress path.

## Sectors
The three sectors of DEFINE-PH: `agriculture` (outdoor, heavy work), `electricity` (indoor, moderate) and `other`
(construction, outdoor heavy; industry, indoor moderate; services by group with the outdoor and air-conditioned
shares of Table 2a), combined with national employment shares (PSA Table 11.9, 2021).

## Upper and lower bounds
`S` is the full productivity loss. It is the upper bound on the extra labour cost: in DEFINE-PH heat raises the
labour input, and so the wage bill, of each sector (Eqs. 40 and 41). Zero (`S_lower`) is the lower bound. SOAS run
the model with both (agreed 1 and 2 December 2026).
- **Agriculture.** The lower bound assumes that the heat effect on farm work is already in the agricultural
  production shock, so that passing it again would count it twice; the upper bound adds the cost of working
  longer hours or hiring help to keep production up, which the production shock does not include.
- **Electricity and other sectors.** Zero is the case where the hours lost to heat are not paid for, the full
  shock the case where they all are.

## Stress path
For each sector and path, `S_stress` is the mean quarterly path of the draws whose total loss over the delivered
quarters lies between the {STRESS[0]}th and {STRESS[1]}th percentiles of the totals ({ns} of the {nd} draws). It is
one consistent path: combining the upper ends of the quarterly ranges (`S_p95`) into one path would overstate the
stress, since all quarters are unlikely to be at the upper end at the same time. The total is the signed sum, so
gains offset losses.

## Paths
The El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed under today's conditions, a unit path (RONI +1 for
four quarters from Q3) and the **C3S forecast of November 2026**, which starts at the El Niño onset (2026Q2), with
the 2025–26 La Niña left out of the path and of the lags, as in the agricultural delivery. Each path continues
for the quarters after the El Niño, through the six-month lag of the WBGT model.

## Results in brief
- C3S forecast: agriculture {tot('agriculture', f)}; electricity {tot('electricity', f)}; other
  {tot('other', f)} (total over 2026Q2–2028Q2, % of a year).
- 1997–98: agriculture {tot('agriculture', e97)}; other {tot('other', e97)}.

## Caveats
- **Gains in the onset quarter.** The forecast gives a gain in 2026Q3 (agriculture {pct(-q3.loc['agriculture', 'S'])},
  other {pct(-q3.loc['other', 'S'])}): in July–September of an onset year the model cools WBGT while the RONI rises.{onset}
- **Services assumptions.** The outdoor and air-conditioned shares of the services groups (Table 2a) are documented
  assumptions; `outputs/labour/shocks_quarterly.csv` has the sensitivity cases (outdoor shares, air conditioning,
  area weights).
- **The forecast is above the record.** The forecast RONI peak is above anything in the data; the WBGT model is
  linear in RONI and extrapolates. The shocks use the median C3S path only.
- **The stress path rests on few draws** ({ns} of {nd}); it is a guide to the shape of a stress path, not a
  precise percentile.
"""


def main():
    cfg = C.load(None)
    rows, tots = [], []
    for p in PATHS:
        r, t = one_path(cfg, *p)
        rows += r
        tots += t
    D, T = pd.DataFrame(rows), pd.DataFrame(tots)
    out = C.path(cfg, "outputs_dir") / "delivery"
    out.mkdir(parents=True, exist_ok=True)
    D.round(6).to_csv(out / "labour_shocks_define_ph.csv", index=False)
    T.round(3).to_csv(out / "labour_shocks_episode_totals.csv", index=False)
    (out / "README_labour_shocks.md").write_text(readme(cfg, D, T))
    pd.set_option("display.width", 200)
    print(T[["sector", "path", "total_loss_pct_of_annual", "p05", "p95", "stress_total_pct_of_annual",
             "stress_draws", "stress_block_years"]].round(2).to_string(index=False))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
