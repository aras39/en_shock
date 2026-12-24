"""Total El Nino response of relative food prices in the Philippines, by food item (price note, Section 2.5).

SOAS asked for the total food price response estimated from past data, for food as a whole and for rice, as a
quarterly profile, to compare with the food prices that DEFINE-PH produces (retail food prices relative to the CPI).
This script estimates it from the PSA consumer price index (CPI), national and for 17 regions, January 1994 onwards,
for food, rice, corn, vegetables, fruits, fish and meat, each relative to the all-items CPI of the same area.

Equations (price note, Section 2.5):
  (5)  d ln(P^i_t / P_t) = a + sum_j w_j(theta) [B+ RONI+_{t-j} + B- RONI-_{t-j}] + lambda' Z_t + s_m(t) + e_t,
       j = 1..K (K = 12 months), RONI+ = max(RONI, 0), RONI- = min(RONI, 0); Z_t: change in the log oil price in
       pesos and in the log exchange rate (lags 0-3), changes in the export-ban indicator of the world rice price
       note (lags 0-6), the Rice Tariffication Law indicator, the change in the price-ceiling share, typhoon and
       flood exposure (lags 0-1); s: month effects. theta by profile estimation on a grid. Newey-West errors.
       The regional version adds region fixed effects and uses Driscoll-Kraay errors.
  (6)  E^i_q(x) = quarterly mean of exp(B+ sum_{s<=t} sum_j w_j(theta) RONI+_{s-j}(x)) - 1: the response of the
       relative price to a path x, against the neutral path (RONI = 0). The range: 1,000 draws of B+ from its
       estimated distribution.
  (7)  local projections, as a check of the timing: ln(P^i/P)_{t+h} - ln(P^i/P)_{t-1} = b_h RONI+_t + controls.

Checks: lag lengths K = 6, 18, 24; each strong episode (1997-98, 2015-16, 2023-24) left out in turn.

Inputs: data/prices/psa_cpi/psa_cpi_region_items_monthly.csv (PSA OpenSTAT, CPI 2018-based, tables 0012M4ACP22 and
0012M4ACP28; --refresh downloads them again), the controls of the F8 frame (src/prices/passthrough.py), the typhoon
and flood exposure of the agricultural code (--agri, default ../agri), and the forecast path (outputs/shared/path.csv,
or --path).

Outputs: outputs/prices/food_price_response/ (estimates, checks, local projections, profiles) and
outputs/delivery/food_price_response_define_ph.csv and food_price_response_estimates.csv for the workbook.

Run:  python scripts/helpers/food_price_response.py [--path PATH_CSV] [--agri AGRI_REPO] [--refresh]
"""
from __future__ import annotations

import argparse
import pathlib
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from prices import passthrough as PT  # noqa: E402
from prices import world_rice as W  # noqa: E402

CPI_FILE = ROOT / "data" / "prices" / "psa_cpi" / "psa_cpi_region_items_monthly.csv"
OUT = ROOT / "outputs" / "prices" / "food_price_response"
DELIVERY = ROOT / "outputs" / "delivery"
ITEMS = ["food", "rice", "corn", "veg", "fruits", "fish", "meat"]
NAMES = {"food": "Food", "rice": "Rice", "corn": "Corn", "veg": "Vegetables", "fruits": "Fruits", "fish": "Fish",
         "meat": "Meat"}
DELIVERED = ["fruits", "veg", "food", "rice"]
THETAS = np.round(np.arange(0.05, 0.96, 0.05), 2)
K = 12
SAMPLE = ("1994-03", "2025-12")
EPISODES = {"1997-98": ("1997-04", "1999-03"), "2015-16": ("2015-04", "2017-03"), "2023-24": ("2023-07", "2025-03")}
NQ = 11                       # quarters delivered from the first quarter of a path
SEED = 20261224
PSA = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2M/PI/CPI/2018NEW/"
PSA_ITEMS = {"0 - ALL ITEMS": "all", "01.1 - FOOD": "food", "01.1.1.12 - Rice": "rice", "01.1.1.16 - Corn": "corn",
             "01.1.3 - Fish and other seafood (ND)": "fish", "01.1.6 - Fruits and nuts (ND)": "fruits",
             "01.1.7 - Vegetables, tubers, plantains, cooking bananas and pulses (ND)": "veg",
             "01.1.2 - Meat and other parts of slaughtered land animals (ND)": "meat"}
# CPI regions and the regions of the agricultural controls (Negros Island Region: Western Visayas, as in the
# agricultural note; the National Capital Region has no agricultural controls and is left out)
REGIONS = {"Bangsamoro Autonomous Region in Muslim Mindanao (BARMM)": "BARMM",
           "Cordillera Administrative Region (CAR)": "CAR", "MIMAROPA Region": "MIMAROPA",
           "Negros Island Region (NIR)": "R06", "Region I (Ilocos Region)": "R01",
           "Region II (Cagayan Valley)": "R02", "Region III (Central Luzon)": "R03",
           "Region IV-A (CALABARZON)": "R04A", "Region IX (Zamboanga Peninsula)": "R09",
           "Region V (Bicol Region)": "R05", "Region VI (Western Visayas)": "R06",
           "Region VII (Central Visayas)": "R07", "Region VIII (Eastern Visayas)": "R08",
           "Region X (Northern Mindanao)": "R10", "Region XI (Davao Region)": "R11",
           "Region XII (SOCCSKSARGEN)": "R12", "Region XIII (Caraga)": "R13"}


def refresh_cpi():
    """Download the national and regional CPI of the items from PSA OpenSTAT."""
    import io
    import requests
    parts = []
    for table in ("0012M4ACP28.px", "0012M4ACP22.px"):
        meta = requests.get(PSA + table, timeout=60).json()
        var = {v["code"]: v for v in meta["variables"]}
        com = [c for c, t in zip(var["Commodity Description"]["values"], var["Commodity Description"]["valueTexts"])
               if t in PSA_ITEMS]
        per = [c for c, t in zip(var["Period"]["values"], var["Period"]["valueTexts"]) if t != "Ave"]
        query = {"query": [{"code": "Geolocation", "selection": {"filter": "all", "values": ["*"]}},
                           {"code": "Commodity Description", "selection": {"filter": "item", "values": com}},
                           {"code": "Year", "selection": {"filter": "all", "values": ["*"]}},
                           {"code": "Period", "selection": {"filter": "item", "values": per}}],
                 "response": {"format": "csv"}}
        r = requests.post(PSA + table, json=query, timeout=300)
        r.raise_for_status()
        d = pd.read_csv(io.BytesIO(r.content), encoding="latin-1", na_values=["..", "...", "."])
        parts.append(d.melt(id_vars=["Geolocation", "Commodity Description"], var_name="ym", value_name="v"))
    p = pd.concat(parts)
    p["month"] = pd.to_datetime(p["ym"], format="%Y %b").dt.to_period("M").astype(str)
    p["level"] = np.where(p["Geolocation"] == "PHILIPPINES", "national",
                          np.where(p["Geolocation"].str.match(r"^\.\.\.\."), "province", "region"))
    p["geo"] = p["Geolocation"].str.lstrip(".").str.strip()
    p["item"] = p["Commodity Description"].map(PSA_ITEMS)
    c = p[p["level"] != "province"].pivot_table(index=["level", "geo", "month"], columns="item", values="v").reset_index()
    c.to_csv(CPI_FILE, index=False)
    print(f"wrote {CPI_FILE} ({len(c)} rows, to {c['month'].max()})")


def controls():
    nat = PT.frame()
    nat = nat[nat.index >= pd.Period("1994-01", "M")].copy()
    nat["dl_fx"] = np.log(nat["php_per_usd"]).diff()
    ban = pd.Series(0.0, index=nat.index)
    for _, r in W.ban_intervals("main").iterrows():
        s = pd.Timestamp(r["start_date"])
        e = pd.Timestamp(r["end_date"]) if pd.notna(r["end_date"]) else s
        ban[(nat.index.start_time <= e) & (nat.index.end_time >= s)] = 1.0
    nat["d_ban"] = ban.diff()
    nat["rpos"] = nat["roni"].clip(lower=0)
    nat["rneg"] = nat["roni"].clip(upper=0)
    return nat[["roni", "rpos", "rneg", "dl_oil_php", "dl_fx", "d_ban", "d_rtl", "dd_ceiling"]]


def load(agri: pathlib.Path):
    nat = controls()
    c = pd.read_csv(CPI_FILE)
    c["month"] = pd.PeriodIndex(c["month"], freq="M")
    ty = pd.read_csv(agri / "data" / "processed" / "typhoon_region_quarter.csv")
    fl = pd.read_csv(agri / "data" / "processed" / "flood_region_quarter.csv")
    ty, fl = ty[ty["ecosystem"] == "total"], fl[fl["ecosystem"] == "total"]

    def prep(d):
        d = d.sort_values(["geo", "month"]).copy()
        for it in ITEMS:
            d[f"l_{it}"] = np.log(d[it] / d["all"])
            d[f"y_{it}"] = d[f"l_{it}"] - d.groupby("geo")[f"l_{it}"].shift(1)
        d["q"] = d["month"].map(lambda m: str(m.asfreq("Q")))
        return d.join(nat, on="month")

    n = prep(c[c["level"] == "national"].copy())
    n["typhoon"] = ty.groupby("period")["damage_index"].mean().reindex(n["q"]).values
    n["flood"] = fl.groupby("period")["flood_share"].mean().reindex(n["q"]).values
    g = c[(c["level"] == "region") & c["geo"].isin(REGIONS)].copy()
    g["code"] = g["geo"].map(REGIONS)
    g = prep(g)
    tyr = ty.set_index(["region_code", "period"])["damage_index"]
    flr = fl.set_index(["region_code", "period"])["flood_share"]
    g["typhoon"] = [tyr.get((r, q), np.nan) for r, q in zip(g["code"], g["q"])]
    g["flood"] = [flr.get((r, q), np.nan) for r, q in zip(g["code"], g["q"])]
    return n.reset_index(drop=True), g.reset_index(drop=True)


def cov(X, e, t, lag=12):
    """Newey-West (one series) or Driscoll-Kraay (panel) covariance: scores summed by month."""
    s = pd.DataFrame(X * e[:, None]).groupby(np.asarray(t)).sum().sort_index().values
    om = s.T @ s
    for k in range(1, lag + 1):
        g = s[k:].T @ s[:-k]
        om += (1 - k / (lag + 1)) * (g + g.T)
    xi = np.linalg.pinv(X.T @ X)
    return xi @ om @ xi


def design(d, dep, theta, k=K, panel=False, exclude=()):
    grp = d.groupby("geo") if panel else None
    lag = (lambda c, j: grp[c].shift(j)) if panel else (lambda c, j: d[c].shift(j))
    w = W.binomial_weights(theta, k)
    c = {"rpos": sum(wj * lag("rpos", j) for j, wj in zip(range(1, k + 1), w)),
         "rneg": sum(wj * lag("rneg", j) for j, wj in zip(range(1, k + 1), w))}
    for j in range(4):
        c[f"oil{j}"], c[f"fx{j}"] = lag("dl_oil_php", j), lag("dl_fx", j)
    for j in range(7):
        c[f"ban{j}"] = lag("d_ban", j)
    c["rtl"], c["ceiling"] = d["d_rtl"], d["dd_ceiling"]
    for j in range(2):
        c[f"ty{j}"], c[f"fl{j}"] = lag("typhoon", j), lag("flood", j)
    mon = d["month"].map(lambda m: m.month)
    for m in range(2, 13):
        c[f"m{m}"] = (mon == m).astype(float)
    X, y = pd.DataFrame(c), d[dep]
    ok = X.notna().all(axis=1) & y.notna() & (d["month"] >= pd.Period(SAMPLE[0], "M")) & \
        (d["month"] <= pd.Period(SAMPLE[1], "M"))
    for a, b in exclude:
        ok &= ~((d["month"] >= pd.Period(a, "M")) & (d["month"] <= pd.Period(b, "M")))
    X, y, t = X[ok], y[ok], d["month"][ok].astype(str)
    if panel:
        geo = d["geo"][ok]
        X, y = X - X.groupby(geo).transform("mean"), y - y.groupby(geo).transform("mean")
    else:
        X.insert(0, "const", 1.0)
    return y, X.loc[:, X.abs().sum() > 0], t


def estimate(d, dep, k=K, panel=False, exclude=()):
    best = None
    for th in THETAS:
        y, X, t = design(d, dep, th, k, panel, exclude)
        b, *_ = np.linalg.lstsq(X.values, y.values, rcond=None)
        e = y.values - X.values @ b
        if best is None or e @ e < best[0]:
            best = (e @ e, th, b, e, X, t)
    _, th, b, e, X, t = best
    V = cov(X.values, e, t)
    cols = list(X.columns)
    ip, ineg = cols.index("rpos"), cols.index("rneg")
    return dict(theta=float(th), b_pos=b[ip], se_pos=np.sqrt(V[ip, ip]), b_neg=b[ineg], se_neg=np.sqrt(V[ineg, ineg]),
                n=len(e))


def local_projection(d, it, panel=False, horizons=range(0, 25, 3)):
    grp = d.groupby("geo") if panel else None
    lag = (lambda c, j: grp[c].shift(j)) if panel else (lambda c, j: d[c].shift(j))
    lead = (lambda c, h: grp[c].shift(-h)) if panel else (lambda c, h: d[c].shift(-h))
    rows = []
    for h in horizons:
        y = lead(f"l_{it}", h) - lag(f"l_{it}", 1)
        c = {"shock": d["rpos"]}
        for j in range(1, 4):
            c[f"rpos{j}"], c[f"dy{j}"] = lag("rpos", j), lag(f"y_{it}", j)
        for j in range(4):
            c[f"rneg{j}"] = lag("rneg", j)
        for j in range(3):
            c[f"oil{j}"], c[f"fx{j}"], c[f"ban{j}"] = lag("dl_oil_php", j), lag("dl_fx", j), lag("d_ban", j)
        c["rtl"], c["ty"], c["fl"] = d["d_rtl"], d["typhoon"], d["flood"]
        mon = d["month"].map(lambda m: m.month)
        for m in range(2, 13):
            c[f"m{m}"] = (mon == m).astype(float)
        X = pd.DataFrame(c)
        ok = X.notna().all(axis=1) & y.notna() & (d["month"] >= pd.Period(SAMPLE[0], "M")) & \
            (d["month"] <= pd.Period(SAMPLE[1], "M"))
        X, yy, t = X[ok], y[ok], d["month"][ok].astype(str)
        if panel:
            geo = d["geo"][ok]
            X, yy = X - X.groupby(geo).transform("mean"), yy - yy.groupby(geo).transform("mean")
        else:
            X.insert(0, "const", 1.0)
        X = X.loc[:, X.abs().sum() > 0]
        b, *_ = np.linalg.lstsq(X.values, yy.values, rcond=None)
        e = yy.values - X.values @ b
        V = cov(X.values, e, t, lag=max(12, h + 1))
        i = list(X.columns).index("shock")
        rows.append(dict(item=it, data="regions" if panel else "national", horizon_months=h,
                         response_pct=100 * b[i], se_pct=100 * np.sqrt(V[i, i])))
    return rows


def monthly_paths(path_csv: pathlib.Path):
    """RONI+ by month for the forecast, the past episodes replayed and the unit path, with their first quarter."""
    out = {}
    p = pd.read_csv(path_csv)
    p.index = pd.PeriodIndex(p["date"].str[:7], freq="M")
    s = p["roni"].clip(lower=0)
    first = s[s > 0].index.min().asfreq("Q")
    idx = pd.period_range((first - 4).asfreq("M", "start"), (first + NQ + 4).asfreq("M", "end"), freq="M")
    out["forecast"] = (s.reindex(idx).fillna(0.0), first)
    roni = controls()["roni"]
    for name, (a, b) in W.EPISODE_PATHS.items():
        st = pd.Period(a, "Q")
        idx = pd.period_range((st - 4).asfreq("M", "start"), (st + NQ + 4).asfreq("M", "end"), freq="M")
        x = pd.Series(0.0, index=idx)
        m = (idx >= st.asfreq("M", "start")) & (idx <= pd.Period(b, "Q").asfreq("M", "end"))
        x[m] = roni.reindex(idx)[m].clip(lower=0)
        out[name] = (x, st)
    st = pd.Period("2001Q3", "Q")
    idx = pd.period_range((st - 4).asfreq("M", "start"), (st + NQ + 4).asfreq("M", "end"), freq="M")
    x = pd.Series(0.0, index=idx)
    x["2001-07":"2002-06"] = 1.0
    out["unit"] = (x, st)
    return out


def response(x, first, theta, b):
    prof = sum(wj * x.shift(j).fillna(0.0) for j, wj in zip(range(1, K + 1), W.binomial_weights(theta, K)))
    level = np.exp(np.cumsum(b * prof)) - 1
    q = level.groupby(level.index.asfreq("Q")).mean()
    return q.reindex(pd.period_range(first, periods=NQ, freq="Q"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", type=pathlib.Path, default=W.FORECAST_PATH)
    ap.add_argument("--agri", type=pathlib.Path, default=ROOT.parent / "agri")
    ap.add_argument("--forecast-label", default=None, help="label of the forecast path, e.g. 'C3S forecast (Dec 2026)'")
    ap.add_argument("--refresh", action="store_true", help="download the CPI from PSA OpenSTAT first")
    a = ap.parse_args(argv)
    if a.refresh:
        refresh_cpi()
    OUT.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    nat, reg = load(a.agri)
    data = {"national": nat, "regions": reg}

    est, rob = [], []
    for dname, d in data.items():
        for it in ITEMS:
            r = estimate(d, f"y_{it}", panel=dname == "regions")
            est.append(dict(item=it, data=dname, **r))
            for k in (6, 18, 24):
                rk = estimate(d, f"y_{it}", k=k, panel=dname == "regions")
                rob.append(dict(item=it, data=dname, K=k, theta=rk["theta"], b_pos=rk["b_pos"],
                                t_pos=rk["b_pos"] / rk["se_pos"]))
    E = pd.DataFrame(est)
    E["t_pos"], E["t_neg"] = E["b_pos"] / E["se_pos"], E["b_neg"] / E["se_neg"]
    E["el_nino_year_pct"] = 100 * (np.exp(12 * E["b_pos"]) - 1)    # 12 months of RONI+ = 1
    E.to_csv(OUT / "estimates.csv", index=False)
    pd.DataFrame(rob).to_csv(OUT / "robustness_lags.csv", index=False)

    loo = []
    for it in ITEMS:
        for ep, (a0, b0) in EPISODES.items():
            r = estimate(nat, f"y_{it}", exclude=[(a0, b0)])
            prof = sum(wj * nat["rpos"].shift(j) for j, wj in zip(range(1, K + 1), W.binomial_weights(r["theta"], K)))
            m = (nat["month"] >= pd.Period(a0, "M")) & (nat["month"] <= pd.Period(b0, "M"))
            loo.append(dict(item=it, episode=ep, window=f"{a0} to {b0}", theta=r["theta"], b_pos=r["b_pos"],
                            t_pos=r["b_pos"] / r["se_pos"],
                            predicted_pct=100 * (np.exp(r["b_pos"] * prof[m].sum()) - 1),
                            observed_pct=100 * (np.exp(nat.loc[m, f"y_{it}"].sum()) - 1)))
    pd.DataFrame(loo).to_csv(OUT / "leave_one_out.csv", index=False)

    lp = []
    for dname, d in data.items():
        for it in DELIVERED:
            lp += local_projection(d, it, panel=dname == "regions")
    pd.DataFrame(lp).to_csv(OUT / "local_projections.csv", index=False)

    paths = monthly_paths(a.path)
    if a.forecast_label:
        flabel = a.forecast_label
    else:                       # the label of the labour and rice deliveries, from config.yaml
        from stage1 import config as SC, delivery as DL
        flabel = DL.forecast_label(SC.load())
    labels = {"forecast": flabel, "1997-98": "1997-98", "2015-16": "2015-16", "2023-24": "2023-24",
              "unit": "unit RONI +1 (4 quarters from Q3)"}     # the path names of the labour and rice deliveries
    rng = np.random.default_rng(SEED)
    rows = []
    for dname in data:
        for it in DELIVERED:
            r = E[(E["item"] == it) & (E["data"] == dname)].iloc[0]
            draws = rng.normal(r["b_pos"], r["se_pos"], 1000)
            for key, (x, first) in paths.items():
                c = response(x, first, r["theta"], r["b_pos"])
                D = np.array([response(x, first, r["theta"], bb).values for bb in draws])
                for k, q in enumerate(c.index):
                    rows.append(dict(path=labels[key], item=NAMES[it], data=dname, scenario_q=str(q), step=k,
                                     E=c.iloc[k], E_p05=np.percentile(D[:, k], 5), E_p95=np.percentile(D[:, k], 95),
                                     significant=abs(r["t_pos"]) >= 1.96))
    P = pd.DataFrame(rows)
    P.to_csv(OUT / "profiles.csv", index=False)
    P.round(6).to_csv(DELIVERY / "food_price_response_define_ph.csv", index=False)
    E.assign(item=E["item"].map(NAMES)).round(6).to_csv(DELIVERY / "food_price_response_estimates.csv", index=False)
    pd.set_option("display.width", 200)
    print(E[["item", "data", "theta", "b_pos", "t_pos", "b_neg", "t_neg", "el_nino_year_pct"]].round(4).to_string())
    fc = P[(P["path"] == flabel) & (P["data"] == "national")]
    print(fc.pivot(index="item", columns="scenario_q", values="E").mul(100).round(1).to_string())


if __name__ == "__main__":
    main()
