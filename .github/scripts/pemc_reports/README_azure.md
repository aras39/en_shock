# Electricity data collected 1 January 2027

Added next to `../2026-12-30/` (public copies of WESM prices and NGCP hourly load). Nothing there was changed.

## `pemc_monthly_reports/`

The Philippine Electricity Market Corporation (PEMC) Market Surveillance Committee monthly reports, all 188 listed on
www.wesm.ph (Market Outcomes, Market Assessment Reports, Monthly Market Assessment Report) on 31 December 2026:
Monthly Market Assessment Reports (MMAR, June 2011 to May 2018 and 2018-2023), Monthly Market Assessment
Highlights (MMAH, July 2023 to July 2024) and Monthly Market Statistics (MMS, to September 2026). January 2018 is
not on the site.

- `pdf/`: the reports as downloaded; `index.csv` lists title, address, description, publication date and size.
- `page_text/<report>/pNNN.txt`: the text of each page. Reports up to about 2018 are scanned images: their text
  comes from optical character recognition (tesseract), so numbers in tables can be misread and must be checked
  against the page image. `page_text/manifest.csv` says for each page whether the text is from the PDF or OCR.

The reports give, by grid (Luzon, Visayas, Mindanao from 2023) and month: load-weighted average prices, demand,
effective supply and supply margins, capacity on outage by plant type and category, pricing conditions (secondary
price cap, administered price, price substitution), and in recent years spot exposure and a list of plant outages.
Monthly tables extracted from them will be added under `pemc_monthly_reports/tables/`.

## `doe_power_statistics/`

Department of Energy monthly gross generation by grid and plant type (2020-2023), monthly peak demand by grid
(2000-2019) and annual generation by grid and plant type (2002-2018), from archived copies of the old DOE website.
See `doe_power_statistics/README.md`.
