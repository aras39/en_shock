# Electricity data

## ember_monthly_philippines.csv

Monthly electricity generation by source and electricity demand for the Philippines, national level (no split by grid).

- **Source:** Ember, Monthly Electricity Data, global release file `release_generation_monthly_global.csv` (https://ember-energy.org/data/monthly-electricity-data). This file keeps only the rows for the Philippines; the columns are unchanged.
- **Downloaded:** 11 December 2026.
- **Period:** January 2017 to September 2026 (117 months, no gaps).
- **Sources covered:** coal, gas, other fossil, hydro, solar, wind, bioenergy, other renewables, with the aggregates (fossil, renewables, clean, wind and solar, total generation) and demand. Units: TWh for generation and demand, MtCO2e for emissions.
- **Licence:** CC BY 4.0. Cite Ember as the source when the data are used.

### Notes for the El Niño work

- The series covers the 2019 and 2023-24 El Niño episodes, but not 2015-16.
- It is national only. Prices and hourly demand by grid (Luzon, Visayas, Mindanao) are not included; these are still to be requested from the Independent Electricity Market Operator of the Philippines (IEMOP) or the Department of Energy (DOE).

## wesm_luzon_hourly_2006_2021.csv

Hourly Wholesale Electricity Spot Market (WESM) prices for the Luzon grid, in Philippine pesos per MWh.

- **Source:** "WESM Hourly Database 2021 Update" (sheet "Hourly Database"), compiled by Edward Bodmer from WESM downloads and published at https://edbodmer.com/merchant-prices/philippines-prices-wesm/. Not an official IEMOP or Philippine Electricity Market Corporation (PEMC) release; no terms of use are stated on the page.
- **Period:** 26 June 2006, hour 1, to 25 March 2021, hour 23 (129,287 hours).
- **Price definition:** the compiler's sheets label the 2006-2013 prices "Market Clearing Price" and the 2016-2021 prices "GWAP" (generator weighted average price). The definition may therefore not be the same over the whole period, and GWAP differs from the load weighted average price (LWAP).
- **Columns:** `datetime` (end of the trading hour), `hour_ending` (1 to 24), `price_php_mwh`, `flag`.
- **Flags:**
  - empty: value as in the source file.
  - `missing`: hour not in the source file (7,683 hours, all between September 2013 and January 2015).
  - `duplicate_conflict`: the source file has the same hour more than once with different prices; price set to empty (517 hours).
  - `suspect_2013_2015`: other hours between 18 September 2013 and January 2015, where the source file has many repeated and missing hours (3,824 hours). Use with care.
- **Check:** the mean price in 2020 is 50.8% lower than in 2019 in this file; IEMOP reported a 54.8% fall in WESM prices for 2020 (system-wide, not Luzon only).
- **El Niño coverage:** the 2009-10, 2015-16 and 2018-19 episodes are complete, with no flagged hours. The file ends in March 2021, so the 2023-24 episode is not covered.
- **Not included:** Visayas and Mindanao prices, demand, and the intervals with a secondary price cap or administered prices.
