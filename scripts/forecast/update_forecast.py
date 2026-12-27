"""Monthly update of the agricultural El Nino shocks for the latest C3S forecast.

Input: the monthly RONI path built by Van's Stage 1 code from the latest C3S forecast (dev_Van,
scripts/helpers/make_path.py -> outputs/shared/path.csv, with path.zero_before and path.tail of its
config.yaml) and its list of systems (outputs/shared/path_systems.csv).

Steps: (1) quarterly path from the El Nino onset to the last non-zero quarter, as in
scripts/shocks_direct.py; (2) shocks of every series from the stored fits (data/processed/forecast/fit_cache/),
central and 200 bootstrap draws, without re-estimation; (3) the delivery tables (totals, quarterly
shocks, quarterly ranges, stress paths), as in the file of 3 December 2026; (4) a new workbook from version 2 of
that file (6 December 2026, with the sensitivity and stress paths), with only the forecast rows replaced; (5) a summary against the previous forecast.

Run:  python scripts/forecast/update_forecast.py --path <path.csv> --systems <path_systems.csv>
Writes data/processed/forecast/c3s_path_<YYYY-MM>.csv, outputs/forecast/<YYYY-MM>/ (workbook, tables, summary.md)
and appends data/processed/forecast/history.csv.
"""
import argparse
import datetime as dt
import shutil

import pandas as pd

from common import ROOT
from compute import all_shocks, joint_shocks
from deliver import CATEGORIES, tables
import excel

TEMPLATE = ROOT / "data/forecast/template_ElNino_agricultural_shocks_DEFINE-PH_Dec2026_v2.xlsx"
HISTORY = ROOT / "data/processed/forecast/history.csv"


def read_path(f):
    return read_path_df(pd.read_csv(f, parse_dates=["date"]))


def read_path_df(p):
    if "lead_in" in p:
        p = p[~p.lead_in.astype(str).str.lower().eq("true")]
    src = p.roni_source.astype(str)
    fc = p.loc[src.eq("forecast"), "date"]
    if fc.empty:
        raise SystemExit("The path has no forecast months: is it a C3S path?")
    issue = fc.min()
    q = p.assign(q=p.date.dt.to_period("Q"))
    active = q[~src.str.startswith("zero before")]
    onset = active.q.min()
    nonzero = q[q.roni.abs() > 1e-12].q.max()
    roni_q = q.groupby("q").roni.mean().loc[onset:nonzero]
    path = pd.DataFrame({"roni": roni_q, "dmi": 0.0})
    peak = p.loc[p.roni.idxmax()]
    qmean = q.groupby("q").roni.mean()
    obs = p.loc[src.eq("observed"), "date"].max()
    zero = p.loc[src.eq("zero (path.tail)"), "date"].min()
    info = dict(issue=f"{issue:%Y-%m}", issue_long=f"{issue:%B %Y}", label=f"C3S forecast, {issue:%b %Y}",
                obs_last=f"{obs:%B %Y}", peak_month=f"{peak.date:%B %Y}", peak_monthly=float(peak.roni),
                peak_q10=float(peak.get("roni_q10", float("nan"))), peak_q90=float(peak.get("roni_q90", float("nan"))),
                peak_q=float(qmean.max()), peak_quarter=str(qmean.idxmax()),
                n_members=int(peak.get("n_members", 0) or 0),
                zero_month=f"{zero:%B %Y}" if pd.notna(zero) else "the end of the forecast",
                onset=str(onset), path_end=str(nonzero))
    return path, info


def member_paths(base_file, members_file):
    """One full monthly path per C3S member, built as the median path is (dev_Van make_path.py): the
    forecast months take the member's values and the decay months fall linearly from its last forecast
    month to zero; observed and zero months are those of the median path. Returns member id -> quarterly path."""
    base = pd.read_csv(base_file, parse_dates=["date"])
    mem = pd.read_csv(members_file, parse_dates=["date"])
    src = base.roni_source.astype(str)
    fmask, dmask = src.str.startswith("forecast"), src.str.startswith("decay")
    n_decay = int(dmask.sum())
    out = {}
    for (sysn, m), g in mem.groupby(["system", "member"]):
        g = g.set_index("date").roni
        p = base.copy()
        p.loc[fmask, "roni"] = g.reindex(p.loc[fmask, "date"]).to_numpy()
        last = p.loc[fmask, "roni"].iloc[-1]
        p.loc[dmask, "roni"] = [last * (n_decay - i) / (n_decay + 1) for i in range(n_decay)]
        if p.roni.isna().any():
            raise SystemExit(f"Member {sysn} {m} lacks forecast months")
        out[f"{sysn} {m}"] = read_path_df(p)[0]
    return out


def forecast_spread(fc):
    """5th-95th percentiles of the totals over the members, with the central estimates, by food type."""
    from deliver import CATEGORIES, _prep
    out = {}
    for cat, (name, gross) in CATEGORIES.items():
        d = fc[name].rename(columns={"member": "rep"})
        c, d = _prep(d[d.rep == d.rep.iloc[0]], d, gross)
        t = d.groupby("rep").S_D.sum() / 4
        out[cat] = (t.quantile(0.05), t.quantile(0.95), t.mean())
    return out


def summary(info, tabs, prev):
    t = tabs["Totals"].set_index("Food type")
    years = tabs["Quarterly shocks"].assign(year=lambda x: x.Quarter.str[:4]).groupby("year")[list(CATEGORIES)].sum() / 4
    lines = [f"# El Niño agricultural shocks: C3S forecast of {info['issue_long']}", "",
             f"Quarterly RONI peaks at {info['peak_q']:.2f} in {info['peak_quarter']} (monthly {info['peak_monthly']:.2f} "
             f"in {info['peak_month']}, members {info['peak_q10']:.2f} to {info['peak_q90']:.2f}); path from {info['onset']} "
             f"to {info['path_end']}, RONI observed to {info['obs_last']}; {info['n_systems']} forecasting systems, "
             f"{info['n_members']} members.", "",
             "## Total loss over the episode, % of a year's production", "",
             "| Food type | Central | 90% range | Previous forecast | Change |", "|---|---|---|---|---|"]
    for cat, r in t.iterrows():
        pv = prev.get(cat)
        ch = f"{(r['Total loss'] - pv) * 100:+.1f} pts" if pv is not None else "n/a"
        pvs = f"{pv * 100:.1f}" if pv is not None else "n/a"
        lines.append(f"| {cat} | {r['Total loss'] * 100:.1f} | {r['90% range, low'] * 100:.1f} to "
                     f"{r['90% range, high'] * 100:.1f} | {pvs} | {ch} |")
    lines += ["", "## Loss by calendar year, % of that year's production (central)", "",
              "| Year | " + " | ".join(CATEGORIES) + " |", "|---" * (len(CATEGORIES) + 1) + "|"]
    for y, r in years.iterrows():
        lines.append(f"| {y} | " + " | ".join(f"{v * 100:.1f}" for v in r) + " |")
    if "forecast_spread" in info:
        lines += ["", f"## Forecast uncertainty alone ({info['n_member_paths']} C3S members, central estimates), % of a year's production", "",
                  "| Food type | 5th percentile | 95th percentile | Mean over members |", "|---|---|---|---|"]
        for cat, (lo, hi, mean) in info["forecast_spread"].items():
            lines.append(f"| {cat} | {lo * 100:.1f} | {hi * 100:.1f} | {mean * 100:.1f} |")
    lines += ["", "Check before sending: the forecast rows of the workbook are recomputed from the stored fits; the other "
              "scenarios are unchanged. The two-stage check is not repeated."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", required=True)
    ap.add_argument("--systems")
    ap.add_argument("--members", help="path_members.csv of make_path.py: adds the forecast uncertainty "
                    "(the C3S members) to the ranges and stress paths")
    ap.add_argument("--version")
    ap.add_argument("--expect", help="YYYY-MM: stop if the path is not built from this forecast")
    a = ap.parse_args()
    path, info = read_path(a.path)
    if a.expect and a.expect != info["issue"]:
        raise SystemExit(f"The path is built from the forecast of {info['issue']}, not {a.expect}")
    if a.systems:
        info["n_systems"] = len(pd.read_csv(a.systems))
    else:
        info["n_systems"] = info["n_members"] // 10
    out = ROOT / "outputs/forecast" / info["issue"]
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(a.path, ROOT / f"data/processed/forecast/c3s_path_{info['issue']}.csv")
    print(f"{info['label']}: quarterly path {info['onset']} to {info['path_end']}, peak {info['peak_q']:.2f}", flush=True)
    if a.members:
        mp = member_paths(a.path, a.members)
        res, fc = joint_shocks(info["label"], path, mp)
        info["forecast_spread"] = forecast_spread(fc)
        info["n_member_paths"] = len(mp)
    else:
        res = all_shocks(info["label"], path)
    tabs = tables({k: (c, d) for k, (c, d) in res.items()})
    info["central"] = dict(zip(tabs["Totals"]["Food type"], tabs["Totals"]["Total loss"]))
    for name in excel.DATA_SHEETS:
        tabs[name].to_csv(out / f"{name.lower().replace(' ', '_')}.csv", index=False)
    if a.members:  # worst case and 1998-type paths (January 2027 revision)
        import worst_case
        _, wt, band = worst_case.write(out, fc, res, a.members, excel.STRESS_K)
        print(f"worst case: band of {len(band)} members (strength {band.strength.min():.1f} to "
              f"{band.strength.max():.1f}, median of all members {band.median_strength_all_members.iloc[0]:.1f})")
        print((wt * 100).round(2).to_string())
    hist = pd.read_csv(HISTORY) if HISTORY.exists() else pd.DataFrame(columns=["issue", "food_type", "total"])
    prev_rows = hist[hist.issue < info["issue"]]
    prev = {}
    if len(prev_rows):
        last = prev_rows.issue.max()
        prev = prev_rows[prev_rows.issue == last].set_index("food_type").total.to_dict()
    (out / "summary.md").write_text(summary(info, tabs, prev))
    version = a.version or (f"Monthly forecast update, C3S forecast of {info['issue_long']}, built "
                            f"{dt.date.today().day} {dt.date.today():%B %Y} from version 2 of 6 December 2026 (only the forecast rows "
                            "and texts changed).")
    xl = out / f"ElNino_agricultural_shocks_DEFINE-PH_C3S_{info['issue']}.xlsx"
    excel.write(TEMPLATE, xl, info["label"], tabs, info, version)
    t = tabs["Totals"]
    new = pd.DataFrame({"issue": info["issue"], "food_type": t["Food type"], "total": t["Total loss"],
                        "p05": t["90% range, low"], "p95": t["90% range, high"], "peak_q": info["peak_q"]})
    hist = pd.concat([hist[hist.issue != info["issue"]], new], ignore_index=True)
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    hist.round(6).to_csv(HISTORY, index=False)
    print((out / "summary.md").read_text())
    print(f"workbook: {xl}")


if __name__ == "__main__":
    main()
