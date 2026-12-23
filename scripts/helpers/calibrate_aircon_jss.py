#!/usr/bin/env python3
"""Air-conditioned shares of Table 2a calibrated to the 2025 Jobs and Skills Survey (JSS) of the Philippines.

Source: Jandoc, Martinez, Bulan, Molato and Guyos (2026), "Profiling Platform Workers in the Philippines: Evidence
from the Jobs and Skills Survey", UP School of Economics Discussion Paper 2026-02, Table 14. The JSS was a rider to
the March 2025 round of the Labor Force Survey (PSA and ADB), weighted. Share of non-platform workers with access to
air conditioning at the workplace: 35.7 %. The JSS has no breakdown by industry in the published tables.

Method. Keep the groups with their own evidence: information and communication, and finance (1, the note's central
case); administrative and support services (0.77, from the CCAP and IBPAP employment); education (0.009: 0.9 % of
public school classrooms have air conditioning, ACT survey of 11,706 teachers, March 2023). Industry, electricity,
agriculture and construction keep no air conditioning, as before (Eq. 17a covers services only). Find the one share x
of the indoor workers of the other services groups that makes the air-conditioned workers 35.7 % of all employment:

    x = (0.357 * total employment - air-conditioned workers of the fixed groups) / indoor workers of the other groups

"Access to air conditioning" is more than working in air conditioning all day (a workplace with one air-conditioned
room counts), so x is the high value of the range and the central value is x / 2. The low value is the previous
central value (0). Writes the aircon_share columns of services_assumptions.csv and services_assumptions_2021.csv.

  python scripts/helpers/calibrate_aircon_jss.py
"""
from __future__ import annotations

import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
LAB = ROOT / "data" / "labour"
JSS_SHARE = 0.357
FIXED = {"information": 1.0, "finance": 1.0, "admin_support": None, "education": 0.009}   # None: keep the table's value
NON_SERVICES = {2023: 11154.5 + 4548.81 + 94.464 + 3796.63, 2021: 10656.4 + 4319.16 + 75.845 + 3697.46}  # thousand


def calibrate(path: pathlib.Path, year: int) -> float:
    lines = path.read_text().splitlines()
    header = [ln for ln in lines if ln.startswith("#")]
    t = pd.read_csv(path, comment="#")
    emp_total = t.employment_thousand.sum() + NON_SERVICES[year]
    indoor = t.employment_thousand * (1 - t.outdoor_share)
    fixed = t.group.isin(FIXED)
    for g, v in FIXED.items():
        if v is not None:
            t.loc[t.group == g, ["aircon_share", "aircon_share_low", "aircon_share_high"]] = v
    ac_fixed = (indoor * t.aircon_share)[fixed].sum()
    x = min(1.0, (JSS_SHARE * emp_total - ac_fixed) / indoor[~fixed].sum())
    t.loc[~fixed, "aircon_share"] = round(x / 2, 3)
    t.loc[~fixed, "aircon_share_low"] = 0.0
    t.loc[~fixed, "aircon_share_high"] = round(x, 3)
    t.loc[~fixed, "basis"] = t.loc[~fixed, "basis"].astype(str).str.split(" | ", regex=False).str[0] + (
        f" | air conditioning calibrated to the JSS 2025 ({JSS_SHARE:.1%} of workers with access): high {x:.3f}, central half")
    note = (f"# Air-conditioned shares calibrated to the 2025 Jobs and Skills Survey by scripts/helpers/calibrate_aircon_jss.py"
            f" (23 December 2026): x = {x:.3f} for the groups without their own evidence; central x/2, low 0, high x.")
    path.write_text("\n".join([h for h in header if "calibrated to the 2025 Jobs" not in h] + [note])
                    + "\n" + t.to_csv(index=False))
    ac = (indoor * t.aircon_share).sum()
    print(f"{path.name}: total employment {emp_total:,.0f} thousand; x = {x:.3f}; "
          f"air-conditioned workers, central {ac:,.0f} thousand ({ac / emp_total:.1%} of employment)")
    return x


if __name__ == "__main__":
    calibrate(LAB / "services_assumptions.csv", 2023)
    calibrate(LAB / "services_assumptions_2021.csv", 2021)
