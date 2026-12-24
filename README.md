# El Niño shocks for DEFINE-PH: C3S forecast of December 2026 (final, 23 December 2026)

## For SOAS and BSP
- `ElNino_shocks_DEFINE-PH_C3S_2026-12.xlsx`: all shocks for DEFINE-PH, quarterly: agriculture (food), labour productivity and world rice price, with ranges, stress paths, sensitivity paths, analogue scenarios and notes.
- `documents/ENSO_IOD_Methodology_DEFINE-PH_v5_BSP_v4_24Dec2026.docx`: methodology note v5, clean copy (all changes accepted).
- `documents/Labour_Productivity_Supplementary_Report_updated_23Dec2026.pdf`: labour productivity supplementary report (Tran, 2026) with the update of 23 December 2026 (Section 5).
- `documents/World_Rice_Price_Shock_Supplementary_Report_updated_23Dec2026.pdf`: world rice price shock supplementary report (Tran, 2026) with the update of 23 December 2026 (Section 5) and the rice pass-through (F8).
- `documents/Food_Price_Response_Supplementary_Report_24Dec2026.pdf`: total El Niño food price response estimated from the PSA CPI (Aras, 2026), a benchmark for the food prices of DEFINE-PH, with `delivery/food_price_response_*.csv` (methodology Section 2.5; code in `scripts/helpers/food_price_response.py`).

## Internal
- `documents/ENSO_IOD_Methodology_DEFINE-PH_v5_BSP_v4_tracked_24Dec2026.docx`: the same note with tracked changes.
- `presentation/`: narrated video (about 4 minutes) and slide deck.
- `delivery/`: the labour and world rice delivery files (CSV) behind the workbook.
- `two_stage/two_stage_shocks_C3S_2026-12.csv`: the two-stage chain for the December forecast (rice and corn timing paths).

## Changes on 23 December 2026
- Labour: air-conditioned shares of Table 2a calibrated to the 2025 Jobs and Skills Survey (35.7% of workers with access to air conditioning at work; Jandoc et al., 2026); the March correction now starts from the new member draws; analogue and replayed scenarios recomputed.
- Rice export ban case: for the forecast, the ban starts in the first quarter after the forecast issue (2027Q1), since no main exporter had a ban in force in December 2026; two ban quarters (2027Q1–Q2) instead of four. Labour: the onset-quarter gains of the replayed episodes and the unit path are set to zero, as for the forecast. New notes in Excel on the corn 2028Q1 loss and on the lower ends of the 90% range (23 Dec 2026).
- Agriculture: the two-stage timing paths for rice and corn recomputed for the December forecast (inside the 90% range of the direct approach).
