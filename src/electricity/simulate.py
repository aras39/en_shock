"""Simulation of the electricity price shock (methodology v8, electricity note, Section 4.4), on the public-data
estimates of Eqs. (5) and (7) (src/electricity/equations.py) and Van's simulated daily CDD by draw (Eq. 3).

For each draw b and path x in {x_S, x_0}:
  1. CDD_b,g,d(x) from Van's tables (<CDD>_scenario, <CDD>_neutral; the grid's base temperature T*_g);
  2. daily demand (Eq. 7) and price (Eq. 5) predicted with the calendar effects at their latest level (change log E4:
     the demand-weighted mean of the Sep-Nov 2026 month effects in every month; "pattern" = the 2026 month effects,
     Dec <- Nov, Jan <- Feb, as a sensitivity), plus residuals matched by week (v8 §4.4), the same for x_S and x_0;
  3. WESM caps: the offer cap (PHP 32/kWh) on the daily price; the secondary cap (PHP 7.423/kWh when the mean price
     of the three previous days exceeds PHP 12.413/kWh) only if spc=True (change log E14, off by default);
  4. quarterly price weighted by demand (Eq. 8); shock S = P_q(x_S) / P_q(x_0) - 1 (Eq. 9); national shock with the
     grids' demand shares (Eq. 10).

Residuals (v8 §4.4): every draw's block year lies outside the estimation sample (2026), so each seven-day period of
the path is matched to the five seven-day periods of the sample that start within 15 days of the same calendar date
and have the closest neutral CDD (the three grids together, standardised), one of the five drawn at random, and its
price and demand residuals used in the order of its days, for the three grids at once. Where the sample has fewer
than MIN_CANDIDATES periods within 15 days (Dec to mid-Feb), the nearest periods by calendar date are used.

Bootstrap (change log E5): replicates of the 2026 sample by circular blocks of seven days within each calendar
month, the same days for the three grids; each replicate re-chooses the base temperature and both thresholds
(rule b) and gives its own residuals. Replicate b is paired with Van's draw b.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from electricity.cdd import BASES, GRIDS
from electricity.equations import censored_days, choose, fit, fit_tobit, search, tobit_search

OFFER_CAP = 32.0  # PHP/kWh (WESM offer price cap since 2014; daily price, v8 §4.4 step 3)
SPC, SPC_TRIGGER = 7.423, 12.413  # PHP/kWh (ERC Res. No. 26 s.2025)
LATEST_MONTHS = (9, 10, 11)  # months whose level is held in the simulation (change log E4)
PERIOD, WINDOW, N_CLOSEST, MIN_CANDIDATES = 7, 15, 5, 10
# Onset quarters set to zero in every draw, as for labour (config.yaml delivery.labour_zero of aras39/en_shock,
# alper-labour-fixes; v8 labour note "Onset quarters"): change log E18
ONSET_ZERO = {"forecast": ["2026Q2", "2026Q3"], "1997-98": ["1997Q2", "1997Q3"], "2015-16": ["2015Q2", "2015Q3"],
              "2023-24": ["2023Q3"], "unit": ["2001Q3"]}
DT = "C(day_type, Treatment('weekday'))"


@dataclass
class GridModel:
    """Estimated Eqs. (5) and (7) of one grid: base temperature, thresholds, coefficients, residuals by date."""
    grid: str
    base: int
    thr_demand: float | None
    thr_price: float | None
    demand: pd.Series
    price: pd.Series
    month_weights: pd.Series  # demand weights of the latest months (for the latest level)
    resid: pd.DataFrame       # date, u (price), v (log demand), censored on the 2026 sample days (u a lower bound
    #                           on censored days)

    def _part(self, p, month, day_type, cdd, thr, level):
        x = np.full(len(cdd), p["Intercept"])
        me = {int(k.split("[T.")[1][:-1]): v for k, v in p.items() if k.startswith("C(month)")}
        if level == "latest":
            x += sum(self.month_weights.get(m, 0) * me.get(m, 0.0) for m in self.month_weights.index)
        else:  # 2026 month pattern; months without data take the nearest estimated one (April: market
            fill = {12: 11, 1: 2, 4: 3}  # suspended 26 Mar - 30 Apr 2026, takes March)
            x += np.array([me.get(fill.get(m, m), 0.0) for m in month])
        for t in ("holiday", "saturday", "sunday"):
            x += p.get(f"{DT}[T.{t}]", 0.0) * (day_type == t)
        x += p["cdd"] * cdd
        if thr is not None:
            x += p["hinge"] * np.maximum(0.0, cdd - thr)
        return x

    def price_hat(self, month, day_type, cdd, level="latest"):
        return self._part(self.price, month, day_type, cdd, self.thr_price, level)

    def demand_hat(self, month, day_type, cdd, level="latest"):
        return np.exp(self._part(self.demand, month, day_type, cdd, self.thr_demand, level))


def estimate(panel, grid, base=None, rule="spc"):
    """Eqs. (7) and (5) for one grid, with the choices of steps 3.1-3.3 (rule b; price equation as a censored
    regression on the days with the secondary cap, change log E23; flat-not-falling above the threshold, E16). With
    base=None the base temperature is chosen by the demand equation (as in each bootstrap replicate)."""
    d = panel[panel.grid == grid].sort_values("date").reset_index(drop=True)
    t = search(d, "lnE", bases=BASES if base is None else [base])
    cd = choose(t)
    b = int(cd.base)
    pd_ = None if pd.isna(cd.pct) else float(cd.pct)
    rd, cE = fit(d, "lnE", b, pd_)
    cp = choose(tobit_search(d, b, rule))
    pp = None if pd.isna(cp.pct) else float(cp.pct)
    fp = fit_tobit(d, b, pp, rule)
    w = d[d.month.isin(LATEST_MONTHS)].groupby("month").demand_mwh.sum()
    m = GridModel(grid, b, cE, fp["threshold"], rd.params, fp["params"], w / w.sum(), None)
    return refit_residuals(m, panel, rule)


def refit_residuals(m: GridModel, full, rule="spc"):
    """Residuals of model m (fitted on a replicate) on the original 2026 days; on censored days u is a lower bound."""
    d = full[full.grid == m.grid].sort_values("date").reset_index(drop=True)
    cdd = d[f"CDD{m.base}"].to_numpy()
    u = d.price.to_numpy() - m.price_hat(d.month.to_numpy(), d.day_type.to_numpy(), cdd, level="pattern")
    v = np.log(d.demand_mwh.to_numpy()) - np.log(m.demand_hat(d.month.to_numpy(), d.day_type.to_numpy(), cdd,
                                                              level="pattern"))
    m.resid = pd.DataFrame({"date": d.date, "u": u, "v": v, "censored": censored_days(d, rule).to_numpy()})
    return m


def replicate_days(days, rng, length=PERIOD):
    """Circular blocks of `length` days within each calendar month (change log E5); returns positions in days."""
    days = pd.DatetimeIndex(days)
    out = []
    for _, idx in pd.Series(np.arange(len(days))).groupby(days.month):
        idx = idx.to_numpy()
        n = len(idx)
        starts = rng.integers(0, n, int(np.ceil(n / length)))
        out.append(np.concatenate([idx[(s + np.arange(length)) % n] for s in starts])[:n])
    return np.concatenate(out)


def bootstrap_models(panel, n, seed=0, rule="spc"):
    """n replicates: {grid: GridModel} each, re-estimated on resampled days, residuals on the original days."""
    rng = np.random.default_rng(seed)
    days = np.sort(panel.date.unique())
    reps = []
    for _ in range(n):
        sel = replicate_days(days, rng)
        bd = pd.DataFrame({"date": days[sel], "rid": np.arange(len(sel))})
        rp = bd.merge(panel, on="date").sort_values(["grid", "rid"]).reset_index(drop=True)
        reps.append({g: refit_residuals(estimate(rp, g, rule=rule), panel, rule) for g in GRIDS})  # on 2026 days
    return reps


def holiday_calendar(holidays_file):
    """National (and NCR) holidays by date for 2013-2026, and the fixed-date national holidays (month-day that is a
    national holiday in at least 10 of the 14 years) for dates outside the calendar."""
    h = pd.read_csv(holidays_file, parse_dates=["date"])
    nat = h[h.scope == "national"]
    md = nat.groupby(nat.date.dt.strftime("%m-%d")).date.apply(lambda s: s.dt.year.nunique())
    return set(nat.date), set(h.date[h.scope == "ncr"]), set(md[md >= 10].index), (h.date.min(), h.date.max())


def day_types(dates, grid, cal):
    nat, ncr, fixed, (lo, hi) = cal
    dates = pd.DatetimeIndex(dates)
    inside = (dates >= lo) & (dates <= hi + pd.offsets.YearEnd(0))
    hol = np.where(inside, dates.isin(list(nat)) | ((grid == "Luzon") & dates.isin(list(ncr))),
                   dates.strftime("%m-%d").isin(list(fixed)))
    dow = dates.dayofweek
    return np.select([hol, dow == 6, dow == 5], ["holiday", "sunday", "saturday"], "weekday")


SEASON_DAYS, MIN_ABOVE = 45, 10  # v8 §4.4: censored-day residuals from uncensored days of the same season


def censored_draw(res, day, rng):
    """Residual for a censored sample day (v8 §4.4): a draw from the uncensored residuals of the same grid within
    SEASON_DAYS of the calendar date that exceed the lower bound; the bound itself if fewer than MIN_ABOVE."""
    bound = res.at[day, "u"]
    doy = res.index.dayofyear
    dist = np.minimum(np.abs(doy - day.dayofyear), 365 - np.abs(doy - day.dayofyear))
    pool = res.u[(~res.censored) & (dist <= SEASON_DAYS) & (res.u > bound)]
    return rng.choice(pool.to_numpy()) if len(pool) >= MIN_ABOVE else bound


def match_residuals(sim_draw, models, sample_cdd, rng):
    """Residual paths (u, v) for one draw: by seven-day period of the path, the closest of the sample periods near
    the same calendar date (v8 §4.4). sim_draw: rows of one draw (date, grid, CDD<base>_neutral); sample_cdd: 2026
    daily CDD by grid at each model's base (index date, columns grids). Returns {grid: (u, v)} in date order."""
    dates = np.sort(sim_draw.date.unique())
    neut = sim_draw.pivot(index="date", columns="grid", values="cdd_neutral").loc[dates, GRIDS]
    sd = sample_cdd.std()
    sdays = sample_cdd.index
    # sample periods: start days with seven consecutive sample days
    ok = [i for i in range(len(sdays) - PERIOD + 1) if (sdays[i + PERIOD - 1] - sdays[i]).days == PERIOD - 1]
    s_start = sdays[ok]
    s_mean = np.stack([sample_cdd.iloc[i:i + PERIOD].mean().to_numpy() for i in ok])
    s_doy = s_start.dayofyear.to_numpy()
    res = {g: models[g].resid.set_index("date") for g in GRIDS}
    out = {g: (np.empty(len(dates)), np.empty(len(dates))) for g in GRIDS}
    for k in range(0, len(dates), PERIOD):
        blk = slice(k, min(k + PERIOD, len(dates)))
        tgt = neut.iloc[blk].mean().to_numpy()
        doy = pd.Timestamp(dates[k]).dayofyear
        dist_cal = np.minimum(np.abs(s_doy - doy), 365 - np.abs(s_doy - doy))
        cand = np.where(dist_cal <= WINDOW)[0]
        if len(cand) < MIN_CANDIDATES:
            cand = np.argsort(dist_cal)[:MIN_CANDIDATES]
        dist = (((s_mean[cand] - tgt) / sd.to_numpy()) ** 2).sum(1)
        pick = cand[rng.choice(np.argsort(dist)[:N_CLOSEST])]
        n = blk.stop - blk.start
        days = sdays[ok[pick]:ok[pick] + n]
        for g in GRIDS:
            r = res[g]
            out[g][0][blk] = [censored_draw(r, dd, rng) if r.at[dd, "censored"] else r.at[dd, "u"] for dd in days]
            out[g][1][blk] = r.v.reindex(days).to_numpy()
    return out


def apply_caps(price, spc=False):
    """Daily caps in date order (v8 §4.4 step 3)."""
    p = np.minimum(price, OFFER_CAP)
    if spc:
        p = p.copy()
        for i in range(3, len(p)):
            if p[i - 3:i].mean() > SPC_TRIGGER:
                p[i] = min(p[i], SPC)
    return p


def simulate_path(sim, models_by_draw, panel, cal, level="latest", spc=False, seed=0):
    """Daily simulated prices and demand of every draw for x_S and x_0, then quarterly prices and shocks by grid.
    sim: Van's simulated daily table of one path; models_by_draw: function draw -> {grid: GridModel}."""
    rng = np.random.default_rng(seed)
    rows, days_out = [], []
    for b, sd_ in sim.groupby("draw", sort=True):
        models = models_by_draw(b)
        sd_ = sd_.sort_values(["grid", "date"])
        g_rows = {}
        for g in GRIDS:
            x = sd_[sd_.grid == g]
            base = models[g].base
            g_rows[g] = x.assign(cdd_scenario=x[f"CDD{base}_scenario"], cdd_neutral=x[f"CDD{base}_neutral"])
        allg = pd.concat(g_rows.values())
        sample_cdd = pd.concat({g: panel[panel.grid == g].set_index("date")[f"CDD{models[g].base}"] for g in GRIDS},
                               axis=1)
        resid = match_residuals(allg, models, sample_cdd, rng)
        for g in GRIDS:
            x = g_rows[g].sort_values("date")
            m = models[g]
            dt = day_types(x.date, g, cal)
            mo = x.date.dt.month.to_numpy()
            u, v = resid[g]
            out = {"draw": b, "grid": g, "date": x.date.to_numpy()}
            for run in ("scenario", "neutral"):
                c = x[f"cdd_{run}"].to_numpy()
                out[f"P_{run}"] = apply_caps(m.price_hat(mo, dt, c, level) + u, spc)
                out[f"E_{run}"] = m.demand_hat(mo, dt, c, level) * np.exp(v)
            out["cdd_scenario"] = x.cdd_scenario.to_numpy()
            days_out.append(pd.DataFrame(out))
    daily = pd.concat(days_out, ignore_index=True)
    return daily


def quarterly(daily, weights):
    """Demand-weighted quarterly prices (Eq. 8), shocks by grid (Eq. 9) and the national shock (Eq. 10)."""
    d = daily.assign(quarter=pd.PeriodIndex(daily.date, freq="Q").astype(str),
                     PE_s=daily.P_scenario * daily.E_scenario, PE_n=daily.P_neutral * daily.E_neutral)
    q = d.groupby(["draw", "grid", "quarter"]).agg(PE_s=("PE_s", "sum"), E_s=("E_scenario", "sum"),
                                                   PE_n=("PE_n", "sum"), E_n=("E_neutral", "sum")).reset_index()
    q["P_scenario"], q["P_neutral"] = q.PE_s / q.E_s, q.PE_n / q.E_n
    q["S"] = q.P_scenario / q.P_neutral - 1
    nat = q.assign(w=q.grid.map(weights)).assign(wS=lambda x: x.w * x.S).groupby(["draw", "quarter"]).wS.sum()
    nat = nat.rename("S").reset_index().assign(grid="National")
    return pd.concat([q[["draw", "grid", "quarter", "P_scenario", "P_neutral", "S"]], nat], ignore_index=True)


def zero_onset(q, path):
    """Onset quarters of the path set to zero (prices kept; S = 0)."""
    q = q.copy()
    q.loc[q.quarter.isin(ONSET_ZERO.get(path, [])), "S"] = 0.0
    return q


def delivered(point, paired):
    """Central value = mean over the draws of the point run (equations fitted on all 2026 days, Van's main files);
    range and percentiles from the paired draws (weather, Stage 1 and price-equation uncertainty), as v8 §6 and Van's
    convention (change log E17)."""
    c = point[["path", "grid", "quarter", "central"]]
    r = paired[["path", "grid", "quarter", "central", "p05", "p10", "p50", "p90", "p95", "n_draws"]].rename(
        columns={"central": "mean_paired"})
    return c.merge(r, on=["path", "grid", "quarter"], how="outer")


def summarise(q):
    """Central (mean over draws), median, 5th/10th/90th/95th percentiles by grid and quarter."""
    g = q.groupby(["grid", "quarter"]).S
    return pd.DataFrame({"central": g.mean(), "p05": g.quantile(0.05), "p10": g.quantile(0.10),
                         "p50": g.median(), "p90": g.quantile(0.90), "p95": g.quantile(0.95),
                         "n_draws": g.size()}).reset_index()
