"""Does El Nino raise the probability of a rice export ban? With the Eq. (1) coefficients and their intervals
(Alper, Dec 2026). The shocks with and without a ban are step 08's (outputs/prices/world_rice/shocks.csv).

1. Ban risk. Binary models of the ban indicator of Eq. (1) (India, Thailand, Viet Nam, main traded rice; any day
   of the quarter) on the RONI, quarterly 1960Q1-2025Q4:
     in force  P(B_q = 1)                              all quarters
     onset     P(B_q = 1 | B_{q-1} = 0)                quarters without a ban in the previous quarter
   each with the RONI of the same quarter (RONI_q) or the mean RONI of the previous four quarters (RONI_{q-1..q-4},
   the harvest channel: drought, then a poor harvest, then a ban). Logit (main) and probit; with a trend as a
   check; from 1990 as a check. Standard errors: maximum likelihood and Newey-West (bans last several quarters,
   so the in-force indicator is persistent). With so few events (8 onsets) the p-values that rely least on
   asymptotics are the likelihood-ratio test and a circular-shift permutation test: the RONI series is shifted
   against the ban series by every offset of at least 8 quarters, which keeps the persistence of both, and the
   p-value is the share of shifts with a slope at least as large (one-sided, El Nino raises the risk).
   Also the plain table: share of quarters with a ban, and onset rate, in El Nino quarters (RONI_q >= 0.5) and
   the rest, with Fisher's exact test.

2. Eq. (1) coefficients: B^R and the ban coefficient, with Newey-West 90% and 95% intervals.

Run:  python scripts/helpers/prices_ban_risk.py
Writes outputs/prices/world_rice/ban_risk/: ban_models.csv, ban_table.csv, coefficients_ci.csv, summary.txt
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import optimize, stats  # noqa: E402

from prices import world_rice as W  # noqa: E402

OUT = W.OUTPUTS / "prices" / "world_rice" / "ban_risk"      # set again from --config in main()
START, END = "1960Q1", "2025Q4"
MIN_SHIFT = 8
HAC_LAGS = 4


# ---------------------------------------------------------------- binary models
def _cdf(link, z):
    return 1 / (1 + np.exp(-z)) if link == "logit" else stats.norm.cdf(z)


def fit_binary(y, X, link):
    """ML fit; returns b, ML covariance, Newey-West (sandwich) covariance, log-likelihood."""
    def nll(b):
        p = np.clip(_cdf(link, X @ b), 1e-12, 1 - 1e-12)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p)).sum()
    b = optimize.minimize(nll, np.zeros(X.shape[1]), method="BFGS", options={"gtol": 1e-8}).x
    z = X @ b
    p = np.clip(_cdf(link, z), 1e-12, 1 - 1e-12)
    dens = p * (1 - p) if link == "logit" else stats.norm.pdf(z)
    w = dens / (p * (1 - p))                                  # score weight: s_i = w_i (y_i - p_i) x_i
    S = X * (w * (y - p))[:, None]
    I = (X * (w * dens)[:, None]).T @ X                       # expected information
    H = np.linalg.inv(I)
    om = S.T @ S
    for k in range(1, HAC_LAGS + 1):
        g = S[k:].T @ S[:-k]
        om += (1 - k / (HAC_LAGS + 1)) * (g + g.T)
    return b, H, H @ om @ H, -nll(b)


def slope_only(y, x, link, extra=None):
    X = np.column_stack([np.ones(len(y)), x] + ([] if extra is None else [extra]))
    return fit_binary(y, X, link)[0][1]


def binary_row(outcome, pred, link, y, x, extra=None, extra_name=""):
    ok = np.isfinite(y) & np.isfinite(x) & (np.isfinite(extra) if extra is not None else True)
    y, x = y[ok], x[ok]
    e = extra[ok] if extra is not None else None
    X = np.column_stack([np.ones(len(y)), x] + ([] if e is None else [e]))
    b, V, Vh, ll = fit_binary(y, X, link)
    X0 = X[:, [0] + ([2] if e is not None else [])]
    ll0 = fit_binary(y, X0, link)[3]
    se, seh = np.sqrt(V[1, 1]), np.sqrt(Vh[1, 1])
    # circular shifts of the RONI against the ban series (the control, a trend, stays in place)
    n = len(y)
    shifts = range(MIN_SHIFT, n - MIN_SHIFT + 1)
    sl = np.array([slope_only(y, np.roll(x, s), link, e) for s in shifts])
    Xbar = X.copy()
    p0 = _cdf(link, X @ b)
    Xbar[:, 1] = x + 1
    ame = float(np.mean(_cdf(link, Xbar @ b) - p0))            # +1 RONI, average over the sample
    at = lambda r: float(_cdf(link, b[0] + b[1] * r + (b[2] * np.mean(e) if e is not None else 0)))
    return dict(outcome=outcome, predictor=pred, link=link, controls=extra_name or "none", n=n,
                events=int(y.sum()), coef=b[1], se_ml=se, se_hac=seh,
                ci90_lo=b[1] - 1.645 * seh, ci90_hi=b[1] + 1.645 * seh,
                ci95_lo=b[1] - 1.96 * seh, ci95_hi=b[1] + 1.96 * seh,
                p_wald_ml=W.p_value(b[1] / se), p_wald_hac=W.p_value(b[1] / seh),
                p_lr=float(stats.chi2.sf(2 * (ll - ll0), 1)),
                p_perm_one_sided=float(np.mean(sl >= b[1])), n_shifts=len(sl),
                ame_pp_per_roni=100 * ame, prob_roni0_pct=100 * at(0.0), prob_roni2_pct=100 * at(2.0))


def ban_models(start=START):
    """Binary models and the plain table for the main ban indicator, from `start`."""
    d = W.build("rice_thai5", "muv", START, END)
    f = d.frame[d.frame.index >= pd.Period(start, "Q")]
    q = f.index
    r = W.index_quarterly("roni")
    B = f["ban"].to_numpy(float)
    prev = W.ban_indicator(q - 1, "main", "any").to_numpy(float)
    roni_q = r.reindex(q).to_numpy(float)
    roni_prev = np.mean([r.reindex(q - j).to_numpy(float) for j in range(1, 5)], axis=0)
    trend = f["t"].to_numpy(float)
    risk = prev == 0
    onset = ((B == 1) & risk).astype(float)
    rows = []
    for link in ("logit", "probit"):
        for pred, x in (("RONI_q", roni_q), ("RONI_q-1..q-4", roni_prev)):
            rows.append(binary_row("in force", pred, link, B, x))
            rows.append(binary_row("onset", pred, link, onset[risk], x[risk]))
            if link == "logit":
                rows.append(binary_row("in force", pred, link, B, x, trend, "trend"))
                rows.append(binary_row("onset", pred, link, onset[risk], x[risk], trend[risk], "trend"))
    out = pd.DataFrame(rows)
    out.insert(1, "sample", f"{q.min()}-{q.max()}")
    en = roni_q >= 0.5
    tab = []
    for name, y, m in (("in force", B, np.ones(len(B), bool)), ("onset", onset, risk)):
        a, b_ = int(y[m & en].sum()), int((m & en).sum())
        c, dd = int(y[m & ~en].sum()), int((m & ~en).sum())
        _, pf = stats.fisher_exact([[a, b_ - a], [c, dd - c]], alternative="greater")
        tab.append(dict(sample=f"{q.min()}-{q.max()}", outcome=name,
                        el_nino_quarters=b_, el_nino_events=a, el_nino_rate_pct=100 * a / b_,
                        other_quarters=dd, other_events=c, other_rate_pct=100 * c / dd, p_fisher_one_sided=pf))
    onsets = pd.DataFrame({"quarter": q[onset == 1].astype(str), "roni_q": roni_q[onset == 1],
                           "roni_prev4": roni_prev[onset == 1]})
    return out, pd.DataFrame(tab), onsets


# ---------------------------------------------------------------- Eq. (1) and the shocks
def coef_rows(f):
    rows = []
    for k, name in (("BR", "B^R (sustained +1 RONI)"), ("ban", "ban coefficient (lambda_b)")):
        b, s = float(f.params[k]), float(f.se[k])
        pct = lambda v: 100 * (np.exp(v) - 1)
        rows.append(dict(term=name, coef=b, se_nw=s, p=W.p_value(b / s),
                         ci90_lo=b - 1.645 * s, ci90_hi=b + 1.645 * s, ci95_lo=b - 1.96 * s, ci95_hi=b + 1.96 * s,
                         pct=pct(b), pct90_lo=pct(b - 1.645 * s), pct90_hi=pct(b + 1.645 * s),
                         pct95_lo=pct(b - 1.96 * s), pct95_hi=pct(b + 1.96 * s), theta_R=f.theta_R, n=f.n,
                         sample=f.sample))
    return rows


def main(argv=None):
    global OUT
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", help="config file (default: config.yaml): paths of the inputs and outputs")
    a = ap.parse_args(argv)
    W.configure(a.config)
    OUT = W.OUTPUTS / "prices" / "world_rice" / "ban_risk"
    OUT.mkdir(parents=True, exist_ok=True)
    W.BAN_FORM = "any"

    models, tables = [], []
    for start in (START, "1990Q1"):
        m, t, o = ban_models(start)
        models.append(m)
        tables.append(t)
        if start == START:
            onsets = o
    models, tables = pd.concat(models, ignore_index=True), pd.concat(tables, ignore_index=True)
    d = W.build("rice_thai5", "muv", START, END)
    coefs = pd.DataFrame(coef_rows(W.estimate(d, W.Spec())))
    models.round(5).to_csv(OUT / "ban_models.csv", index=False)
    tables.round(5).to_csv(OUT / "ban_table.csv", index=False)
    coefs.round(5).to_csv(OUT / "coefficients_ci.csv", index=False)

    pd.set_option("display.width", 250, "display.max_rows", 200, "display.max_columns", 40)
    key = models[(models.link == "logit") & (models.controls == "none")]
    cols = ["sample", "outcome", "predictor", "n", "events", "coef", "se_hac", "ci95_lo", "ci95_hi",
            "p_wald_hac", "p_lr", "p_perm_one_sided", "ame_pp_per_roni", "prob_roni0_pct", "prob_roni2_pct"]
    lines = ["1. Does El Nino raise the probability of an export ban? Logit, no controls "
             "(probit and trend versions in ban_models.csv)",
             key[cols].round(3).to_string(index=False), "",
             "Ban quarters and onsets in El Nino quarters (RONI_q >= 0.5) and the rest",
             tables.round(3).to_string(index=False), "",
             "Ban onsets and the RONI", onsets.round(2).to_string(index=False), "",
             "2. Eq. (1) coefficients, Newey-West intervals",
             coefs.round(4).to_string(index=False), "",
             "The shocks with and without a ban (S, S_upper_ban) are step 08's: outputs/prices/world_rice/shocks.csv"]
    txt = "\n".join(lines)
    (OUT / "summary.txt").write_text(txt + "\n")
    print(txt)

if __name__ == "__main__":
    main()
