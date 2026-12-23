#!/usr/bin/env python3
"""Markdown note on the labour and world rice shocks of a forecast month, for the monthly pull request."""
import sys

import pandas as pd

d = sys.argv[1].rstrip("/") + "/"
t = pd.read_csv(d + "labour_shocks_episode_totals.csv")
t = t[t["path"].str.startswith("C3S forecast")].set_index("sector")
r = pd.read_csv(d + "world_rice_shocks_episode_totals.csv")
r = r[r["path"].str.startswith("C3S forecast") & (r["case"] == "ban")].iloc[0]
print("\n\n## Labour productivity: total loss, % of a year's productivity\n")
print("| Sector | Central | 90% range | Stress path |\n|---|---|---|---|")
for s in ("agriculture", "electricity", "other"):
    x = t.loc[s]
    print(f"| {s} | {x.total_loss_pct_of_annual:.2f} | {x.p05:.2f} to {x.p95:.2f} | {x.stress_total_pct_of_annual:.2f} |")
print(f"\n**World rice price:** no shock without an export ban; with a ban, {r.S_per_ban_quarter_pct:.1f}% in each of "
      f"{int(r.ban_quarters)} quarters ({r.first_ban_quarter} to {r.last_ban_quarter}).")
print("\nAll three shocks for DEFINE-PH are in ElNino_shocks_DEFINE-PH_C3S_<month>.xlsx in this folder.")
