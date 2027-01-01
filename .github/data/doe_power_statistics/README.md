# Department of Energy (DOE) power statistics, monthly and annual (collected 1 January 2027)

The DOE website was rebuilt in 2026 and its power statistics pages and files are no longer online. These files are
copies of the old DOE files kept by the Internet Archive (Wayback Machine), downloaded by Alper Aras in his browser
on 1 January 2027 and converted to CSV here. Values are as DOE published them; nothing is adjusted.

## CSV files

| File | Content | Period |
|---|---|---|
| `doe_monthly_electricity_sales_consumption_2021_2025.csv` | **Series for the model.** Monthly electricity sales by sector (residential, commercial, industrial, others), own-use, system loss and total consumption (MWh), by grid and Philippines; 2021-2023 from the DOE PDFs below (`parse_doe_sales_2021_2023.py` gives `doe_monthly_electricity_sales_consumption_2021_2023.csv`), 2024-2025 from the existing tables. Checks: sectors add to total sales, sales + own-use + loss add to consumption, grids add to Philippines (all within 1 MWh rounding); total consumption equals DOE total gross generation (2021 106,114,712; 2022 111,515,669; 2023 118,003,909 MWh). Supersedes the earlier `..._2022_2025.csv` and `..._2022_2023.csv` (same values for 2022-2025) | Jan 2021 to Dec 2025 |
| `doe_monthly_gross_generation_2020_2025.csv` | Monthly gross generation (MWh) by grid (Luzon, Visayas, Mindanao, Philippines) and plant type (coal, oil-based and its sub-types, natural gas, renewable energy and its sub-types, total) | Jan 2020 to Dec 2025, without 2024 |
| `monthly_peak_demand_by_grid_2000_2024.csv` | **Series for the model.** Monthly peak demand (MW) by grid, one value per grid-month, with its source: DOE series 2000-2019, DOE 2020 report for 2020, the NGCP-based estimate for 2021-2022 (`is_estimate` = true), DOE 2024 report for 2023-2024. Do not use NGCP hourly load for Mindanao in late 2023: that series has errors there | Jan 2000 to Dec 2024 |
| `doe_monthly_peak_demand_2000_2019.csv` | Monthly system peak demand (MW) by grid | Jan 2000 to Dec 2019 |
| `doe_annual_gross_generation_by_type_2002_2018.csv` | Annual gross generation (MWh) by grid and plant type | 2002 to 2018 |

Columns of the monthly generation file: `month`, `grid`, `coverage`, `plant_type`, `gross_generation_mwh`.
`coverage` is `grid`, `off-grid` or `grid + off-grid`:

- 2021-2023 and 2025: DOE publishes grid and off-grid separately; `grid + off-grid` is their sum, computed here.
- 2020: DOE publishes only `grid + off-grid`.

So `grid + off-grid` is the only coverage available for all years. 2024 is missing: its monthly generation file
by plant type was not found (see below); for 2024 use the monthly consumption by grid. DOE notes that generation includes
grid-connected, embedded and off-grid generators and excludes battery storage (BESS).

| `doe_monthly_electricity_sales_consumption_2024.csv`, `..._2025.csv` | Monthly electricity sales by sector (residential, commercial, industrial, others), own use, system loss and total consumption (MWh), by grid (Luzon, Visayas, Mindanao, Philippines). Total consumption equals gross generation (Philippines 2024: 126,940,827 MWh) | Jan to Dec 2024; Jan to Dec 2025 |
| `doe_monthly_electricity_rates_by_du_2018_2026.csv` | Monthly retail electricity rates (residential, commercial, industrial) and blended generation charge, PHP/kWh, per distribution utility (142 utilities, with grid status, region, island and type) | residential Jan 2018 to Dec 2026; commercial and industrial 84 of the months; blended generation charge only Jan 2025 to Dec 2026; gaps where DOE has no data |
| `doe_compendium_electricity_1990_2021.csv` | Annual electricity tables of the DOE Compendium (section 5): generation by source (GWh, Philippines, 1990-2021, with oil and renewable sub-types); generation by grid and source (GWh, Luzon, Visayas, Mindanao and Philippines, 1998-2021); installed capacity by source (MW, 1990-2021); electricity consumption by sector (GWh, incl. manufacturing sub-sectors, own use and losses, 1990-2021); fuel input to power generation (kTOE, 1990-2021) | 1990 to 2021 |

| `doe_monthly_peak_demand_2023_2024.csv` | Monthly peak demand (MW) by grid (Luzon, Visayas, Mindanao), from the data labels of Figures 2-4 of the DOE 2024 Power Situation Report (source NGCP) | Jan 2023 to Dec 2024 |
| `doe_monthly_peak_demand_2019_2020.csv` | Monthly peak demand (MW) by grid, from the data labels of Figures 5, 9 and 13 of the DOE 2020 Power Situation Report (source NGCP). With the 2000-2019 and 2023-2024 files this leaves only 2021-2022 without monthly peaks | Jan 2019 to Dec 2020 |
| `doe_power_situation_2020_annual.csv` | Annual 2020 (and some 2019) figures from the 2020 Power Situation Report: peak demand by grid with dates, sales and consumption by grid, gross generation by grid, installed and dependable capacity by grid (grid, off-grid) and by technology, yellow and red alerts by grid with dates | 2019, 2020 |
| `doe_power_situation_2019_annual.csv` | Annual 2019 figures from the 2019 Power Situation Report: peak demand by grid with dates, gross generation by grid, sales and consumption by grid and sector, installed and dependable capacity by grid (grid, off-grid) and by technology within each grid (incl. hydro: Luzon 2,593, Visayas 19, Mindanao 1,147 MW installed), yellow and red alerts by grid | 2019 |
| `ngcp_monthly_peak_demand_estimate_2021_2022.csv` | Estimated monthly peak demand (MW) by grid for the two years no DOE source covers: the largest hour of NGCP hourly load in the calendar month, times the grid's median ratio of DOE monthly peak to that hourly peak (Luzon 1.0055, Visayas 1.0011, Mindanao 1.0037, from 2013-2020 and 2023-2024). Not a DOE figure | Jan 2021 to Dec 2022 |
| `fuel_prices/` | World Bank Pink Sheet monthly fuel prices (Brent, Dubai, WTI, Australian and South African coal, US and European gas, Japan LNG), nominal USD, and the BSP monthly peso-dollar rate; see its own README | Jan 2000 to Nov 2026 |
| `iemop_lwap/` | **Official IEMOP 5-minute and hourly LWAP by region** (Luzon, Visayas, Mindanao, system), all that IEMOP's public server still holds; see its own README | 17 Feb to 31 Dec 2026 |
| `ngcp_hourly_load/` | **NGCP hourly load by grid and Visayas sub-grid**, official workbook; replaces the 2013-2025 GitHub copy (identical where they overlap) and adds 2026; see its own README | 1 Jan 2013 to 31 Oct 2026 |
| `ngcp_generation/` | **NGCP monthly gross generation by grid and plant type, hydro included**, January 2013 to September 2026, with a monthly hydro-by-grid series for the model; see its own README | 2013 to 2026 |
| `pagasa_dam_levels/` | PAGASA daily water levels of nine Luzon dams on 32 dates (April 2023 to May 2025), from Wayback Machine captures of PAGASA's Flood Information page, plus 3-4 August 2016 from an archived table image, and 119 readings from the press (mostly Angat) for El Niño episodes 1998-2026 with a monthly Angat table; see its own README | 1998 to 2026 |
| `doe_alert_days_by_grid_2013_2024.csv` | Days with red and yellow alert notices per year, by grid, from the data tables under Figures 34-36 of the 2024 Power Situation Report (source NGCP) | 2013 to 2024 |
| `doe_power_situation_2024_annual.csv` | Annual 2024 figures from the 2024 Power Situation Report: gross generation by grid and (national) by plant type, peak demand by grid (2023 and 2024, and the PDP forecast for 2024), consumption by sector (2023 and 2024, MWh), installed and dependable capacity by grid, grid distribution utility sales by grid. Columns `item`, `grid`, `year`, `value`, `where` (page or figure) | 2023, 2024 |

Columns of the compendium file: `year`, `table`, `unit`, `grid`, `item`, `value`. Shares and growth rates printed in
the Compendium are left out (they can be computed). An empty value is a blank cell in the Compendium; "-" is 0.

## Checks done

- Consumption by grid is not generation by grid once the Mindanao-Visayas interconnection operates (2024): in
  2025 Mindanao generated 20,769 GWh on grid but consumed 18,691 GWh, and Visayas generated 15,994 GWh but consumed
  17,738 GWh; the Philippines totals agree (126,378 GWh, grid only).
- 2024 and 2025 monthly sales: sectors add up to total sales, and total sales + own use + system loss to total consumption, within 3 MWh; Luzon + Visayas + Mindanao equals the Philippines within 3 MWh; the 12 months add up to the annual column.
- Compendium: parts add up to totals within 1 GWh (1.5 kTOE for fuel input) in every table and year: generation =
  coal + natural gas + oil + renewable; oil and renewable = their sub-types; Luzon + Visayas + Mindanao =
  Philippines for every source; installed capacity likewise; total sales = consumption + own use + losses;
  consumption = transport + industry + household + services + agriculture; and the Philippines total of the grid
  table equals the source table. One exception in the Compendium itself: in 1990 renewable generation
  (11,959 GWh) exceeds hydro + geothermal (11,528 GWh) by 431 GWh, with biomass shown as "-".

- Monthly generation: the 12 months sum to DOE's annual total in every row (within 2 MWh of rounding); Luzon +
  Visayas + Mindanao equals the Philippines total within 1 MWh; the Philippines annual totals (grid + off-grid)
  equal DOE's published totals, e.g. 2023: 119,938,897 MWh; 2022: 113,284,634 MWh.
- 2024 Power Situation Report: in each grid and year the largest monthly peak equals the annual peak stated in the
  text (Luzon 14,016 MW in April 2024 and 12,550 MW in 2023; Visayas 2,681 and 2,458; Mindanao 2,577 and 2,323).
  Consumption by sector is taken from the data table of Figure 5, which agrees with DOE's 2024 Power Statistics
  summary; the sentence below the figure gives other numbers (for example residential 42,226 GWh against 41,205 GWh in
  the table). The alert tables print the years 2013, 2014, 2016, 2015, 2017 in that order; the `year_label` column
  keeps this as printed. The report gives generation by plant type only for the whole country, not by grid.
- 2020 Power Situation Report: the 2019 monthly peaks in its charts agree with DOE's monthly peak series in 35 of 36
  grid-months; the exception is Visayas, March 2019 (2,010 MW in the report, 1,956 MW in the DOE series). The largest
  monthly value equals the annual peak in the text for each grid and year (2020: Luzon 11,103, Visayas 2,201, Mindanao
  1,978 MW). Sales by grid add up to the Philippines total within 1 GWh; capacity by technology within 1 MW.
- 2019 Power Situation Report: capacity by technology adds up to each grid's total within 1 MW, and sectors add up
  to each grid's consumption within 2 GWh. Luzon gross generation is 76,176 GWh in the text and 76,167 GWh in the
  summary box; the text value is used. The report counts 46 yellow and 16 red alerts for Luzon in 2019, while the
  2024 report's NGCP chart counts 66 yellow and 17 red alert days: the first counts alert notices, the second days.
- 2021-2022 peak estimates: in 2013-2020 and 2023-2024, 93% of 360 grid-months have a DOE monthly peak within 3% of
  the NGCP hourly peak (the rest are mostly Mindanao in late 2023, where the hourly series has errors, e.g. 9,807 MW in
  December 2023). The estimated annual maxima are within 2% of DOE's actual annual peaks (2024 Power Situation Report,
  p.12): 2021 Luzon 11,663 vs 11,640, Visayas 2,254 vs 2,252, Mindanao 2,108 vs 2,144; 2022 Luzon 12,071 vs 12,113,
  Visayas 2,287 vs 2,316, Mindanao 2,155 vs 2,167 MW.
- Monthly peak demand: in every grid and year the largest monthly value equals DOE's annual maximum; the 2018 and
  2019 editions agree on all 648 overlapping values (2001-2018).

## Source files (in this folder)

| File | DOE title | Wayback address of the original |
|---|---|---|
| `DOE_2023_monthly_gross_generation_wayback.pdf` | 2023 Monthly Gross Generation in MWh (Separate Grid and Off-Grid), updated 19 July 2024 | web.archive.org/web/20240925161323/https://doe.gov.ph/sites/default/files/pdf/energy_statistics/10_2023 Monthly Gross Generation in MWh (Separate Grid and Off-Grid).pdf |
| `DOE_2022_monthly_gross_generation_wayback.pdf` | 2022 Monthly Gross Generation (Separate Grid / Off-Grid) | legacy.doe.gov.ph/sites/default/files/pdf/2022-Gross-Generation-Separate-Grid-and-Off-Grid.pdf |
| `DOE_2021_monthly_gross_generation_wayback.pdf` | 2021 Monthly Generation per Technology per Grid, updated 8 July 2022 | doe.gov.ph/sites/default/files/pdf/energy_statistics/03_2021 Monthly Generation per Technology per Grid_1.pdf |
| `DOE_2020_monthly_gross_generation.numbers` | 2020 Monthly Gross Generation (grid + offgrid) per technology per grid (Excel saved as Apple Numbers) | doe.gov.ph/sites/default/files/pdf/energy_statistics/DOE 2020 Power Statistics_Monthly Gross Generation (grid + offgrid) per technology per grid + total PHL (protected).xlsx |
| `DOE_2001_2019_monthly_peak_demand_wayback.pdf` | Monthly System Peak Demand as of 2019, revised 8 May 2020 | doe.gov.ph/sites/default/files/pdf/energy_statistics/2019_power_statistic_07_monthly_system_peak_demand_per_grid.pdf |
| `DOE_2000_2018_monthly_peak_demand_wayback.pdf` | Monthly System Peak Demand as of 2018, revised 29 March 2019 | 2018 Power Statistics page of doe.gov.ph |
| `DOE_2002_2018_annual_generation_by_type_wayback.pdf` | Gross Power Generation by Plant Type, 2018 Power Statistics, revised 29 March 2019 | 2018 Power Statistics page of doe.gov.ph |

| `DOE_2024_monthly_electricity_sales_consumption_wayback.pdf` | 2024 Monthly Electricity Sales and Power Consumption Data | web.archive.org/web/20251118223913/https://legacy.doe.gov.ph/sites/default/files/pdf/energy_statistics/10_2024 Monthly E Sales and Power Consumption Data.pdf |
| `DOE_2025_monthly_gross_generation.pdf` | 02_2025 Monthly Grid and Off-Grid Gross Generation per Technology, updated 25 June 2026 | DOE 2025 Power Statistics page (published 27 June 2026), file server d24qbtp4vooyzi.cloudfront.net |
| `DOE_2025_monthly_electricity_sales_consumption.pdf` | 2025 Monthly Electricity Sales and Power Consumption Data | same page |
| `DOE_2001_2025_annual_peak_demand.pdf` | System Peak Demand per Grid, 2001-2025 (annual; no CSV, the values are in `data/electricity/doe_capacity_peak_by_grid.csv`) | same page |
| `DOE_rates_per_customer_class_DU_region.xlsx` | Rates per Customer Class, Per DU, Per Region (Google Sheet linked from the DOE Electricity Rates page, doe.gov.ph/data-and-prices/electricity, last reviewed 27 July 2026), exported 1 January 2027 | docs.google.com/spreadsheets/d/1oGc1iGpacELS6tkHjesvAeKZo8v2iv4UkYFY04e0p-I |
| `DOE_2024_Power_Situation_Report.pdf` | 2024 Power Situation Report, DOE Electric Power Industry Management Bureau (48 pages) | DOE file server d24qbtp4vooyzi.cloudfront.net (2024 Power Situation Report.pdf), downloaded by Alper Aras |
| `DOE_2019_Power_Situation_Report.pdf` | 2019 Power Situation Report, DOE EPIMB (62 pages) | legacy.doe.gov.ph/sites/default/files/pdf/electric_power/2019-power-situation-report.pdf, downloaded by Alper Aras |
| `DOE_2020_Power_Situation_Report.pdf` | 2020 Power Situation Report, as of 9 September 2021, DOE EPIMB (52 pages) | legacy.doe.gov.ph/sites/default/files/pdf/electric_power/2020_power-situation-report_as_of_09-september-2021.pdf, downloaded by Alper Aras |
| `DOE_Compendium_Energy_Statistics_1990_2021.pdf` | Compendium of Philippine Energy Statistics and Information, Issue No. 2 (1990-2021), DOE Energy Policy and Planning Bureau | old doe.gov.ph Energy Statistics pages (Compendium of Energy Statistics) |

The PDFs are browser prints of the archived files. `parse_compendium.py` (with `parse_compendium_extract.py`)
rebuilds the compendium CSV from section 5 of the Compendium (pages 66-81). The scripts `parse_doe.py` (PDFs), `parse_doe_numbers.py`
(2020 workbook) and `combine_doe_generation.py` rebuild the monthly generation CSV; `parse_doe_sales_2024.py` and
`parse_doe_sales_2025.py` the sales CSVs; `parse_doe_rates.py` the rates CSV ("NDA" cells and blanks left out).

## Meralco sales by customer class and DOE first-half 2016 sales by grid (added 1 January 2027)

| File | What it holds | Source |
|---|---|---|
| `meralco_sales/` | Meralco and Clark Electric sales by customer class, GWh: year-to-date 2014-2021 and derived quarters 2015-2020 (see its README) | Meralco SEC Form 17-Q reports and annual reports on meralcomain.s3.ap-southeast-1.amazonaws.com; press reports for H1 2016 and H1 2017 |
| `doe_power_situation_highlights_2016_h1.csv` | Electricity sales by sector, own-use, system loss and consumption per grid, January-June 2016, MWh | DOE 1st Half 2016 Power Situation Highlights, legacy.doe.gov.ph/sites/default/files/pdf/electric_power/2016_power_situation_highlight_jan_to_june.pdf |

Both were read from the source PDFs with a web reading tool, because the hosts refuse downloads from this environment. Sectors add to the printed totals (within 1 MWh for DOE). DOE monthly sectoral sales for 2015-2020 were not found: the eFOI portal holding a published DOE reply (monthly by sector and grid, January 2015 to June 2020, tracking no. DOE-102899750463) has been under maintenance since October 2026, and no archived copy was found.

## DOE annual electricity sales and consumption per grid and sector, 2003-2025 (added 1 January 2027)

| File | What it holds | Source |
|---|---|---|
| `doe_annex5_sales_consumption_grid_sector_2003_2025_as_printed.csv` | The DOE table as printed: Luzon, Visayas, Mindanao, Philippines; residential, commercial, industrial, others, electricity sales, own-use, system loss, electricity consumption; 2003-2025, MWh, with 2025 shares | DOE 2025 Power Statistics, "Electricity Sales and Consumption per Grid and per sector, 2003-2025", linked from doe.gov.ph/data-and-prices/energy-statistics/electric-power-industry/2025-power-statistics (file on d24qbtp4vooyzi.cloudfront.net) |
| `doe_annual_sales_consumption_by_grid_sector_2003_2025.csv` | Same table in long form (grid, item, year, mwh) | made by `tidy_annex5.py` |

Read from the PDF with a web reading tool (the file host refuses downloads from this environment). Checks, all passed: sectors add to electricity sales, sales + own-use + system loss add to consumption, and the three grids add to the Philippines, within 2 MWh in every year; 2021-2025 values equal the annual sums of the DOE monthly series (`doe_monthly_electricity_sales_consumption_2021_2025.csv`) within 2 MWh. DOE notes that off-grid consumption is excluded from 2021.

## DOE annual gross generation per grid and technology, 2003-2025 (added 1 January 2027)

| File | What it holds | Source |
|---|---|---|
| `doe_annual_gross_generation_by_grid_technology_2003_2025.csv` | Gross grid generation, MWh, for Luzon, Visayas, Mindanao and the Philippines: hydro, geothermal, coal, natural gas, oil-based, renewable energy (RE, which includes hydro and geothermal) and total grid generation, 2003-2025 (long form: grid, item, year, mwh) | DOE 2025 Power Statistics, "Gross Generation per Grid and per technology, 2003-2025" (grid data updated 10 June 2026), linked from doe.gov.ph/data-and-prices/energy-statistics/electric-power-industry/2025-power-statistics (file on d24qbtp4vooyzi.cloudfront.net) |

Read from the PDF with a web reading tool, grid by grid; solar, wind and biomass are not split out here (they are inside RE). Checks, all passed: the three grids add to the Philippines for every item and year; coal + natural gas + oil-based + RE equals total grid generation for every grid and year; Philippine total generation equals Philippine electricity consumption in `doe_annual_sales_consumption_by_grid_sector_2003_2025.csv` in every year. By grid, generation differs from consumption by inter-grid transfers (Visayas to Luzon through the Leyte-Luzon link; Mindanao from 2023). Natural gas "-" from 2019 in Visayas and Mindanao is stored as 0. Data only: the hydro channel stays out of the El Niño model.

## Meralco retail rates before 2018 (added 1 January 2027)

`meralco_rates/`: Meralco average generation, transmission and distribution charges and average retail rate for 2014-2019 from its SEC Form 17-Q reports (official), plus a secondary monthly residential rate series for 2015-2018. See its README for the conflicts found in Meralco's own reports and why the two series should not be spliced with the DOE rates file.

## DOE installed and dependable capacity per grid and technology, 2003-2025 (added 1 January 2027)

| File | What it holds | Source |
|---|---|---|
| `doe_annual_capacity_by_grid_technology_2003_2025.csv` | Installed (nameplate) and dependable capacity, MW, for Luzon, Visayas, Mindanao and the Philippines (on-grid): hydro, geothermal, coal, natural gas, oil-based, renewable energy (RE, which includes hydro and geothermal) and total, 2003-2025 (long form: grid, capacity_type, item, year, mw) | DOE 2025 Power Statistics, "Installed and Dependable Capacity per Grid and per technology, 2003-2025" (based on the List of Existing Power Plants as of December 2025; updated 10 June 2026), linked from doe.gov.ph/data-and-prices/energy-statistics/electric-power-industry/2025-power-statistics (file on d24qbtp4vooyzi.cloudfront.net) |

Read from the PDF with a web reading tool, grid by grid. Checks, all passed: the three grids add to the Philippines; coal + natural gas + oil-based + RE equals total; hydro + geothermal never exceeds RE; dependable never exceeds installed. The 2019 installed hydro values (Luzon 2,593, Visayas 19, Mindanao 1,147 MW) equal those in the 2019 Power Situation Report. Grid-connected and embedded plants are included; off-grid capacity is separated from 2021. "-" is stored as 0.

Use for the hydro channel: divide hydro generation (`doe_annual_gross_generation_by_grid_technology_2003_2025.csv`) by installed hydro capacity x 8,760 hours to get the hydro capacity factor, which removes capacity additions. Mindanao's factor falls in El Nino years (about 48-53% in normal years; 41% in 2010, 41.5% and 32.7% in 2015-2016, 28.7% and 25.6% in 2019-2020), but the 2017-2020 lows are also affected by non-weather problems, so the model needs care there. Whether the hydro channel enters the model is not yet decided.

## What is not available

DOE published monthly generation by grid and plant type only from 2020 (the 2019 and earlier power statistics pages
list annual tables and monthly peak demand, but no monthly generation). The 2024 monthly generation file by plant type is listed on DOE's new file server but
was not found in the archive; for 2024 only monthly consumption by grid is available. Monthly peak demand for 2021-2022 was not found either (2019-2020 are in the 2020 and 2023-2024 in the 2024 Power Situation Report); 2021-2022 are estimated from NGCP hourly load (see above); hourly NGCP load by grid
for 2013-2025 is in `data/electricity_external/2026-12-30/`.

The 2022 Power Situation Report exists (legacy.doe.gov.ph, electric_power) but is not in this folder
yet. DOE lists no Power Situation Report for 2021 or 2023.

The 2019 report attributes Luzon's 2019 alerts mainly to high demand with the mild El Niño, which also lowered the
available hydro capacity in the summer months, and says the mild El Niño depleted the Agus-Pulangi hydro capacity in
Mindanao (pp.9-10). The 2024 Power Situation Report links the year to El Niño: PAGASA dates the event July 2023 to June 2024; the 11.2%
rise in the national peak is attributed mainly to El Niño-driven electricity use with record heat index (p.10); wind
generation fell 5.3% because of an El Niño-related wind drought (p.16); and the rise in yellow and red alerts in Luzon
and Visayas is attributed to a demand surge together with reduced hydro availability, mostly in the summer months
(p.45). Visayas had 36 alert notices (28 yellow, 8 red), mainly April to May, with rotating brownouts (p.11).

| `DOE_2022_monthly_electricity_sales_consumption_wayback.pdf` | 2022 Monthly Electricity Sales and Power Consumption by Sector, per grid, as of 21 June 2023 (final, 29 Aug 2023) | web.archive.org copy of www.doe.gov.ph/sites/default/files/pdf/energy_statistics/2022-MONTHLY-Electricity-Sales-and-Consumption_LVM PHL-final-08292023.pdf |
| `DOE_2023_monthly_electricity_sales_consumption_wayback.pdf` | 2023 Monthly Electricity Sales and Power Consumption by Sector, per grid (file 08_PHL_Summary_Electricity_Sales_and_Consumption_rev1.pdf) | web.archive.org copy of doe.gov.ph/sites/default/files/pdf/energy_statistics/08_PHL_Summary_Electricity_Sales_and_Consumption_rev1.pdf |
| `DOE_2021_monthly_electricity_sales_consumption_wayback.pdf` | 2021 Monthly Electricity Sales and Power Consumption by Sector, per grid, as of 14 July 2022 (two archived copies under different names are identical) | web.archive.org copy of www.doe.gov.ph/sites/default/files/pdf/energy_statistics/2021 Monthly Electricity Sales and Consumption_LVM PHL final.pdf |
