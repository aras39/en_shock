"""Do the region-months where Stage 1 gives El Nino drying but the observations show more rain affect
the two-stage result? Asked by Alper (2-3 Dec 2026), for the rule of v5 Section 3.5 (two-stage = upper
end of the range for stress scenarios when it is clearly above the direct approach). Diagnostic only.

Van's rainfall sign check (dev_Van 40db708, rainfall_sign_check_16regions.csv, copied untracked to
data/reference/van/40db708/): RONI model, region-months with obs_el_nino_wetter and not
model_el_nino_wetter (10: June in XII and BARMM, July in VII-XIII and BARMM).

In Van's simulated scenarios the El Nino effect in those region-months is removed by giving the scenario
run the neutral run's value (same draw, month, region), then the main two-stage chain (compact boosting,
change from 2000; scripts/chain_two_stage.py) is re-run:
- as delivered;
- rain neutralised: P and the daily rain statistics (NDRY, LDRY, N50);
- all water neutralised: also SM_RZ, SM_DEEP, RO, SPEI3, CWB3, E (an upper bound on their effect).
Totals: sum of the scaled quarterly shocks / 4, % of a year's production, mean over Van's 73 draws,
over the same quarters as outputs/delivery/comparison/two_stage_comparison_totals.csv, next to the
direct 90% range.

Run:  python scripts/check_rain_sign_two_stage.py
Writes outputs/tables/check_rain_sign_two_stage.csv and outputs/check_rain_sign_two_stage.md
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd  # noqa: E402

import chain_two_stage as cc  # noqa: E402
from build_stage2_features import calendars  # noqa: E402
from estimation.stage2 import VARS, window_features  # noqa: E402

SIGN = ROOT / "data/reference/van/40db708/rainfall_sign_check_16regions.csv"
RAIN = ["P", "NDRY", "LDRY", "N50"]
WATER = RAIN + ["SM_RZ", "SM_DEEP", "RO", "SPEI3", "CWB3", "E"]
VERSIONS = {"as delivered": [], "rain neutralised": RAIN, "all water neutralised": WATER}


def region_months():
    t = pd.read_csv(SIGN)
    t = t[(t.model == "RONI") & t.obs_el_nino_wetter & ~t.model_el_nino_wetter]
    return set(zip(t.code, t.month))


def neutralise(w, cols, rm):
    """Scenario rows of the region-months rm get the neutral run's values of cols."""
    if not cols:
        return w
    w = w.copy()
    w["month"] = pd.to_datetime(w.date).dt.month
    hit = [(c, m) in rm for c, m in zip(w.region_code, w.month)]
    hit = pd.Series(hit, index=w.index) & (w.path == "scenario")
    key = ["draw", "date", "region_code"]
    neu = w[w.path == "neutral"].set_index(key)[cols]
    idx = pd.MultiIndex.from_frame(w.loc[hit, key])
    w.loc[hit, cols] = neu.reindex(idx).to_numpy()
    return w.drop(columns="month")


def main():
    rm = region_months()
    print(f"{len(rm)} region-months: {sorted(rm)}")
    fits = {s_: cc.fit_variant(s_, *cc.VARIANTS[cc.MAIN]) for s_ in cc.SERIES}
    cmp_ = pd.read_csv(ROOT / "outputs/delivery/comparison/two_stage_comparison_totals.csv")
    rows = []
    for scen, pname in cc.SCEN.items():
        f = cc.FORECAST_SIM if scen == "c3s" else cc.VAN / scen / "roni" / "simulated_monthly_16regions.csv"
        w0 = pd.read_csv(f).rename(columns={"code": "region_code"})[["path", "draw", "date", "region_code"] + VARS]
        for ver, cols in VERSIONS.items():
            w = neutralise(w0, cols, rm)
            feats = {}
            for s_ in cc.SERIES:
                ft = window_features(w, calendars()[s_], keys=["path", "draw"])
                ft["q"] = ft.period.str[-1].astype(int)
                feats[s_] = ft
            parts = {}
            for s_ in cc.SERIES:
                fn, used, ybar, obs = fits[s_]
                ft = feats[s_]
                complete = ft.groupby("period")[used].apply(lambda x: x.notna().all().all())
                ft = ft[ft.period.isin(complete[complete].index)]
                fs = ft[ft.path == "scenario"].sort_values(["draw", "region_code", "period"]).reset_index(drop=True)
                f0 = ft[ft.path == "neutral"].sort_values(["draw", "region_code", "period"]).reset_index(drop=True)
                x = fs[["draw", "region_code", "period", "q"]].copy()
                x["yb"] = ybar.reindex(pd.MultiIndex.from_frame(x[["region_code", "q"]])).fillna(0).to_numpy()
                x["fS"], x["f0"] = fn(fs), fn(f0)
                parts[s_] = x
            for crop, members in (("rice", ["irrigated", "rainfed"]), ("corn", ["corn"])):
                x = pd.concat([parts[m_] for m_ in members])
                x["yS"], x["y0"] = x.yb * x.fS, x.yb * x.f0
                g = x.groupby(["period", "draw"])[["yS", "y0"]].sum().reset_index()
                g["S"] = 1 - g.yS / g.y0
                g["q"] = g.period.str[-1].astype(int)
                y0q = x.groupby("q").y0.sum() / x.groupby("q").period.nunique()
                g["S_D"] = g.S * 4 * g.q.map(y0q / y0q.sum())
                c = cmp_[(cmp_.category == crop) & (cmp_.path == pname)].iloc[0]
                a, z = c.quarters.split("-")
                g = g[(g.period >= a) & (g.period <= z)]
                tot = g.groupby("period").S_D.mean().sum() / 4 * 100
                rows.append({"path": pname, "crop": crop, "version": ver, "two_stage_total_pct": tot,
                             "direct_total_pct": c.direct_total_pct, "direct_p05": c.direct_p05,
                             "direct_p95": c.direct_p95, "quarters": c.quarters})
        print(f"{scen}: done", flush=True)
    r = pd.DataFrame(rows)
    r["above_direct_p95"] = r.two_stage_total_pct > r.direct_p95
    r.round(3).to_csv(cc.TAB / "check_rain_sign_two_stage.csv", index=False)
    p = r.pivot_table(index=["crop", "path"], columns="version", values="two_stage_total_pct").round(2)
    p = p[list(VERSIONS)]
    d = r.drop_duplicates(["crop", "path"]).set_index(["crop", "path"]).reindex(p.index)
    p["direct (90% range)"] = [f"{x:.1f} ({lo:.1f} to {hi:.1f})" for x, lo, hi in
                               zip(d.direct_total_pct, d.direct_p05, d.direct_p95)]
    txt = ["# Two-stage totals with and without the 10 wetter-observed region-months (diagnostic)", "",
           __doc__.split("\n\n")[1], "", p.to_markdown(), "",
           f"Any two-stage total above the direct 95th percentile: {bool(r.above_direct_p95.any())}"]
    (cc.OUT / "check_rain_sign_two_stage.md").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
