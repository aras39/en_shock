# PEMC monthly market reports: monthly table by grid, 2011 to 2026

Built 1 January 2027 for the El Niño electricity model (Philippines).

## Files

| File | Content |
|---|---|
| `pemc_monthly_by_grid_2011_2026.csv` | Main table. One row per WESM billing month (26th of the previous month to the 25th), January 2011 to September 2026 (189 rows; January 2018 has no report). |
| `pemc_monthly_raw_answers.csv` | The values as read from each report, before the steps below, with the reader's note and a quoted phrase from the report. |
| `pemc_monthly_task.md` | The reading instructions used for every report. |
| `pemc_hydro_outage_by_month.csv` | Hydro plant outages by billing month from the outage lists of the reports (58 reports, mostly July 2022 to September 2026; earlier lists are in another layout and not parsed): number of hydro outage rows, rows whose cause is lack of water, and average MW out (all causes; water-related only). |
| `pemc_hydro_outage_rows.csv` | Each hydro outage row: report, page, plant and unit, MW, date out and in, cause as printed, water-related flag. |
| `build_hydro_outage.py` | Rebuilds the two hydro outage files from the page texts. |
| `ngcp_billing_month_mean.csv` | Billing-month mean of NGCP hourly load by grid (MW), 2013 to 2025, used for checks and gap filling. |

Source documents: the 188 PEMC monthly reports (MMAR 2011 to June 2023, MMAH July 2023 to July 2024, MMS 2025 to September 2026) and their page texts, in `data/electricity_external/2027-01-01/pemc_monthly_reports/` on Azure.

## How the table was made

1. For each report, the pages with the monthly summary tables were selected from the page texts (OCR for scanned pages).
2. Each report was read in full by a language-model reader, which recorded only the report's own billing-month averages. It did not use previous-month, year-ago, weekly, peak or cap values. Where a value was garbled by OCR, shown only in a chart, or stated differently in two places without a clear choice, the field was left empty. Each row keeps the reader's note (pages used, conflicts) and a quoted phrase from the report.
3. Fields: load-weighted average price (LWAP, PHP/MWh) for the system and each grid; average demand (MW); supply margin (MW); average outage capacity (total and hydro, MW); share of trading intervals under the secondary price cap (SPC) and administered price (AP), by grid, in percent; spot share in percent.

## Checks

- **Luzon price against an independent hourly series.** Billing-month means of hourly Luzon WESM prices (2011 to 2021, 104 months) were compared with the report Luzon price (system price where no Luzon price is given). The hourly simple mean is 0.925 times the report LWAP at the median (10th to 90th percentile 0.867 to 0.955; correlation 0.987). No month falls more than 20% off the median ratio.
- **Demand against NGCP hourly load.** Report demand divided by the NGCP billing-month mean: Luzon median 1.021 (51 months, range 1.01 to 1.12), Visayas 0.994 (45 months, 0.91 to 1.14), Mindanao 1.053 (17 months, 1.04 to 1.13). All months are within 15%. This also confirms the grid order for July 2023 to June 2024, where the OCR had dropped the grid names.
- **Against values restated in later reports.** 166 previous-month and year-ago prices restated in 2012 to 2018 reports were compared with the table: 90% agree within 2%. The rest are mostly 2011, mid-2014 and mid-2017 values, restated 5 to 16% higher in a later report. The table keeps the value from the month's own report, which fits the hourly series (ratio 0.95 to 0.99 in those months).
- **Mindanao price, 2023.** The report values agree with an hourly regional LWAP series to within 0.3% (February to May 2023).

## Derived columns

- `lwap_luzon_visayas`: January to June 2023, when Mindanao had joined the market and the reports gave one Luzon-Visayas price and a separate Mindanao price.
- `lwap_luzon_best`: the Luzon price for the model. Report Luzon price; else the report system price before 2023 (Luzon is about 80% of Luzon-Visayas demand); else the Luzon-Visayas price. Two months come from the hourly Luzon series divided by 0.925: January 2018 (no report) and March 2021 (price only as a chart label). For March 2021 this gives 4,380, against a chart label of 4,381.
- `demand_<grid>_best`: report demand; else the NGCP billing-month mean times the median ratio above (1.021, 0.994, 1.053). The `_source` column says which.
- `check_lwap_hourly_luzon_mean`, `check_ratio_hourly_to_report`: the check above, by month.

## Months that need care (`event_flag`)

- **2011 to April 2014:** the reports give an "average market price": LWAP with some intervals replaced by ex-post, re-run, administered or substitute prices.
- **November 2013 to March 2014:** the Visayas market was suspended after Typhoon Haiyan (Yolanda); only Luzon values. The very high Luzon prices of November and December 2013 were later voided by the regulator and replaced with regulated prices; check before using them.
- **May and June 2014:** averages after the secondary price cap; the uncapped values are in the note.
- **September 2014:** the Luzon-Visayas HVDC link was down; no system price.
- **July to September 2017:** Visayas market suspension and HVDC outage; September 2017 has only sub-period averages and is empty.
- **March to May 2020:** COVID-19 lockdown.
- **April 2026:** the market was suspended by the regulator; administered prices in all intervals. **May 2026:** the market restarted on 1 May; part of the month at administered prices.

## Hydro outages for lack of water

Water-related means the printed cause mentions insufficient water supply, low water or forebay elevation, low
reservoir level, low inflow, hydrological constraints, rule curve or drought; water leaks and cooling water are
excluded. Overlapping outages of the same unit are merged; an outage with no return date counts to the end of the
billing period. Average MW out = MW-days within the billing period / days in the period.

El Niño 2023-24 shows clearly: water-related hydro outages averaged 85 MW in March 2024, 240 MW in April, 355 MW in
May and 76 MW in June (mostly Agus and Pulangi in Mindanao, and Bakun, Ambuklao and Binga in Luzon), against a
March-June average of 17 MW in 2023, 1 MW in 2025 and 3 MW in 2026. The April 2024 report also says that hydro plants
posted a significant increase in capacity on outage with the reduced water availability under El Niño.
Limits: the lists record plant outages as the reports print them; derating short of an outage is not in them, and
months before July 2022 are not covered.

## Gaps

- Price is missing for September 2017 (sub-period only) and October 2023 (chart only); January 2018 and March 2021 are filled from the hourly series.
- From 2019, and again from 2021, many reports give "demand plus reserve" instead of demand; those cells are empty in the report columns and filled from NGCP in `demand_<grid>_best`.
- Supply margin is stated by grid in few months. Its definition changed in January 2016 (net of reserves), so it is not comparable across that date.
- SPC and AP percentages are stated mostly from 2021 onward; earlier reports give interval counts, left empty.
- Hydro outage and spot share are stated in few months.
- An hourly system price series for 2021 to 2024 from another public repository was checked and not used: it departs from the reports by up to 87% in late 2023 and 2024.
