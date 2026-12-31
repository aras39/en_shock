"""E2: daily grid panel for the electricity price equation (methodology v5, electricity note, Sections 4.1-4.2),
built with src/electricity/panel.py. On the public IEMOP months (21 Aug 2026 - latest final prices) this is a
PIPELINE TEST: about 100 days and one reserve-margin value per grid, too few to estimate Eq. (5). The BSP
history (Dec 2013-) goes through the same functions once read into the interval table.

Inputs: public IEMOP files (~/data_tmp/electricity/raw/iemop, scripts/download_iemop.py; listed in
data/electricity/raw_manifest.csv); CDD: Van's observed_daily_3grids.csv (dev_Van 0228614, 1950-2025) and ours
for 2026 (data/processed/electricity_observed_daily_3grids_2026.csv); data/electricity/ (DOE capacity and peak,
Pink Sheet, PHP/USD, holidays, WESM caps).

Checks
1. Coverage: every grid-day has its 288 five-minute prices; intervals without demand.
2. Weighting: the daily price from hourly prices (v5 Eq. 4) equals the demand-weighted mean over all intervals;
   difference from the simple mean of the intervals (diagnostic).
3. Completeness: no missing CDD, reserve margin, fuel price or caps.
4. Censoring evidence: grid-days with intervals at or above the offer cap, at the SPC, and days on which the
   trigger proxy (72-hour mean of the system LWAP above the CPT) fires.

Run:  python scripts/build_electricity_panel.py [--iemop ~/data_tmp/electricity/raw/iemop]
Writes data/processed/electricity_panel_daily.csv, outputs/tables/electricity_panel_check.csv,
outputs/electricity_panel_check.md, outputs/figures/electricity_panel_daily.png
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from electricity.cdd import BASES, GRIDS  # noqa: E402
from electricity.panel import build_panel, daily_prices, load_cdd, read_iemop_public  # noqa: E402

VAN_OBS = ROOT / "data/reference/van/0228614/electricity/observed_daily_3grids.csv"
OURS_2026 = ROOT / "data/processed/electricity_observed_daily_3grids_2026.csv"
PROC, TAB, FIG, OUT = (ROOT / "data/processed", ROOT / "outputs/tables", ROOT / "outputs/figures", ROOT / "outputs")
INK, MUTED, GRIDC = "#0b0b0b", "#52514e", "#d9d8d4"
COLORS = {"Luzon": "#2a78d6", "Visayas": "#eb6834", "Mindanao": "#3a9a5b"}

rows = []


def add(check, ok, detail):
    rows.append({"check": check, "ok": bool(ok), "detail": detail})
    print(f"[{'ok ' if ok else 'BAD'}] {check}: {detail}")


def checks(iv, p):
    # 1. coverage
    n = p.n_intervals
    nodem = int(iv.demand_mw.isna().sum())
    fd = p[p.n_demand_filled > 0]
    add("1 coverage", (p.groupby("grid").size().nunique() == 1) and n.min() == 288,
        f"{p.date.nunique()} days ({p.date.min():%Y-%m-%d} to {p.date.max():%Y-%m-%d}) x {p.grid.nunique()} grids; "
        f"intervals per grid-day used {n.min()}-{n.max()} (288 = full day); {nodem} price intervals without demand "
        f"in the source, all filled by interpolation ({int(p.n_demand_filled.sum())} grid-intervals on "
        f"{fd.date.nunique()} days: " + ", ".join(f"{d:%Y-%m-%d} {k}" for d, k in
                                                 fd.groupby('date').n_demand_filled.max().items()) + " per grid)")
    # 2. weighting
    v = iv.dropna(subset=["price", "demand_mw"]).copy()
    v["date"] = v.interval_start.dt.normalize()
    v["pq"] = v.price * v.demand_mw
    g = v.groupby(["grid", "date"])
    direct = (g.pq.sum() / g.demand_mw.sum() / 1000).rename("direct")
    simple = (g.price.mean() / 1000).rename("simple")
    m = p.set_index(["grid", "date"]).join(direct).join(simple)
    err = float((m.price - m.direct)[m.n_demand_filled == 0].abs().max())  # filled days differ by construction
    rel = (m.price / m.simple - 1).groupby("grid").median() * 100
    add("2 daily price: hourly weighting = direct weighting", err < 1e-9,
        f"max |difference| {err:.1e} PHP/kWh; demand-weighted vs simple mean, median by grid: "
        + ", ".join(f"{k} {rel[k]:+.1f}%" for k in GRIDS))
    # 3. completeness
    cols = [f"CDD{b}" for b in BASES] + ["TMEAN", "rm", "crude_php_bbl", "coal_php_t", "offer_cap", "spc"]
    miss = p[cols].isna().sum()
    miss = miss[miss > 0]
    cy = p.groupby("year").capacity_year.max()
    add("3 no missing CDD, reserve margin, fuel or caps", miss.empty,
        ("none missing" if miss.empty else "missing: " + ", ".join(f"{k} {v}" for k, v in miss.items()))
        + "; capacity year used: " + ", ".join(f"{y} -> {c}" for y, c in cy.items())
        + "; reserve margin " + ", ".join(f"{g} {p[p.grid == g].rm.iloc[-1]:.3f}" for g in GRIDS))
    # 4. censoring evidence
    oc = [f"{g} {(x.n_at_offer_cap > 0).sum()} days ({x.n_at_offer_cap.sum():,} intervals)"
          for g, x in p.groupby("grid")]
    sp = p.groupby("grid").n_at_spc.apply(lambda x: f"{(x > 0).sum()}")
    trig = sorted(p.loc[p.spc_trigger_proxy, "date"].dt.strftime("%Y-%m-%d").unique())
    add("4 censoring evidence (not yet a rule)", True,
        "grid-days with intervals at or above the offer cap: " + "; ".join(oc)
        + "; grid-days with intervals at the SPC (regional price 1.5-2.6% above the cap, losses): " + ", ".join(f"{g} {sp[g]}" for g in GRIDS)
        + f"; trigger proxy fires on {len(trig)} days: {', '.join(trig) if trig else 'none'}")


def report(chk, p):
    s = ["# E2: daily grid panel, public IEMOP months (pipeline test)", "",
         "A check, not a result. Script: `scripts/build_electricity_panel.py`; functions in "
         "`src/electricity/panel.py`. Output: `data/processed/electricity_panel_daily.csv`.", "",
         f"{int(chk.ok.sum())} of {len(chk)} checks pass.", "", "| check | ok | detail |", "|---|---|---|"]
    s += [f"| {r.check} | {'yes' if r.ok else '**NO**'} | {r.detail} |" for r in chk.itertuples()]
    mo = p.assign(m=p.date.dt.strftime("%Y-%m")).groupby(["m", "grid"]).agg(
        price=("price", "mean"), demand=("demand_mwh", "mean"), cdd24=("CDD24", "mean"),
        oc=("n_at_offer_cap", "sum"), days=("date", "size")).reset_index()
    s += ["", "## Monthly means (diagnostic)", "",
          "Mean of the daily demand-weighted price (PHP/kWh), daily demand (GWh), daily CDD24, and intervals at or "
          "above the offer cap. August starts on the 21st.", "",
          "| month | grid | days | price | demand | CDD24 | intervals at offer cap |", "|---|---|---|---|---|---|---|"]
    s += [f"| {r.m} | {r.grid} | {r.days} | {r.price:.2f} | {r.demand / 1000:.1f} | {r.cdd24:.2f} | {r.oc:,} |"
          for r in mo.itertuples()]
    (OUT / "electricity_panel_check.md").write_text("\n".join(s) + "\n")


def figure(p):
    fig, axes = plt.subplots(3, 1, figsize=(8, 6.5), sharex=True)
    for ax, g in zip(axes, GRIDS):
        x = p[p.grid == g]
        ax.plot(x.date, x.price, color=COLORS[g], lw=1.4)
        ax.set_ylabel("PHP/kWh", fontsize=8, color=MUTED)
        a2 = ax.twinx()
        a2.plot(x.date, x.CDD24, color=MUTED, lw=.9, ls="--")
        a2.set_ylabel("CDD24", fontsize=8, color=MUTED)
        ax.set_title(f"{g}: daily price (solid) and CDD24 (dashed)", loc="left", fontsize=9, color=INK)
        for a in (ax, a2):
            a.tick_params(labelsize=8, colors=MUTED)
            a.spines["top"].set_visible(False)
        ax.grid(axis="y", color=GRIDC, lw=.5)
    fig.suptitle("Public IEMOP months, demand-weighted daily price (pipeline test, not a result)", fontsize=9,
                 color=INK)
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "electricity_panel_daily.png", dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iemop", default=str(Path.home() / "data_tmp/electricity/raw/iemop"))
    a = ap.parse_args()
    iv, system = read_iemop_public(a.iemop)
    days = iv.groupby(iv.interval_start.dt.normalize()).price.count()
    iv = iv[iv.interval_start.dt.normalize().isin(days.index[days > 0])]
    d = daily_prices(iv, system)
    p = build_panel(d, load_cdd(VAN_OBS, OURS_2026))
    checks(iv, p)
    PROC.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    p.round({c: 6 for c in p.select_dtypes("number").columns}).to_csv(PROC / "electricity_panel_daily.csv", index=False, date_format="%Y-%m-%d")
    chk = pd.DataFrame(rows)
    chk.to_csv(TAB / "electricity_panel_check.csv", index=False)
    report(chk, p)
    figure(p)
    print(f"\n{int(chk.ok.sum())} of {len(chk)} checks pass; {len(p):,} grid-days, {p.shape[1]} columns")


if __name__ == "__main__":
    main()
