"""Pass-through of import prices to domestic rice prices: Equation F8 of the framework paper
("Bringing El Nino into the Central Bank's Macro-Financial Framework", Section 4.4), to calibrate
DEFINE-PH's rice import elasticity (SOAS request, via Alper, Nov 2026).

F8 as written: dln P^f_t = alpha + sum_k psi_k ONI_{t-k} + sum_k chi_k dln P^M_{t-k} + eps_t, with a
dummy for the Rice Tariffication Law (RTL) in the text. Estimated here, monthly, as

  dln P^r_t = alpha + delta D_t + B^R sum_{j=1..K} w_j(theta^R) RONI_{t-j}
              + sum_{k=0..K_M} [chi^pre_k (1 - D_t) + chi^post_k D_t] dln P^M_{t-k}
              + lambda' Z_t + s_{m(t)} + e_t                                                   (F8')

  dln P^M,$_t = a + sum_{j=0..J} beta_j dln P^W_{t-j} + s_{m(t)} + u_t                        (W)

Changes to F8 as written:
  1. The pass-through may differ before and after the RTL (D_t = 1 from March 2019): the import-price
     terms are interacted with D_t. A plain dummy only shifts the intercept.
  2. RONI instead of ONI, as in every channel, with the binomial lag profile of the agricultural note
     (A5; K = 12 months; timing theta^R by profile estimation), the "profile method" the paper names.
     The DMI enters only as a variant.
  3. P^r is the rice CPI sub-index (the food CPI as a check); P^M is the rice import unit value in
     pesos (PSA CIF value / net quantity, times BSP PHP/USD; data/prices/f8_inputs_monthly.csv).
  4. Equation (W) links the world price (Pink Sheet Viet Nam 5%) to the unit value in dollars, since
     the world rice shock fed into DEFINE-PH is the former. World to domestic: beta-bar * chi-bar.

chi-bar = sum_k chi_k is the pass-through: the change in the rice CPI, after K_M months, from a sustained
1% rise in the import price. Z: dln crude oil price in pesos (lags 0-2) and the change in the share of
the month under a mandated retail price ceiling (EO 39 of 2023, EO 118 of 2026). s: month-of-year
effects. Newey-West errors with the bandwidth rule of world_rice.py. Only numpy and pandas.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
import pandas as pd

from . import world_rice as W

PRICES = W.PRICES
DATA = W.DATA
CPI_DIR = PRICES / "psa_cpi"
CPI_SOURCES = ("psa_cpi_2018base_1994-01_2017-12_backcast.csv", "psa_cpi_2018base_2018-01_2026-10.csv")
CPI_ITEMS = {"0 - ALL ITEMS": "cpi_all", "01.1 - FOOD": "cpi_food", "01.1.1.12 - Rice": "cpi_rice"}
CPI_NATIONAL = CPI_DIR / "psa_cpi_national_monthly.csv"
F8_INPUTS = PRICES / "f8_inputs_monthly.csv"
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
                                       "Nov", "Dec"], 1)}
THETA_GRID = W.THETA_GRID
RTL_START = "2019-03"


# ------------------------------------------------------------------ data
def cpi_national(refresh: bool = False) -> pd.DataFrame:
    """National all-items, food and rice CPI (2018 = 100), monthly from January 1994. Extracted from the
    two PSA tables (the national rows are at the top) into psa_cpi_national_monthly.csv on first use."""
    if CPI_NATIONAL.exists() and not refresh:
        df = pd.read_csv(CPI_NATIONAL)
        return df.set_index(W._monthly_index(df.pop("month")))
    recs: dict[str, dict] = {}
    for f in CPI_SOURCES:
        raw = pd.read_csv(CPI_DIR / f, skiprows=1, nrows=60, dtype=str)
        raw.columns = [c.strip() for c in raw.columns]
        raw = raw[raw["Geolocation"].str.strip().str.upper().eq("PHILIPPINES")
                  & raw["Commodity Description"].str.strip().isin(CPI_ITEMS)]
        if len(raw) != len(CPI_ITEMS):
            raise ValueError(f"{f}: expected {len(CPI_ITEMS)} national rows, found {len(raw)}")
        for _, r in raw.iterrows():
            name = CPI_ITEMS[r["Commodity Description"].strip()]
            for c in raw.columns:
                m = re.fullmatch(r"(\d{4}) ([A-Z][a-z]{2})", c)
                if m and m.group(2) in MONTHS:
                    recs.setdefault(f"{m.group(1)}-{MONTHS[m.group(2)]:02d}", {})[name] = \
                        pd.to_numeric(r[c], errors="coerce")
    df = pd.DataFrame.from_dict(recs, orient="index").sort_index()
    df = df[list(CPI_ITEMS.values())]
    df.rename_axis("month").reset_index().to_csv(CPI_NATIONAL, index=False, float_format="%.6f")
    return df.set_index(W._monthly_index(df.index))


@lru_cache(maxsize=None)
def _index_monthly(name: str) -> pd.Series:
    if name == "roni":
        df = pd.read_csv(DATA / "indices" / "roni" / "roni_nino34_monthly_ersst.csv")
        s = pd.Series(pd.to_numeric(df["rel_ssta"], errors="coerce").to_numpy(float),
                      index=W._monthly_index(df["month"]))
    elif name == "dmi":
        df = pd.read_csv(DATA / "indices" / "dmi" / "dmi_had.csv", skipinitialspace=True)
        df.columns = df.columns.str.strip()
        s = pd.Series(pd.to_numeric(df["DMI"], errors="coerce").to_numpy(float),
                      index=pd.DatetimeIndex(pd.to_datetime(df["Date"])).to_period("M"))
    else:
        raise ValueError(name)
    return s.mask(s <= -9998).rename(name)


def index_monthly(name: str) -> pd.Series:
    """Monthly RONI (relative Nino-3.4) or DMI, as read by world_rice.index_quarterly."""
    return _index_monthly(name).copy()


def _log_import_price(level: pd.Series, ok: pd.Series, rule: str) -> pd.Series:
    """Log of an import price series with flagged months removed: 'interpolate' fills the gaps linearly
    in logs (interior gaps only), 'drop' leaves them missing (so the changes next to them drop out)."""
    x = np.log(level.where(ok & (level > 0)))
    if rule == "interpolate":
        return x.interpolate(limit_area="inside")
    if rule == "drop":
        return x
    raise ValueError(rule)


def frame(uv_rule: str = "interpolate") -> pd.DataFrame:
    """The monthly estimation frame: levels and the log changes used by F8' and (W)."""
    f8 = pd.read_csv(F8_INPUTS)
    f8 = f8.set_index(W._monthly_index(f8.pop("month")))
    cpi = cpi_national()
    pink = W.pink_sheet_monthly()
    idx = pd.period_range("1991-01", max(cpi.index.max(), f8.index.max()), freq="M")
    df = pd.DataFrame(index=idx)
    df = df.join(cpi).join(f8).join(pink[["rice_viet5", "rice_thai5", "oil"]])
    df["roni"] = index_monthly("roni").reindex(idx)
    df["dmi"] = index_monthly("dmi").reindex(idx)
    ok = df["uv_flag"].eq("ok")
    fx = df["php_per_usd"]
    ln_usd = _log_import_price(df["unit_value_usd_per_t"], ok, uv_rule)
    df["ln_pm_usd"] = ln_usd
    df["ln_pm"] = ln_usd + np.log(fx / 1000)                             # pesos per kg, CIF
    df["ln_pm_landed"] = df["ln_pm"] + np.log1p(df["tariff_applied_pct"] / 100)
    df.loc[df.index < pd.Period(RTL_START, "M"), "ln_pm_landed"] = np.nan  # the tariff did not bind NFA imports
    df["ln_pm_rel"] = df["ln_pm"] - np.log(df["cpi_all"])
    for c in ("rice", "food", "all"):
        df[f"dl_{c}"] = np.log(df[f"cpi_{c}"]).diff()
    df["dl_rice_rel"] = df["dl_rice"] - df["dl_all"]
    df["dl_rice_l1"] = df["dl_rice"].shift(1)          # lagged dependent variable, for the ARDL check
    for c in ("pm", "pm_usd", "pm_landed", "pm_rel"):
        df[f"dl_{c}"] = df[f"ln_{c}"].diff()
    df["dl_pw_viet"] = np.log(df["rice_viet5"].interpolate(limit_area="inside")).diff()
    df["dl_pw_thai"] = np.log(df["rice_thai5"]).diff()
    df["dl_pw_viet_php"] = df["dl_pw_viet"] + np.log(fx).diff()
    df["dl_oil_php"] = np.log(df["oil"] * fx).diff()
    df["dd_ceiling"] = df["d_price_ceiling"].diff()
    df["d_rtl"] = (df.index >= pd.Period(RTL_START, "M")).astype(float)
    return df


# ------------------------------------------------------------------ F8'
@dataclass(frozen=True)
class Spec:
    dep: str = "dl_rice"          # dl_rice, dl_food, dl_rice_rel
    pm: str = "dl_pm"             # dl_pm (CIF, pesos), dl_pm_landed, dl_pm_rel, dl_pw_viet_php (reduced form)
    K_M: int = 6                  # import-price lags 0..K_M
    K: int = 12                   # RONI lags 1..K, binomial profile
    dmi: bool = False
    oil_lags: int = 2             # dln oil in pesos, lags 0..oil_lags; -1 = none
    ceiling: bool = True
    extra: tuple = ()             # further controls, column names of frame()
    start: str = "1995-01"
    end: str = "2026-09"
    uv_rule: str = "interpolate"
    exclude: tuple = ()           # (first, last) month windows left out of the sample
    bandwidth: int | None = None  # Newey-West bandwidth; None = the rule of world_rice.newey_west
    label: str = "main"


def _regimes(df: pd.DataFrame, spec: Spec) -> bool:
    d = df.loc[spec.start:spec.end, "d_rtl"]
    return 0 < d.mean() < 1


def design(df: pd.DataFrame, spec: Spec, tR: float, tD: float | None = None):
    sl = slice(pd.Period(spec.start, "M"), pd.Period(spec.end, "M"))
    D = df["d_rtl"]
    cols: dict[str, pd.Series] = {"const": pd.Series(1.0, index=df.index)}
    two = _regimes(df, spec)
    if two:
        cols["rtl"] = D
    lag = lambda s, j: s.shift(j)  # noqa: E731
    cols["roni_profile"] = sum(w * lag(df["roni"], j) for j, w in
                               zip(range(1, spec.K + 1), W.binomial_weights(tR, spec.K)))
    if spec.dmi:
        cols["dmi_profile"] = sum(w * lag(df["dmi"], j) for j, w in
                                  zip(range(1, spec.K + 1), W.binomial_weights(tD, spec.K)))
    for k in range(spec.K_M + 1):
        x = lag(df[spec.pm], k)
        if two:
            cols[f"chi_pre_{k}"] = x * (1 - D)
            cols[f"chi_post_{k}"] = x * D
        else:
            cols[f"chi_{'post' if D.loc[sl].iloc[0] == 1 else 'pre'}_{k}"] = x
    for k in range(spec.oil_lags + 1):
        cols[f"oil_{k}"] = lag(df["dl_oil_php"], k)
    if spec.ceiling:
        cols["ceiling_change"] = df["dd_ceiling"]
    for c in spec.extra:
        cols[c] = df[c]
    month = pd.Series(df.index.month, index=df.index)
    for m in range(2, 13):
        cols[f"m{m:02d}"] = (month == m).astype(float)
    X = pd.DataFrame(cols).loc[sl]
    y = df[spec.dep].loc[sl]
    keep = X.notna().all(axis=1) & y.notna()
    for a, b in spec.exclude:
        keep &= ~((X.index >= pd.Period(a, "M")) & (X.index <= pd.Period(b, "M")))
    X, y = X[keep], y[keep]
    X = X.loc[:, (X != 0).any(axis=0) | (X.columns == "const")]
    if "ceiling_change" in X and X["ceiling_change"].abs().sum() == 0:
        X = X.drop(columns="ceiling_change")
    return y, X


def _ols(y, X):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    return b, e


@dataclass
class Fit:
    spec: object
    params: pd.Series
    cov: pd.DataFrame
    n: int
    sample: str
    r2: float
    theta_R: float | None = None
    theta_D: float | None = None
    on_grid_edge: bool = False
    profile: pd.DataFrame = field(default_factory=pd.DataFrame)
    resid: pd.Series = field(default_factory=pd.Series)

    @property
    def se(self) -> pd.Series:
        return pd.Series(np.sqrt(np.diag(self.cov)), index=self.params.index)

    def lincom(self, w: dict) -> tuple[float, float]:
        v = pd.Series(0.0, index=self.params.index)
        for k, x in w.items():
            v[k] = x
        return float(v @ self.params), float(np.sqrt(v @ self.cov @ v))


def _fit(y: pd.Series, X: pd.DataFrame, spec, bandwidth=None, **kw) -> Fit:
    b, e = _ols(y.to_numpy(float), X.to_numpy(float))
    V = W.newey_west(X.to_numpy(float), e, bandwidth)
    r2 = 1 - (e @ e) / (((y - y.mean()) ** 2).sum())
    return Fit(spec=spec, params=pd.Series(b, index=X.columns), cov=pd.DataFrame(V, X.columns, X.columns),
               n=len(y), sample=f"{y.index[0]}-{y.index[-1]}", r2=float(r2),
               resid=pd.Series(e, index=y.index), **kw)


def estimate(df: pd.DataFrame, spec: Spec, grid=THETA_GRID, bandwidth=None) -> Fit:
    """Profile estimation of theta^R (and theta^D with the DMI) by the residual sum of squares; then OLS
    with Newey-West errors at the chosen timing."""
    rows = []
    for tR in grid:
        for tD in (grid if spec.dmi else [None]):
            y, X = design(df, spec, tR, tD)
            _, e = _ols(y.to_numpy(float), X.to_numpy(float))
            rows.append(dict(theta_R=tR, theta_D=tD, rss=float(e @ e), n=len(y)))
    prof = pd.DataFrame(rows)
    best = prof.loc[prof.rss.idxmin()]
    tR, tD = float(best.theta_R), (float(best.theta_D) if spec.dmi else None)
    y, X = design(df, spec, tR, tD)
    edge = tR in (grid[0], grid[-1]) or (spec.dmi and tD in (grid[0], grid[-1]))
    bandwidth = spec.bandwidth if bandwidth is None else bandwidth
    return _fit(y, X, spec, bandwidth, theta_R=tR, theta_D=tD, on_grid_edge=bool(edge), profile=prof)


def regimes_of(fit: Fit) -> list[str]:
    return [r for r in ("pre", "post") if f"chi_{r}_0" in fit.params]


def passthrough(fit: Fit, regime: str = "post", z: float = 1.645) -> pd.DataFrame:
    """chi_k and the cumulative pass-through after h months, with Newey-West errors and a 90% interval."""
    K_M = fit.spec.K_M
    rows = []
    for h in range(K_M + 1):
        c, cs = fit.lincom({f"chi_{regime}_{h}": 1.0})
        t, ts = fit.lincom({f"chi_{regime}_{k}": 1.0 for k in range(h + 1)})
        rows.append(dict(regime=regime, months_after=h, chi=c, chi_se=cs, cumulative=t, cumulative_se=ts,
                         cumulative_lo90=t - z * ts, cumulative_hi90=t + z * ts))
    return pd.DataFrame(rows)


def quarterly(fit: Fit, regime: str = "post", z: float = 1.645) -> pd.DataFrame:
    """The monthly lag profile converted to quarters, for quarterly DEFINE-PH (note 2.4): a sustained 1% rise
    in the import price from the first month of quarter 0. The rice CPI of a quarter is the mean of its three
    months, so the cumulative pass-through of quarter n is the mean of the monthly cumulative pass-through
    over months 3n..3n+2 (all of chi_0..chi_K_M from month K_M on). quarterly_coef is its increase from the
    quarter before: the coefficient of the quarterly change in the import price lagged n quarters."""
    K_M = fit.spec.K_M
    rows, prev = [], {}
    for n in range(int(np.ceil((K_M + 1) / 3))):
        w = {}
        for h in range(3 * n, 3 * n + 3):
            for k in range(min(h, K_M) + 1):
                w[f"chi_{regime}_{k}"] = w.get(f"chi_{regime}_{k}", 0.0) + 1 / 3
        c, cs = fit.lincom(w)
        q, qs = fit.lincom({k: w.get(k, 0.0) - prev.get(k, 0.0) for k in set(w) | set(prev)})
        rows.append(dict(regime=regime, quarter_after=n, cumulative=c, cumulative_se=cs,
                         cumulative_lo90=c - z * cs, cumulative_hi90=c + z * cs, quarterly_coef=q, quarterly_coef_se=qs))
        prev = w
    return pd.DataFrame(rows)


def total(fit: Fit, regime: str = "post") -> tuple[float, float]:
    return fit.lincom({f"chi_{regime}_{k}": 1.0 for k in range(fit.spec.K_M + 1)})


def roni_effect(fit: Fit) -> tuple[float, float, float]:
    """B^R (log change of the rice CPI per month of RONI at +1, summed over the lags), its error and the
    mean lag in months."""
    b, s = fit.lincom({"roni_profile": 1.0})
    w = W.binomial_weights(fit.theta_R, fit.spec.K)
    return b, s, float(w @ np.arange(1, fit.spec.K + 1))


# ------------------------------------------------------------------ (W): world price -> import unit value
@dataclass(frozen=True)
class WSpec:
    dep: str = "dl_pm_usd"
    pw: str = "dl_pw_viet"        # dl_pw_viet (main), dl_pw_thai
    J: int = 4                    # world-price lags 0..J
    start: str = RTL_START
    end: str = "2026-09"
    uv_rule: str = "interpolate"
    label: str = "main"


def world_design(df: pd.DataFrame, ws: WSpec):
    sl = slice(pd.Period(ws.start, "M"), pd.Period(ws.end, "M"))
    cols = {"const": pd.Series(1.0, index=df.index)}
    for j in range(ws.J + 1):
        cols[f"beta_{j}"] = df[ws.pw].shift(j)
    month = pd.Series(df.index.month, index=df.index)
    for m in range(2, 13):
        cols[f"m{m:02d}"] = (month == m).astype(float)
    X = pd.DataFrame(cols).loc[sl]
    y = df[ws.dep].loc[sl]
    keep = X.notna().all(axis=1) & y.notna()
    return y[keep], X[keep]


def estimate_world(df: pd.DataFrame, ws: WSpec, bandwidth=None) -> Fit:
    y, X = world_design(df, ws)
    return _fit(y, X, ws, bandwidth)


def world_passthrough(fit: Fit, z: float = 1.645) -> pd.DataFrame:
    rows = []
    for h in range(fit.spec.J + 1):
        c, cs = fit.lincom({f"beta_{h}": 1.0})
        t, ts = fit.lincom({f"beta_{j}": 1.0 for j in range(h + 1)})
        rows.append(dict(months_after=h, beta=c, beta_se=cs, cumulative=t, cumulative_se=ts,
                         cumulative_lo90=t - z * ts, cumulative_hi90=t + z * ts))
    return pd.DataFrame(rows)


def world_total(fit: Fit) -> tuple[float, float]:
    return fit.lincom({f"beta_{j}": 1.0 for j in range(fit.spec.J + 1)})
