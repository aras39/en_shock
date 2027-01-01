# Meralco retail rates before 2018 (added 1 January 2027)

The DOE rates file (`../doe_monthly_electricity_rates_by_du_2018_2026.csv`) starts in January 2018. These files cover Meralco for 2014-2019, so that the 2015-16 El Niño has retail price data. No public pre-2018 rate series was found for other distribution utilities.

| File | What it holds | Source | Use |
|---|---|---|---|
| `meralco_average_rates_2014_2019.csv` | Average generation, transmission and distribution charges and average retail rate, PHP/kWh, for Q1, H1 and 9M periods as stated in Meralco's MD&A, with the quoted context and conflicts in `note` | Meralco SEC Form 17-Q reports (links in each row) | Official; primary |
| `meralco_residential_rate_typical_secondary.csv` | Monthly all-in residential rate for a 200 kWh/month household, PHP/kWh, 2015-2018 (only January, May and December for 2015) | pinas.solar/solar-guides/meralco-rate-data, which says it compiled the figures from Meralco's Rates Archives | Secondary; use only with the caveats below |
| `build_rates.py` | Writes the official table | | |

## Checks and caveats

- Official table: values were read from the PDFs with a web reading tool. Meralco's own reports disagree in places: Q1 2016 generation charge 3.94 or 4.05; Q1 2017 4.95 or 4.21; 9M 2015 4.72 or 4.67; 9M 2019 average retail rate 9.00 is called 8% above 9M 2018, but the 9M 2018 report gives 8.92. Each conflict is in the `note` column. The 9M 2018 generation charge (5.06) agrees with the 9M 2019 report's stated change (5.32 minus 0.26).
- Secondary monthly series: January 2015 (9.67) agrees with Meralco's January 2015 rate in press reports. Against the DOE rates file in 2018 it is lower by about 0.6 PHP/kWh from May to December and by 0.85-1.28 in February-April, and January 2018 repeats December 2017 (likely a copy error); the correlation of month-to-month changes with the DOE series is 0.54. The two series measure different things (a 200 kWh bill versus DOE's average residential rate), so do not splice them.
- For the model, use the official 9M and Q1 generation charges to describe pass-through in 2015-16 (the generation charge fell from 4.72-4.93 in 2015 to 3.87-3.94 in 2016 as fuel prices fell, despite El Niño demand).
