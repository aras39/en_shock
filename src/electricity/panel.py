"""Daily grid panel for the electricity price equation (methodology v5, electricity note, Sections 4.1-4.2):
one row per grid and day with the daily price, demand, CDD, reserve margin, fuel prices in pesos, calendar
effects and the evidence for censoring at the WESM caps.

The market data enter as a table of trading intervals (interval_start in PHT, grid, price in PHP/MWh, demand in
MW, interval length in minutes), so any source can be used once it is read into that table: the public IEMOP
files (read_iemop_public) now, the IEMOP history from the BSP (hourly to 25 Jun 2021, five-minute after) when it
arrives. Everything after the reader is the same.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from electricity.cdd import BASES, GRIDS

ROOT = Path(__file__).resolve().parents[2]
ELEC = ROOT / "data/electricity"
IEMOP_GRIDS = {"CLUZ": "Luzon", "CVIS": "Visayas", "CMIN": "Mindanao"}
FIVE_MIN_DISPATCH = pd.Timestamp("2021-06-26")  # hourly dispatch to 25 Jun 2021 (v5 Section 4.1)
# Days on which the ERC suspended the market (administered prices): dropped from the estimation (v8 Section 4.2).
# 2026: WESM suspended in all grids from 26 Mar 2026, 05:00 (national energy emergency over fuel supply) to 30 Apr
# 2026; trading resumed on 1 May at 00:05 (ERC press release, erc.gov.ph/Press-Singular/84902; Manila Bulletin, 1 May
# 2026). The whole of 26 Mar is dropped. In these days the three grids have the same price (within PHP 0.05/kWh).
# The dates for the BSP history (e.g. the red-alert suspensions from 1 May 2024) are still to be listed.
MARKET_SUSPENDED: list[str] = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-03-26", "2026-04-30")]
CAP_TOL = 1.0  # PHP/MWh: an interval is at the offer cap if its price is at least the cap less this
# An interval is at the secondary cap if its regional LWAP lies between these multiples of the cap: the regional price
# of a capped interval includes losses (about 1.5-2.6% above the cap; 2026: 7,540-7,610 PHP/MWh for a cap of 7,423).
# Before 31 Dec 2026 the test was |price - SPC| <= CAP_TOL, which missed almost all capped intervals (change log E21).
SPC_BAND = (1.015, 1.026)
# A day is censored if it has a run of at least SPC_MIN_RUN consecutive intervals at the secondary cap (change log E27):
# in the weeks when the cap could not be in force (17 Feb - 25 Mar 2026, prices far below the trigger), prices pass
# through the band by chance in runs of at most 3 intervals; IEMOP does not publish the capped intervals.
SPC_MIN_RUN = 4
DEMAND_FILL_MAX = 24  # longest demand gap filled by interpolation (intervals; 2 hours at five minutes)


def _read_iemop(files, cols):
    d = pd.concat([pd.read_csv(f, usecols=cols) for f in files], ignore_index=True)
    d = d.dropna(subset=["TIME_INTERVAL"])  # each file ends with an empty footer row
    # TIME_INTERVAL is the END of the five-minute interval (the last one of a day is stamped 00:00 of the next)
    d["interval_start"] = pd.to_datetime(d.TIME_INTERVAL, format="%m/%d/%Y %I:%M:%S %p", errors="coerce").fillna(
        pd.to_datetime(d.TIME_INTERVAL, format="%m/%d/%Y", errors="coerce")) - pd.Timedelta(minutes=5)
    return d


def read_iemop_public(raw_dir, start=None, end=None):
    """Five-minute intervals from the public IEMOP files: price = final LWAP (finallwap, PHP/MWh), demand = market
    requirement of energy (RTDREG, COMMODITY_TYPE En, MKT_REQT, MW). Returns (intervals by grid, system price):
    the system LWAP is kept for the secondary-cap trigger, which is market-wide."""
    raw = Path(raw_dir).expanduser()
    day = lambda f: pd.Timestamp(f.stem.split("_")[-1])
    pick = lambda folder: [f for f in sorted((raw / folder).glob("*.csv"))
                           if (start is None or day(f) >= pd.Timestamp(start)) and (end is None or day(f) <= pd.Timestamp(end))]
    p = _read_iemop(pick("finallwap"), ["TIME_INTERVAL", "REGION_NAME", "LWAP"])
    q = _read_iemop(pick("RTDREG"), ["TIME_INTERVAL", "REGION_NAME", "COMMODITY_TYPE", "MKT_REQT"])
    q = q[q.COMMODITY_TYPE == "En"]
    system = p[p.REGION_NAME == "SYSTEM"].set_index("interval_start").LWAP.rename("price").sort_index()
    p = p[p.REGION_NAME.isin(IEMOP_GRIDS)]
    out = p.merge(q[["interval_start", "REGION_NAME", "MKT_REQT"]], on=["interval_start", "REGION_NAME"], how="left")
    out = out.rename(columns={"LWAP": "price", "MKT_REQT": "demand_mw"})
    out["grid"] = out.REGION_NAME.map(IEMOP_GRIDS)
    out["minutes"] = 5
    return out[["interval_start", "grid", "price", "demand_mw", "minutes"]].sort_values(["grid", "interval_start"]), system


def caps_on(dates, caps_file=ELEC / "wesm_price_caps.csv"):
    """Offer cap, secondary cap (SPC) and its trigger (CPT, window in hours) in force on each date (PHP/MWh).
    Gaps between regimes (e.g. Dec 2014) are left empty."""
    c = pd.read_csv(caps_file, parse_dates=["start_date", "end_date"])
    d = pd.DataFrame({"date": pd.DatetimeIndex(dates).unique().sort_values()})
    for measure, cols in [("offer_cap", {"cap_php_mwh": "offer_cap"}),
                          ("secondary_price_cap", {"cap_php_mwh": "spc", "cpt_php_mwh": "spc_trigger",
                                                   "window_hours": "spc_window_h"})]:
        r = c[c.measure == measure]
        for k, v in cols.items():
            d[v] = np.nan
            for _, row in r.iterrows():
                on = (d.date >= row.start_date) & (pd.isna(row.end_date) | (d.date <= row.end_date))
                d.loc[on, v] = row[k]
    return d


def spc_trigger_proxy(system, caps):
    """Days on which the rolling mean of the system price over the SPC window exceeded the trigger in at least
    one interval: an approximation (the rule uses the generator-weighted price, GWAP), used until the days on
    which the SPC was actually imposed are known."""
    s = system.to_frame()
    s["date"] = s.index.normalize()
    s = s.reset_index().merge(caps[["date", "spc_trigger", "spc_window_h"]], on="date", how="left")
    s = s.set_index("interval_start")
    out = []
    for w, g in s.groupby("spc_window_h"):
        roll = s.price.rolling(f"{int(w)}h").mean().reindex(g.index)
        out.append((roll > g.spc_trigger).groupby(g.date).any())
    return pd.concat(out).rename("spc_trigger_proxy") if out else pd.Series(dtype=bool, name="spc_trigger_proxy")


def daily_prices(iv, system=None, caps=None):
    """Grid-day price and demand (v5 Eq. 4): intervals are combined into hourly prices with demand weights, and
    the daily price is the demand-weighted mean of the hourly prices (the same as weighting all intervals of the
    day by their demand). Price in PHP/kWh. Also the evidence for censoring: intervals at or above the offer cap,
    intervals at the SPC, and the trigger proxy. Demand missing in the source (gaps of up to DEMAND_FILL_MAX
    intervals) is filled by linear interpolation in time within the grid; n_demand_filled counts these."""
    iv = iv.sort_values(["grid", "interval_start"]).reset_index(drop=True)
    miss = iv.demand_mw.isna()
    for g in iv.grid.unique():
        k = iv.grid == g
        s = iv.loc[k].set_index("interval_start").demand_mw
        iv.loc[k, "demand_mw"] = s.interpolate("time", limit=DEMAND_FILL_MAX, limit_area="inside").to_numpy()
    iv["demand_filled"] = miss & iv.demand_mw.notna()
    iv = iv.dropna(subset=["price", "demand_mw"])
    iv["date"] = iv.interval_start.dt.normalize()
    iv["hour"] = iv.interval_start.dt.floor("h")
    iv["mwh"] = iv.demand_mw * iv.minutes / 60
    iv["pq"] = iv.price * iv.mwh
    h = iv.groupby(["grid", "date", "hour"]).agg(pq=("pq", "sum"), mwh=("mwh", "sum"))
    h["price_h"] = h.pq / h.mwh
    h = h.reset_index()
    h["pq"] = h.price_h * h.mwh
    d = h.groupby(["grid", "date"]).agg(pq=("pq", "sum"), demand_mwh=("mwh", "sum"), n_hours=("hour", "size"))
    d["price"] = d.pq / d.demand_mwh / 1000  # PHP/MWh -> PHP/kWh
    g = iv.groupby(["grid", "date"])
    d["n_intervals"] = g.size()
    d["n_demand_filled"] = g.demand_filled.sum().astype(int)
    d["peak_mw"] = g.demand_mw.max()
    d["price_min"] = g.price.min() / 1000
    d["price_max"] = g.price.max() / 1000
    d = d.drop(columns="pq").reset_index()
    if caps is None:
        caps = caps_on(d.date)
    iv = iv.merge(caps[["date", "offer_cap", "spc"]], on="date", how="left")
    iv["at_offer_cap"] = iv.price >= iv.offer_cap - CAP_TOL
    iv["at_spc"] = iv.price.between(SPC_BAND[0] * iv.spc, SPC_BAND[1] * iv.spc)
    n = iv.groupby(["grid", "date"])[["at_offer_cap", "at_spc"]].sum().astype(int)
    d = d.merge(n.rename(columns=lambda c: f"n_{c}").reset_index(), on=["grid", "date"], how="left")
    iv = iv.sort_values(["grid", "interval_start"])
    run_id = (~iv.at_spc).groupby(iv.grid).cumsum()  # one id per run of capped intervals within a grid
    iv["spc_run"] = iv.groupby([iv.grid, run_id]).at_spc.transform("sum").where(iv.at_spc, 0)
    r = iv.groupby(["grid", "date"]).spc_run.max().astype(int).rename("spc_run_max").reset_index()
    d = d.merge(r, on=["grid", "date"], how="left")
    d = d.merge(caps, on="date", how="left")
    if system is not None:
        d = d.merge(spc_trigger_proxy(system, caps).reset_index(), on="date", how="left")
        d["spc_trigger_proxy"] = d.spc_trigger_proxy.fillna(False).astype(bool)
    return d


def reserve_margin(file=ELEC / "doe_capacity_peak_by_grid.csv"):
    """Reserve margin by grid and year (v5 Eq. 6): RM = (C - E) / E, C = dependable capacity of the year, E = mean
    system peak of the three previous years; rm_same_year uses the peak of the same year (check in Section 4.2).
    Years after the last DOE year carry its capacity forward (capacity_year says which year was used)."""
    k = pd.read_csv(file).set_index("year")
    rows = []
    for g in GRIDS:
        cap, peak = k[f"cap_{g.lower()}_mw"], k[f"peak_{g.lower()}_mw"]
        for y in range(k.index.min() + 3, k.index.max() + 2):
            cy = min(y, k.index.max())
            e = peak.reindex([y - 1, y - 2, y - 3]).mean()
            rows.append({"grid": g, "year": y, "capacity_mw": cap[cy], "capacity_year": cy, "peak_prev3_mw": e,
                         "rm": (cap[cy] - e) / e,
                         "rm_same_year": (cap[y] - peak[y]) / peak[y] if y in peak.index else np.nan})
    return pd.DataFrame(rows)


def fuel_php(fuel=ELEC / "pinksheet_crude_coal_monthly.csv", fx=ELEC / "php_per_usd_monthly.csv"):
    """Monthly fuel prices in pesos (v5 Eq. 5, F_m): crude oil PHP/bbl and coal PHP/t."""
    f = pd.read_csv(fuel).merge(pd.read_csv(fx), on="month", how="inner")
    f["crude_php_bbl"] = f.crude_avg_usd_bbl * f.php_per_usd_avg
    f["coal_php_t"] = f.coal_aus_usd_mt * f.php_per_usd_avg
    return f[["month", "php_per_usd_avg", "crude_php_bbl", "coal_php_t"]]


def calendar(d, holidays=ELEC / "ph_holidays_2013_2026.csv"):
    """Calendar effects (v5 Eq. 5): month, day of week, public holidays (national days for all grids, NCR days
    for Luzon only), day type (weekday, saturday, sunday, holiday) and the five-minute dispatch indicator."""
    hol = pd.read_csv(holidays, parse_dates=["date"])
    nat = set(hol.date[hol.scope == "national"])
    ncr = set(hol.date[hol.scope == "ncr"])
    d = d.copy()
    d["month"] = d.date.dt.month
    d["dow"] = d.date.dt.dayofweek  # 0 = Monday
    d["holiday"] = d.date.isin(nat) | ((d.grid == "Luzon") & d.date.isin(ncr))
    d["day_type"] = np.select([d.holiday, d.dow == 6, d.dow == 5], ["holiday", "sunday", "saturday"], "weekday")
    d["five_min_dispatch"] = d.date >= FIVE_MIN_DISPATCH
    d["market_suspended"] = d.date.isin(pd.to_datetime(MARKET_SUSPENDED))
    return d


def estimation_sample(p):
    """The panel without the days of market suspension (administered prices), as v8 Section 4.2 asks."""
    return p[~p.market_suspended.astype(bool)].reset_index(drop=True)


def build_panel(daily, cdd):
    """Grid-day panel: daily prices with CDD (all bases), reserve margin, fuel in pesos and calendar."""
    p = daily.merge(cdd, on=["date", "grid"], how="left")
    p["year"] = p.date.dt.year
    p = p.merge(reserve_margin(), on=["grid", "year"], how="left")
    p["ym"] = p.date.dt.strftime("%Y-%m")
    p = p.merge(fuel_php().rename(columns={"month": "ym"}), on="ym", how="left").drop(columns="ym")
    p = calendar(p)
    return p.sort_values(["grid", "date"]).reset_index(drop=True)


def load_cdd(van_observed, ours_2026):
    """Observed daily CDD and temperatures by grid: Van's series (1950-2025) and ours from 2026 (same method and
    weights, scripts/check_electricity_inputs.py check 9)."""
    v = pd.read_csv(van_observed, parse_dates=["date"])
    o = pd.read_csv(ours_2026, parse_dates=["date"])
    cols = ["date", "grid"] + [f"CDD{b}" for b in BASES] + ["TMEAN", "TMAX", "TMIN"]
    return pd.concat([v[cols], o.loc[o.date > v.date.max(), cols]], ignore_index=True)
