# E2: daily grid panel, public IEMOP months (pipeline test)

A check, not a result. Script: `scripts/build_electricity_panel.py`; functions in `src/electricity/panel.py`. Output: `data/processed/electricity_panel_daily.csv`.

4 of 4 checks pass.

| check | ok | detail |
|---|---|---|
| 1 coverage | yes | 282 days (2026-02-17 to 2026-11-25) x 3 grids; intervals per grid-day used 288-288 (288 = full day); 63 price intervals without demand in the source, all filled by interpolation (63 grid-intervals on 4 days: 2026-02-23 18, 2026-03-15 1, 2026-06-09 1, 2026-10-16 1 per grid) |
| 2 daily price: hourly weighting = direct weighting | yes | max |difference| 1.4e-14 PHP/kWh; demand-weighted vs simple mean, median by grid: Luzon +2.6%, Visayas +5.4%, Mindanao +5.8% |
| 3 no missing CDD, reserve margin, fuel or caps | yes | none missing; capacity year used: 2026 -> 2025; reserve margin Luzon 0.510, Visayas 0.338, Mindanao 0.595 |
| 4 censoring evidence (not yet a rule) | yes | grid-days with intervals at or above the offer cap: Luzon 51 days (746 intervals); Mindanao 170 days (6,267 intervals); Visayas 180 days (5,544 intervals); grid-days with intervals at the SPC (regional price 1.5-2.6% above the cap, losses): Luzon 83, Visayas 100, Mindanao 121; trigger proxy fires on 12 days: 2026-05-29, 2026-05-30, 2026-06-17, 2026-06-18, 2026-06-19, 2026-06-23, 2026-06-24, 2026-06-25, 2026-07-08, 2026-07-09, 2026-07-10, 2026-11-25 |

## Monthly means (diagnostic)

Mean of the daily demand-weighted price (PHP/kWh), daily demand (GWh), daily CDD24, and intervals at or above the offer cap. August starts on the 21st.

| month | grid | days | price | demand | CDD24 | intervals at offer cap |
|---|---|---|---|---|---|---|
| 2026-02 | Luzon | 12 | 3.44 | 225.5 | 2.47 | 0 |
| 2026-02 | Mindanao | 12 | 4.49 | 46.0 | 1.73 | 9 |
| 2026-02 | Visayas | 12 | 4.88 | 45.1 | 2.60 | 3 |
| 2026-03 | Luzon | 31 | 4.53 | 225.0 | 2.57 | 11 |
| 2026-03 | Mindanao | 31 | 4.96 | 48.4 | 2.40 | 3 |
| 2026-03 | Visayas | 31 | 5.58 | 45.1 | 2.66 | 8 |
| 2026-04 | Luzon | 30 | 5.69 | 246.2 | 4.63 | 0 |
| 2026-04 | Mindanao | 30 | 5.70 | 50.5 | 3.53 | 0 |
| 2026-04 | Visayas | 30 | 5.71 | 48.2 | 4.09 | 0 |
| 2026-05 | Luzon | 31 | 7.95 | 269.7 | 5.83 | 259 |
| 2026-05 | Mindanao | 31 | 10.74 | 51.0 | 3.36 | 405 |
| 2026-05 | Visayas | 31 | 12.18 | 51.7 | 4.96 | 762 |
| 2026-06 | Luzon | 30 | 7.65 | 256.6 | 4.53 | 297 |
| 2026-06 | Mindanao | 30 | 12.87 | 50.4 | 3.16 | 1,141 |
| 2026-06 | Visayas | 30 | 14.95 | 51.1 | 4.42 | 1,462 |
| 2026-07 | Luzon | 31 | 7.42 | 251.7 | 4.04 | 59 |
| 2026-07 | Mindanao | 31 | 11.94 | 48.7 | 2.48 | 391 |
| 2026-07 | Visayas | 31 | 11.98 | 49.1 | 3.82 | 357 |
| 2026-08 | Luzon | 31 | 4.78 | 224.8 | 2.93 | 37 |
| 2026-08 | Mindanao | 31 | 13.69 | 51.9 | 3.56 | 1,579 |
| 2026-08 | Visayas | 31 | 12.64 | 50.1 | 4.71 | 955 |
| 2026-09 | Luzon | 30 | 5.84 | 238.4 | 3.39 | 27 |
| 2026-09 | Mindanao | 30 | 13.05 | 51.2 | 3.26 | 1,364 |
| 2026-09 | Visayas | 30 | 12.82 | 49.9 | 4.20 | 928 |
| 2026-10 | Luzon | 31 | 7.85 | 250.5 | 4.05 | 26 |
| 2026-10 | Mindanao | 31 | 11.97 | 50.2 | 3.03 | 872 |
| 2026-10 | Visayas | 31 | 11.90 | 49.9 | 3.87 | 640 |
| 2026-11 | Luzon | 25 | 6.64 | 239.2 | 3.57 | 30 |
| 2026-11 | Mindanao | 25 | 10.12 | 50.2 | 3.11 | 503 |
| 2026-11 | Visayas | 25 | 10.01 | 50.2 | 4.03 | 429 |
