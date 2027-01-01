# Meralco energy sales by customer class, 2014-2021

Consolidated sales of Manila Electric Company (Meralco) and Clark Electric Distribution Corporation, in GWh, by customer class (residential, commercial, industrial, streetlights). Meralco's franchise area is most of the Luzon demand and the main air-conditioning load. Collected 1 January 2027 for the El Niño electricity demand model, to cover the 2015-16 and 2019 El Niño episodes that the DOE monthly sectoral series (2021-2025) does not reach.

## Files

| File | What it holds |
|---|---|
| `meralco_sales_by_class_cumulative_2014_2021.csv` | Year-to-date sales as published: Q1, H1, 9M and full year, with the source of each row |
| `meralco_sales_by_class_quarterly_2015_2020.csv` | Quarterly sales derived by differencing the cumulative figures (Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = FY - 9M) |
| `build_meralco.py` | Script that writes both files and runs the checks |

## Sources

- Quarterly reports filed with the Securities and Exchange Commission (SEC Form 17-Q), tables of energy sales volume per customer class. Each report compares the current year with the previous year, and the MD&A repeats the previous comparison, so one report gives up to three years.
- Annual reports (five-year Financial and Operational Highlights tables) for full-year figures.
- H1 2016 and H1 2017: no 17-Q table was found. Values come from press reports of Meralco's H1 results releases (residential and total for 2016; residential, commercial, industrial and total for 2017).

The figures were read from the source PDFs with a web reading tool, not from downloaded files (the file host refuses direct downloads from this environment). Check a number against the PDF before quoting it.

## Checks

- Residential + commercial + industrial + streetlights equals the printed total in every period with all four classes.
- Where streetlights are not given, the implied value (total minus the three classes) is 132-134 GWh a year and 68 GWh for H1 2017, in line with the printed 136-142 GWh (full year) and 65-71 GWh (H1) in other years.
- 2016 Q2 and Q3 commercial and industrial cannot be split, because the H1 2016 split is not in the sources found. Their Q2+Q3 sum (9M minus Q1) is given instead.

## Limits

- Quarterly, not monthly. Meralco only, not Visayas or Mindanao.
- 2020 Q2 onward reflects COVID-19 quarantine (residential up, commercial and industrial down); exclude or dummy it in estimation.
- Meralco reclassified some customers over time; the class totals are as published each year.
