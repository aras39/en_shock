# Historical WESM prices and NGCP hourly load (found 30 December 2026)

Public copies of Wholesale Electricity Spot Market (WESM) prices and National Grid Corporation of the Philippines (NGCP) hourly load, collected from public GitHub repositories of student and research projects. The underlying data are published by IEMOP/PEMC and NGCP; the repositories carry no licence. They are secondary copies: check them against the official monthly figures before use, and replace them with IEMOP data if those arrive.

| File | Content | Period | Source (GitHub) |
|---|---|---|---|
| `wesm_hourly_effective_gwap_2015-01_2021-06.csv` | Hourly Effective GWAP (generator-weighted average price, PHP/MWh) and its rolling average, Luzon-Visayas system | 9 Jan 2015 to 25 Jun 2021, 56,640 hours, no gaps | vankler/Electricity-Price-Forecasting-in-WESM (undergraduate thesis; monthly files from the WESM website) |
| `wesm_hourly_price_2020-12_2024-12.csv` | Hourly average market price (PHP/MWh), system | 26 Dec 2020 to 25 Dec 2024, 35,064 hours | alfredo3robles/Electricity-Price-Forecasting-Capstone (`wesm_db_ave`) |
| `wesm_hourly_lwap_by_region_2022-12_2023-06.csv` | Load-weighted average price (LWAP, PHP/MWh) by region (CLUZ, CVIS, CMIN, SYSTEM), hourly mean of 5-minute values | 1 Dec 2022 to 9 Jun 2023 | jdumali/wesm-nbeats (IEMOP file PROD_RAW_NMMS_PUB_LWAP) |
| `wesm_hourly_luzon_nodes_php_kwh_2023-11_2025-08.csv` | Nodal prices at two Luzon nodes (Botolan, Olongapo; PHP/kWh), hourly mean of 5-minute values | 26 Nov 2023 to 25 Aug 2025 | Superbi12/Historical-WESM-Price |
| `ngcp_hourly_load_per_grid_2013_2025.csv` | NGCP actual hourly load (MW) by grid: Luzon, Visayas, Mindanao, and the Visayas sub-grids | 1 Jan 2013 to 31 Dec 2025, no gaps | jstnphlp/css142p-luzon-demand-simulation (NGCP workbook "Hourly Demand per Grid") |

## Checks done

- Effective GWAP, billing year 2016 (26 Dec 2015 to 25 Dec 2016): mean PHP 2,693/MWh, against PHP 2,948/MWh in PEMC's Annual Market Assessment Report 2016. The gap suggests a different weighting (time- against load-weighted); the series is usable for the response to heat, not as the official level.
- 2020-12 to 2024-12 price, billing month June 26 to July 25 2024: PHP 5.97/kWh, the same as IEMOP's reported system-wide average for that month; April 2024 billing PHP 6.50/kWh (IEMOP reported PHP 6.90 for early April).
- The two hourly price series overlap from 26 Dec 2020 to 25 Jun 2021: correlation 0.83, means PHP 4,369 and 4,112/MWh. They are different measures: do not splice them without care.
- NGCP Luzon peak 13,957 MW on 24 April 2024, the recorded all-time peak. The Mindanao sheet has a maximum of 9,807 MW, far above its normal range (about 2,000 MW): at least one outlier to clean.

## What is still missing

- Regional (Luzon, Visayas, Mindanao) daily or hourly prices for 2015-2022 and for 2024 (the 2023-24 El Nino peak); only the system price and two Luzon nodes cover 2024.
- Official IEMOP files (settlement prices, LWAP and GWAP by region) for the whole period.
