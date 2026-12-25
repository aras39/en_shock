# El Niño Shocks on Macroeconomic Models

This GitHub explores the application of machine learning models to predict agricultural, labor, and hydropower shocks from El Niño and the Indian Ocean Dipole (IOD).

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Status](https://img.shields.io/badge/status-in%20development-orange)

## Motivation
 
El Niño-Southern Oscillation (ENSO) is one of the strongest drivers of year-to-year climate variability, and the Indian Ocean Dipole (IOD) is a second major mode that often co-occurs with it and can amplify or offset its regional effects. Their effects propagate through the real economy: crop yields fall or rise, heat and rainfall anomalies change how much people can safely work, and shifts in precipitation alter reservoir inflows and hydropower output. Macroeconomic models typically treat these as exogenous noise. This project asks whether machine learning can turn ENSO and IOD signals into usable, forecastable shock estimates that feed into macroeconomic analysis.

## Research Questions
 
1. How well can ML models predict sector-level shocks (agriculture, labor, hydropower) from El Niño indicators?
2. How do ENSO and IOD interact? Do joint events produce larger or different shocks than either mode alone?
3. How do ML-based shock estimates compare with traditional econometric baselines (e.g., distributed-lag regression approaches)?
4. Can predicted shocks be integrated into macroeconomic models to improve scenario analysis?

## Data Sources
 
- **ENSO indices:** NOAA Climate Prediction Center (Niño 3.4, ONI/RONI)
- **IOD index:** NOAA Physical Sciences Laboratory (Dipole Mode Index, DMI)
- **Climate reanalysis:** ECMWF ERA5 (temperature, precipitation, humidity)
- **Agriculture:** OpenSTAT
- **Labor:** TBD
- **Hydropower:** TBD

## Getting Started
 
```bash
# Clone the repository
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
```

## Status (agriculture and electricity, Ginevra) — updated 3 Dec 2026

Delivery: rolling — agriculture ~8 Dec, electricity by **18 Dec 2026** (BSP electricity data promised by 15 Dec). IDs follow the milestone tracker (G = Ginevra, V = Van).
Agriculture is final (Alper, 3 Dec 2026): the write-up (`scripts/build_writeup.py`) and the delivery files are worded for SOAS (no draft or provisional labels, no internal process notes; numbers unchanged). Electricity results are provisional.

| ID | Task | Status | Outputs | Code |
|---|---|---|---|---|
| G1, G2 | Inputs; crop panels on the 16 regions; typhoon, flood and geophysical controls | Done (crop calendars: rice from RiceAtlas, corn from GGCMI, for G7) | `data/processed/` | `scripts/build_*.py` |
| G4 | Direct model, rice (irrigated, rainfed) and corn | Done | `outputs/tables/direct_{rice,corn}_*`, `shocks_{rice,corn}*` | `scripts/estimate_direct.py`, `shocks_direct.py` |
| G5 | Direct model, vegetables and root crops (VR), perennial fruits (PF) | Done; PF re-run 2 Dec with the final FNRI banana edible portions (fruit shock 1997-98 1.57 → 1.62% of a year's production; VR unchanged) | `outputs/tables/direct_{vr,pf}_*`, `shocks_{vr,pf}*` | same |
| G6 | Validation (episodes; 1997–98 vs FAOSTAT) and food categories for DEFINE-PH | Done; 2 Dec (Alper): C3S forecast path starts at the onset 2026Q2 (La Niña quarters out of path and lags); corn gross effect, timing-adjusted (`corn_gross_timing_adjusted`, for runs with the supply response on; 1997-98 11.8% vs net 9.1) | `outputs/delivery/` (see its README), `validation_strict_*`, `faostat_*` | `scripts/validate_strict.py`, `check_faostat_vrpf.py`, `deliver_food_shocks.py` |
| G7, G8 | Stage 2 (weather → production) and two-stage shocks | Done, agreed with Alper 3 Dec (incl. compact boosting for rainfed rice, corn calendar, reliability flag): stage 2 on monthly and daily weather, nested model choice (compact boosting, response changing from 2000, water constraint); chain with Van's Stage 1 (40db708, fixed 6-month lag, 27 Nov; 73 draws) for the four paths and the C3S forecast; validation on past episodes; v5 §3.5 rule applied (direct delivered, two-stage in `outputs/delivery/comparison/`); VR/PF tested, not applicable (write-up 7.1–7.8) | `data/processed/stage2_features.csv`, `outputs/stage2_*.md`, `outputs/two_stage_shocks.md`, `outputs/validation_two_stage.md`, `outputs/tables/stage2_*`, `two_stage_*` | `scripts/build_stage2_features.py`, `estimate_stage2.py`, `select_stage2.py`, `chain_two_stage.py`, `validate_two_stage.py`, `check_stage1_scenarios.py`, `src/estimation/stage2.py` |
| G12 | Total food price response (price note Eqs. 3–4; SOAS asked for it instead of a residual shock) | Van. National typhoon and flood controls for Eq. 3 built for him (24 Nov: palay, food-calorie and population weights; food weights updated 2 Dec with the final FNRI factors, correlation with the old series 0.99999) | `data/processed/hazard_national_quarter.csv`, `hazard_national_weights.csv`, `outputs/tables/hazard_national_checks.csv` | `scripts/build_national_hazard_controls.py` |
| G3, G9 | Electricity: inputs; demand and price equations | G3 done (public inputs; ERA5 t2m Aug–Nov 2026); Van delivered daily CDD by grid (observed 1950–2025, forecast and four scenarios, 73 draws; dev_Van 40db708, copied to `data/reference/van/40db708/electricity/`). E1 done (30 Nov): Van's files pass all 38 checks; our daily CDD by grid for 1 Aug–14 Nov 2026 (same method, reproduces his Nov–Dec 2025 to the last digit). E2 next (IEMOP, t2m to end Nov, daily grid panel); IEMOP history (BSP) promised by 15 Dec | `data/electricity/` (see its README); IEMOP in `~/data_tmp/electricity/raw/iemop/`; `outputs/electricity_inputs_check.md`, `data/processed/electricity_observed_daily_3grids_2026.csv` | `scripts/download_iemop.py`, `build_ph_holidays.py`, `check_electricity_inputs.py`, `src/electricity/cdd.py` |
| G10 | Report sections | Agriculture done (sections 1–7.8; section 2.7 lists the v5 changes, all agreed with Alper by 3 Dec and written into v5 the same day; it serves as the supplementary report for agriculture; hand-typed numbers checked against the result tables on 3 Dec, 12 corrections, mostly figures left over from before Stage 1 40db708 and the onset start); electricity to add | `outputs/writeup/agriculture_results.docx` | `scripts/build_writeup.py` |

**Decisions** (recorded in the write-up; agreed with Alper on 27 Nov unless marked):
- RONI alone is the main driver (16 Nov 2026), in the direct approach and in stage 1: the DMI improves
  out-of-sample prediction neither of production (`scripts/test_dmi.py`) nor of the weather (Van). The
  specification with the DMI is a variant (`--with-dmi`, outputs `*_with_dmi`), also for stress
  scenarios. Agriculture and stage 1 only: in labour and electricity the DMI stays until tested there.
- Recommended specifications (differ from v5 as written; agreed): rice: El Niño / La Niña separate,
  smooth regional trends, effect changing from 2000, wet-season shift; corn: the same without the change
  over time; VR and PF: v5's single RONI effect with smooth trends and one national effect.
- Regional weather: Van's stage 1 is the single source (observed and predicted; 349 ERA5-mask cells,
  cropland weights, agreed 17 Nov). `data/processed/weather_region_month.csv` is a frozen cross-check.
- Residual food price shock: ours (Alper, 17 Nov); its last step follows a DEFINE-PH run by SOAS.
- World rice price: Van (agreed 19 Nov); scope and export-ban indicator agreed with Alper (Nov 2026).
- Work split (19 Nov): Ginevra does the electricity data and stage 2. Van does the world rice price now, then the residual food price step 1 if he has time (otherwise Ginevra), and CDD and labour once the ERA5 hourly data arrive.

**Open points:**
- Data values to double-check (FNRI calorie factors, palay milling recovery): listed in
  `data/TO_VERIFY.md`, with where each is set and what to re-run.
- Rice shocks are probably too low: part of the smaller effect after 2000 is typhoon rain over Luzon in
  late 2015 (`scripts/check_luzon_2015.py`); the estimate without those quarters is delivered as the
  rice upper bound. Typhoon-rainfall control (30 Nov, Alper's request): leaves the change in 2000 intact, so
  the central shocks stand and the upper bound is kept (`scripts/check_typhoon_rain.py`, write-up Table 4b).
- Severe droughts are understated (1997–98 validation and FAOSTAT): direct shocks are lower bounds for
  stress scenarios.
- FNRI calorie factors settled (2 Dec 2026, Alper's corrected Excel `data/agriculture/FNRI_calorie_factors_DEFINE-PH.xlsx`):
  Lakatan and Latundan edible portions 0.78 and 0.73 (FNRI Food Exchange List) in the PF index; rice 3,560 kcal/kg
  of milled rice (A019) and corn white 3,570 / yellow 3,500 (A001/A002, by province production; 3,518 nationally) in
  the food weights of `hazard_national_quarter.csv`. Corn grits stand in for dried corn (Excel note 2, still "to confirm").
- Food categories: the five food types of the DEFINE-PH equations (Nov 2026): rice, corn, vegetables (VR),
  fruits (PF), each with its own shock, and other food with **no** El Niño shock. The VR + PF combination
  and the two-food-type fallback were dropped (27 Nov).
- Stage 2 (25 Nov, provisional, monthly + daily weather): the response to the same weather changed
  from 2000, and the models allowing for it predict best out of sample (they reproduce 1997-98 for
  both rice ecosystems). Chain: hinge regression T + SM_RZ (post-2000) for irrigated rice, boosting
  on all 30 features (post-2000) for rainfed rice and corn; both run for every series. Some dry-soil
  thresholds still sit on the edge of the 5-95% grid. Inputs: Van's 40db708 (observed weather as f6ddf65 except VPD) (`data/reference/van/`,
  untracked); the features are committed in `data/processed/`.
- Van's scenario simulations (40db708, 27 Nov, fixed 6-month lag; before f6ddf65): 73 draws, leading months, daily variables; all checks pass; June/July temperature gap gone. Fixed lags (change log B6) agreed with Alper 2 Dec; his two checks done (dry-season soil moisture: `scripts/check_b6_soil_moisture.py`, small effect on the two-stage check only; one-sided rainfall test: Van, nothing real dropped). The 10 region-months with model drying but observed wetter rain (June–July, Visayas and Mindanao) change the two-stage totals by at most 0.08 points in the past episodes and 0.09 for the C3S forecast, all inside the direct 90% range (`scripts/check_rain_sign_two_stage.py`, 3 Dec).
- VR and PF in the two-stage approach (27 Nov): tested with fixed windows of 6 and 12 months; weather does not improve their out-of-sample prediction, so the two-stage approach is not applied to them and the direct shocks stand (write-up 7.8).
- C3S forecast path (Nov 2026) added to the direct and two-stage shocks and to the delivery (26 Nov): peak quarterly RONI 2.8, above anything in the data (2.25), so flagged. From 2 Dec it starts at the onset (2026Q2), the 2025-26 La Niña left out (Alper).

## Data

Raw inputs sit in `data/`, one folder per source (there is no `data/raw/`); they are
read-only. Derived files go to `data/processed/` and are rebuilt by the scripts below.
Large or licensed inputs are kept out of git (marked "local").

### Regions

All agricultural series, weather and controls use the **16 regions of methodology v5**:
the structure before the Negros Island Region (2024), so Negros Occidental is in VI and
Negros Oriental and Siquijor in VII for all years; Sulu and Cotabato City in BARMM for all
years; no NCR. From 2023 the PSA BARMM total includes the Eight Cluster Areas (63 barangays
of Cotabato province, Region XII until 2022), which are in no province row: their output
(BARMM total minus BARMM provinces) is added to XII, so both regions keep their pre-2023
boundaries. Region codes (R01–R13, R04A, CAR, MIMAROPA, BARMM) follow Van's boundary file.
Rules: `src/agriculture/regions.py`, `src/agriculture/rebuild.py`.

### Sources

| File | Source | Version / downloaded | Used by |
|---|---|---|---|
| `data/agriculture/palay_and_corn_volume.csv`, `palay_and_corn_area.csv` | PSA OpenSTAT tables 2E4EVCP0 (production, t) and 2E4EAHC0 (area harvested, ha), palay by ecosystem and corn by type, province × quarter | release of 29 Jul 2026, 1987Q1–2026Q2 | `build_rice_panel.py`, `build_crop_panel.py`, `hazards/weights.py` |
| `data/agriculture/psa_veg_root_crops_2010-2026.csv`, `psa_fruit_crops_2010-2026.csv` | PSA OpenSTAT, Vegetables and Root Crops / Fruit Crops: volume of production by region, province and quarter. The source of the VR and PF indices: the province rows are needed to put the NIR provinces back into VI and VII | downloaded 9 Nov 2026, 2010Q1–2026Q2 | `build_crop_panel.py` |
| `data/agriculture/fnri_calorie_factors.csv` | FNRI PhilFCT, compiled by A. Aras (UNDRR ROAP), 9 Nov 2026 | one row per PSA commodity; banana Lakatan (E011), Latundan (E012), Bungulan (E006) updated 11 Nov 2026; edible portions Lakatan 0.78, Latundan 0.73 (FNRI Food Exchange List), Bungulan 0.64 (Cavendish type), 2 Dec 2026 | `build_crop_panel.py` (`agriculture/calories.py`) |
| `data/agriculture/FNRI_calorie_factors_DEFINE-PH.xlsx` | Alper Aras, UNDRR ROAP: FNRI calorie factors for the five DEFINE-PH food types (also sent to SOAS) | corrected version, 2 Dec 2026 | source of the csv above; rice and corn factors in `build_national_hazard_controls.py` |
| `data/agriculture/FNRI_calorie_factors_VR_PF_v35.xlsx` (local, gitignored) | Alper Aras, UNDRR ROAP: calorie factors, shares and quarterly VR/PF indices | v35 | comparison in `build_crop_panel.py` |
| `data/roni/`, `data/oni/`, `data/dmi/` | NOAA CPC (RONI, ONI; ERSST and OISST) and NOAA PSL (DMI, HadISST) | in the repo since 12 Oct 2026 | `src/climate/indices.py` |
| ERA5 monthly single levels (local: folder `era5_monthly_dir` in `config/paths.toml`) | Copernicus CDS, `reanalysis-era5-single-levels-monthly-means`, monthly averaged reanalysis, 0.25°, N22 W116 S4 E127.5, 11 variables, 1950–2025 (one `.json` download record per file) | downloaded 28–31 Oct 2026 by `scripts/01_download_era5.py` | `src/climate/era5.py`, `build_weather_monthly.py`, `check_era5.py` |
| `data/era5/era5_land_sea_mask_0.25deg_phl.nc` | Copernicus CDS, ERA5 land-sea mask (same grid) | downloaded 9 Nov 2026 | `build_weather_monthly.py` |
| `data/boundaries/phl_16_regions.gpkg` (+ `.json`) | built by `scripts/make_regions.py` (Van, branch `dev_Van`, commit 8271a50, copied unchanged) from geoBoundaries gbOpen PHL ADM1/ADM2, simplified, 2020 vintage (NAMRIA/PSA/OCHA), CC BY 3.0 IGO | the script downloads geoBoundaries `main` (not a pinned release), so the output is committed; downloaded 10 Nov 2026, same files (sha256 in the `.json`) as Van's check of 21 Oct 2026 | `build_weather_monthly.py`, `hazards/geophysical.py` |
| `data/hazards/boundaries/geoBoundaries-PHL-ADM2_simplified.geojson` | geoBoundaries gbOpen PHL ADM2, commit 41af8f1 | downloaded 20 Oct 2026 | typhoon and flood controls |
| `data/hazards/ibtracs/` (local, 109 MB) | IBTrACS v04r01, Western Pacific (NOAA NCEI) | downloaded 20 Oct 2026 by `scripts/download_hazards.py` | `build_typhoon_exposure.py` |
| `data/hazards/emdat/` (local, licence: no redistribution) | EM-DAT (CRED), Philippines floods and storms 1986–2025 | downloaded by hand 20 Oct 2026 | `build_flood_exposure.py` |
| `data/hazards/earthquakes/usgs_earthquakes_m6.5_1987-2025.csv` | USGS ComCat, M ≥ 6.5, Philippines, 1987–2025 | downloaded 9 Nov 2026 | `build_geophysical_controls.py` |
| `data/hazards/volcanoes/gvp_volcano_list_holocene_v5.4.0.xlsx` | Smithsonian Global Volcanism Program, Holocene volcano list | v5.4.0, downloaded 9 Nov 2026 | `build_geophysical_controls.py` |
| `data/hazards/volcanoes/gvp_eruption_list_holocene_20260424.xlsx` | GVP, confirmed Holocene eruptions (the only eruption spreadsheet GVP offers during its 2026 website rebuild) | generated 24 Apr 2026 from v5.3.5 | `build_geophysical_controls.py` |

More detail on the hazard downloads: `data/hazards/DOWNLOADS.txt`, `data/era5/DOWNLOADS.txt`.

Notes:
- Kanlaon's October 2024 eruption is VEI 2 in the GVP eruption file but VEI 3 in the current
  GVP database, so it is not among the eruptions with VEI ≥ 3 (Kanlaon's June 2024 eruption,
  VEI 3, is).
- `data/agriculture/palay_yield.csv` and `corn_yield.csv` (origin unknown, published
  boundaries, no ecosystem split) are not used.

### Local paths

Copy `config/paths.example.toml` to `config/paths.toml` (gitignored) and set
`era5_monthly_dir`; scripts that read ERA5 also take `--era5-dir`. The `.nc` files are never
copied into or committed to the repo (`*.nc` is gitignored except the land-sea mask).

### Processed data (`data/processed/`)

| File | Content | Script |
|---|---|---|
| `crop_region_quarter.csv` | long panel: `group`, `series`, `region_code`, `period`, `variable` (`production_t` t, `area_ha` ha, `energy_bkcal` billion kcal, `index` 2021–2023 = 100), `value`, `provisional` (2026). Palay (irrigated, rainfed, total) and corn (white, yellow, total) 1987Q1–2026Q2; the 13 VR and PF crops (bananas by variety) and the calorie indices `vr`, `vr_noroot`, `pf`, `pf_nobanana`, `pf_nocavendish` 2010Q1–2026Q2 | `build_crop_panel.py` |
| `barmm_cluster_residual.csv` | Eight Cluster Areas (BARMM total − BARMM provinces) by crop and quarter | `build_crop_panel.py` |
| `weather_region_month.csv` | **Cross-check only, not the reference.** The single source of regional weather (observed and predicted) is Van's stage 1 (`stage1_enso_iod/outputs/agriculture/hist_fitted_16regions.csv` on dev_Van; copy in `data/reference/van/`); stage 2 uses that. This file is computed independently from the same cells and cropland weights (349 cells, land fraction ≥ 0.5, v5 Eq. 7, dev_Van f879f0f) and equals Van's `_obs` columns (checked 17 Nov 2026); it is frozen and not extended (variables missing from stage 1 are added there, by Van). Region × month, 1950-01–2025-12: `t2m_c`, `d2m_c` (°C), `tp_mm`, `e_mm`, `pev_mm`, `ro_mm` (mm/month; evaporation positive), `ssrd_mj` (MJ m⁻² day⁻¹), `swvl1`–`swvl4`, `swvl_rz` (m³ m⁻³), `rh_pct` (%), `vpd_kpa` (kPa) | `build_weather_monthly.py` |
| `era5_region_cells.csv` | ERA5 cells used per region and their cropland weights (`assigned`: own land or island fix) | `build_weather_monthly.py` |
| `geophysical_region_quarter.csv` | `eq`, `eq_next`, `eruption`, `eruption_kanlaon_vi_vii`, `pinatubo_1991` by region × quarter, 1987Q1–2026Q2 | `build_geophysical_controls.py` |
| `typhoon_region_quarter.csv`, `typhoon_storm_province.csv` | typhoon exposure by PAGASA category (rice-production weights) | `build_typhoon_exposure.py` |
| `flood_region_quarter.csv` | flood occurrence (rice-production weights) | `build_flood_exposure.py` |
| `rice_region_quarter.csv`, `province_region_map.csv` | rice panel with area; province → region map | `build_rice_panel.py` |

Validation report: `outputs/panel_validation.md` (`scripts/report_panel.py`).

### Direct model (agriculture)

**Recommended specifications — differ from the current methodology (v5).** v5 Eqs. (4)-(6)
with the changes the data support, RONI only (the DMI is a variant). Rice: El Niño and La Niña
separate, smooth regional trends, effects that shift from 2000 on, wet-season shift. Corn: the
same without the shift over time. VR and PF: one RONI effect, smooth trends, one national effect.
Poisson main, log-LS check. They fit and predict the past episodes better than v5 as written;
the changes were agreed with Alper on 27 Nov 2026 and are being written into v5 (Dec 2026).
Code: `src/estimation/direct.py` (`Spec`), `RECOMMENDED_BY_CROP` in `scripts/estimate_direct.py`.
- Estimates: `scripts/estimate_direct.py --crop rice|corn|vr|pf [--with-dmi]` → `outputs/tables/direct_<crop>_*`.
- Specification tests and leave-one-episode-out validation: `scripts/compare_direct_v5_rice.py --crop … --set … [--no-dmi]`.
- Stricter validation (episode + 4 quarters held out, choices made inside each fold): `scripts/validate_strict.py`.
- DMI tests (blocked nested CV, typhoon channel): `scripts/test_dmi.py`; RONI/DMI parts of the shocks: `scripts/shocks_decompose.py`.
- 25 Dec 2026 (Alper): `scripts/check_faostat_strong_episodes.py` (the strong El Niños since 1965 replayed through the direct model against FAOSTAT national annual rice and maize: the model is below the observed loss in all but rice 1982–83); `scripts/check_1998_stress_rice_corn.py` (rice and corn 1998 stress factors from the PSA quarterly data, 1998Q1–Q3: 3.05 and 1.21; read by `scripts/forecast/excel.py`, new columns and rows in the template); `scripts/validate_two_stage.py` adds 1991–92 and takes the Stage 1 hindcast of the global-temperature trend (`VAN_HIST`). Strong El Niños are those with a monthly RONI peak of 2 or more (1991–92, 1997–98, 2015–16 in the data); 2023–24 is moderate.
- Checks: `scripts/check_faostat_vrpf.py` (1997–98 vs FAOSTAT, and FAOSTAT = PSA in 2010–2024),
  `scripts/check_luzon_2015.py` (rice change in 2000 vs the Luzon typhoon rain of late 2015).

Shocks (v5 §3.5, Eqs. 12–13b; `src/estimation/shocks.py`): `scripts/shocks_direct.py --crop rice|corn|vr|pf
[--with-dmi] [--drop luzon2015]` gives the quarterly share of production lost against the neutral
path, under today's conditions, by region, national, and scaled for DEFINE-PH, with a 90% range from
a block bootstrap over years (`outputs/tables/shocks_<crop>*.csv`, `outputs/figures/shocks_<crop>.png`).
Paths: the 1997–98, 2015–16 and 2023–24 El Niño quarters, and a unit path.
**Delivery to DEFINE-PH**: `scripts/deliver_food_shocks.py` → `outputs/delivery/` (food categories
rice, corn, vegetables (VR), fruits (PF), other food, and the rice upper bound; see `outputs/delivery/README_food_shocks.md`).
Write-up: `scripts/build_writeup.py` → `outputs/writeup/agriculture_results.docx`.

### Rebuilding from scratch

```bash
python scripts/make_regions.py                # 16-region boundaries (downloads geoBoundaries)
python scripts/download_hazards.py            # IBTrACS + ADM2 boundaries
python scripts/01_download_era5.py            # ERA5 monthly, to era5_monthly_dir (needs ~/.cdsapirc)
python scripts/check_era5.py
python scripts/build_rice_panel.py
python scripts/build_crop_panel.py
python scripts/build_weather_monthly.py
python scripts/check_island_coverage.py     # provinces with no ERA5 cell
python scripts/build_typhoon_exposure.py
python scripts/build_flood_exposure.py        # needs the EM-DAT file
python scripts/build_geophysical_controls.py
python scripts/report_panel.py
```

### Attribution

- ERA5 (CC-BY 4.0): Contains modified Copernicus Climate Change Service information [2026].
  Neither the European Commission nor ECMWF is responsible for any use of this information.
- Calorie factors: FNRI PhilFCT, compiled by A. Aras (UNDRR ROAP), 9 Nov 2026; corrected Excel of 2 Dec 2026 (FNRI Food Exchange List for banana edible portions). Palay milling recovery rate: PSA press release 2025-88 (19 Mar 2025).
- Volcanoes: Global Volcanism Program, 2026. [Database] Volcanoes of the World (v. 5.4.0;
  7 Aug 2026). Distributed by Smithsonian Institution, compiled by Venzke, E.
  https://doi.org/10.5479/si.GVP.VOTW5-2026.5.4 (the eruption list was generated on
  24 Apr 2026 from v. 5.3.5).
- Boundaries: geoBoundaries (Runfola et al. 2020), CC BY 3.0 IGO.
- Earthquakes: U.S. Geological Survey, ANSS Comprehensive Earthquake Catalog (ComCat).
- Typhoon tracks: IBTrACS v04r01 (Knapp et al. 2010; Gahtan et al. 2024), NOAA NCEI.
- Floods: EM-DAT, CRED / UCLouvain, www.emdat.be (not redistributed).
