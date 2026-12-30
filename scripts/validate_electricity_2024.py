"""Step 6: validation against the March -> April 2024 price increase reported by IEMOP (methodology v8, electricity
note, Section 7).

IEMOP (2024): the average spot price rose from March to April 2024 from PHP 5.34 to 6.63/kWh in Luzon, 6.38 to 8.73
in the Visayas and 4.21 to 6.43 in Mindanao. The 2026 price equation (Eq. 5, main estimate) predicts the part of this
change that comes from the weather and the calendar: the observed daily CDD of March and April 2024 (Van's
observed_daily_3grids.csv) and the day types of 2024 (Holy Week fell on 28-29 March), with the month effects left
out, since those of 2026 do not describe 2024. The predicted change in PHP/kWh is compared with the reported one, in
levels and as a share of the March price. Months: calendar months, and IEMOP's billing months (26th to 25th) as a
check. Range: the 73 bootstrap replicates of the price equation (change log E5). The comparison cannot be made on
the days without the secondary cap, as v8 asks, since the 2024 market data are not available; the SPC (then PHP
6.245/kWh) applied in about a fifth of the April trading intervals, so the observed increase was limited by it.

Rough check of the secondary cap of 2024 (PHP 6.245/kWh when the 72-hour mean exceeded PHP 9.0/kWh): daily prices of
26 Feb - 30 Apr 2024 built from the reported March level, the predicted weather and calendar part and the 2026
price residual of the same calendar day, with the cap applied when the mean of the three previous days exceeds the
trigger. It shows how much of the gap the cap can explain; the market suspension of 2024 is not represented.

Run:  python scripts/validate_electricity_2024.py
Writes outputs/tables/electricity_validation_2024.csv, outputs/tables/electricity_validation_2024_spc.csv
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from electricity.cdd import GRIDS  # noqa: E402
from electricity.panel import estimation_sample  # noqa: E402
from electricity.simulate import bootstrap_models, day_types, estimate, holiday_calendar  # noqa: E402

PANEL = ROOT / "data/processed/electricity_panel_daily.csv"
HOLIDAYS = ROOT / "data/electricity/ph_holidays_2013_2026.csv"
OBS = ROOT / "data/reference/van/0228614/electricity/observed_daily_3grids.csv"
TAB = ROOT / "outputs/tables"
RESID = ROOT / "data/processed/electricity_residuals_daily.csv"
SPC_2024, CPT_2024 = 6.245, 9.0  # PHP/kWh, secondary cap and trigger in force in 2024 (data/electricity/wesm_price_caps.csv)
REPORTED = {"Luzon": (5.34, 6.63), "Visayas": (6.38, 8.73), "Mindanao": (4.21, 6.43)}  # IEMOP (2024), PHP/kWh
MONTHS = {"calendar": (("2024-03-01", "2024-03-31"), ("2024-04-01", "2024-04-30")),
          "billing": (("2024-02-26", "2024-03-25"), ("2024-03-26", "2024-04-25"))}


def weather_part(m, d, cal):
    """Daily price net of the month effects and the intercept: day type and CDD terms of Eq. (5)."""
    p, cdd = m.price, d[f"CDD{m.base}"].to_numpy()
    dt = day_types(d.date, m.grid, cal)
    x = p["cdd"] * cdd
    if m.thr_price is not None:
        x = x + p["hinge"] * np.maximum(0.0, cdd - m.thr_price)
    for t in ("holiday", "saturday", "sunday"):
        x = x + p.get(f"C(day_type, Treatment('weekday'))[T.{t}]", 0.0) * (dt == t)
    return x


def change(m, obs, cal, months):
    (a0, a1), (b0, b1) = months
    out = {}
    for name, (s, e) in (("mar", (a0, a1)), ("apr", (b0, b1))):
        d = obs[(obs.grid == m.grid) & obs.date.between(s, e)]
        out[name] = (weather_part(m, d, cal).mean(), d[f"CDD{m.base}"].mean())
    return out["apr"][0] - out["mar"][0], out["mar"][1], out["apr"][1]


def spc_check(m, obs, cal, resid):
    """April 2024 mean price without and with the 2024 secondary cap rule (rough check, see the docstring)."""
    d = obs[(obs.grid == m.grid) & obs.date.between("2024-02-26", "2024-04-30")].sort_values("date")
    wp = weather_part(m, d, cal)
    mar, apr = (d.date.dt.month == 3).to_numpy(), (d.date.dt.month == 4).to_numpy()
    r = resid[resid.grid == m.grid]
    u = d.date.dt.strftime("%m-%d").map(dict(zip(r.date.dt.strftime("%m-%d"), r.u_price))).fillna(0).to_numpy()
    p = wp + u
    p = p - p[mar].mean() + REPORTED[m.grid][0]
    cap, n = p.copy(), np.zeros(len(p), bool)
    for i in range(3, len(p)):
        if cap[i - 3:i].mean() > CPT_2024:
            cap[i], n[i] = min(cap[i], SPC_2024), True
    return {"grid": m.grid, "reported_mar": REPORTED[m.grid][0], "reported_apr": REPORTED[m.grid][1],
            "predicted_apr_uncapped": p[apr].mean(), "predicted_apr_spc2024": cap[apr].mean(),
            "april_days_capped": int(n[apr].sum())}


def main():
    panel = estimation_sample(pd.read_csv(PANEL, parse_dates=["date"])).sort_values(["grid", "date"]).reset_index(drop=True)
    obs = pd.read_csv(OBS, parse_dates=["date"])
    cal = holiday_calendar(HOLIDAYS)
    main_m = {g: estimate(panel, g) for g in GRIDS}
    reps = bootstrap_models(panel, 73, seed=0)
    rows = []
    for mname, months in MONTHS.items():
        for g in GRIDS:
            dp, c_mar, c_apr = change(main_m[g], obs, cal, months)
            rr = np.array([change(r[g], obs, cal, months)[0] for r in reps])
            p_mar, p_apr = REPORTED[g]
            obs_dp = p_apr - p_mar
            rows.append({"months": mname, "grid": g, "base": main_m[g].base, "cdd_mar": c_mar, "cdd_apr": c_apr,
                         "reported_mar": p_mar, "reported_apr": p_apr, "reported_change": obs_dp,
                         "reported_pct": 100 * obs_dp / p_mar, "predicted_change": dp,
                         "predicted_p05": np.percentile(rr, 5), "predicted_p95": np.percentile(rr, 95),
                         "predicted_pct": 100 * dp / p_mar, "share_explained": dp / obs_dp})
    t = pd.DataFrame(rows)
    t.to_csv(TAB / "electricity_validation_2024.csv", index=False)
    resid = pd.read_csv(RESID, parse_dates=["date"])
    spc = pd.DataFrame([spc_check(main_m[g], obs, cal, resid) for g in GRIDS])
    spc.to_csv(TAB / "electricity_validation_2024_spc.csv", index=False)
    print(spc.round(2).to_string(index=False))
    pd.set_option("display.width", 200)
    print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
