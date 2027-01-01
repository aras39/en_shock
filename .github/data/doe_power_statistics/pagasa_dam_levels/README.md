# PAGASA dam water levels from Wayback Machine captures, April 2023 to May 2025

PAGASA's Flood Information page (www.pagasa.dost.gov.ph/flood) shows only the latest "Dam Water Level Update"
(the observation day and the day before). No downloadable history was found. These values come from 16 captures of
that page in the Internet Archive (Wayback Machine), whose text Alper Aras copied on 1 January 2027.

`pagasa_dam_levels_wayback_2023_2025.csv`: 282 dam-days, 32 dates, nine Luzon dams (Angat, Ipo, La Mesa, Ambuklao,
Binga, San Roque, Pantabangan, Magat, Caliraya). Columns: `dam`, `date`, `rwl_m` (reservoir water level, metres
above sea level), `nhwl_m` (normal high water level), `rule_curve_m`, `table_date` (date of the PAGASA table),
`source_file` (page text in `page_texts/`). Caliraya is missing on 30 April, 3 and 7 May 2024. PAGASA gives no
NHWL for Caliraya and no rule curve for Ipo, La Mesa and Caliraya; those cells are empty.

Dates: 13-14 Apr, 26-27 Jul, 30 Sep-1 Oct, 27-28 Nov 2023; 25-26 Jan, 3-4, 16-17, 29-30 Apr, 2-3, 6-7, 15-16, 21-22 May,
23-24 Aug 2024; 15-16 Apr, 5-6, 25-26 May 2025. Several calendar days in the archive redirect to another capture
(May and June 2023, 4 August 2024); only pages whose table date matches are used.

Notes for use:
- Compare levels in metres, not deviations from the NHWL: PAGASA changes the NHWL by season (Angat 212 m in
  January-May, 210 m from late May; Pantabangan 221, 218.5 or 216 m; Magat 193 or 190 m).
- Lake Lanao (Agus plants) and the Pulangi plants in Mindanao are not in PAGASA's list.
- The hydropower shock is not part of the electricity methodology (dropped as agreed with the BSP); these data
  document the size of the channel left out.

El Niño 2023-24 against 2025, same week of the year (RWL, m):

| Dam | 16-17 Apr 2024 | 15-16 Apr 2025 | 6-7 May 2024 | 5-6 May 2025 |
|---|---|---|---|---|
| Angat | 193.29 | 207.22 | 185.18 | 202.21 |
| San Roque | 232.61 | 246.15 | 227.06 | 243.83 |
| Pantabangan | 173.57 | 200.84 | 173.60 | 197.43 |
| Magat | 177.25 | 189.53 | 177.88 | 190.01 |
| Binga | 566.15 | 573.05 | 567.40 | 572.91 |
| Ambuklao | 740.02 | 746.49 | 740.17 | 742.79 |

Angat fell to 180.07 m on 22 May 2024, at its minimum operating level of 180 m.

`parse_pagasa_dams.py` rebuilds the CSV from `page_texts/`.

## August 2016 (after the 2015-16 El Niño), from a table image

`pagasa_dam_levels_image_2016.csv`: same columns, nine dams, 3 and 4 August 2016 (table dated 4 August 2016, 6:00 AM).
In 2015-2016 PAGASA posted the table as an image, not as text. The image the Wayback Machine holds is saved as
`images/damstatus_20160804.gif` (saved by Alper Aras on 1 January 2027); the values were read from it by eye.
Every value was checked against the table's own columns (24-hour change, deviation from NHWL, deviation from rule
curve): all agree to 0.01 m. No image from January-June 2016, the driest months of that El Niño, was found in the archive.

Two Augusts after an El Niño (RWL, m, 4 Aug 2016 against 24 Aug 2024):

| Dam | 4 Aug 2016 | 24 Aug 2024 | Rule curve 2016 |
|---|---|---|---|
| Angat | 175.18 | 184.78 | 180.45 |
| San Roque | 231.69 | 251.93 | 240.14 |
| Pantabangan | 184.32 | 188.39 | 204.84 |
| Magat | 160.45 | 183.92 | 179.19 |

In August 2016 Angat was 4.8 m below its 180 m minimum operating level, and Pantabangan and Magat were about 20 m
below their rule curves: the 2015-16 drawdown was deeper and lasted longer into the wet season than the 2023-24 one.

## Dam levels reported in the press, 1998-2026

`dam_levels_news_1998_2026.csv`: 119 readings (101 for Angat; a few for La Mesa, San Roque, Magat, Pantabangan,
Ambuklao, Binga and Ipo) taken from Philippine newspapers, PNA, a journal article and a 2010 PAGASA presentation,
which quote PAGASA, NWRB, MWSS or the Bulacan PDRRMO. Columns: `dam`, `date`, `date_precision` (day, month or year),
`rwl_m`, `kind` (observed, episode_low, record_low), `episode`, `source`, `source_url`, `note`. Episodes: 1997-98,
2002-03, 2004-05, 2006-07, 2009-10, 2014 (El Niño watch, no event), 2015-16, 2018-19, 2023-24, 2026-27, plus one
2017 comparison point. Rebuilt by `build_news_dams.py`, which holds every value and its source.

`angat_monthly_last_reading_1998_2026.csv`: Angat only, one row per month with any reading, the last reading of the
month, from the news table, the Wayback PAGASA table and the August 2016 image (`build_angat_monthly.py` rebuilds it).
Columns add flags for readings below 180 m (minimum operating level) and 160 m (critical level for domestic supply).

Checks and caveats:
- Where news and PAGASA tables overlap (Angat, 16 and 22 May 2024) the values agree exactly.
- Dates are the observation day (usually 6 or 8 a.m.). Where an article gave only a weekday or "yesterday", the date
  was worked out from the publication date; such rows say so in `note`. 2016-03-10 has its year inferred from context.
- Sources disagree slightly on some values (2010 low: 157.55-157.76 m, 13 or 18 July; 2026 low: 150.55 or 150.60 m);
  the PAGASA figure is used and the others are noted.
- The series is uneven: many readings in dry or crisis months, few in normal months. 1997-98 has only the episode low
  (158.15 m on 15 September 1998); no 1998 monthly values were found. May-July 2016 are missing.
- In 2026 the January-May drawdown came before PAGASA declared El Niño conditions (9 June 2026); Angat then fell to
  an all-time low of 150.60 m on 25 July 2026 and recovered to about 209 m by October.
- The full daily record is held by NPC (Angat operator) and PAGASA; both provide it on request.

Angat lowest levels by episode (m): 1998 158.15 (15 Sep); 2010 157.57 (18 Jul); 2015 172.66 (22 Jun, lowest found);
2019 158.40 (26 Jun); 2024 178.8 (26 May, lowest found); 2026 150.60 (25 Jul). Minimum operating level 180 m,
critical level 160 m.
