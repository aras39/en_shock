# Department of Energy (DOE) power statistics, monthly and annual (collected 1 January 2027)

The DOE website was rebuilt in 2026 and its power statistics pages and files are no longer online. These files are
copies of the old DOE files kept by the Internet Archive (Wayback Machine), downloaded by Alper Aras in his browser
on 1 January 2027 and converted to CSV here. Values are as DOE published them; nothing is adjusted.

## CSV files

| File | Content | Period |
|---|---|---|
| `doe_monthly_gross_generation_2020_2025.csv` | Monthly gross generation (MWh) by grid (Luzon, Visayas, Mindanao, Philippines) and plant type (coal, oil-based and its sub-types, natural gas, renewable energy and its sub-types, total) | Jan 2020 to Dec 2025, without 2024 |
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
| `DOE_Compendium_Energy_Statistics_1990_2021.pdf` | Compendium of Philippine Energy Statistics and Information, Issue No. 2 (1990-2021), DOE Energy Policy and Planning Bureau | old doe.gov.ph Energy Statistics pages (Compendium of Energy Statistics) |

The PDFs are browser prints of the archived files. `parse_compendium.py` (with `parse_compendium_extract.py`)
rebuilds the compendium CSV from section 5 of the Compendium (pages 66-81). The scripts `parse_doe.py` (PDFs), `parse_doe_numbers.py`
(2020 workbook) and `combine_doe_generation.py` rebuild the monthly generation CSV; `parse_doe_sales_2024.py` and
`parse_doe_sales_2025.py` the sales CSVs; `parse_doe_rates.py` the rates CSV ("NDA" cells and blanks left out).

## What is not available

DOE published monthly generation by grid and plant type only from 2020 (the 2019 and earlier power statistics pages
list annual tables and monthly peak demand, but no monthly generation). The 2024 monthly generation file by plant type is listed on DOE's new file server but
was not found in the archive; for 2024 only monthly consumption by grid is available. Monthly peak demand after 2019 was not found either; hourly NGCP load by grid
for 2013-2025 is in `data/electricity_external/2026-12-30/`.
