"""Demand and price equations of the electricity channel (methodology v8, electricity note, Sections 4.2-4.3),
estimated by grid on the daily panel (src/electricity/panel.py).

Eq. (7): ln E_gd = a_gy + s_gm + o_g,dow + eta CDD_gd + eta~ max(0, CDD_gd - c*E_g) + v_gd
Eq. (5): P_gd = alpha_gy + s_gm + o_g,dow + beta CDD_gd + delta max(0, CDD_gd - c*_g) + u_gd   (public-data form)
The base temperature T*_g (22-26 C) and the demand threshold c*E_g (a percentile of CDD_gd) are chosen together by
the fit of Eq. (7); with T*_g fixed, the price threshold c*_g is chosen by the fit of Eq. (5). In both, a hinge is
kept only if it improves the AIC by at least MIN_GAIN over the same equation without it (change log E10, E12).

Year effects enter only when the sample has more than one year: the public IEMOP data cover 2026 only (change log
E1); the BSP history would bring them back, with the reserve-margin interaction and fuel prices. Standard errors:
Newey-West (v8 Section 4.2).
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from electricity.cdd import BASES

NW_LAGS = 7  # Newey-West lags (days): one week of serial correlation
PCTS = tuple(range(10, 95, 5))  # percentiles of CDD_gd tried as thresholds (10th-90th)
MIN_GAIN = 2.0  # AIC points a hinge must gain to be kept (Ginevra, 29 Dec: option b)


def calendar_terms(d):
    """Calendar effects of Eqs. (5) and (7): year (if more than one), calendar month, day type."""
    terms = ["C(month)", "C(day_type, Treatment('weekday'))"]
    if d.year.nunique() > 1:
        terms.insert(0, "C(year)")
    return terms


def fit(d, y, base, pct=None):
    """Eq. (7) (y = "lnE") or Eq. (5) by OLS (y = "price") for one grid at base temperature `base`, with the
    threshold at percentile `pct` of CDD (None: no hinge). Returns the statsmodels result and the threshold."""
    d = d.assign(lnE=np.log(d.demand_mwh), cdd=d[f"CDD{base}"])
    rhs = calendar_terms(d) + ["cdd"]
    c = None
    if pct is not None:
        c = float(np.percentile(d.cdd, pct))
        d["hinge"] = np.maximum(0.0, d.cdd - c)
        rhs.append("hinge")
    res = smf.ols(f"{y} ~ " + " + ".join(rhs), data=d).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
    return res, c


def fit_demand(d, base, pct=None):
    return fit(d, "lnE", base, pct)


def search(d, y, bases=BASES, pcts=PCTS):
    """Fit the equation for every base temperature and threshold (and without hinge) for one grid. dAIC is
    measured from the best fit overall (n ln(SSR/n) + 2k)."""
    rows = []
    for b in bases:
        for pct in (None, *pcts):
            res, c = fit(d, y, b, pct)
            row = {"base": b, "pct": pct, "threshold": c, "n": int(res.nobs), "k": int(res.df_model + 1),
                   "ssr": res.ssr, "r2": res.rsquared, "coef": res.params["cdd"], "se": res.bse["cdd"]}
            if pct is not None:
                row.update(coef_hinge=res.params["hinge"], se_hinge=res.bse["hinge"])
            rows.append(row)
    t = pd.DataFrame(rows)
    t["aic"] = t.n * np.log(t.ssr / t.n) + 2 * t.k
    t["daic"] = t.aic - t.aic.min()
    return t


def demand_search(d, bases=BASES, pcts=PCTS):
    return search(d, "lnE", bases, pcts)


def choose(t, min_gain=MIN_GAIN):
    """Chosen specification: the best fit with a hinge (lowest SSR: same number of parameters) if its AIC is at
    least `min_gain` below the best fit without one; otherwise the best fit without a hinge (min_gain=-inf: v8 as
    written, always a hinge)."""
    h, nh = t[t.pct.notna()], t[t.pct.isna()]
    bh, bnh = h.loc[h.ssr.idxmin()], nh.loc[nh.ssr.idxmin()]
    return bh if bh.aic <= bnh.aic - min_gain else bnh


# ---------------------------------------------------------------- censored price equation (v8 Section 4.2)
def censored_days(d, rule):
    """Days treated as censored (true price >= observed daily price), change log E2:
    - "spc":   days on which the secondary price cap was imposed (v8 as written). The public files do not say
               when; on the 2026 days where the trigger proxy fires, prices stay far above the SPC, so none.
    - "cap12": days with at least 12 intervals (one hour) at the offer cap (sensitivity: price without the cap);
    - "cap1":  days with at least one interval at the offer cap (sensitivity)."""
    if rule == "spc":
        return d.get("spc_imposed", pd.Series(False, index=d.index)).astype(bool)
    if rule == "cap12":
        return d.n_at_offer_cap >= 12
    if rule == "cap1":
        return d.n_at_offer_cap >= 1
    raise ValueError(rule)


def _tobit_parts(theta, y, X, cens):
    """Log-likelihood by day and its scores for a regression with right-censoring at the observed value."""
    from scipy.stats import norm
    b, s = theta[:-1], np.exp(theta[-1])
    z = (y - X @ b) / s
    ll = np.where(cens, norm.logsf(z), norm.logpdf(z) - np.log(s))
    lam = np.exp(norm.logpdf(z) - norm.logsf(z))  # inverse Mills ratio for the censored days
    gb = np.where(cens, lam, z) / s
    gs = np.where(cens, lam * z, z ** 2 - 1)
    return ll, np.column_stack([X * gb[:, None], gs])


def fit_tobit(d, base, pct=None, rule="spc", lags=NW_LAGS):
    """Eq. (5) as a censored regression (Tobit with the observed daily price as lower bound on censored days).
    Newey-West (sandwich) standard errors on the daily scores. With no censored day it equals OLS (with the ML
    variance). Returns a dict with params, se, loglik, aic, n_censored, sigma and the threshold."""
    from scipy.optimize import minimize
    import patsy
    d = d.sort_values("date").assign(cdd=lambda x: x[f"CDD{base}"])
    rhs = calendar_terms(d) + ["cdd"]
    c = None
    if pct is not None:
        c = float(np.percentile(d.cdd, pct))
        d["hinge"] = np.maximum(0.0, d.cdd - c)
        rhs.append("hinge")
    y, X = patsy.dmatrices("price ~ " + " + ".join(rhs), d, return_type="dataframe")
    names, y, X = list(X.columns), y.to_numpy().ravel(), X.to_numpy()
    cens = censored_days(d, rule).to_numpy()
    b0, *_ = np.linalg.lstsq(X, y, rcond=None)
    th0 = np.append(b0, np.log((y - X @ b0).std()))
    obj = lambda t: -_tobit_parts(t, y, X, cens)[0].sum()  # noqa: E731
    jac = lambda t: -_tobit_parts(t, y, X, cens)[1].sum(0)  # noqa: E731
    r = minimize(obj, th0, jac=jac, method="BFGS", options={"maxiter": 5000})
    th = r.x
    converged = bool(np.abs(jac(th)).max() < 1e-3)  # judged by the gradient (BFGS can stop on precision loss)
    ll, g = _tobit_parts(th, y, X, cens)
    # Hessian by finite differences of the analytic gradient; Bartlett-weighted (Newey-West) score covariance
    k, eps = len(th), 1e-5
    H = np.column_stack([(jac(th + eps * np.eye(k)[j]) - jac(th - eps * np.eye(k)[j])) / (2 * eps) for j in range(k)])
    H = (H + H.T) / 2
    S = g.T @ g
    for l in range(1, lags + 1):
        G = g[l:].T @ g[:-l]
        S += (1 - l / (lags + 1)) * (G + G.T)
    Hi = np.linalg.inv(H)
    V = Hi @ S @ Hi
    se = np.sqrt(np.diag(V))
    p = pd.Series(th[:-1], index=names)
    return {"params": p, "se": pd.Series(se[:-1], index=names), "sigma": float(np.exp(th[-1])),
            "loglik": float(ll.sum()), "aic": float(-2 * ll.sum() + 2 * k), "n": len(y),
            "n_censored": int(cens.sum()), "threshold": c, "converged": converged}


def tobit_search(d, base, rule, pcts=PCTS):
    """Censored Eq. (5) for every threshold and without one; dAIC from the best fit (same rule as OLS)."""
    rows = []
    for pct in (None, *pcts):
        f = fit_tobit(d, base, pct, rule)
        row = {"base": base, "pct": pct, "threshold": f["threshold"], "rule": rule, "n": f["n"],
               "n_censored": f["n_censored"], "aic": f["aic"], "ssr": -f["loglik"], "sigma": f["sigma"],
               "coef": f["params"]["cdd"], "se": f["se"]["cdd"], "converged": f["converged"]}
        if pct is not None:
            row.update(coef_hinge=f["params"]["hinge"], se_hinge=f["se"]["hinge"])
        rows.append(row)
    t = pd.DataFrame(rows)
    t["daic"] = t.aic - t.aic.min()
    return t
