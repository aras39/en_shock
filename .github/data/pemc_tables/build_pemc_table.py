"""Build pemc_monthly_by_grid_2011_2026.csv from the reader answers (pemc_monthly_raw_answers.csv).

Inputs (paths as arguments): the raw answers CSV, NGCP hourly load per grid (2013-2025),
the hourly Luzon WESM price series (2006-2021), and an output path.
    python3 build_pemc_table.py raw.csv ngcp_hourly_load.csv luzon_hourly.csv out.csv
"""
import re
import sys

import numpy as np
import pandas as pd

RATIO_HOURLY_TO_LWAP = 0.925                     # median, 104 months, see README
DEMAND_RATIO = {"luz": 1.021, "vis": 0.994, "min": 1.053}   # report / NGCP, medians


def billing_month(ts):
    """WESM billing month: 26th of the previous month to the 25th. Stamps are hour-ending."""
    t = ts - pd.Timedelta(hours=1)
    p = t.dt.to_period("M")
    return np.where(t.dt.day >= 26, (p + 1).astype(str), p.astype(str))


def main(raw_path, ngcp_path, luzon_path, out_path):
    t = pd.read_csv(raw_path).set_index("ym").sort_index()
    num = [c for c in t.columns if c not in ("id", "note", "quote", "status")]
    t[num] = t[num].apply(pd.to_numeric, errors="coerce")

    ld = pd.read_csv(ngcp_path)
    g = ld[ld.grid.isin(["Luzon", "Visayas", "Mindanao"])].copy()
    g["bm"] = billing_month(pd.to_datetime(g.date) + pd.to_timedelta(g.hour_ending, unit="h"))
    ngcp = g.groupby(["bm", "grid"]).load_mw.agg(["mean", "count"]).unstack()
    ngcp = ngcp[ngcp["count"].min(axis=1) > 600]["mean"]

    lh = pd.read_csv(luzon_path)
    lh["bm"] = billing_month(pd.to_datetime(lh.datetime))
    hb = lh.groupby("bm").price_php_mwh.agg(["mean", "count"])
    hb = hb[hb["count"] > 600]["mean"]

    f = pd.DataFrame(index=pd.Index(pd.period_range("2011-01", "2026-09", freq="M").astype(str), name="billing_month"))
    f = f.join(t[num + ["note", "quote", "id"]])

    # Jan-Jun 2023: one Luzon-Visayas price beside Mindanao
    lv = {m: t.at[m, "lw_sys"] for m in ["2023-01", "2023-05", "2023-06"]}
    for m in ["2023-02", "2023-03", "2023-04"]:
        lv[m] = float(re.search(r"PHP\s?([\d,]+)", t.at[m, "note"]).group(1).replace(",", ""))
    f["lwap_luzon_visayas"] = pd.Series(lv)
    f.loc[["2023-05", "2023-06"], "lw_sys"] = np.nan

    f["check_lwap_hourly_luzon_mean"] = hb.reindex(f.index).round(1)
    f["check_ratio_hourly_to_report"] = (f.check_lwap_hourly_luzon_mean / f.lw_luz.fillna(f.lw_sys)).round(3)

    for k, G in [("luz", "Luzon"), ("vis", "Visayas"), ("min", "Mindanao")]:
        n = ngcp[G].reindex(f.index)
        f[f"demand_{k}_ngcp"] = n.round(1)
        best = f[f"dem_{k}"].copy()
        src = pd.Series(np.where(best.notna(), "PEMC report", None), index=f.index, dtype=object)
        fill = best.isna() & n.notna()
        best[fill] = (n[fill] * DEMAND_RATIO[k]).round(0)
        src[fill] = f"NGCP hourly x {DEMAND_RATIO[k]}"
        f[f"demand_{k}_best"], f[f"demand_{k}_source"] = best, src

    f["lwap_luzon_best"] = f.lw_luz.fillna(f.lw_sys.where(f.index < "2023-01")).fillna(f.lwap_luzon_visayas)
    f["lwap_luzon_best_source"] = np.where(
        f.lw_luz.notna(), "PEMC report, Luzon",
        np.where(f.lwap_luzon_best.notna(), "PEMC report, system or Luzon-Visayas", None))
    for m in ["2018-01", "2021-03"]:
        f.at[m, "lwap_luzon_best"] = round(hb[m] / RATIO_HOURLY_TO_LWAP)
        f.at[m, "lwap_luzon_best_source"] = f"hourly Luzon mean / {RATIO_HOURLY_TO_LWAP}"

    ev = {}

    def put(months, text):
        for m in months:
            ev[m] = (ev.get(m, "") + "; " + text).strip("; ")

    put([str(x) for x in pd.period_range("2011-01", "2014-04", freq="M")],
        "price is the report average market price (LWAP with substituted intervals)")
    put(["2013-11", "2013-12", "2014-01", "2014-02", "2014-03"],
        "Visayas market suspended after Typhoon Haiyan (Yolanda); Luzon only")
    put(["2013-11", "2013-12"], "Luzon price spike; the regulator later voided these prices and set regulated ones (check before use)")
    put(["2014-05", "2014-06"], "average after secondary price cap (uncapped in note)")
    put(["2014-09"], "Luzon-Visayas HVDC link down; no system price")
    put(["2017-07", "2017-08", "2017-09"], "Visayas market suspension and HVDC outage; partial-month figures")
    put(["2018-01"], "report missing on PEMC site")
    put(["2020-03", "2020-04", "2020-05"], "COVID-19 lockdown (ECQ)")
    put(["2026-04"], "market suspended by the regulator; administered prices all month")
    put(["2026-05"], "market restarted 1 May; part of month administered prices")
    f["event_flag"] = pd.Series(ev)
    f["mindanao_in_market"] = f.index >= "2023-01"

    f = f.rename(columns={
        "lw_sys": "lwap_system", "lw_luz": "lwap_luzon", "lw_vis": "lwap_visayas", "lw_min": "lwap_mindanao",
        "dem_sys": "demand_system_report", "dem_luz": "demand_luzon_report", "dem_vis": "demand_visayas_report",
        "dem_min": "demand_mindanao_report", "sm_sys": "supply_margin_system", "sm_luz": "supply_margin_luzon",
        "sm_vis": "supply_margin_visayas", "sm_min": "supply_margin_mindanao", "out_tot": "outage_total_mw",
        "out_hyd": "outage_hydro_mw", "spot": "spot_share_pct", "spc_luz": "spc_pct_luzon", "spc_vis": "spc_pct_visayas",
        "spc_min": "spc_pct_mindanao", "ap_luz": "ap_pct_luzon", "ap_vis": "ap_pct_visayas", "ap_min": "ap_pct_mindanao",
        "note": "reader_note", "quote": "reader_quote", "id": "source_report"})
    f = f.rename(columns=lambda c: c.replace("_luz_", "_luzon_").replace("_vis_", "_visayas_").replace("_min_", "_mindanao_"))
    f.to_csv(out_path)


if __name__ == "__main__":
    main(*sys.argv[1:5])
