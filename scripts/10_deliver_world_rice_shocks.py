#!/usr/bin/env python3
"""World rice price shocks for DEFINE-PH, without and with an export ban, in the format of the agricultural and
labour deliveries (scripts/deliver_food_shocks.py on ginevra-agriculture, scripts/09_deliver_labour_shocks.py): one row
per case, path and quarter, on the same paths and quarters, with the value columns of the labour delivery
(S, S_p05, S_p95, S_stress) and the case (no ban, ban) in place of the sector.

Input: the shocks of step 08 (price note, Section 2.3; scripts/helpers/prices_shocks_rice.py), ban variable "any":
  outputs/prices/world_rice/shocks.csv            central shock S and export ban scenario S_ban, with their ranges
  outputs/prices/world_rice/shocks_bootstrap.csv  the same for each of the 1,000 moving-block bootstrap draws
and, for the README, checks.csv (ban coefficient, ban effect by exporter) and ban_risk/ban_table.csv.

Cases (Alper, 3 Dec 2026):
  no ban  S = 0: the RONI coefficient is not significant and its sign depends on the timing, so it is set to zero
  ban     S_ban = (1 + S) exp(lambda_b b^S_q) - 1 = exp(lambda_b b^S_q) - 1: only the ban coefficient enters. A
          separate stress scenario that can be combined with the El Nino scenario, not an effect of El Nino (bans
          are no more frequent in El Nino quarters). The ban lasts for the path quarters with RONI >= 0.5; for
          a forecast, from the first quarter after the forecast issue.

Stress path, as for labour (Alper, 4 Dec 2026): for each path, the mean quarterly path of the draws whose total over
the delivered quarters lies between the 92.5th and 97.5th percentiles of the totals. Every ban quarter of a draw has
the same lambda_b, so it is close to the 95th percentile of the range.

The pass-through to domestic rice prices is not part of this delivery.

Paths and quarters: delivery: in config.yaml, as for the labour delivery.

Run:  python scripts/10_deliver_world_rice_shocks.py      (after python scripts/08_prices.py, ban risk included)
Writes outputs/delivery/world_rice_shocks_define_ph.csv (path x quarter),
outputs/delivery/world_rice_shocks_episode_totals.csv and outputs/delivery/README_world_rice_shocks.md.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from prices import world_rice as W  # noqa: E402
from stage1 import config as SC  # noqa: E402
from stage1 import delivery as DL  # noqa: E402

WR = W.OUTPUTS / "prices" / "world_rice"       # set again from --config in main()
OUT = W.OUTPUTS / "delivery"

# The paths and quarters of the agricultural delivery are delivery.paths in config.yaml (as for the labour delivery);
# a path's name in shocks.csv is its label, and the C3S forecast is found by its prefix.
BASE = "Thai 5% export price, MUV-deflated, Eq. 1 1960Q1-2025Q4"
NOTE = "price note in methodology v5, updated December 2026"
STATUS = {"no ban": f"{BASE}; RONI coefficient set to zero, S = 0 ({NOTE})",
          "ban": f"{BASE}; export ban in the path quarters with RONI >= 0.5 (for a forecast, from the quarter after its issue), exp(lambda_b) - 1 ({NOTE})"}
CASES = ("no ban", "ban")
STRESS = (92.5, 97.5)
TOL = 1e-9                      # a shock outside the delivered quarters must be zero


def source_name(names, src):
    if src is not None:
        return src
    c3s = [n for n in names if n.startswith("C3S forecast")]
    if len(c3s) != 1:
        raise SystemExit(f"no single C3S forecast path in shocks.csv: {c3s}")
    return c3s[0]


def one_path(S, B, name, src, first, n, n_in, ban_from=None):
    src = source_name(S["path"].unique(), src)
    grid = [str(p) for p in pd.period_range(pd.Period(first, "Q"), periods=n, freq="Q")]
    s = S[S["path"] == src]
    b = B[B["path"] == src]
    outside = s[~s["scenario_q"].isin(grid)][["S", "S_ban"]].abs().to_numpy().max(initial=0.0)
    if outside > TOL:
        raise SystemExit(f"{name}: a shock of {outside:.2e} lies outside the delivered quarters {grid[0]}-{grid[-1]}")
    s = s.set_index("scenario_q").reindex(grid)
    if s["S"].isna().any():
        raise SystemExit(f"{name}: shocks.csv does not cover {grid[0]}-{grid[-1]}")
    draws = b[b["scenario_q"].isin(grid)].pivot(index="rep", columns="scenario_q", values="S_ban")[grid].fillna(0.0)
    if ban_from:                # a forecast: no ban in quarters already past or under way at the forecast issue
        past = [q for q in grid if pd.Period(q, "Q") < pd.Period(ban_from, "Q")]
        s = s.copy()
        s.loc[past, ["S_ban", "S_ban_p05", "S_ban_p95"]] = 0.0
        s.loc[past, "ban_quarter"] = False
        draws[past] = 0.0
    tot = draws.sum(axis=1)
    lo, hi = np.percentile(tot, STRESS)
    keep = tot[(tot >= lo) & (tot <= hi)].index
    stress = draws.loc[keep].mean()
    ban = s["ban_quarter"].astype(bool)
    bq = [q for q in grid if ban[q]]
    rows, tots = [], []
    for case in CASES:
        b_on = case == "ban"
        for k, q in enumerate(grid):
            r = s.loc[q]
            on = b_on and bool(ban[q])
            rows.append(dict(case=case, path=name, scenario_q=q, q=int(q[-1]), step=k, in_path=k < n_in,
                             roni_path=round(float(r["roni_path"]), 3), ban=on,
                             S=float(r["S_ban"]) if b_on else float(r["S"]),
                             S_p05=float(r["S_ban_p05"]) if b_on else float(r["S_p05"]),
                             S_p95=float(r["S_ban_p95"]) if b_on else float(r["S_p95"]),
                             S_stress=float(stress[q]) if b_on else 0.0, status=STATUS[case]))
        one = s.loc[bq[0]] if (b_on and bq) else None
        tots.append(dict(case=case, path=name,
                         total_pct_of_annual=100 * (s["S_ban"] if b_on else s["S"]).sum() / 4,
                         p05=100 * np.percentile(tot, 5) / 4 if b_on else 0.0,
                         p95=100 * np.percentile(tot, 95) / 4 if b_on else 0.0,
                         stress_total_pct_of_annual=100 * stress.sum() / 4 if b_on else 0.0,
                         ban_quarters=len(bq) if b_on else 0,
                         first_ban_quarter=bq[0] if (b_on and bq) else "",
                         last_ban_quarter=bq[-1] if (b_on and bq) else "",
                         S_per_ban_quarter_pct=100 * one["S_ban"] if one is not None else 0.0,
                         S_per_ban_quarter_p05=100 * one["S_ban_p05"] if one is not None else 0.0,
                         S_per_ban_quarter_p95=100 * one["S_ban_p95"] if one is not None else 0.0,
                         stress_draws=len(keep) if b_on else 0, n_draws=int(draws.shape[0]),
                         status=STATUS[case]))
    for c in ("S", "S_p05", "S_p95"):
        if s[c].abs().max() > TOL:
            raise SystemExit(f"{name}: the no-ban case is not zero ({c}); the central shock is S = 0")
    return rows, tots


def india_spells():
    """Lengths in quarters of India's ban spells in the main ban variable (consecutive ban quarters merged)."""
    q = pd.period_range("1960Q1", "2025Q4", freq="Q")
    iv = W.ban_intervals("main")
    on = pd.Series(False, index=q)
    for _, x in iv[iv["country"] == "india"].iterrows():
        e = x["end_date"] if pd.notna(x["end_date"]) else x["start_date"]
        on[(q.start_time <= e) & (q.end_time >= x["start_date"])] = True
    spells, run, start = [], 0, None
    for p, v in on.items():
        if v:
            start = start or p
            run += 1
        elif run:
            spells.append((start, run))
            run, start = 0, None
    if run:
        spells.append((start, run))
    return spells


def readme(D, T, fl: str, month: str) -> str:
    C = pd.read_csv(WR / "checks.csv")
    m = C.iloc[0]
    sp = C[C["check"] == "ban effect by exporter"]
    bt = pd.read_csv(WR / "ban_risk" / "ban_table.csv")
    bt = bt[(bt.get("variant", "main") == "main") & bt["sample"].str.startswith("1960") & (bt["outcome"] == "in force")]
    Tb = T[T["case"] == "ban"].set_index("path")
    f = Tb.loc[fl]
    fd = D[(D["case"] == "ban") & (D["path"] == fl)]
    pre_ban = fd[fd["in_path"] & ~fd["ban"]]
    sens = pd.read_csv(WR / "shocks.csv")
    sens = sens[sens["path"].str.startswith("C3S")]
    i = sens["S_roni_est"].abs().idxmax()
    nd = int(f["n_draws"])
    ns = int(f["stress_draws"])
    spl = " and ".join(f"{n} quarters from {p}" for p, n in india_spells())
    durations = "; ".join(f"{p}: {int(r['ban_quarters'])} quarters, {r['first_ban_quarter']}–{r['last_ban_quarter']}"
                          for p, r in Tb.iterrows())
    split, n_ban = "", None
    if len(sp):
        r = sp.iloc[0]
        n_ban = sum(int(r[f"{c}_quarters"]) for c in W.BAN_SPLIT)
        split = (f" Split by exporter, the effect comes from bans by India alone ({r['ban_india_alone_pct']:.1f}%, "
                 f"{int(r['ban_india_alone_quarters'])} quarters) and by several exporters at once "
                 f"({r['ban_multi_pct']:.1f}%, {int(r['ban_multi_quarters'])} quarters, 2007–09); short bans by "
                 f"Thailand or Viet Nam alone ({int(r['ban_other_alone_quarters'])} quarters) show none "
                 f"({r['ban_other_alone_pct']:.1f}%, p = {r['ban_other_alone_p']:.2f}). The ban case therefore "
                 f"represents a ban by India, or by several large exporters at once.")
    avg = f" It is the average effect over the {n_ban} ban quarters of 1960–2025." if n_ban else ""
    inforce = (f" A ban was in force in {bt['el_nino_rate_pct'].iloc[0]:.1f}% of El Niño quarters (RONI ≥ 0.5) and "
               f"{bt['other_rate_pct'].iloc[0]:.1f}% of the others, 1960–2025.") if len(bt) else ""
    caveat_q2 = ""
    if len(pre_ban):
        q = pre_ban.iloc[0]
        caveat_q2 = (f"\n- **The forecast's first path quarter has no ban.** {q['scenario_q']} is inside the El Niño path, "
                     f"but its RONI ({q['roni_path']:.2f}) is just below 0.5, so the ban starts in "
                     f"{f['first_ban_quarter']}. A ban from {q['scenario_q']} would add one more quarter of the same size.")
    return f"""# El Niño world rice price shock for DEFINE-PH, without and with an export ban

Built by `scripts/10_deliver_world_rice_shocks.py` (price note in methodology v5, Section 2; `src/prices/README.md`). The
real export price of Thai 5% broken rice (MUV-deflated, 1960Q1–2025Q4) regressed on the lagged RONI, with urea, oil, an
export ban indicator, quarter effects and a trend (Eq. 1). All shocks are quarterly, against the neutral path
(RONI = 0, no ban). Same paths and quarters as the agricultural and labour deliveries (`food_shocks_define_ph.csv`,
`labour_shocks_define_ph.csv`). The pass-through to domestic rice prices is not part of this delivery.

## Files
- `world_rice_shocks_define_ph.csv`: one row per case, path and quarter, with the value columns of the labour
  delivery and the case in place of the sector.
  - `case`: `no ban` or `ban` (below).
  - `S`: the relative change of the world rice price from the neutral path (positive = rise). Zero in every
    quarter of the no-ban case; exp(λ_b) − 1 in the ban quarters of the ban case and zero in the others.
  - `S_p05`, `S_p95`: 90% range over {nd} moving-block bootstrap draws (blocks of 5 years; Eq. 1, timing included,
    re-estimated in each draw).
  - `S_stress`: the stress path (below).
  - `ban`: an export ban is in force in the quarter (ban case only).
  - `roni_path`: the quarterly RONI of the path; `step`: quarters since the start of the path; `in_path`: quarter
    inside the El Niño path.
  - Values are fractions (0.219 = 21.9%). They are relative changes, so they are the same for the real and the
    nominal price.
- `world_rice_shocks_episode_totals.csv`: by case and path, the total over the delivered quarters, Σ S / 4: the
  extra cost of rice imports as % of one year's import bill at the neutral price, with import volumes unchanged and
  spread evenly over the year. With the 90% range of the draws, the stress path's total, the number of ban quarters
  and the shock in each ban quarter with its range.

## Into DEFINE-PH
The El Niño rice import price shock: it raises the food import bill (Eq. D99) and lowers the importers' margin
(Eq. D224). SOAS apply it to rice imports only, so it is not scaled by the share of rice in agricultural imports
(Eq. 2a of the price note is dropped; Alper, Nov 2026). SOAS run both cases: the no-ban case, and the ban case on its
own or together with the El Niño scenarios of the other channels.

## The two cases
- **No ban, S = 0.** A sustained one-unit rise in RONI changes the real price by {m['effect_pct_per_unit_RONI']:.1f}%
  (90% interval {m['effect_lo90']:.1f} to {m['effect_hi90']:.1f}, p = {m['B_R_p']:.2f}), and the sign depends on the
  timing of the response: the two best timings fit almost equally well and give opposite signs. The RONI coefficient
  is therefore set to zero (Alper, 3 Dec 2026): apart from export bans, El Niño has no robust effect on the world
  rice price.
- **Ban.** S = (1 + S_no ban) exp(λ_b b) − 1 = exp(λ_b) − 1 in each ban quarter, since S_no ban = 0: it depends
  only on the ban coefficient, and the insignificant RONI effect does not enter it. It is a separate stress scenario,
  not an effect of El Niño, since bans are no more frequent in El Niño quarters.{inforce} It can be combined with the
  El Niño scenario, as in 2023, when India's ban was partly a response to expected El Niño losses.

## The ban: definition, estimate and duration
- **Definition.** The ban indicator of Eq. 1 is 1 in any quarter in which India, Thailand or Viet Nam had a ban in
  force, on any day of the quarter, on exports of its main traded rice (for India, non-basmati white rice)
  (`data/prices/rice_export_bans.csv`: the IFPRI tracker from 2007, the literature before).
- **Estimate.** λ_b = {m['ban_coef']:.3f} in the main specification (Newey–West s.e. {m['ban_se']:.3f},
  p = {m['ban_p']:.3f}), so exp(λ_b) − 1 = {m['ban_pct']:.1f}% in each ban quarter: 90% bootstrap range
  {f['S_per_ban_quarter_p05']:.1f} to {f['S_per_ban_quarter_p95']:.1f}%, Newey–West 95% interval {m['ban_lo95']:.1f} to
  {m['ban_hi95']:.1f}%.{avg}{split}
- **Duration.** The ban lasts for the quarters of the path with RONI ≥ 0.5: {durations}. India's bans lasted
  {spl}. The shock is the same in every ban quarter, so a longer or shorter ban only changes the number of quarters
  in which it applies.

## Stress path
For each path, `S_stress` of the ban case is the mean quarterly path of the draws whose total over the delivered
quarters lies between the 92.5th and 97.5th percentiles of the totals ({ns} of the {nd} draws), as for labour. Each
draw has one λ_b for all its ban quarters, so here, unlike for labour, the stress path is close to the upper end of
the quarterly range (`S_p95`). The no-ban case has no stress path (zero).

## Paths
The El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed, a unit path (RONI +1 for four quarters from Q3) and
the **C3S forecast of {month}**, each continued through the quarters after the El Niño, as in the agricultural
delivery. In the forecast the quarterly RONI is the observed index where there is one (through 2026Q2), then the
median of the C3S members (Stage 1's path, `outputs/shared/path.csv`).

## Results in brief
- No ban: 0 in every path and quarter.
- Ban, C3S forecast: {f['S_per_ban_quarter_pct']:.1f}% ({f['S_per_ban_quarter_p05']:.1f} to
  {f['S_per_ban_quarter_p95']:.1f}) in each of the {int(f['ban_quarters'])} quarters {f['first_ban_quarter']}–{f['last_ban_quarter']};
  total {f['total_pct_of_annual']:.1f}% of a year's rice import bill ({f['p05']:.1f} to {f['p95']:.1f}), stress path
  {f['stress_total_pct_of_annual']:.1f}%. The same in 1997–98, 2015–16 and the unit path (4 ban quarters each);
  2023–24 has 3 ban quarters, total {Tb.loc['2023-24', 'total_pct_of_annual']:.1f}%.

## Caveats
- **The RONI effect is not robust, either way.** With the estimated coefficient the C3S forecast would give
  {100 * sens.loc[i, 'S_roni_est']:.1f}% in {sens.loc[i, 'scenario_q']} ({100 * sens.loc[i, 'S_roni_est_p05']:.1f} to
  {100 * sens.loc[i, 'S_roni_est_p95']:.1f}); this is a sensitivity only (`S_roni_est` in
  `outputs/prices/world_rice/shocks.csv`). The checks that move the timing to longer lags give positive effects, two
  of them significant at 10%, and in 1997–98 and 2015–16 the price rose while the model predicts a fall, so a small
  positive effect cannot be ruled out.
- **The ban coefficient is an average** of India's bans, the multi-exporter episode of 2007–09 and short bans with no
  effect; the split by exporter rests on few episodes.
- **The duration of a ban is an assumption** (above).{caveat_q2}
- **The forecast is above the record.** The forecast RONI peak is above anything in 1960–2025; it only sets which
  quarters have a ban.
"""


def main(argv=None):
    global WR, OUT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    a = ap.parse_args(argv)
    cfg = SC.load(a.config)
    W.configure(a.config)
    WR, OUT = W.OUTPUTS / "prices" / "world_rice", W.OUTPUTS / "delivery"
    DL.check_forecast(cfg)
    S = pd.read_csv(WR / "shocks.csv")
    B = pd.read_csv(WR / "shocks_bootstrap.csv")
    rows, tots = [], []
    for p in DL.paths(cfg):
        # Alper, 23 Dec 2026: for the forecast, the ban starts in the first quarter after the forecast issue (no
        # export ban by the main exporters by December 2026), so no ban falls in quarters already past
        bf = str(pd.Period(DL._issue(cfg), "Q") + 1) if p["key"] == "forecast" else None
        r, t = one_path(S, B, p["label"], None if p["key"] == "forecast" else p["label"], p["first"], p["quarters"],
                        p["in_path"], bf)
        rows += r
        tots += t
    D, T = pd.DataFrame(rows), pd.DataFrame(tots)
    OUT.mkdir(parents=True, exist_ok=True)
    D.round(6).to_csv(OUT / "world_rice_shocks_define_ph.csv", index=False)
    T.round(3).to_csv(OUT / "world_rice_shocks_episode_totals.csv", index=False)
    (OUT / "README_world_rice_shocks.md").write_text(readme(D, T, DL.forecast_label(cfg), DL.forecast_month(cfg)))
    pd.set_option("display.width", 200)
    print(T[["case", "path", "ban_quarters", "first_ban_quarter", "last_ban_quarter", "S_per_ban_quarter_pct",
             "total_pct_of_annual", "p05", "p95", "stress_total_pct_of_annual", "stress_draws"]].round(2)
          .to_string(index=False))
    print(f"\nwrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
