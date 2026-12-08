"""World rice price shock, price note Section 2.3: the central shock and the export ban stress scenario.

Eq. (2), for a climate-mode path against the neutral path (RONI = 0), controls at neutral values:

  S_q = exp( B^R sum_j w_j(theta^R) RONI^S_{q-j} ) - 1                                          (2)

Central shock (Alper, Dec 2026): B^R is not significant (p = 0.25) and its sign depends on the timing
parameter, so the central shock sets B^R = 0: S_q = 0 for every path (world_rice.CENTRAL_ZERO). Eq. (2)
with the estimated B^R is kept as a sensitivity (S_roni_est), with its range.

Export ban stress scenario: the price effect of a ban, the coefficient lambda_b of the ban indicator in
Eq. (1), on top of the central shock,

  S^ban_q = (1 + S_q) exp(lambda_b b^S_q) - 1 = exp(lambda_b b^S_q) - 1   (since S_q = 0)          (2b)

so it depends only on the ban coefficient; the insignificant RONI effect does not enter it. Bans are no
more frequent in El Nino quarters (prices_ban_risk.py), so this is a separate stress scenario that can
be combined with the El Nino scenario, not an effect of El Nino. Ban definition: 1 in a quarter in which
India, Thailand or Viet Nam had a ban on its main traded rice in force; its effect comes mainly from bans
by India or by several exporters at once (check "ban effect by exporter" in checks.csv). The ban is
assumed to last for b^S_q = 1: the quarters of an episode path (its quarters with RONI >= 0.5) and the
forecast quarters with RONI >= 0.5.

Paths: the RONI of the quarters with RONI >= 0.5 of the three strong episodes (1997Q2-1998Q1,
2015Q2-2016Q1, 2023Q3-2024Q1), replayed, a unit path (RONI +1 for four quarters from Q3) and the C3S
forecast path of Stage 1. Delivered for the quarters of the path and the K = 6 quarters after it.

Range: moving-block bootstrap over years (blocks of 5 consecutive years, whole years), re-estimating
the timing in each replication; 5th and 95th percentiles. Blocks of one year are a check
(shocks_block1_check.csv).

SOAS applies the shocks to rice imports only (Alper, Nov 2026), with no Eq. (2a) scaling.

Run:  python scripts/08_prices.py [--reps 1000] [--block-years 5] (both parts), or this part alone:
      python scripts/helpers/prices_shocks_rice.py [--reps 1000] [--block-years 5]
Writes outputs/prices/world_rice/: shocks.csv, shocks_bootstrap.csv, shocks_block1_check.csv,
figure_shocks.png, summary_shocks.txt
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # the en_shock repository
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from prices import world_rice as W  # noqa: E402

OUT = W.OUTPUTS / "prices" / "world_rice"      # set again from --config in main()
MAIN = W.Spec()
KEY = ["path", "scenario_q"]


SHOCKS = ("S", "S_ban", "S_roni_est", "S_roni_est_ban")
COLUMNS = ["path", "scenario_q", "step", "in_path", "roni_path", "ban_quarter"] + \
    [c for s in SHOCKS for c in (s, f"{s}_p05", f"{s}_p95")]


def ranges(draws: pd.DataFrame, prefix: str = "") -> pd.DataFrame:
    g = draws.groupby(KEY, sort=False)
    out = pd.DataFrame({f"{prefix}{s}_{n}": g[s].quantile(q) for s in SHOCKS for n, q in (("p05", 0.05), ("p95", 0.95))})
    return out.reset_index()


def figure(out: pd.DataFrame):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: figure skipped")
        return
    INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
    BLUE, BAND, RED = "#2a78d6", "#b7d3f6", "#d03b3b"
    names = list(dict.fromkeys(out.path))
    nrow = int(np.ceil(len(names) / 2))
    fig, axes = plt.subplots(nrow, 2, figsize=(10, 3.6 * nrow), sharey=True, constrained_layout=True)
    for ax in axes.flat[len(names):]:
        ax.set_visible(False)
    for ax, name in zip(axes.flat, names):
        e = out[out.path == name]
        ax.axvspan(-0.5, e[e.in_path].step.max() + 0.5, color="#ecebe7", lw=0, zorder=0)
        if name.startswith("C3S"):
            ax.set_xticks(e.step)
        ax.fill_between(e.step, e.S_ban_p05 * 100, e.S_ban_p95 * 100, color="#f6c9c9", lw=0, alpha=0.8,
                        label="export ban scenario, 90% range")
        ax.plot(e.step, e.S_ban * 100, color=RED, lw=2, marker="o", ms=4, label="export ban scenario, exp(lambda_b) - 1")
        ax.fill_between(e.step, e.S_roni_est_p05 * 100, e.S_roni_est_p95 * 100, color=BAND, lw=0, alpha=0.6,
                        label="estimated RONI effect, 90% range (sensitivity)")
        ax.plot(e.step, e.S_roni_est * 100, color=BLUE, lw=1.2, ls="--", label="estimated RONI effect (sensitivity)")
        ax.plot(e.step, e.S * 100, color=INK, lw=2.2, label="central shock, S = 0")
        ax.axhline(0, color=INK2, lw=0.8)
        labels = [f"+{v}" for v in e.step] if name == W.UNIT_PATH else list(e.scenario_q)
        ax.set_xticks(e.step, labels, fontsize=8, rotation=45)
        ax.set_title(name, fontsize=10, color=INK, loc="left")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(labelsize=8, colors=INK2)
        ax.grid(axis="y", color=GRID, lw=0.5)
    for ax in axes[:, 0]:
        ax.set_ylabel("rise of the real world rice price (%)", fontsize=8, color=INK2)
    axes[0, 0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("World rice price: central shock S = 0 and export ban stress scenario (Thai 5%, price note 2.3); "
                 "grey: quarters of the path", fontsize=10, color=INK)
    fig.savefig(OUT / "figure_shocks.png", dpi=160, facecolor="white")
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", help="config file (default: config.yaml): paths of the inputs and outputs")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--block-years", type=int, default=5)
    ap.add_argument("--no-forecast", action="store_true", help="leave out the C3S forecast path (outputs/shared/path.csv)")
    ap.add_argument("--ban-form", choices=W.BAN_FORMS, default="any",
                    help="any: 1 in a quarter with a ban on any day (main); share: share of the quarter's days")
    a = ap.parse_args(argv)
    global OUT
    W.configure(a.config)
    W.BAN_FORM = a.ban_form
    OUT = W.OUTPUTS / "prices" / ("world_rice" if a.ban_form == "any" else f"world_rice_ban_{a.ban_form}")
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"ban variable: {a.ban_form}; outputs in {W.rel(OUT)}")
    d = W.build("rice_thai5", "muv", "1960Q1", "2025Q4")
    f = W.estimate(d, MAIN)
    path_set = W.paths()
    if not a.no_forecast and W.FORECAST_PATH.exists():
        fname, fpath = W.forecast_path(K=MAIN.K, first_lag=MAIN.first_lag)
        path_set = {fname: fpath, **path_set}
    elif not a.no_forecast:
        print(f"no forecast path ({W.rel(W.FORECAST_PATH)}; run scripts/04_simulate.py): scenarios only")
    central = W.all_shocks(f, path_set)
    draws = W.block_bootstrap(d, MAIN, a.reps, a.block_years, seed=1, path_set=path_set)
    draws.round(6).to_csv(OUT / "shocks_bootstrap.csv", index=False)
    out = central.merge(ranges(draws), on=KEY, how="left")
    out = out[COLUMNS]
    note = (f"Thai 5%, MUV-deflated, RONI only, K = {MAIN.K}, urea and oil controls, {f.sample}; "
            f"central shock {'S = 0 (B^R set to zero)' if W.CENTRAL_ZERO else 'with the estimated B^R'}")
    out.assign(reps=a.reps, block_years=a.block_years, spec_note=note).round(5).to_csv(OUT / "shocks.csv", index=False)

    chk = W.block_bootstrap(d, MAIN, min(a.reps, 500), 1, seed=2, path_set=path_set)
    out.merge(ranges(chk, "block1_"), on=KEY)[["path", "scenario_q", "S_ban", "S_ban_p05", "S_ban_p95",
                                               "block1_S_ban_p05", "block1_S_ban_p95", "S_roni_est",
                                               "S_roni_est_p05", "S_roni_est_p95", "block1_S_roni_est_p05",
                                               "block1_S_roni_est_p95"]].round(5).to_csv(
        OUT / "shocks_block1_check.csv", index=False)
    figure(out)

    pd.set_option("display.width", 250, "display.max_rows", 200)
    show = out.copy()
    for c in COLUMNS[6:]:
        show[c] = (show[c] * 100).round(1)
    th = draws.groupby("rep").theta_R.first()
    lam = draws.groupby("rep").B_ban.first()
    ban = f.params.get("ban", np.nan)
    ban_se = f.se.get("ban", np.nan) if "ban" in f.params else np.nan
    pct = lambda b: 100 * (np.exp(b) - 1)
    BR, BR_se = W.total_effect(f)
    nban = out[out.ban_quarter].groupby("path", sort=False).scenario_q.agg(["count", "first", "last"])
    peaks = []
    for name, e in out.groupby("path", sort=False):
        i = e.S_roni_est.abs().idxmax()
        peaks.append(dict(path=name, quarter=e.loc[i, "scenario_q"], S_roni_est_pct=100 * e.loc[i, "S_roni_est"],
                          p05=100 * e.loc[i, "S_roni_est_p05"], p95=100 * e.loc[i, "S_roni_est_p95"]))
    lines = [f"World rice price shock (price note 2.3): {note}",
             f"theta_R = {f.theta_R}; B_R = {f.params['BR']:.4f} (sustained +1 RONI: {pct(BR):+.1f}%, "
             f"Newey-West s.e. {BR_se:.4f}, p = {W.p_value(BR / BR_se):.3f}); "
             f"bootstrap: {a.reps} reps, moving blocks of {a.block_years} years; theta_R in the draws: median "
             f"{th.median():.2f}, 5-95% {th.quantile(0.05):.2f}-{th.quantile(0.95):.2f}",
             "",
             "Central shock: S = 0 for every path and quarter (B^R set to zero: not significant, and its sign depends "
             "on the timing)." if W.CENTRAL_ZERO else "Central shock: Eq. (2) with the estimated B^R.",
             "Export ban stress scenario: S_ban = (1 + S) exp(lambda_b b) - 1 = exp(lambda_b) - 1 in each ban quarter, "
             "0 otherwise; only the ban coefficient enters, not the RONI effect.",
             f"  ban definition: 1 in a quarter with a ban by India, Thailand or Viet Nam on its main traded rice "
             f"({'any day of the quarter' if W.BAN_FORM == 'any' else 'share of the quarter days'}); "
             f"main specification, {f.sample}",
             f"  lambda_b = {ban:.4f} (Newey-West s.e. {ban_se:.4f}): exp(lambda_b) - 1 = {pct(ban):.1f}% "
             f"(bootstrap 90% {pct(lam.quantile(0.05)):.1f} to {pct(lam.quantile(0.95)):.1f}; Newey-West 95% "
             f"{pct(ban - 1.96 * ban_se):.1f} to {pct(ban + 1.96 * ban_se):.1f}; 90% {pct(ban - 1.645 * ban_se):.1f} "
             f"to {pct(ban + 1.645 * ban_se):.1f})",
             "  ban quarters (assumed duration) by path:"]
    for name, r in nban.iterrows():
        lines.append(f"    {name}: {int(r['count'])} quarters, {r['first']}-{r['last']}")
    lines += ["", "Shock by path and quarter, % (S central; S_ban export ban scenario; S_roni_est with the estimated "
              "B^R, sensitivity; S_roni_est_ban both)", show.to_string(index=False), "",
              "Sensitivity: largest shock with the estimated B^R (in either direction), %",
              pd.DataFrame(peaks).round(1).to_string(index=False), "",
              "Into DEFINE-PH: S (= 0) and S_ban, the % difference of the world rice price from the neutral path (values in "
              "shocks.csv are fractions), with ban_quarter; SOAS applies them to rice imports, with no Eq. (2a) scaling, "
              "and can run the ban scenario on its own or with the El Nino scenario."]
    txt = "\n".join(lines)
    (OUT / "summary_shocks.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
