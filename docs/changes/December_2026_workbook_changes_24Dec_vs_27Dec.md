# December 2026 workbook: changes from the 24 December 2026 delivery to the 27 December 2026 rebuild

Compared files: `ElNino_shocks_DEFINE-PH_C3S_2026-12.xlsx` as delivered on 24 December 2026 (branch `ft`, commit 5300481) and the rebuild of 27 December 2026 (workflow run 52157655245, branch `forecast-test/2026-12`, Azure `outputs/forecast-test/2026-12`). The same C3S forecast of December 2026 is used in both. Every changed cell is listed in `December_2026_workbook_cell_differences_24Dec_vs_27Dec.csv`. The 24 December file is kept unchanged for the record.

## New sheets

Forecast correction; Food model check; Rice pass-through (F8); Food price response; Food price estimates; Food price notes; Worst case totals; Worst case paths; Worst case notes; Past episodes totals; Past episodes quarterly; Past episodes annual; Past episodes notes; Past episodes evidence. Contents lists them.

## Changes in the sheets that were delivered, and their causes

1. **Forecast amplitude correction (27 December).** The El Niño months of the C3S forecast are multiplied by k = 0.78, estimated from the C3S hindcasts of 1993–2016 (methodology, "Forecast amplitude correction"; agricultural supplementary report, Section 9; labour supplementary report, Section 7.7). It changes every forecast row: Scenarios (peak quarterly RONI 2.6 to 2.3), Food totals, Food quarterly shocks, ranges, stress and sensitivity paths, the labour forecast rows and the quarterly RONI column of the rice price sheets. Totals, central (90 % range):
   - Rice 6.7 % (−1.8 to 17.7) to 6.1 % (−1.1 to 15.7)
   - Corn (net) 10.1 % (−17.3 to 20.0) to 10.1 % (−12.0 to 18.5)
   - Corn, gross 13.7 % (6.9 to 26.1) to 13.2 % (6.5 to 23.1)
   - Vegetables 0.55 % (−3.5 to 4.2) to 0.48 % (−3.0 to 3.5)
   - Fruits 2.0 % (0.9 to 3.7) to 1.8 % (0.8 to 3.2)
2. **Labour Stage 1 with the global mean surface temperature trend (25 December)** and the correction above. Labour forecast totals, central (90 % range; stress path):
   - Agriculture 3.32 % (2.28 to 5.18; 5.16) to 3.43 % (2.31 to 5.12; 5.15); 3.80 % with the trend alone
   - Electricity 0.28 % (0.13 to 0.56; 0.56) to 0.35 % (0.17 to 0.60; 0.61)
   - Other sectors 0.77 % (0.50 to 1.28; 1.29) to 0.82 % (0.53 to 1.30; 1.30)
3. **Labour analogue scenarios redesigned (January revision).** The three rows "Analogue: observed heat on the Dec 2026 forecast path" are replaced by the replayed episodes (1997–98, 2015–16, 2023–24), and the 1998-type and worst-case paths are in the new Worst case sheets.
4. **Rice export ban scenario.** For the forecast the ban now starts in the first quarter after the forecast issue, since no ban was in force when it was issued: 2 quarters (2027Q1–Q2), total 11.0 %, instead of 4 quarters from 2026Q3, total 21.9 %. The replayed 1997–98 ban is unchanged.
5. **Two-stage timing paths (sensitivity).** They are now recomputed on the current forecast; the delivered file still carried the November 2026 paths, labelled "C3S forecast, Nov 2026". Rice 7.7 % to 7.4 %, corn 10.1 % to 10.3 %.
6. **1998 stress rows** added under Food totals (rice and corn, forecast and 1997–98 replayed).
7. **Notes** (Food, Labour, Rice price) rewritten to match the numbers above.
8. **Past El Niño episodes for calibration (new sheets "Past episodes").** All 12 El Niño episodes since 1986 (runs of quarterly RONI of 0.5 or more, two quarters or more or a peak of 0.9 or more), with (a) the El Niño shocks in the conditions of each episode's own time (food: the El Niño effect and neutral production of the episode's first year; labour: the climate of that year), with 90 % ranges; (b) the same episodes under today's conditions; (c) the observed change from ALL causes, which is not an El Niño shock: rice and corn quarterly losses against trend (PSA), vegetables and fruits by year (FAOSTAT) with the noise of the series, and for labour the heat-stress loss under the observed weather. These results do not depend on the forecast; they are computed once and stored, and each monthly workbook copies them. Main findings: rice in 1997–98, 22.4 % (El Niño, conditions of the time) against 23.3 % observed; but the same pre-2000 sensitivity gives 62.6 % for the other El Niños before 2000 against 10.5 % observed, so it is read as largely specific to 1997–98 and the 1998-type path stays an upper bound; summed over the episodes, the labour heat-stress loss under the observed weather in agriculture is larger than the El Niño shock (32.5 % against 16.0 % of a year), so the model does not overstate the El Niño heat. Methodology ("Past episodes in the conditions of the time"); agricultural supplementary report, Section 10; labour supplementary report, Section 7.8.
9. **Workbook code.** The block that writes the Forecast correction and Past episodes sheets was present twice in the builder from 27 December (commit a3dee88) to its removal (commit 4eeeeef); the sheet order kept one copy of each sheet, but the duplicate is removed.
10. **Past episodes under today's conditions renamed.** The rows "1997–98 replayed", "2015–16 replayed" and "2023–24 replayed" are now "1997–98 El Niño under today's conditions" (and so on) in every sheet, so that they are not mistaken for the same episodes in the conditions of their own time (sheets "Past episodes"). Values unchanged.
11. **Food model check: all eight El Niño episodes.** The sheet now gives the leave-one-episode-out validation of 6 December 2026 for all eight El Niño episodes in the production data (1991–92, 1994–95, 1997–98, 2002–03, 2009–10, 2015–16, 2018–19, 2023–24), as in the supplementary report (Section 8.4, Table 32); the 24 December file showed four. Over the eight episodes the errors average about zero (irrigated rice −1.2, rainfed rice 0.0, corn −1.0 points), but single episodes differ by 10 points or more.

All the numbers of the sheets present on 24 December are unchanged in this rebuild except where items 1 to 7 say so; the sheets of items 8 and 11 are new or extended.
