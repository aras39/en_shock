#!/usr/bin/env python3
"""The March response (Alper, 8 Dec 2026, point 4): on the strong C3S paths the 2027Q1 loss is smaller than on the
median path, because the model gives a cooler March when the RONI is higher. Does the data show this?

In January-March 2027 the lag-6 RONI is the observed July-September 2026, the same for every member, so the members
differ only in the RONI of the month itself: what matters is the partial effect of the same-month RONI with the
lag-6 RONI held fixed. For January, February and March, the four WBGT models of the shocks and mean temperature T:

  model   the effect of +1 in the same-month RONI and of +1 in the lag-6 RONI (the model fitted on all years; linear)
  data    OLS of the observed national value minus the model's neutral year, W(Y) - W_hat(0; Y), on the same two
          predictors over 1950-2025, with a 90 % bootstrap interval over years (2,000 resamples); and the same with
          the same-month RONI alone
  skill   the nested cross-validated correlation of the month's model (wbgt_skill_17regions.csv, mean of the regions)
  decay   the same regression within the years whose lag-6 RONI is at least 1.0 (the months after a strong El Nino,
          the regime of 2027Q1), and the highest same-month RONI observed after a September with RONI >= 1.5
  members across the 100 C3S members: the model's national WBGT effect in each month of 2027Q1 and the 2027Q1 shock
          (mean of the member's paired draws) against the member's RONI

National: agricultural employment weights (2023). Writes outputs/shared/analysis/march_response/: coefficients.csv,
members_2027q1.csv and summary.txt.

  python scripts/helpers/analysis/march_response.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "helpers"))
from stage1 import config as C  # noqa: E402
from stage1 import fit as F  # noqa: E402
from stage1 import labour as L  # noqa: E402
from stage1 import simulate as SIM  # noqa: E402

WS = "r17_population"
VARS = ["WBGTSUN_P50", "WBGTSUN_P90", "WBGTSHD_P50", "WBGTSHD_P90", "T"]
MONTHS = (1, 2, 3)
NB = 2000
DECAY = 1.0          # "decay years": lag-6 RONI >= 1.0, i.e. the months after a strong El Nino


def ols(y, X):
    A = np.column_stack([np.ones(len(y)), X])
    return np.linalg.lstsq(A, y, rcond=None)[0][1:]


def main():
    cfg = C.load(None)
    D0, _, _ = F.load_data(cfg, refresh_indices=False)
    P = D0.P
    MW = C.load_pickle(C.work(cfg, "models_wbgt.pkl"), "scripts/helpers/labour_fit_wbgt.py")
    MT = C.load_pickle(C.work(cfg, "models.pkl"), "scripts/03_fit_climate_model.py")
    W = D0.W(WS)
    _, codes = D0.regions(WS)
    lc = cfg["labour"]
    emp, emp_year = L.read_regional_employment(C.path(cfg, "labour_dir") / lc["regional_employment_table"],
                                               lc.get("employment_year", "latest"))
    ag = emp.loc[codes, "agriculture"].to_numpy(float)
    wag = ag / ag.sum()
    hw = pd.read_csv(C.out(cfg, "labour", "wbgt_hist_fitted_17regions.csv"), parse_dates=["date"]).set_index(["date", "code"])
    ht = pd.read_csv(C.out(cfg, "labour", "hist_fitted_17regions.csv"), parse_dates=["date"]).set_index(["date", "code"])
    sk = pd.read_csv(C.out(cfg, "labour", "wbgt_skill_17regions.csv"))
    sk = sk[(sk["cv"] == "nested") & (sk["weights"] == WS)] if "nested" in set(sk["cv"]) else sk.iloc[0:0]
    t_star = float(cfg["period"]["t_star"])
    y0, y1 = (int(v) for v in cfg["period"]["train"])
    out = C.out(cfg, "analysis", "march_response", "x").parent
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    def nat(M, var, m, x, t):
        return float(M[(var, m)].physical(np.atleast_2d(x), np.atleast_1d(float(t)))[0] @ W.T @ wag)

    rows = []
    for var in VARS:
        M, tab = (MW, hw) if var.startswith("WBGT") else (MT, ht)
        for m in MONTHS:
            mdl = M[(var, m)]
            names = mdl.x_names()
            e = {n: nat(M, var, m, np.eye(len(names))[k], t_star) - nat(M, var, m, np.zeros(len(names)), t_star)
                 for k, n in enumerate(names)}
            ys, xs = [], []
            for Y in range(y0, y1 + 1):
                d = pd.Timestamp(Y, m, 1)
                try:
                    sub = tab.xs(d, level="date").reindex(codes)
                except KeyError:
                    continue
                x = SIM.x_vector(mdl, P, d)
                if not np.isfinite(x).all() or not np.isfinite(sub[f"{var}_obs"]).all():
                    continue
                o = float(sub[f"{var}_obs"].to_numpy(float) @ wag)
                ys.append(o - nat(M, var, m, np.zeros(len(names)), Y))
                xs.append(x)
            ys, xs = np.array(ys), np.array(xs)
            b2, b1 = ols(ys, xs), ols(ys, xs[:, :1])
            dec = xs[:, 1] >= DECAY                                   # Januaries-Marches after a strong El Nino
            bd = ols(ys[dec], xs[dec]) if dec.sum() > 3 else np.full(2, np.nan)
            bootd = []
            for _ in range(NB):
                i = rng.choice(np.where(dec)[0], dec.sum())
                bootd.append(ols(ys[i], xs[i]) if np.ptp(xs[i, 0]) > 0 else np.full(2, np.nan))
            bootd = np.array(bootd)
            boot2, boot1 = [], []
            for _ in range(NB):
                i = rng.integers(0, len(ys), len(ys))
                boot2.append(ols(ys[i], xs[i])); boot1.append(ols(ys[i], xs[i, :1]))
            boot2, boot1 = np.array(boot2), np.array(boot1)
            r = dict(var=var, month=m, n_years=len(ys), corr_sync_lag6=float(np.corrcoef(xs[:, 0], xs[:, 1])[0, 1]),
                     model_sync=e.get("roni", np.nan), model_lag6=e.get("roni_lag6", np.nan),
                     data_sync=b2[0], data_sync_p05=np.percentile(boot2[:, 0], 5), data_sync_p95=np.percentile(boot2[:, 0], 95),
                     data_lag6=b2[1], data_lag6_p05=np.percentile(boot2[:, 1], 5), data_lag6_p95=np.percentile(boot2[:, 1], 95),
                     data_sync_alone=b1[0], data_sync_alone_p05=np.percentile(boot1[:, 0], 5),
                     data_sync_alone_p95=np.percentile(boot1[:, 0], 95),
                     share_boot_sync_negative=float((boot2[:, 0] < 0).mean()),
                     n_decay_years=int(dec.sum()), decay_sync=bd[0], decay_sync_p05=np.nanpercentile(bootd[:, 0], 5),
                     decay_sync_p95=np.nanpercentile(bootd[:, 0], 95),
                     max_sync_roni_after_strong=float(xs[xs[:, 1] >= 1.5, 0].max()) if (xs[:, 1] >= 1.5).any() else np.nan)
            s = sk[(sk["var"] == var) & (sk["month"] == m)] if len(sk) else sk
            r["nested_corr_regions_mean"] = float(s["pearson"].mean()) if len(s) else np.nan
            rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(out / "coefficients.csv", index=False)

    # ------------------------------------------------------------------ the members, 2027Q1
    from labour_members import member_paths
    path = pd.read_csv(C.out(cfg, "shared", "path.csv"), parse_dates=["date"]).set_index("date")
    mem = pd.read_csv(C.out(cfg, "shared", "path_members.csv"), parse_dates=["date"])
    mp = member_paths(cfg, path, mem, False)
    bm = pd.read_csv(C.out(cfg, "labour", "shocks_by_draw_quarterly_members.csv.gz"))
    q1 = bm[bm["quarter"] == "2027Q1"].groupby(["sector", "member"])["shock"].mean().unstack(0)
    med_q1 = pd.read_csv(C.out(cfg, "labour", "shocks_quarterly.csv"))
    med_q1 = med_q1[(med_q1["case"] == "central") & (med_q1["quarter"] == "2027Q1")].set_index("sector")["shock_mean"]
    mrows = []
    for k, p in mp.items():
        r = dict(member=k)
        for m in MONTHS:
            d = pd.Timestamp(2027, m, 1)
            r[f"roni_{m:02d}"] = float(p.loc[d, "roni"])
            for var in ("WBGTSUN_P50", "WBGTSHD_P50"):
                x = SIM.x_vector(MW[(var, m)], p, d)
                r[f"{var}_{m:02d}"] = nat(MW, var, m, x, t_star) - nat(MW, var, m, np.zeros_like(x), t_star)
        for s in ("agriculture", "other"):
            r[f"shock_2027Q1_{s}"] = float(q1.loc[k, s])
        mrows.append(r)
    Mm = pd.DataFrame(mrows)
    Mm["roni_q1"] = Mm[[f"roni_{m:02d}" for m in MONTHS]].mean(axis=1)
    Mm.to_csv(out / "members_2027q1.csv", index=False)

    # ------------------------------------------------------------------ summary
    pd.set_option("display.width", 250)
    L_ = [f"National values with agricultural employment weights ({emp_year}); °C per unit of RONI. 'sync' = the RONI of "
          "the month, 'lag6' = the RONI six months before; data = OLS of observed minus the model's neutral year, "
          f"{y0}-{y1}, 90 % bootstrap interval over years.", ""]
    cols = ["var", "month", "corr_sync_lag6", "model_sync", "data_sync", "data_sync_p05", "data_sync_p95",
            "model_lag6", "data_lag6", "data_lag6_p05", "data_lag6_p95", "data_sync_alone", "share_boot_sync_negative",
            "nested_corr_regions_mean"]
    L_.append(R[cols].round(3).to_string(index=False))
    L_ += ["", f"The same partial coefficient within the decay years only (lag-6 RONI >= {DECAY}), 90 % bootstrap interval, and "
           "the highest same-month RONI observed after a September with RONI >= 1.5:",
           R[["var", "month", "n_decay_years", "model_sync", "decay_sync", "decay_sync_p05", "decay_sync_p95",
              "max_sync_roni_after_strong"]].round(3).to_string(index=False)]
    L_ += ["", "C3S members, 2027 (model, central): slope across the 100 members against the member's RONI"]
    for m in MONTHS:
        for var in ("WBGTSUN_P50", "WBGTSHD_P50"):
            sl = np.polyfit(Mm[f"roni_{m:02d}"], Mm[f"{var}_{m:02d}"], 1)[0]
            L_.append(f"  {var} month {m}: {sl:+.3f} °C per unit RONI of the month (member RONI "
                      f"{Mm[f'roni_{m:02d}'].quantile(.1):.2f} to {Mm[f'roni_{m:02d}'].quantile(.9):.2f}, 10th-90th percentile)")
    for s in ("agriculture", "other"):
        sl = np.polyfit(Mm["roni_q1"], 100 * Mm[f"shock_2027Q1_{s}"], 1)[0]
        hi = Mm[Mm["roni_q1"] >= Mm["roni_q1"].quantile(0.9)]
        lo = Mm[Mm["roni_q1"] <= Mm["roni_q1"].quantile(0.1)]
        L_.append(f"  2027Q1 shock, {s}: {sl:+.2f} points per unit of Q1 RONI; strongest 10 members "
                  f"{100 * hi[f'shock_2027Q1_{s}'].mean():.2f}%, weakest 10 {100 * lo[f'shock_2027Q1_{s}'].mean():.2f}%, "
                  f"median path {100 * med_q1[s]:.2f}%")
    txt = "\n".join(L_)
    (out / "summary.txt").write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
