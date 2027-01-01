# NGCP hourly load by grid, 1 January 2013 to 31 October 2026

Source: National Grid Corporation of the Philippines (NGCP), workbook "Hourly Demand per Grid",
www.ngcp.ph/operations, downloaded by Alper Aras on 1 January 2027 and kept here as
`NGCP_Hourly_Demand_per_Grid_2013_2026.xlsx` (sheets for Luzon, Visayas, Mindanao and the Visayas sub-grids Cebu,
Negros, Panay, Leyte-Samar, Bohol).

`ngcp_hourly_load_per_grid_2013_2026.csv`: `date`, `hour_ending` (1-24), `grid`, `load_mw` (actual load, MW),
`suspect` (true for one Mindanao value of 9,807 MW on 7 December 2023, hour 24, far above the normal range of about
2,000-3,000 MW; drop or replace it). Rebuilt by `parse_ngcp_hourly_load.py`.

Checks: for 1 January 2013 to 31 December 2025 every value equals the earlier copy
(`ngcp_hourly_load_per_grid_2013_2025.csv`, taken from a public GitHub copy of the same NGCP workbook): 911,607 hours,
no difference. This file adds January to October 2026 and replaces the earlier one. Luzon's highest load is
14,451 MW on 28 May 2026, hour ending 15.
