# Data values to double-check

Values used in the results that come from a stand-in, an assumption or a secondary source. Each needs
someone with access to the original source to confirm it or give the right value. The FNRI PhilFCT site
(https://i.fnri.dost.gov.ph/fct/library) cannot be opened from Bangkok.

When a value is confirmed or corrected, update it where it is set (column "Set in") and re-run the outputs
listed under "Affects".

Last updated: 2 Dec 2026 (Alper's corrected Excel, FNRI_calorie_factors_DEFINE-PH.xlsx).

## FNRI calorie factors (kcal per 100 g edible portion, and edible portion)

The factors come from Alper Aras's Excel `data/agriculture/FNRI_calorie_factors_DEFINE-PH.xlsx` (corrected
version of 2 Dec 2026, all five food types; extract for VR and PF in `data/agriculture/fnri_calorie_factors.csv`),
which replaces his earlier VR/PF workbook `FNRI_calorie_factors_VR_PF_v35.xlsx` (9 Nov 2026; gitignored, kept
only for the replication check in build_crop_panel.py). Its notes
document the sources and choices: FNRI PhilFCT Release 1 December 2019, accessed 9 Nov 2026 (note 1); edible
portion and energy per kg as produced (note 2); mungbean, onion, sweet potato, cassava and mango records
(notes 3-6, 8); bananas (note 7); calamansi (note 9); base period 2021-2023 (note 10). Only what is still
open is listed here.

Settled on 2 Dec 2026 by Alper's corrected Excel (`data/agriculture/FNRI_calorie_factors_DEFINE-PH.xlsx`):

1. **Rice, well-milled (FNRI A019): 356 kcal/100 g**, i.e. 3,560 kcal/kg of milled rice (Excel, rice row,
   accessed 26 Nov 2026). Set in `scripts/build_national_hazard_controls.py` (`RICE_KCAL_PER_KG`). The Excel
   still marks the milling conversion "to confirm" (its note 1 asks which rate DEFINE-PH uses; see item 6).

2. **Corn: white 357 (A001), yellow 350 kcal/100 g (A002)**, corn grits as the closest records (Excel note 2,
   still "to confirm": FNRI has no record for dried shelled corn). The code applies them to each province's
   white and yellow production (national equivalent 3,518 kcal/kg, as the Excel's production-weighted factor).
   Set in `scripts/build_national_hazard_controls.py`. Affects the food weights of the national hazard series only.

3. **Bananas Lakatan (E011) and Latundan (E012): edible portions 0.78 and 0.73** from the FNRI Food Exchange
   List (40 g edible out of 51 g and 55 g as purchased; Excel note 7). Bungulan (E006) keeps the Cavendish 0.64
   as a Cavendish type. Set in `data/agriculture/fnri_calorie_factors.csv`.

Still open:

4. **Banana, others.** No PhilFCT record; the Cavendish values (E008) are used, as in the workbook (note 7).
   Open only if a better record exists.
   Set in: `data/agriculture/fnri_calorie_factors.csv`.

5. **Calamansi.** 44 kcal/100 g, edible portion 0.38, from Juan Nutrisyon citing PhilFCT
   (https://nuxt-ssr-juanutrisyon.pages.dev/food/calamansiphilippine-lemon), workbook note 9. Alper (24 Nov
   2026): its share is very small (about 0.2% of PF calories), so it does not affect the results. Kept as is;
   verify only if the FNRI record becomes available.

## Other

6. **Palay milling recovery rate.** 0.63 kg of milled rice per kg of palay, PSA press release 2025-88
   (19 Mar 2025; PSA Board approval of 15 Nov 2024; 0.654 before, from the 1995 SUA Handbook). Source settled;
   the open point is only which rate DEFINE-PH uses (Excel note 1, for SOAS).
   Set in: `scripts/build_national_hazard_controls.py` (`MILLING_RECOVERY`).

## Re-running after a change

- FNRI file (items 3-4): `python scripts/build_crop_panel.py`, then the VR/PF estimation, shocks and delivery
  (`scripts/estimate_direct.py --crop pf|vr`, `scripts/shocks_direct.py --crop pf|vr`,
  `scripts/deliver_food_shocks.py`), the FAOSTAT check (`scripts/check_faostat_vrpf.py`), the hazard controls (`scripts/build_typhoon_exposure.py`,
  `scripts/build_flood_exposure.py`, whose VR/PF weights are in kcal) and `scripts/build_writeup.py`.
- Items 1, 2 and 6: `python scripts/build_national_hazard_controls.py` (tell Van: his food price Eq. 3 uses it).
