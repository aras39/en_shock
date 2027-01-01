# Official WESM load-weighted average prices (LWAP) by region, 17 February to 31 December 2026

Source: Independent Electricity Market Operator of the Philippines (IEMOP), public Market Data pages
"Load Weighted Average Prices (Final)" and "Load Weighted Average Prices (Original)" (www.iemop.ph/market-data/...),
one CSV per day with 5-minute LWAP (PHP/MWh) for CLUZ (Luzon), CVIS (Visayas), CMIN (Mindanao) and SYSTEM.
Downloaded on 1 January 2027. The IEMOP server keeps these files only back to 17 February 2026; earlier days return
"not found" (checked back day by day). Older official 5-minute data is sold by IEMOP (MIND, Knowledge Suites).

| File | Content |
|---|---|
| `iemop_lwap_daily_files_2026.tar.gz` | The 600 daily files as downloaded: `finallwap/` (282 days, 17 Feb to 25 Nov 2026) and `origlwap/` (318 days, 17 Feb to 31 Dec 2026) |
| `iemop_lwap_5min_by_region_2026.csv` | `interval_end`, `region`, `lwap_php_mwh`, `version` (final up to 25 Nov 2026; original for 26 Nov to 31 Dec 2026, not yet final) |
| `iemop_lwap_hourly_by_region_2026.csv` | Hourly means of the 5-minute values by region (`hour_start` = interval end minus 5 minutes, floored to the hour), with `version` |
| `build_iemop_lwap.py` | Rebuilds the two tables from the daily files |

Checks and caveats:
- No missing days. Each day has 288 intervals per region (four days have 287).
- Use the final prices. Original prices differ from final in most intervals (all of April 2026, when the market was
  suspended and administered prices applied) and include extreme values (up to PHP 773,503/MWh in August 2026) that
  the final settlement corrects. 26 November to 31 December 2026 are original prices only; treat them as provisional.
- Simple billing-month means of the hourly values are about 0.95 of PEMC's official monthly LWAP (system: March 0.94,
  April 0.99, May 0.95, June 0.95, July 0.95, August 0.97, September 0.96), because the official monthly figure weights
  intervals by load. Scale hourly values to the official monthly level, or weight by NGCP hourly load.
- Negative prices occur (down to PHP -11,503/MWh in the final data).
