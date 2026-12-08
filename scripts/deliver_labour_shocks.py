#!/usr/bin/env python3
"""Labour-productivity shocks for DEFINE-PH, in the format of the agricultural delivery (scripts/deliver_food_shocks.py
on the branch ginevra-agriculture): one row per sector, path and quarter, on the same paths and quarters.

Inputs: the shocks of step 06, RONI only (the DMI does not improve the out-of-sample WBGT predictions;
scripts/helpers/analysis/labour_dmi_test.py):
  C3S forecast   outputs/labour/
  past episodes  outputs/shared/scenarios/<name>/roni/labour/
each with shocks_quarterly.csv (central estimate: shock_mean, case central), shocks_quarterly_boot.csv (the 90 % range
of the paired weather + parameter draws) and shocks_by_draw_quarterly_boot.csv (the same draws one by one).
For the C3S forecast, the range and the stress path come instead from outputs/labour/shocks_by_draw_quarterly_members.csv.gz
(scripts/helpers/labour_members.py; Alper, 8 Dec 2026): every C3S member's path with every paired draw, 100 x 73 draws,
so that they include the spread of the forecast. The central estimate stays the mean of the median path's weather draws.

Sectors: the three of DEFINE-PH: agriculture, electricity and other (construction, industry and services).

Bounds (labour note, Sections 9 and 9.1; Alper, 1, 2 and 8 Dec 2026): S, the full productivity loss, is the upper
bound on the extra labour cost. The lower bound (S_lower) is zero for agriculture, where the heat effect on farm work
may already be in the production shock (the upper bound adds the cost of working longer or hiring help), and S_p05,
the lower end of the 90 % range, for electricity and other, where the heat effect on workers enters DEFINE-PH only
through this shock. SOAS run both bounds.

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
import textwrap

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
MEMBERS = "shocks_by_draw_quarterly_members.csv.gz"   # the C3S members x paired draws (scripts/helpers/labour_members.py)
# Quarters set to zero in the delivery (Alper, 8 Dec 2026): the model's WBGT cooling in the months of the onset gives a gain
# that the recent onsets (1997, 2015, 2023) and the observed July-September 2026 do not support
# (scripts/helpers/analysis/onset_check.py, jas2026_check.py). Every draw is set to zero in these quarters, so the central
# shock, the range and the stress path all leave them out; shocks_quarterly.csv keeps the model's values.
ZERO = {"C3S forecast (Nov 2026)": ("2026Q2", "2026Q3")}
ZERO_NOTE = "; set to zero: the model's onset-year cooling is not supported (Alper, 8 Dec 2026)"


def folder(cfg, sub):
    return C.out(cfg, "labour", "x").parent if sub is None else C.out(cfg, "shared", "x").parent / sub


def one_path(cfg, name, sub, first, n, n_in):
    d = folder(cfg, sub)
    grid = [str(p) for p in pd.period_range(pd.Period(first, "Q"), periods=n, freq="Q")]
    qs = pd.read_csv(d / "shocks_quarterly.csv")
    qb = pd.read_csv(d / "shocks_quarterly_boot.csv")
    bd = pd.read_csv(d / "shocks_by_draw_quarterly_boot.csv")
    qs, qb = qs[qs["case"] == "central"], qb[qb["case"] == "central"]
    mp = d / MEMBERS if sub is None else None
    members = mp is not None and mp.exists()
    if members:                                    # the C3S forecast: members x paired draws
        bm = pd.read_csv(mp)
        bm["draw"] = bm["member"] + " | " + bm["draw"].astype(str)
        draws = bm
    else:
        draws = bd
    outside = qs[~qs["quarter"].isin(grid) & qs["sector"].isin(SECTORS)]["shock_mean"].abs().max()
    if outside > TOL:
        raise SystemExit(f"{name}: a shock of {outside:.2e} lies outside the delivered quarters {grid[0]}-{grid[-1]}")
    rows, tots = [], []
    for s in SECTORS:
        c = qs[qs["sector"] == s].set_index("quarter").reindex(grid)
        z = [q for q in ZERO.get(name, ()) if q in grid]
        model_total = 100 * c["shock_mean"].fillna(0).sum() / 4
        c.loc[z, "shock_mean"] = 0.0
        ds = draws[draws["sector"] == s].copy()
        ds.loc[ds["quarter"].isin(z), "shock"] = 0.0
        if members:                                # quarterly 5th and 95th percentiles of the member draws
            Sq = ds.pivot_table(index="draw", columns="quarter", values="shock").reindex(columns=grid).fillna(0.0)
            b = pd.DataFrame({"shock_q05": np.percentile(Sq, 5, axis=0), "shock_q95": np.percentile(Sq, 95, axis=0)},
                             index=grid)
        else:
            b = qb[qb["sector"] == s].set_index("quarter").reindex(grid)
            b.loc[z, ["shock_q05", "shock_q95"]] = 0.0
        path, keep, total = L.stress_path(ds, grid, *STRESS)
        kept = ds[ds["draw"].isin(keep)].groupby("draw")[["block_year"] + (["member"] if members else [])].first()
        years = sorted(set(kept["block_year"].astype(int)))
        detail = " ".join(map(str, years)) if len(years) <= 12 else f"{len(years)} block years"
        if members:
            detail += f"; {kept['member'].nunique()} members"
        lower = (lambda q: 0.0) if s == "agriculture" else (lambda q: b.loc[q, "shock_q05"])
        for k, q in enumerate(grid):
            rows.append(dict(sector=s, path=name, scenario_q=q, q=int(q[-1]), step=k, in_path=k < n_in,
                             S=c.loc[q, "shock_mean"], S_p05=b.loc[q, "shock_q05"], S_p95=b.loc[q, "shock_q95"],
                             S_stress=path[q], S_lower=lower(q), status=STATUS + (ZERO_NOTE if q in z else "")))
        p05 = 100 * np.percentile(total, 5) / 4
        tots.append(dict(sector=s, path=name,
                         total_loss_pct_of_annual=100 * c["shock_mean"].fillna(0).sum() / 4,
                         total_before_zeroing=model_total, zeroed_quarters=" ".join(z),
                         p05=p05, p95=100 * np.percentile(total, 95) / 4,
                         stress_total_pct_of_annual=100 * path.sum() / 4,
                         lower_bound=0.0 if s == "agriculture" else p05,
                         stress_draws=len(keep), stress_block_years=detail,
                         n_draws=int(ds["draw"].nunique()),
                         draws="C3S members x weather + parameter" if members else "weather + parameter",
                         status=STATUS))
    return rows, tots


def pct(x):
    return f"{100 * x:.1f}%"


def readme(cfg, D, T) -> str:
    f = T[T["path"] == "C3S forecast (Nov 2026)"].set_index("sector")
    e97 = T[T["path"] == "1997-98"].set_index("sector")
    raw = pd.read_csv(folder(cfg, None) / "shocks_quarterly.csv")
    raw = raw[raw["case"] == "central"].set_index(["sector", "quarter"])["shock_mean"]
    zq = ZERO.get("C3S forecast (Nov 2026)", ())

    def gains(s):
        return " and ".join(f"{pct(-raw[(s, q)])} in {q}" for q in zq)
    fc = T["path"] == "C3S forecast (Nov 2026)"
    nd = int(T.loc[~fc, "n_draws"].iloc[0])
    ns = int(T.loc[~fc, "stress_draws"].median())
    ndm = int(T.loc[fc, "n_draws"].iloc[0])
    nsm = int(T.loc[fc, "stress_draws"].median())
    nmem = ndm // nd
    ew = C.out(cfg, "analysis", "wbgt_episodes", "peak_mam.csv")
    valid = ""
    if ew.exists():
        e = pd.read_csv(ew)
        e = e[e["var"] == "WBGTSUN_P50"]
        qs_ = pd.read_csv(ew.parent / "quarters_strong.csv")
        qs_ = qs_[qs_["var"] == "WBGTSUN_P50"]
        valid = (f" With each of the {len(e)} El Niño episodes since 1950 left out of the fit in turn, the outdoor median "
                 f"WBGT of March–May after the onset is predicted with a mean absolute error of "
                 f"{e['err_agri_employment'].abs().mean():.2f} °C, about the spread of the observed anomalies "
                 f"({e['obs_agri_employment'].std():.2f} °C): the model captures the average El Niño effect, not the "
                 f"WBGT of a particular episode. Over the quarters of 1997–98, 2015–16 and 2023–24 it predicts "
                 f"{qs_['pred_agri_employment'].mean():.2f} °C against {qs_['obs_agri_employment'].mean():.2f} °C "
                 f"observed, so it underpredicts the warming of the strong episodes "
                 f"(`outputs/shared/analysis/wbgt_episodes/`, `scripts/helpers/analysis/wbgt_episodes.py`).")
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
    jc = C.out(cfg, "analysis", "jas2026", "shock_2026q3.csv")
    if jc.exists():
        j = pd.read_csv(jc).set_index("sector")
        onset += (f" July–September 2026 is now observed and was warmer than the model's neutral year: the observed "
                  f"hours give a loss in 2026Q3 (agriculture {pct(j.loc['agriculture', 'realised'])}, other "
                  f"{pct(j.loc['other', 'realised'])}) where the forecast path gives a gain; for agriculture the "
                  f"difference is larger than the model's error in all but one year since 1951 "
                  f"(`scripts/helpers/analysis/jas2026_check.py`).")

    es = pd.read_csv(C.out(cfg, "labour", "employment_shares.csv"))
    emp_year = int(es.loc[es["case"] == "central", "year"].iloc[0])
    name, _, first, n, _ = next(p for p in PATHS if p[1] is None)
    grid = [str(p) for p in pd.period_range(pd.Period(first, "Q"), periods=n, freq="Q")]
    fq = pd.read_csv(folder(cfg, None) / "shocks_quarterly.csv")
    fq = fq[fq["quarter"].isin(grid)]

    def case_total(case, s):
        return 100 * fq.loc[(fq["case"] == case) & (fq["sector"] == s), "shock_mean"].sum() / 4

    data21 = ""
    if (fq["case"] == "data_2021").any():
        data21 = ("**Employment year.** With the 2021 employment weights and occupation mix in place of "
                  f"{emp_year} (case `data_2021` in `outputs/labour/shocks_quarterly.csv`), the forecast totals are "
                  + "; ".join(f"{s} {case_total('data_2021', s):.2f}% (central {case_total('central', s):.2f}%)"
                              for s in SECTORS) + ".")
        data21 = "\n- " + textwrap.fill(data21, 115, subsequent_indent="  ")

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
    (positive = loss, negative = gain). DEFINE-PH applies it as λ = λ_N (1 − S) (Eqs. D101, D162 and D218 of
    the methodology v5, Table 1), in its own quarter only, so no adjustment for persistence (Eq. 13a) is needed.
  - `S_p05`, `S_p95`: 90% range of the {nd} paired draws: each draw has the weather of one historical year and
    its own refit of the WBGT models on a bootstrap resample of the years (the draws of the electricity channel).
    For the C3S forecast, each of these draws is run with each of the {nmem} C3S members' paths ({ndm} draws), so
    that the range includes the spread of the forecast.
  - `S_stress`: the stress path (below).
  - `S_lower`: the lower bound: zero for agriculture, `S_p05` for electricity and other (below).
  - `step`: quarters since the start of the path; `in_path`: quarter inside the El Niño path.
- `labour_shocks_episode_totals.csv`: total loss over the delivered quarters, % of one year's labour
  productivity (Σ S / 4), with the 90% range of the draws, the stress path's total, the lower bound's total, the
  draws used (`draws`, `n_draws`) and the historical years (and, for the forecast, the number of members) of the
  draws that make up the stress path; `total_before_zeroing` and `zeroed_quarters` give the model's total and the
  quarters set to zero (below).

## Sectors
The three sectors of DEFINE-PH: `agriculture` (outdoor, heavy work), `electricity` (indoor, moderate) and `other`
(construction, outdoor heavy; industry, indoor moderate; services by group with the outdoor and air-conditioned
shares of Table 2a), combined with national employment shares. Employment is for {emp_year}: regional employment by
industry from the PSA Statistical Yearbook 2025, Table 11.8; the occupation mix behind Table 2a is the 2021
industry × occupation table (PSA Statistical Yearbook 2022, Table 11.8, the latest published) raked to the {emp_year}
employment by industry and by occupation (Yearbook 2025, Tables 11.8 and 11.9).

## Upper and lower bounds
`S` is the full productivity loss. It is the upper bound on the extra labour cost: in DEFINE-PH heat raises the
labour input, and so the wage bill, of each sector (Eqs. D101, D162 and D218). The Hothaps functions do not allow
for adaptation, such as moving work to cooler hours or taking longer breaks, which is one reason the full shock is
an upper end. SOAS run the model with both bounds (agreed 1, 2 and 8 December 2026).
- **Agriculture.** The lower bound (`S_lower`) is zero: it assumes that the heat effect on farm work is already in
  the agricultural production shock, so that passing it again would count it twice; the upper bound adds the cost
  of working longer hours or hiring help to keep production up, which the production shock does not include.
- **Electricity and other.** The heat effect on workers enters DEFINE-PH only through this shock, so a zero lower
  bound would leave it out altogether. The lower bound (`S_lower`) is the lower end of the 90% range, `S_p05`.

## Stress path
For each sector and path, `S_stress` is the mean quarterly path of the draws whose total loss over the delivered
quarters lies between the {STRESS[0]}th and {STRESS[1]}th percentiles of the totals ({ns} of the {nd} draws for the
past episodes and the unit path, {nsm} of the {ndm} member draws for the C3S forecast). It is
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
  {tot('other', f)} (total over 2026Q2–2028Q2, % of a year, with {' and '.join(zq)} set to zero).
- 1997–98: agriculture {tot('agriculture', e97)}; other {tot('other', e97)}.

## Caveats
- **Gains in the onset quarters, set to zero.** The model gives a gain in {' and '.join(zq)} (agriculture
  {gains('agriculture')}; other {gains('other')}): in the months of an onset the model cools WBGT while the RONI
  rises.{onset} In the delivered forecast these quarters are therefore set to zero in every draw (`S`, the range and
  the stress path; Alper, 8 Dec 2026) until it is tested whether the onset response has changed in recent episodes;
  `outputs/labour/shocks_quarterly.csv` keeps the model's values. Without the gains the forecast totals are
  agriculture {f.loc['agriculture', 'total_loss_pct_of_annual']:.2f}% (model {f.loc['agriculture', 'total_before_zeroing']:.2f}%),
  electricity {f.loc['electricity', 'total_loss_pct_of_annual']:.2f}% ({f.loc['electricity', 'total_before_zeroing']:.2f}%) and
  other {f.loc['other', 'total_loss_pct_of_annual']:.2f}% ({f.loc['other', 'total_before_zeroing']:.2f}%).
- **Services assumptions.** The outdoor and air-conditioned shares of the services groups (Table 2a) are documented
  assumptions; `outputs/labour/shocks_quarterly.csv` has the sensitivity cases (outdoor shares, air conditioning,
  area weights).{data21}
- **The forecast is above the record.** The forecast RONI peak is above anything in the data; the WBGT model is
  linear in RONI and extrapolates. `S` is the mean of the weather draws on the median C3S path; the range and the
  stress path of the forecast include the spread of the {nmem} members.
- **Episodes.** The model is fitted on all El Niño episodes and gives their average effect.{valid}
- **The stress path of the past episodes rests on few draws** ({ns} of {nd}); it is a guide to the shape of a
  stress path, not a precise percentile. The forecast's rests on {nsm}.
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
