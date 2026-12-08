# E2: daily grid panel, public IEMOP months (pipeline test)

A check, not a result. Script: `scripts/build_electricity_panel.py`; functions in `src/electricity/panel.py`. Output: `data/processed/electricity_panel_daily.csv`.

4 of 4 checks pass.

| check | ok | detail |
|---|---|---|
| 1 coverage | yes | 97 days (2026-08-21 to 2026-11-25) x 3 grids; intervals per grid-day used 287-288 (288 = full day); 3 price intervals without demand (left out of the weighting) |
| 2 daily price: hourly weighting = direct weighting | yes | max |difference| 1.1e-14 PHP/kWh; demand-weighted vs simple mean, median by grid: Luzon +2.5%, Visayas +5.7%, Mindanao +7.0% |
| 3 no missing CDD, reserve margin, fuel or caps | yes | none missing; capacity year used: 2026 -> 2025; reserve margin Luzon 0.510, Visayas 0.338, Mindanao 0.595 |
| 4 censoring evidence (not yet a rule) | yes | grid-days with intervals at or above the offer cap: Luzon 16 days (88 intervals); Mindanao 88 days (3,411 intervals); Visayas 82 days (2,365 intervals); grid-days with intervals at the SPC (within 1 PHP/MWh): Luzon 0, Visayas 9, Mindanao 3; trigger proxy fires on 1 days: 2026-11-25 |

## Monthly means (diagnostic)

Mean of the daily demand-weighted price (PHP/kWh), daily demand (GWh), daily CDD24, and intervals at or above the offer cap. August starts on the 21st.

| month | grid | days | price | demand | CDD24 | intervals at offer cap |
|---|---|---|---|---|---|---|
| 2026-08 | Luzon | 11 | 4.61 | 229.7 | 3.41 | 5 |
| 2026-08 | Mindanao | 11 | 14.17 | 50.7 | 3.54 | 672 |
| 2026-08 | Visayas | 11 | 13.14 | 49.9 | 4.72 | 368 |
| 2026-09 | Luzon | 30 | 5.84 | 238.4 | 3.39 | 27 |
| 2026-09 | Mindanao | 30 | 13.05 | 51.2 | 3.26 | 1,364 |
| 2026-09 | Visayas | 30 | 12.82 | 49.9 | 4.20 | 928 |
| 2026-10 | Luzon | 31 | 7.85 | 250.5 | 4.05 | 26 |
| 2026-10 | Mindanao | 31 | 11.97 | 50.1 | 3.03 | 872 |
| 2026-10 | Visayas | 31 | 11.90 | 49.9 | 3.87 | 640 |
| 2026-11 | Luzon | 25 | 6.64 | 239.2 | 3.57 | 30 |
| 2026-11 | Mindanao | 25 | 10.12 | 50.2 | 3.11 | 503 |
| 2026-11 | Visayas | 25 | 10.01 | 50.2 | 4.03 | 429 |
