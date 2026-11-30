# E1: check of Van's electricity files (40db708)

A check, not a result. Script: `scripts/check_electricity_inputs.py`.

38 of 38 checks pass.

| path | check | ok | detail |
|---|---|---|---|
| observed | 1 structure | yes | 83,274 rows, 1950-01-02 to 2025-12-31, every day x 3 grids: True; 0 missing; TMEAN 21.0 to 31.1 °C |
| observed | 1 structure (hourly) | yes | 666,208 hours, 1950-01-01 08:00:00 to 2025-12-31 23:00:00 PHT, no gaps: True, 0 missing |
| weights | 2 grid weights | yes | sum by grid Luzon 0.999999, Visayas 1.000000, Mindanao 1.000000; MIMAROPA weight 0.0; region -> grid as region_grid_map.csv: True; 349 cells in 501 cell-region pieces |
| observed | 3 CDD falls with the base, by at most 1 per °C | yes | step between bases -0.0000 to 1.0000 |
| observed | 3 CDD >= max(0, TMEAN - T*) | yes | min difference -0.00000; mean excess at 24 °C 0.242 (hours and cells above the base on days whose mean is below it) |
| observed | 3 TMIN <= TMEAN <= TMAX | yes | 0 violations |
| observed | 3 TMEAN = daily mean of the hourly grid file | yes | 83,274 grid-days, max |difference| 0.0003 °C (hourly file has 3 decimals) |
| observed | 3 CDD >= CDD of the grid's hourly mean | yes | CDD24 minus CDD24 of the hourly grid temperature: min -0.0001, mean 0.119, 95th pct 0.245 (cells differ within a grid) |
| forecast | 1 structure | yes | 73 draws, 30 months 2026-01 to 2028-06, 199,563 rows, 0 duplicate draw-day-grid, 0 missing |
| forecast | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1951-2025 |
| forecast | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| forecast | 4 CDD change within the bounds of the regions' shifts | yes | 0 grid-days outside [sum w min(0, shift), sum w max(0, shift)] over 5 bases x 2 runs |
| forecast | 7 scenario = neutral 7+ months after the last non-zero RONI | yes | last non-zero RONI 2027-06; 39,693 grid-days after 2027-12, max |diff| 0; lead-in months in path.csv 6 |
| 1997-98 | 1 structure | yes | 73 draws, 30 months 1996-10 to 1999-03, 199,728 rows, 0 duplicate draw-day-grid, 0 missing |
| 1997-98 | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1950-2025 |
| 1997-98 | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| 1997-98 | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| 1997-98 | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 1997-04 to 1998-03; 79,716 grid-days outside, max |diff| 0; table ends 1999-03 |
| 2015-16 | 1 structure | yes | 73 draws, 30 months 2014-10 to 2017-03, 199,785 rows, 0 duplicate draw-day-grid, 0 missing |
| 2015-16 | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1950-2025 |
| 2015-16 | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| 2015-16 | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| 2015-16 | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 2015-04 to 2016-03; 79,716 grid-days outside, max |diff| 0; table ends 2017-03 |
| 2023-24 | 1 structure | yes | 73 draws, 27 months 2023-01 to 2025-03, 179,637 rows, 0 duplicate draw-day-grid, 0 missing |
| 2023-24 | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1951-2025 |
| 2023-24 | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| 2023-24 | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| 2023-24 | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 2023-07 to 2024-03; 79,497 grid-days outside, max |diff| 0; table ends 2025-03 |
| unit | 1 structure | yes | 73 draws, 30 months 2001-01 to 2003-06, 199,509 rows, 0 duplicate draw-day-grid, 0 missing |
| unit | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1951-2025 |
| unit | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| unit | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| unit | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 2001-07 to 2002-06; 79,278 grid-days outside, max |diff| 0; table ends 2003-06 |
| all | 6 neutral shift depends only on the historical month | yes | 2,691 historical month-grids, 2,691 in more than one path; max spread across paths 0 °C |
| forecast | 8 RONI path = ours (c3s_path_2026-11.csv) | yes | 36 common months (2025-07 to 2028-06), max |difference| 0 |
| forecast | 8 simulated months = path months after the lead-in | yes | simulated 2026-01 to 2028-06 (30); path 2026-01 to 2028-06 (30) |
| 2026 | 9 our CDD reproduces Van's observed days (Nov-Dec 2025, raw Azure files) | yes | 180 grid-days 2025-11-02 to 2025-12-31; max |error| CDD22 5e-05, CDD23 5e-05, CDD24 5e-05, CDD25 5e-05, CDD26 5e-05, TMEAN 7e-05, TMAX 7e-05, TMIN 7e-05; hourly grid temperature 0.0005 °C |
| 2026 | 9 observed daily CDD Aug-Nov 2026 (our t2m, Van's weights) | yes | 2026-08-01 to 2026-11-14, 106 days x 3 grids, no gaps; written to data/processed/electricity_observed_daily_3grids_2026.csv |

## 2026 against 1991-2020 (diagnostic)

Monthly mean of daily CDD24 and TMEAN, 2026 minus the 1991-2020 mean of the same month; rank = place of 2026 among 1950-2026 (1 = highest CDD24). November 2026 covers 1-14 Nov only (ERA5T).

| month | grid | CDD24 2026 | CDD24 - clim | TMEAN - clim | rank |
|---|---|---|---|---|---|
| 8 | Luzon | 2.93 | -0.03 | -0.01 | 24 |
| 8 | Mindanao | 3.56 | +1.25 | +1.39 | 1 |
| 8 | Visayas | 4.71 | +1.40 | +1.41 | 1 |
| 9 | Luzon | 3.39 | +0.46 | +0.49 | 5 |
| 9 | Mindanao | 3.26 | +0.93 | +1.07 | 1 |
| 9 | Visayas | 4.20 | +0.99 | +1.01 | 1 |
| 10 | Luzon | 4.05 | +1.10 | +1.16 | 1 |
| 10 | Mindanao | 3.03 | +0.71 | +0.85 | 2 |
| 10 | Visayas | 3.87 | +0.78 | +0.79 | 2 |
| 11 | Luzon | 3.54 | +0.86 | +0.91 | 1 |
| 11 | Mindanao | 3.21 | +0.95 | +1.09 | 1 |
| 11 | Visayas | 3.95 | +0.98 | +1.00 | 2 |
