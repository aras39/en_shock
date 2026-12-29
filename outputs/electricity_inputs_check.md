# E1: check of Van's electricity files (0228614)

A check, not a result. Script: `scripts/check_electricity_inputs.py`.

68 of 68 checks pass.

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
| forecast boot | 1 structure | yes | 73 draws, 30 months 2026-01 to 2028-06, 199,563 rows, 0 duplicate draw-day-grid, 0 missing |
| forecast boot | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1951-2025 |
| forecast boot | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| forecast boot | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| forecast boot | 7 scenario = neutral 7+ months after the last non-zero RONI | yes | last non-zero RONI 2027-06; 39,693 grid-days after 2027-12, max |diff| 0; lead-in months in path.csv 6 |
| forecast boot | 10 paired with the main draws; range at least as wide | yes | same draw-day-grid rows and hist_date: True; one replicate per draw: True; 73 replicates; 10-90 range of the monthly CDD24 effect, boot / main, median over 52 month-grids 26.54 (min 3.49, max 219.12); max |mean CDD24 effect boot - main| 0.031; boot 10-90 range of the TMEAN effect, median 0.254, max 0.485 °C (main: one shift, range 0) |
| 1997-98 boot | 1 structure | yes | 73 draws, 30 months 1996-10 to 1999-03, 199,728 rows, 0 duplicate draw-day-grid, 0 missing |
| 1997-98 boot | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1950-2025 |
| 1997-98 boot | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| 1997-98 boot | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| 1997-98 boot | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 1997-04 to 1998-03; 79,716 grid-days outside, max |diff| 0; table ends 1999-03 |
| 1997-98 boot | 10 paired with the main draws; range at least as wide | yes | same draw-day-grid rows and hist_date: True; one replicate per draw: True; 73 replicates; 10-90 range of the monthly CDD24 effect, boot / main, median over 46 month-grids 24.38 (min 3.51, max 123.11); max |mean CDD24 effect boot - main| 0.026; boot 10-90 range of the TMEAN effect, median 0.213, max 0.415 °C (main: one shift, range 0) |
| 2015-16 boot | 1 structure | yes | 73 draws, 30 months 2014-10 to 2017-03, 199,785 rows, 0 duplicate draw-day-grid, 0 missing |
| 2015-16 boot | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1950-2025 |
| 2015-16 boot | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| 2015-16 boot | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| 2015-16 boot | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 2015-04 to 2016-03; 79,716 grid-days outside, max |diff| 0; table ends 2017-03 |
| 2015-16 boot | 10 paired with the main draws; range at least as wide | yes | same draw-day-grid rows and hist_date: True; one replicate per draw: True; 73 replicates; 10-90 range of the monthly CDD24 effect, boot / main, median over 48 month-grids 26.71 (min 3.44, max 127.39); max |mean CDD24 effect boot - main| 0.024; boot 10-90 range of the TMEAN effect, median 0.196, max 0.402 °C (main: one shift, range 0) |
| 2023-24 boot | 1 structure | yes | 73 draws, 27 months 2023-01 to 2025-03, 179,637 rows, 0 duplicate draw-day-grid, 0 missing |
| 2023-24 boot | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1951-2025 |
| 2023-24 boot | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| 2023-24 boot | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| 2023-24 boot | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 2023-07 to 2024-03; 79,497 grid-days outside, max |diff| 0; table ends 2025-03 |
| 2023-24 boot | 10 paired with the main draws; range at least as wide | yes | same draw-day-grid rows and hist_date: True; one replicate per draw: True; 73 replicates; 10-90 range of the monthly CDD24 effect, boot / main, median over 39 month-grids 22.81 (min 3.18, max 102.78); max |mean CDD24 effect boot - main| 0.016; boot 10-90 range of the TMEAN effect, median 0.124, max 0.377 °C (main: one shift, range 0) |
| unit boot | 1 structure | yes | 73 draws, 30 months 2001-01 to 2003-06, 199,509 rows, 0 duplicate draw-day-grid, 0 missing |
| unit boot | 5 same residual days (scenario and neutral share one row) | yes | hist_date = date shifted by whole years: True; one shift per draw: True; same hist_date in the 3 grids: True; days per month = days of the historical month: True; historical years 1951-2025 |
| unit boot | 4 TMEAN/TMAX/TMIN = observed of hist_date + grid shift | yes | 0 rows without an observed day or shift; max |error| 0.00010 °C over the 3 variables and 2 runs |
| unit boot | 4 CDD change against the grid shift (loose: regions' shifts not in the file) | yes | 0 grid-days where the CDD change has the wrong sign or exceeds |shift| by > 0.05 |
| unit boot | 7 scenario = neutral before the episode and 7+ months after it | yes | RONI non-zero 2001-07 to 2002-06; 79,278 grid-days outside, max |diff| 0; table ends 2003-06 |
| unit boot | 10 paired with the main draws; range at least as wide | yes | same draw-day-grid rows and hist_date: True; one replicate per draw: True; 73 replicates; 10-90 range of the monthly CDD24 effect, boot / main, median over 48 month-grids 24.72 (min 3.25, max 102.49); max |mean CDD24 effect boot - main| 0.017; boot 10-90 range of the TMEAN effect, median 0.128, max 0.470 °C (main: one shift, range 0) |
| forecast | 8 RONI path = ours (c3s_path_2026-11.csv, zero before the onset 2026Q2) | yes | 36 common months (2025-07 to 2028-06), max |difference| 0 |
| forecast | 8 simulated months = path months after the lead-in | yes | simulated 2026-01 to 2028-06 (30); path 2026-01 to 2028-06 (30) |
| 2026 | 9 our CDD reproduces Van's observed days (Nov-Dec 2025, raw Azure files) | yes | 180 grid-days 2025-11-02 to 2025-12-31; max |error| CDD22 5e-05, CDD23 5e-05, CDD24 5e-05, CDD25 5e-05, CDD26 5e-05, TMEAN 7e-05, TMAX 7e-05, TMIN 7e-05; hourly grid temperature 0.0005 °C |
| 2026 | 9 observed daily CDD Feb-Dec 2026 (our t2m, Van's weights) | yes | 2026-02-02 to 2026-12-23, 325 days x 3 grids, no gaps; written to data/processed/electricity_observed_daily_3grids_2026.csv |

## 2026 against 1991-2020 (diagnostic)

Monthly mean of daily CDD24 and TMEAN, 2026 minus the 1991-2020 mean of the same month; rank = place of 2026 among 1950-2026 (1 = highest CDD24). Recent days are ERA5T; the last month may be partial.

| month | grid | CDD24 2026 | CDD24 - clim | TMEAN - clim | rank |
|---|---|---|---|---|---|
| 2 | Luzon | 2.05 | +0.14 | +0.27 | 22 |
| 2 | Mindanao | 2.00 | +0.08 | +0.23 | 20 |
| 2 | Visayas | 2.43 | +0.11 | +0.17 | 21 |
| 3 | Luzon | 2.57 | -0.26 | -0.40 | 52 |
| 3 | Mindanao | 2.40 | +0.02 | -0.01 | 23 |
| 3 | Visayas | 2.66 | -0.35 | -0.41 | 43 |
| 4 | Luzon | 4.63 | +0.46 | +0.45 | 7 |
| 4 | Mindanao | 3.53 | +0.59 | +0.62 | 6 |
| 4 | Visayas | 4.09 | +0.10 | +0.05 | 22 |
| 5 | Luzon | 5.83 | +1.38 | +1.40 | 1 |
| 5 | Mindanao | 3.36 | +0.47 | +0.55 | 9 |
| 5 | Visayas | 4.96 | +0.71 | +0.72 | 8 |
| 6 | Luzon | 4.53 | +0.61 | +0.64 | 6 |
| 6 | Mindanao | 3.16 | +0.72 | +0.82 | 2 |
| 6 | Visayas | 4.42 | +0.71 | +0.72 | 2 |
| 7 | Luzon | 4.04 | +0.89 | +0.91 | 3 |
| 7 | Mindanao | 2.48 | +0.27 | +0.37 | 14 |
| 7 | Visayas | 3.82 | +0.60 | +0.61 | 5 |
| 8 | Luzon | 2.93 | -0.03 | -0.01 | 24 |
| 8 | Mindanao | 3.56 | +1.25 | +1.39 | 1 |
| 8 | Visayas | 4.71 | +1.40 | +1.41 | 1 |
| 9 | Luzon | 3.39 | +0.46 | +0.49 | 5 |
| 9 | Mindanao | 3.26 | +0.93 | +1.07 | 1 |
| 9 | Visayas | 4.20 | +0.99 | +1.01 | 1 |
| 10 | Luzon | 4.05 | +1.10 | +1.16 | 1 |
| 10 | Mindanao | 3.03 | +0.71 | +0.85 | 2 |
| 10 | Visayas | 3.87 | +0.78 | +0.79 | 2 |
| 11 | Luzon | 3.50 | +0.82 | +0.89 | 3 |
| 11 | Mindanao | 3.15 | +0.90 | +1.05 | 1 |
| 11 | Visayas | 4.00 | +1.03 | +1.06 | 2 |
| 12 | Luzon | 3.17 | +1.19 | +1.40 | 1 |
| 12 | Mindanao | 3.12 | +1.05 | +1.26 | 1 |
| 12 | Visayas | 3.77 | +1.23 | +1.28 | 1 |
