"""World rice price: estimation of the price note's Eq. (1), its checks and the episode validation
(DEFINE-PH methodology v5, price note Sections 2.2 and 4). RONI only; the DMI enters only as a variant.

Main specification: quarterly log real export price of Thai 5% broken white rice (World Bank Pink
Sheet, deflated by the MUV index), 1960Q1-2025Q4, on the RONI of the previous 1..6 quarters with the
binomial lag profile, the log real prices of urea and crude oil, the export ban indicator (1 in any
quarter with a ban by India, Thailand or Viet Nam on its main traded rice), quarter-of-year effects and
a linear trend; timing by
profile estimation; Newey-West standard errors.

Checks named in the note (Section 2.2): year-on-year changes; the lagged price (long-run effect);
Viet Nam 5% (from 2004, the first full quarter of the series); the FAO All Rice Price Index (all rice
types): annual, 1990-2025 (fao_annual), since FAO shows it monthly only from 2022, and quarterly if a
monthly series from 1990 is placed in data/prices/fao_all_rice_price_index.csv; from 1990, with a test
of whether the RONI effect differs after 1990. Further checks: DAP added (from 1967, when the series starts) next to
the main model on the same years; 4 lags; the US CPI as deflator; no export ban control;
India's restriction from Sep 2022 (robustness asked by Alper); bans of all countries and rice types; the
ban effect by exporter (India alone, Thailand or Viet Nam alone, several at once; Alper, Dec 2026); the
DMI added.

Validation (note Section 4): each episode (1997-98, 2015-16, 2023-24) is left out in turn, from the
first quarter of its path to K quarters after it; the equation is re-estimated without it, and the
predicted El Nino effect is compared with the observed deviation of the price from the model's
non-climate part (for 2023-24 with and without the effect of the restriction indicator). And a
real-time check: 2026, after the end of the estimation sample.

Run:  python scripts/08_prices.py (both parts), or this part alone: python scripts/helpers/prices_estimate_rice.py
Writes outputs/prices/world_rice/: coefficients.csv, lag_profile.csv, profile.csv, checks.csv,
validation.csv, validation_2026.csv, fao_annual.csv, estimation_data.csv, figure_price.png,
summary_estimation.txt
"""
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # the en_shock repository
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from prices import world_rice as W  # noqa: E402

OUT = W.OUTPUTS / "prices" / "world_rice"      # set again from --config in main()
MAIN = W.Spec()
START, END = "1960Q1", "2025Q4"


def pct(b):
    return 100 * (np.exp(b) - 1)


def row(name, d, fit, note=""):
    B, se = W.total_effect(fit)
    w = W.binomial_weights(fit.theta_R, fit.spec.K)
    mean_lag = float(w @ np.arange(fit.spec.first_lag, fit.spec.first_lag + fit.spec.K))
    ban = fit.params.get("ban", np.nan)
    ban_se = fit.se.get("ban", np.nan) if "ban" in fit.params else np.nan
    r = dict(check=name, price=d.price, deflator=d.deflator, form=fit.spec.form, K=fit.spec.K,
             controls=" ".join(fit.spec.controls), sample=fit.sample, n=fit.n, theta_R=fit.theta_R,
             mean_lag_quarters=round(mean_lag, 2), B_R=B, B_R_se=se, B_R_p=W.p_value(B / se) if se > 0 else np.nan,
             effect_pct_per_unit_RONI=pct(B), effect_lo90=pct(B - 1.645 * se), effect_hi90=pct(B + 1.645 * se),
             ban_coef=ban, ban_pct=pct(ban), ban_se=ban_se, ban_lo90=pct(ban - 1.645 * ban_se),
             ban_hi90=pct(ban + 1.645 * ban_se), ban_lo95=pct(ban - 1.96 * ban_se), ban_hi95=pct(ban + 1.96 * ban_se),
             ban_p=W.p_value(ban / ban_se) if ban_se > 0 else np.nan,
             theta_on_grid_edge=fit.on_grid_edge, r2=fit.r2, note=note)
    for c in W.BAN_SPLIT:
        if c in fit.params:
            b, s = fit.params[c], fit.se[c]
            r.update({f"{c}_pct": pct(b), f"{c}_lo90": pct(b - 1.645 * s), f"{c}_hi90": pct(b + 1.645 * s),
                      f"{c}_p": W.p_value(b / s), f"{c}_quarters": int(d.frame[c].sum())})
    if "BR_post" in fit.params:
        b, s = fit.lincom({"BR_post": 1.0})
        r.update(B_post_1990=b, B_post_1990_se=s, B_post_1990_p=W.p_value(b / s))
    if "BD" in fit.params:
        b, s = fit.lincom({"BD": 1.0})
        r.update(B_D=b, B_D_se=s, B_D_p=W.p_value(b / s), theta_D=fit.theta_D)
    return r


def checks(d_main, f_main):
    rows = [row("main", d_main, f_main, "Eq. (1): Thai 5%, MUV, K = 6, urea and oil, levels")]
    rows.append(row("year-on-year changes", d_main, W.estimate(d_main, replace(MAIN, name="yoy", form="yoy")),
                    "note 2.2; 4-quarter changes of all variables"))
    rows.append(row("lagged price", d_main, W.estimate(d_main, replace(MAIN, name="ldv", form="ldv")),
                    "note 2.2; long-run effect B / (1 - rho)"))
    dv = W.build("rice_viet5", "muv", START, END)
    rows.append(row("Viet Nam 5%", dv, W.estimate(dv, MAIN), "note 2.2; the series starts in Dec 2003"))
    if W.FAO_FILE.exists():
        df = W.build(W.FAO_PRICE, "muv", START, END)
        r = row("FAO All Rice Price Index", df, W.estimate(df, MAIN),
                "note 2.2; FARPI, all rice types, from Jan 1990; same years as 'from 1990'")
        yy = pd.concat([d_main.frame["y"], df.frame["y"]], axis=1, keys=["thai5", "fao"]).diff(4).dropna()
        r["corr_4q_changes_with_thai5"] = yy.corr().iloc[0, 1]
        rows.append(r)
    else:
        print(f"Quarterly FAO check skipped: no {W.rel(W.FAO_FILE)} (the monthly series from 1990 "
              "must be requested from FAO); the annual FAO check is in fao_annual.csv")
    d90 = d_main.subset(d_main.frame["year"] >= 1990)
    rows.append(row("from 1990", d90, W.estimate(d90, MAIN), "note 2.2"))
    rows.append(row("test: RONI effect after 1990", d_main,
                    W.estimate(d_main, replace(MAIN, name="post1990", post_year=1990)),
                    "note 2.2; B_post_1990 = change of the RONI effect from 1990 (same timing)"))
    d67 = d_main.subset(d_main.frame["year"] >= 1967)
    rows.append(row("from 1967 (main controls)", d67, W.estimate(d67, MAIN),
                    "same years as the DAP check, to separate the sample from the control"))
    rows.append(row("DAP added (from 1967)", d67, W.estimate(d67, replace(MAIN, controls=W.CONTROLS_WITH_DAP)),
                    "urea, DAP and oil, as in the note; DAP starts in Jan 1967"))
    d4 = W.build("rice_thai5", "muv", START, END, K=4)
    rows.append(row("4 lags", d4, W.estimate(d4, replace(MAIN, K=4))))
    dc = W.build("rice_thai5", "cpi", START, END)
    rows.append(row("US CPI deflator", dc, W.estimate(dc, MAIN), "added check, not in the note"))
    rows.append(row("no export ban control", d_main,
                    W.estimate(d_main, replace(MAIN, controls=("lnurea", "lnoil")))))
    di = W.build("rice_thai5", "muv", START, END, ban_variant="india_sep2022")
    rows.append(row("India's restriction from Sep 2022", di, W.estimate(di, MAIN),
                    "robustness (Alper): India's restriction starts with the broken-rice ban of 8 Sep 2022"))
    da = W.build("rice_thai5", "muv", START, END, ban_variant="all")
    rows.append(row("bans of all countries and rice types", da, W.estimate(da, MAIN),
                    "every row of data/prices/rice_export_bans.csv"))
    rows.append(row("ban effect by exporter", d_main,
                    W.estimate(d_main, replace(MAIN, controls=("lnurea", "lnoil") + W.BAN_SPLIT)),
                    "the ban quarters split: India alone / Thailand or Viet Nam alone / several of the three at once"))
    rows.append(row("DMI added (variant)", d_main, W.estimate(d_main, replace(MAIN, dmi=True)),
                    "not used: RONI only, as agreed"))
    return pd.DataFrame(rows)


def fao_annual():
    """The FAO All Rice Price Index check, at annual frequency (note Section 2.2), 1990-2025:

    (a) the same annual version of Eq. (1) estimated on the real FAO index and on the real Thai 5% price,
        ln p_y = a + b0 RONI_y + b1 RONI_(y-1) + l_u ln urea_y + l_o ln oil_y + l_b ban_y + tau t_y + e_y,
        with calendar-year means (ban_y: share of the year's quarters with a ban), prices deflated by the
        annual MUV and Newey-West standard errors; b0 + b1 is the effect of a sustained +1 RONI;
    (b) the regression of the annual change of the real FAO index on that of the real Thai 5% price
        (how far a Thai 5% shock carries over to the index of all rice types)."""
    fa = W.fao_all_rice_annual()
    years = pd.Index(range(int(fa.index.min()), int(END[:4]) + 1), name="year")
    m = W.pink_sheet_monthly()
    g = m.groupby(m.index.year)
    ann = g.mean().where(g.count() == 12).reindex(years)
    muv = W.muv_annual().reindex(years)
    df = pd.DataFrame(index=years)
    df["thai5"] = np.log(ann["rice_thai5"] / muv)
    df["fao"] = np.log(fa.reindex(years) / muv)
    df["lnurea"] = np.log(ann["urea"] / muv)
    df["lnoil"] = np.log(ann["oil"] / muv)
    q = pd.period_range(f"{years[0]}Q1", f"{years[-1]}Q4", freq="Q")
    df["ban"] = W.ban_indicator(q).groupby(q.year).mean().reindex(years).to_numpy()
    r = W.index_quarterly("roni")
    gr = r.groupby(r.index.year)
    ry = gr.mean().where(gr.count() == 4)
    df["roni"] = ry.reindex(years).to_numpy()
    df["roni_lag1"] = ry.reindex(years - 1).to_numpy()
    df["t"] = (years.to_numpy() - 2000) / 10
    names = ["const", "roni", "roni_lag1", "lnurea", "lnoil", "ban", "t"]
    X = np.column_stack([np.ones(len(df)), df[names[1:]].to_numpy(float)])
    rows = []
    for s in ("thai5", "fao"):
        b, e, ok = W._ols(df[s].to_numpy(float), X)
        V = W.newey_west(X[ok], e)
        yrs = df.index[ok]
        for k, nm in enumerate(names[1:], start=1):
            rows.append(dict(series=s, term=nm, coef=b[k], se=np.sqrt(V[k, k])))
        tot, tse = b[1] + b[2], np.sqrt(V[1, 1] + V[2, 2] + 2 * V[1, 2])
        rows.append(dict(series=s, term="roni + roni_lag1", coef=tot, se=tse))
        for rr in rows[-len(names):]:
            rr.update(sample=f"{yrs.min()}-{yrs.max()}", n=int(ok.sum()))
    dy = df[["thai5", "fao"]].diff().dropna()
    Z = np.column_stack([np.ones(len(dy)), dy["thai5"].to_numpy(float)])
    b, e, ok = W._ols(dy["fao"].to_numpy(float), Z)
    V = W.newey_west(Z[ok], e)
    rows.append(dict(series="fao on thai5", term="slope of annual changes", coef=b[1], se=np.sqrt(V[1, 1]),
                     sample=f"{dy.index.min()}-{dy.index.max()}", n=int(ok.sum()),
                     r2=1 - e.var() / dy["fao"].var(ddof=0), corr=dy.corr().iloc[0, 1]))
    out = pd.DataFrame(rows)
    out["p"] = [W.p_value(c / s) if s > 0 else np.nan for c, s in zip(out.coef, out.se)]
    out["pct"] = np.where(out.series.isin(["thai5", "fao"]) & out.term.str.startswith("roni"), pct(out.coef), np.nan)
    return out


def climate_part(fit, d):
    """y, the regressors, the climate component and the rest of the fitted value."""
    y, X = W.design(d, fit.theta_R, fit.theta_D, fit.spec)
    cl = [c for c in X.columns if c in ("BR", "BD", "BR_post")]
    clim = X[cl].to_numpy(float) @ fit.params[cl].to_numpy()
    rest = X.drop(columns=cl).to_numpy(float) @ fit.params.drop(cl).to_numpy()
    return y, X, clim, rest


def resid_at(fit, d, quarter):
    """The non-climate residual (y - fitted) of `fit` in one quarter of `d`."""
    one = d.subset(d.frame.index == quarter)
    y, _, clim, rest = climate_part(fit, one)
    return float(y[0] - rest[0] - clim[0])


def validation(d, f_main):
    """Leave each episode out (path start to K quarters after its end), re-estimate, compare.

    observed = y - (non-climate fitted part), i.e. the climate component plus the residual. The
    residual is very persistent (long swings of the price), so the observed deviation is measured
    against the residual of the quarter before the path ("vs_pre"); the level is kept for reference."""
    rows = []
    K = MAIN.K
    roni = W.index_quarterly("roni")
    for name, (a, b) in W.EPISODE_PATHS.items():
        a, b = pd.Period(a, "Q"), pd.Period(b, "Q")
        win = np.asarray((d.frame.index >= a) & (d.frame.index <= b + K))
        f = W.estimate(d.subset(~win), MAIN)
        pre = resid_at(f, d, a - 1)
        dw = d.subset(win)
        y, X, clim, rest = climate_part(f, dw)
        ban = X["ban"].to_numpy(float) * f.params["ban"]
        _, _, clim_full, _ = climate_part(f_main, dw)
        for i, qq in enumerate(dw.frame.index):
            obs = y[i] - rest[i]
            rows.append(dict(episode=name, quarter=str(qq), step=(qq - a).n, in_path=bool(qq <= b),
                             roni=float(roni.get(qq, np.nan)), ban_share=float(dw.frame["ban"].iloc[i]),
                             predicted_pct=pct(clim[i]), observed_vs_pre_pct=pct(obs - pre),
                             observed_vs_pre_incl_ban_pct=pct(obs + ban[i] - pre),
                             observed_level_pct=pct(obs), in_sample_predicted_pct=pct(clim_full[i]),
                             theta_R_loo=f.theta_R, B_R_loo=f.params["BR"]))
    return pd.DataFrame(rows)


def validation_2026(f_main):
    """Real time: the model fitted to 2025Q4, predicting the quarters of 2026 with complete data;
    the observed deviation is measured against the residual of 2025Q4."""
    d = W.build("rice_thai5", "muv", "2025Q1", "2026Q4")
    pre = resid_at(f_main, d, pd.Period("2025Q4", "Q"))
    d = d.subset(d.frame["year"] >= 2026)
    if not len(d.frame):
        return pd.DataFrame()
    y, X, clim, rest = climate_part(f_main, d)
    roni = W.index_quarterly("roni")
    return pd.DataFrame(dict(quarter=[str(q) for q in d.frame.index],
                             roni=[float(roni.get(q, np.nan)) for q in d.frame.index],
                             predicted_pct=pct(clim), observed_vs_2025Q4_pct=pct(y - rest - pre),
                             price_usd=d.frame["price_usd"].to_numpy()))


def figure(d, f):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: figure skipped")
        return
    INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
    BLUE, RED, GREY = "#2a78d6", "#d03b3b", "#9c9b96"
    y, X, clim, rest = climate_part(f, d)
    idx = d.frame.index.to_timestamp(how="start") + pd.Timedelta(days=45)
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True,
                               gridspec_kw=dict(height_ratios=[1.5, 1], hspace=0.12))
    ban = d.frame["ban"].to_numpy()
    for ax in (a, b):
        for i in np.flatnonzero(ban > 0):
            ax.axvspan(idx[i] - pd.Timedelta(days=45), idx[i] + pd.Timedelta(days=46), color=GREY,
                       alpha=0.3 * ban[i], lw=0)
        ax.grid(axis="y", color=GRID, lw=0.6)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=8)
    base = np.exp(y[(d.frame["year"] == 2010).to_numpy()]).mean()
    a.plot(idx, np.exp(y) / base * 100, color=INK, lw=1.2, label="observed")
    a.plot(idx, np.exp(rest + clim) / base * 100, color=BLUE, lw=1, label="fitted, Eq. (1)")
    a.set_yscale("log")
    a.set_ylabel("real Thai 5% price, 2010 = 100 (log scale)", fontsize=8, color=INK2)
    a.legend(frameon=False, fontsize=8, loc="upper right")
    a.set_title("a  World rice price (Thai 5%, deflated by MUV); grey: quarters with a ban by India, Thailand or Viet Nam",
                loc="left", fontsize=9.5, color=INK, fontweight="bold")
    b.axhline(0, color=INK2, lw=0.8)
    b.fill_between(idx, 0, pct(clim), where=clim >= 0, color=RED, lw=0, alpha=0.85, label="price higher")
    b.fill_between(idx, 0, pct(clim), where=clim < 0, color=BLUE, lw=0, alpha=0.85, label="price lower")
    b.set_ylabel("ENSO effect on the price, %", fontsize=8, color=INK2)
    b.set_title(f"b  Estimated ENSO component, B * sum_j w_j RONI(q-j)  (theta = {f.theta_R:.2f}, K = {f.spec.K})",
                loc="left", fontsize=9.5, color=INK, fontweight="bold")
    b.legend(frameon=False, fontsize=8, loc="upper left")
    fig.savefig(OUT / "figure_price.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def out_dir(form: str) -> Path:
    """outputs/prices/world_rice for the main form (any), world_rice_ban_<form> otherwise."""
    base = W.OUTPUTS / "prices"
    return base / "world_rice" if form == "any" else base / f"world_rice_ban_{form}"


def main(argv=None):
    global OUT
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", help="config file (default: config.yaml): paths of the inputs and outputs")
    ap.add_argument("--ban-form", choices=W.BAN_FORMS, default="any",
                    help="any: 1 in a quarter with a ban on any day (main); share: share of the quarter's days")
    a = ap.parse_args(argv)
    W.configure(a.config)
    W.BAN_FORM = a.ban_form
    OUT = out_dir(a.ban_form)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"ban variable: {a.ban_form}; outputs in {W.rel(OUT)}")
    d = W.build("rice_thai5", "muv", START, END)
    f = W.estimate(d, MAIN)
    tab = pd.DataFrame({"coef": f.params, "se": f.se})
    tab["p"] = [W.p_value(c / s) if s > 0 else np.nan for c, s in zip(tab.coef, tab.se)]
    tab.loc["theta_R"] = [f.theta_R, np.nan, np.nan]
    tab.round(5).to_csv(OUT / "coefficients.csv", index_label="term")
    w = W.binomial_weights(f.theta_R, MAIN.K)
    pd.DataFrame({"lag_quarters": np.arange(MAIN.first_lag, MAIN.first_lag + MAIN.K), "weight": w,
                  "beta": f.params["BR"] * w}).round(5).to_csv(OUT / "lag_profile.csv", index=False)
    f.profile.round(6).to_csv(OUT / "profile.csv", index=False)
    ed = d.frame.copy()
    for j in range(MAIN.K):
        ed[f"roni_lag{MAIN.first_lag + j}"] = d.lagsR[:, j]
    ed.round(5).to_csv(OUT / "estimation_data.csv", index_label="quarter")
    C = checks(d, f)
    C.round(4).to_csv(OUT / "checks.csv", index=False)
    V = validation(d, f)
    V.round(3).to_csv(OUT / "validation.csv", index=False)
    V26 = validation_2026(f)
    V26.round(3).to_csv(OUT / "validation_2026.csv", index=False)
    FA = fao_annual()
    FA.round(4).to_csv(OUT / "fao_annual.csv", index=False)
    figure(d, f)

    pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_colwidth", 40)
    B, se = W.total_effect(f)
    mean_lag = float(w @ np.arange(MAIN.first_lag, MAIN.first_lag + MAIN.K))
    lines = [f"World rice price, Eq. (1): Thai 5%, deflated by MUV, {f.sample}, n = {f.n}",
             f"controls: {', '.join(MAIN.controls)}, quarter effects, linear trend",
             f"theta_R = {f.theta_R} (mean lag {mean_lag:.2f} quarters), R2 = {f.r2:.3f}",
             f"B_R = {B:.4f} (Newey-West s.e. {se:.4f}, p = {W.p_value(B / se):.3f}): a sustained +1 RONI "
             f"raises the real price by {pct(B):.1f}% (90% interval {pct(B - 1.645 * se):.1f} to "
             f"{pct(B + 1.645 * se):.1f})",
             "", "Coefficients", tab.round(4).to_string(), "",
             "Checks (effect = % rise of the real price for a sustained +1 RONI)",
             C[["check", "sample", "n", "theta_R", "mean_lag_quarters", "effect_pct_per_unit_RONI",
                "effect_lo90", "effect_hi90", "B_R_p", "ban_pct"]].round(3).to_string(index=False)]
    post = C[C.check.str.startswith("test")].iloc[0]
    lines.append(f"\nRONI effect after 1990 minus before: {post.B_post_1990:.4f} (s.e. {post.B_post_1990_se:.4f}, "
                 f"p = {post.B_post_1990_p:.3f})")
    if "corr_4q_changes_with_thai5" in C:
        c = C.corr_4q_changes_with_thai5.dropna().iloc[0]
        lines.append(f"FAO All Rice Price Index: correlation of its 4-quarter real changes with Thai 5% = {c:.2f}")
    t = FA.set_index(["series", "term"])
    s = t.loc[("fao on thai5", "slope of annual changes")]
    lines += ["", f"FAO All Rice Price Index, annual check {t.loc[('fao', 'roni')]['sample']} (FAO shows the index "
              "monthly only from 2022)",
              "  same annual Eq. (1) on each series, effect of a sustained +1 RONI (RONI_y + RONI_y-1), %:"]
    for k, lab in (("thai5", "Thai 5%"), ("fao", "FAO All Rice")):
        x = t.loc[(k, "roni + roni_lag1")]
        lines.append(f"    {lab:13s} {pct(x.coef):6.1f} (90% {pct(x.coef - 1.645 * x.se):.1f} to "
                     f"{pct(x.coef + 1.645 * x.se):.1f}), p = {x['p']:.3f}, n = {x['n']}")
    lines.append(f"  annual change of the FAO index on that of Thai 5%: slope {s.coef:.2f} (s.e. {s.se:.2f}), "
                 f"R2 = {s['r2']:.2f}, correlation {s['corr']:.2f}, {s['sample']}")
    m0 = C.iloc[0]
    lines += ["", f"Export ban coefficient (main): {m0.ban_coef:.4f} (s.e. {m0.ban_se:.4f}, p = {m0.ban_p:.3f}): "
              f"{m0.ban_pct:+.1f}% in a quarter with a ban (90% {m0.ban_lo90:+.1f} to {m0.ban_hi90:+.1f}; "
              f"95% {m0.ban_lo95:+.1f} to {m0.ban_hi95:+.1f}), {int(d.frame['ban'].sum())} ban quarters"]
    sp = C[C.check == "ban effect by exporter"]
    if len(sp):
        r0 = sp.iloc[0]
        lines.append("Ban effect by exporter (check), % in a quarter with a ban (90% interval), p, quarters:")
        for c, lab in (("ban_india_alone", "India alone"), ("ban_other_alone", "Thailand or Viet Nam alone"),
                       ("ban_multi", "several at once")):
            lines.append(f"  {lab:27s} {r0[c + '_pct']:+6.1f} ({r0[c + '_lo90']:+.1f} to {r0[c + '_hi90']:+.1f}), "
                         f"p = {r0[c + '_p']:.3f}, {int(r0[c + '_quarters'])} quarters")
    va = V.groupby("episode", sort=False)[["predicted_pct", "observed_vs_pre_pct", "observed_vs_pre_incl_ban_pct",
                                           "in_sample_predicted_pct"]].mean()
    lines += ["", "Validation, episode left out (mean over the path and the K quarters after it, %; observed",
              "measured against the quarter before the path)", va.round(1).to_string()]
    if len(V26):
        lines += ["", "Real-time check, 2026 (model fitted to 2025Q4)", V26.round(1).to_string(index=False)]
    txt = "\n".join(lines)
    (OUT / "summary_estimation.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
