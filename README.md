# El Niño Shocks on Macroeconomic Models (DEFINE-PH)

This repository estimates how El Niño and the Indian Ocean Dipole (IOD) shock the Philippine economy, for the DEFINE-PH model: agriculture, labour productivity, electricity demand and food prices. Stage 1 links the climate-mode indices (RONI, and DMI as a variant) to monthly weather on the ERA5 grid with one EOF–CCA per variable and month; each section then turns that weather, or the indices directly, into its shock.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Status](https://img.shields.io/badge/status-in%20development-orange)

## Layout

```
en_shock/
├── config.yaml                 settings and paths of the whole run (relative to this folder); delivery: the paths
│                               and quarters of the deliveries
├── requirements.txt
├── data/
│   ├── indices/                roni/ (ERSST, monthly and seasonal), dmi/ (HadISST)
│   ├── agriculture/            PSA palay and corn tables; ESA CCI land cover (cropland weights)
│   ├── labour/                 PSA employment tables; services assumptions (Table 2a)
│   ├── electricity/            (inputs of the electricity section, when there are any)
│   ├── prices/                 World Bank Pink Sheet, US CPI, rice export bans, PSA CPI, F8 inputs
│   └── shared/                 era5/ (monthly, hourly, land-sea mask), boundaries/, c3s/ (forecasts),
│                               paths/ (scenario paths), population/
├── outputs/
│   ├── agriculture/  labour/  electricity/  prices/      what each section uses
│   ├── delivery/               the deliveries to SOAS (steps 09 and 10)
│   └── shared/                 path, blocks, cells, skill/, scenarios/, variants/, analysis/ (local), work/ (caches)
├── scripts/
│   ├── 00_download_inputs.py … 10_deliver_world_rice_shocks.py   the main run, in order
│   ├── run_all.py                                        runs them in one go
│   └── helpers/                parts of the steps; ERA5 downloads and Azure; one-off tools that built inputs
└── src/
    ├── stage1/                 the Stage 1 package (EOF–CCA engine, weights, simulation, labour, hand-off, deliveries)
    └── prices/                 the world rice price shock and the F8 pass-through
```

`analysis/` (next to `scripts/`, not in git) holds the stand-alone checks behind the model choices; see *Stand-alone analyses* below.

## Set-up

```bash
cd en_shock                      # every command below runs from the repository root
python -m pip install -r requirements.txt
```

Labour also needs `pywbgt` (on macOS first `brew install libomp`) and the hourly ERA5 files. The CDS downloads of step 00 use your key in `~/.cdsapirc`. The monthly ERA5 files are downloaded on the `ginevra-agriculture` branch (`scripts/01_download_era5.py`), not by step 00.

**Not in git** (local only): the monthly and hourly ERA5 files (`data/shared/era5/monthly/`, `data/shared/era5/hourly/`; the hourly files are also on Azure), the C3S forecasts (`data/shared/c3s/`), `data/shared/archive/`, `analysis/`, the model caches (`outputs/shared/work/`) and every output that is not a hand-off file (see `.gitignore`).

## Running

```bash
python scripts/run_all.py                 # steps 01-10: every hand-off file and both deliveries
python scripts/run_all.py --no-hourly     # without the steps that need the hourly ERA5 files (02, 06, daily tables of 07)
python scripts/run_all.py --dry-run       # the commands it would run, in order
```

| Step | Script | What it does | Writes |
|---|---|---|---|
| 00 | `00_download_inputs.py` | land-sea mask, land cover, population, C3S forecasts (`--all`, or `--c3s` each month) | `data/shared/`, `data/agriculture/` |
| 01 | `01_prepare_inputs.py` | ERA5 land cells; area, cropland and population weights; monthly Table 2 fields; observed tables | `outputs/<section>/`, `outputs/shared/` |
| 02 | `02_hourly_metrics.py` | hourly rows of Table 2 (EDD, TMAX, TMIN, …) and the monthly mean of hourly VPD, once the hourly files are there | `outputs/shared/work/` |
| 03 | `03_fit_climate_model.py` | EOF–CCA fit, cross-validation, nested CV, skill; historical fitted values (`run_all.py` also fits `--variant roni_dmi`) | `outputs/shared/skill/`, `hist_fitted_*` |
| 04 | `04_simulate.py` | the scenario path (latest C3S forecast) and its simulated weather; `--scenarios` adds the direct-approach scenarios (`run_all.py`: both models and the scenarios) | `outputs/shared/path.csv`, section tables, `outputs/shared/scenarios/` |
| 05 | `05_agriculture.py` | hand-off check of the agriculture files (Stage 2 runs here once merged) | |
| 06 | `06_labour.py` | hourly WBGT, its EOF–CCA, the productivity shocks (paired draws, scenarios) and the C3S members | `outputs/labour/` |
| 07 | `07_electricity.py` | daily CDD and temperatures by grid, observed and simulated (Eqs. 1–3; `helpers/electricity_daily.py`), then the hand-off check of the electricity files | `outputs/electricity/` |
| 08 | `08_prices.py` | world rice price shock (price note, Section 2), ban risk, F8 pass-through; uses the RONI directly | `outputs/prices/` |
| 09 | `09_deliver_labour_shocks.py` | the labour delivery for DEFINE-PH | `outputs/delivery/labour_shocks_*` |
| 10 | `10_deliver_world_rice_shocks.py` | the world rice delivery for DEFINE-PH | `outputs/delivery/world_rice_shocks_*` |

Every script runs on its own and lists its options with `--help`. Common runs:

```bash
python scripts/00_download_inputs.py --c3s && python scripts/04_simulate.py    # each month, a new forecast; refits nothing
python scripts/run_all.py --download-c3s --from 4 --labour-from shocks --no-scenarios   # ... and every step after it
python scripts/03_fit_climate_model.py --variant roni_dmi                        # the RONI + DMI variant
python scripts/04_simulate.py --scenarios-only                                   # the El Niño scenarios of the direct approach
python scripts/run_all.py --from 2 --to 2 --azure --delete-raw                   # step 02 straight from Azure
python scripts/06_labour.py --delete-raw                                         # labour straight from Azure
python scripts/06_labour.py --from shocks                                        # labour shocks and members only
python scripts/07_electricity.py --check-only                                    # the electricity hand-off check alone
python scripts/08_prices.py --only shocks                                        # the rice price shock alone
python scripts/run_all.py --from 8                                               # prices and both deliveries
```

With a new C3S forecast, update `delivery:` in `config.yaml` (the forecast's issue month and quarters) before steps 09 and 10: they stop if `delivery.forecast_issue` is not the forecast of `outputs/shared/path.csv`.

**Helpers** (`scripts/helpers/`): the parts of steps 04 (`make_path.py`, `simulate_path.py`, `run_scenarios.py`), 06 (`hourly_wbgt_edd.py`, `labour_wbgt_hourly.py`, `labour_fit_wbgt.py`, `labour_shocks.py`, `labour_members.py`), 07 (`electricity_daily.py`) and 08 (`prices_estimate_rice.py`, `prices_shocks_rice.py`, `prices_ban_risk.py`, `prices_passthrough_f8.py`); the downloads (`download_era5_hourly.py` from the CDS, `era5_azure_upload.sh` and `sync_era5_hourly.py` for Azure, `fetch_psa_rice_imports.py` for the PSA rice imports); and one-off tools that built inputs in `data/` (`make_regions.py` for the region boundaries, `draft_services_table.py` for Table 2a).

**Indices.** `data/indices/` holds one copy of each index, shared by every part of the repository. Stage 1 reads the seasonal RONI (`roni/roni_nino34_seasonal_ersst.csv`, CPC's RONI, centred 3-month means) and the DMI (`dmi/dmi_had.csv`); with `indices.refresh: true` it downloads the latest values on each run and updates those two files when they change. The world rice price uses the monthly RONI (`roni/roni_nino34_monthly_ersst.csv`), which is not refreshed automatically.

**Prices.** See [`src/prices/README.md`](src/prices/README.md) for the world rice price shock: inputs, outputs and the choices to confirm. `scripts/10_deliver_world_rice_shocks.py` (step 10) writes its delivery for SOAS (`outputs/delivery/`: `world_rice_shocks_define_ph.csv`, `world_rice_shocks_episode_totals.csv` and `README_world_rice_shocks.md`): the cases `no ban` (S = 0) and `ban`, on the paths and quarters of the agricultural delivery.

---

# Stage 1 in detail

Stage 1 is one EOF–CCA per variable and target month (Section 3.3 of the agricultural note), fitted on the ERA5 grid cells with the RONI as predictor (in the target month, alone or with its value 1, 3 or 6 months earlier) and cross-validated leave-5-years-out. RONI alone is the main specification, because adding the DMI does not improve the out-of-sample hindcasts; the RONI + DMI fit is kept as the variant `roni_dmi`, for the sensitivity and for stress scenarios. The cell results are aggregated to regions with each section's weights:

| Section | Regions | Weights | Main outputs |
|---|---|---|---|
| Agriculture | 16 (pre-2024, no NCR; Sulu and Cotabato City in BARMM) | cropland area (Eq. 7) | observed and simulated region × month tables of the Table 2 variables |
| Electricity | 17 (the 16 + NCR), on 3 grids | population (Eq. 2) | temperature response for Eq. 3: path, neutral, historical fitted, shift by block |
| Labour | 17 (as the LFS tables) | population (area as sensitivity) | temperature response by region and quarter, and its coefficients, for the §11.1 check |

Every section draws on the same fit and the same historical blocks $Y_b$, so a draw carries one weather path through all three channels.

**Parameter bootstrap, shared by the channels.** `outputs/shared/bootstrap_replicates.csv` holds one resample of the training years (drawn with replacement, `model.seed`) for each historical block year. A channel that bootstraps the model refits it on those years, with the configuration (lag set, $M_y$, $M_c$) held fixed, and pairs each draw with the replicate of its block year. Draw $d$ thus carries the same weather **and** the same replicate in every channel (electricity note §3.2, labour note §11.1). The central values stay those of the model fitted on all years; the paired draws give the range. Holding the configuration fixed makes that range slightly narrow. Implemented for electricity (`electricity_daily.py --bootstrap`, regional T shifts) and labour (`labour_shocks.py --bootstrap`, the four WBGT models cell by cell), both in `src/stage1/bootstrap.py`; agriculture should read the same file.

**Step numbers in the text below** are those of Stage 1 before the restructure: 1 prepare, 2 hourly metrics, 3 fit (`scripts/03_fit_climate_model.py`), 4 path and 5 simulation (both now `scripts/04_simulate.py`, through `helpers/make_path.py` and `helpers/simulate_path.py`), and 6–8 labour (now `scripts/06_labour.py`: 6 the hourly WBGT, 7 its fit, 8 the shocks).

**The land-sea mask is required.** Step 1 keeps the cells with an ERA5 land fraction of at least 0.5 (v5, Section 3.3.2), from `data/shared/era5/era5_land_sea_mask_0.25deg_phl.nc` (or `python scripts/00_download_inputs.py --lsm`). With the 2020 mask the model has **349 cells**. Without the cropland or population files, area weights are used instead, and every output that depends on them says so (`weights` column, `shared/weights_coverage.csv`, `shared/run_metadata.json`).

**Hourly data: EDD and WBGT.** Both come from the hourly ERA5 files (`era5_YYYY_MM.nc`, one per month, with `t2m`, `d2m`, `tp`, `sp`, `u10`, `v10` and `ssrd`). `scripts/helpers/hourly_wbgt_edd.py` reads each month once and saves both products (`outputs/shared/work/hourly_metrics/`, `outputs/shared/work/wbgt_hourly/`), so it can be stopped and run again; with `--azure` it downloads the months that are not here, and with `--delete-raw` it removes a raw file once both products of its month and of the next are saved. `--tables` writes the fields and observed tables of step 02 and of labour once every month is done (`--allow-incomplete` writes them with the missing months as NaN). After step 02, refit with `scripts/03_fit_climate_model.py` (and `--variant roni_dmi`): TMAX, TMIN, EDD, NHOT, NDRY, LDRY, N50 and VPDMAX become extra variables, and TMAX and TMIN are added to the electricity outputs. Step 02 also replaces VPD by the monthly mean of hourly VPD, max(e_s(T) − e_s(T_d), 0) averaged over every hour of the month: e_s is convex, so the VPD of the monthly-mean t2m and d2m that step 01 computes is biased low, and by more in months with a wide daily temperature range. Without step 02 the model falls back to the step-01 VPD and step 03 prints a note. VPDMAX (the afternoon VPD) is the mean over the days of each day's highest hourly VPD. EDD and NHOT use T\* = 35 °C (`hourly.t_star`), where EDD is zero in most region-months; each lower threshold in `hourly.t_star_extra` (30 and 32 °C) adds the same pair, named after it: EDD30, NHOT30, EDD32 and NHOT32. Changing the thresholds makes step 02 recompute every stored month.

**Variants.** `model.predictors` in `config.yaml` sets the indices of the main run (`[roni]`). A variant is a named set of overrides under `variants:`, with its own models (`outputs/shared/work/variants/<name>/`) and outputs (`outputs/shared/variants/<name>/`, with the same sub-folders as `outputs/`), reading the shared inputs of the main run. `roni_dmi` is the RONI + DMI model: use its RONI and DMI effects together; adding the DMI effect to the RONI-alone model would count the IOD twice. A stress scenario (for example a strong El Niño with a strong positive IOD) is a path csv plus a variant like the commented `stress_nino_piod`, run with `python scripts/04_simulate.py --variant stress_nino_piod`. The scenarios of the direct approach (`scen_*`, path tables in `data/shared/paths/`) run with `python scripts/04_simulate.py --scenarios-only` and are written to `outputs/shared/scenarios/` with every month of their tables, the 6 leading zero months included; their variants set `path.lead_in: zero`, so the months before a table are zeros rather than the observed indices and those leading months are exactly neutral. Steps 04 and 06 stop with a message if the saved models were fitted with other predictors than the run asks for.

**Stand-alone analyses** (`analysis/`, kept locally and not in git; they do not change the fit): `lag_analysis.py` then `lag_summary.py` (about 15 minutes), `lag_mechanism.py` and `lag_rules.py` (its lag-rule variants are in `analysis/lag_variants.yaml`); `dmi_analysis.py` (needs the `roni_dmi` variant) then `dmi_figure.py`, and `labour_dmi_test.py`; `sst_predictors.py` and `nonlinear_test.py`, which need the ERSSTv5 file in `data/shared/archive/stage1_sst/` (about 160 MB, not tracked; the download command is at the top of `sst_predictors.py`); `wbgt_episodes.py`, `onset_check.py`, `jas2026_check.py`, `march_response.py` and `panel_vs_eofcca.py` for labour. They write to `outputs/shared/analysis/`, which is not tracked either. The findings are summarised in the sections below.

## Stage 1 outputs

All tables are CSV with one row per region (or cell) and month. Dates are the first day of the month. Each table has both `code` (NCR, CAR, R01 … R13, R04A, MIMAROPA, BARMM) and the PSA `region` name.

### `outputs/agriculture/`

| File | Content |
|---|---|
| `observed_monthly_16regions_cropland.csv` | **Stage 2 estimation data**: observed ERA5 Table 2 variables, 1950–2025, cropland-weighted |
| `observed_monthly_16regions_area.csv` | the same with area weights (sensitivity) |
| `hist_fitted_16regions.csv` | **hindcast**: for every month 1950–2025 and region, each variable's observed value `<v>_obs`, the in-sample model value `<v>_fitted` and the out-of-sample ones `<v>_cv` and `<v>_nested` (cropland-weighted; CWB3 in mm next to SPEI3). See *What `*_fitted`, `*_cv` and `*_nested` are* in *Where this differs from the v5 text* |
| `simulated_monthly_16regions.csv` | `path` (scenario / neutral) × `draw` × month × region. `block_year` is the historical year whose residuals the draw uses at the start of the path; `hist_date` is the historical month used in each row |
| `deterministic_monthly_16regions.csv` | the response with the residual set to zero, for both paths |
| `effects_16regions.csv` | scenario − neutral by variable, region and month: mean over draws, 10th and 90th percentiles, deterministic |
| `cell_weights_16regions.csv` | every cell–region piece: area, cropland area, and the weights. `*_reassigned_km2` is the part that came from dropped cells |
| `island_reassignment_16regions.csv` | every piece of land moved from a dropped cell (island or coastal sliver) to its nearest model cell: from and to cell, `distance_km` between cell centres, `farther_than_threshold` (`weights.far_km` in `config.yaml`, 100 km), whether the receiving cell belongs mainly to another region, and the cropland moved. The same for the 17 regions is in `shared/island_reassignment_17regions.csv`. Equally distant cells go to the lowest cell index, so the result is the same on every machine. |

**Variables** (`shared/variables.csv`):

| Column | Variable | Units |
|---|---|---|
| T | mean 2 m temperature | °C |
| VPD | vapour pressure deficit, monthly mean of hourly values (step 02) | kPa |
| P | precipitation | mm/month |
| SM_RZ | root-zone soil moisture (swvl1–3 weighted 7/21/72 cm) | m³/m³ |
| SM_DEEP | deep soil moisture (swvl4) | m³/m³ |
| PET | potential evaporation, × −1 | mm/month |
| E | actual evaporation, × −1 | mm/month |
| SPEI3 | 3-month P − PET, standardised | std. units |
| CWB3 | 3-month P − PET | mm |
| RS | solar radiation | MJ m⁻² day⁻¹ |
| RO | runoff | mm/month |

Accumulated fields are the monthly means × days in the month.

### `outputs/electricity/`

| File | Content |
|---|---|
| `path_response_17regions.csv` | $\widehat W_{T,r,m}(x^S; t^*)$ and $\widehat W_{T,r,m}(0; t^*)$ for every month of the path (`T_scenario`, `T_neutral`) |
| `hist_fitted_17regions.csv` | $\widehat W_{T,r,m}(x_{obs}; Y)$ for every historical month 1950–2025 (`T_fitted`), next to the observed population-weighted value (`T_obs`) and the out-of-sample values `T_cv` and `T_nested` |
| `shift_by_block_17regions.csv` | **the bracket of Eq. 3** for every draw, path month and region: `T_shift_scenario` and `T_shift_neutral`, to be added to the observed hourly temperatures of `hist_date` |
| `cells_path_response.csv.gz`, `cells_hist_fitted.csv.gz` | the same per cell, for a version of Eq. 3 that uses the cell's own response instead of its region's |
| `cell_weights_17regions.csv` | population weights of every cell–region piece: within the region, and within the grid (Eq. 2), with and without MIMAROPA |
| `region_grid_map.csv` | region → grid, with population and the MIMAROPA flag |
| `observed_daily_3grids.csv` | **observed, by PHT day and grid**, 1950-01-02 to 2025-12-31: `CDD22` … `CDD26` (Eqs. 1–2 at base temperatures 22–26 °C), and `TMEAN`, `TMAX`, `TMIN`, the population-weighted means of each cell's daily mean, maximum and minimum |
| `observed_hourly_3grids.csv.gz` | the population-weighted hourly temperature of each grid (`datetime_pht`, `Luzon`, `Visayas`, `Mindanao`), for Version 2 |
| `simulated_daily_3grids.csv.gz` | **simulated, Eq. 3**, by `draw`, day of the path (`date`), historical day (`hist_date`) and grid: the same values for the scenario (`<var>_scenario`) and neutral (`<var>_neutral`) runs of the forecast path; the scenarios' are in `outputs/shared/scenarios/<name>/roni/` |
| `shift_by_block_3grids.csv` | Eq. 3's shift by grid (population-weighted mean of the regions' shifts): a simulated hourly grid temperature is the observed one of the historical hour plus this shift |
| `simulated_daily_3grids_boot.csv.gz`, `shift_by_block_3grids_boot.csv` | **the paired draws** (`electricity_daily.py --bootstrap`): the same tables with draw *d* = the historical weather of its block year **and** the replicate of the T model that belongs to that block year (`src/stage1/bootstrap.py`). The `replicate` column names the replicate. With `shift: mean` only T needs replicates: TMAX and TMIN follow from the shifted hours |
| `effect_quarterly_3grids.csv` | scenario minus neutral by quarter, grid and variable (CDD22 … CDD26, TMEAN, TMAX, TMIN): `central` (the model fitted on all years, mean over the weather draws), `weather_p05`/`weather_p95` (90 % range over the weather draws alone) and `paired_p05`/`paired_p95` (90 % range over the paired weather + parameter draws). Deliver `central` with the paired range |
| `check_section32_*.csv` | the check of Section 3.2: Stage 1's TMAX and TMIN responses against T's, and its hot-day responses against those a single shift implies |

For Eq. 3, $r(i)$ is the region holding most of the cell's population. It is given as `region17_majority_population` in `shared/cells.csv`.

**Daily CDD and temperatures** (`scripts/helpers/electricity_daily.py`, run by step 07 with both models and the paired draws; settings in `sections.electricity.daily`). Days are Philippine days (UTC+8), so each month takes the last 8 hours of the previous UTC file. CDD is computed for each cell from its hourly temperature (Eq. 1), before any averaging, and then averaged over the grid with population weights (Eq. 2, NCR included, MIMAROPA left out as in `cell_weights_17regions.csv`). In the simulation each cell–region piece of `cell_weights_17regions.csv` takes its own region's shift, rather than that of the cell's majority region. A path month keeps the days of its historical month that exist in it, so a leap-year February of the path has 28 days when its historical year is a common year.

The hourly files are read once, into a store of every cell's hourly temperature in PHT (`outputs/shared/work/electricity_hourly/`, about 330 MB, not tracked). After a new Stage 1 run only `--only simulate check` needs re-running, which takes about two minutes.

**Section 3.2.**
- Stage 1's daily maximum responds 1.2–1.7 times as much as its mean, and its minimum 0.4–0.9 times.
- Its hot-day counts (NHOT at 30, 32 and 35 °C) respond about as much as a single shift by T implies, while a shift by TMAX would overstate them by 20–50 %.

The main tables therefore use the single shift (`shift: mean`). `shift: maxmin` shifts the daily maximum and minimum separately, as the note's alternative.

### `outputs/labour/`

| File | Content |
|---|---|
| `T_coefficients_monthly_17regions.csv` | the Stage 1 temperature response per unit of each predictor (RONI; RONI and DMI in the variant), by region and month. Columns: `coef_*` per predictor; `sustained_*` = target month + lagged month, i.e. the response to an anomaly that holds steady from the lagged month to the target month (`lagset` says which lag); bootstrap 5–95 % ranges |
| `T_coefficients_quarterly_17regions.csv` | the same averaged over JFM, AMJ, JAS, OND, **for the comparison with the panel regression on mean temperature (§11.1)** |

Compare the panel regression with the `sustained_*` coefficients, not the `coef_*` ones. RONI and DMI are persistent 3-month means, so the value in the target month and the lagged value are correlated. Where the model uses both, the two `coef_*` often have opposite signs: the model also responds to how fast the index is changing. In spring, for example, warming follows a decaying El Niño. The sustained coefficient is the response to an anomaly that holds steady, which is what a panel regression on RONI and DMI estimates. Where the model uses lag 3 or lag 6, it is the response to an anomaly that has lasted four or seven months, which is how El Niño episodes behave; keep this in mind when comparing months with different lags.
| `hist_fitted_17regions.csv` | **hindcast**: `T_obs`, `T_fitted`, `T_cv` and `T_nested` for every month 1950–2025 and region (population-weighted; same values as the T columns of the electricity file) |
| `T_response_monthly_17regions.csv`, `T_response_quarterly_17regions.csv` | scenario, neutral and their difference for the path |
| `cell_weights_17regions.csv` | as for electricity |

The WBGT and shock files of steps 6–8 are listed under *Labour* below.

### `outputs/shared/`

| File | Content |
|---|---|
| `path.csv` | monthly RONI and DMI of the path, with the source of every value (zero before the onset / observed / forecast / interpolated / the tail's decay and zeros), the members' 10–90 % range and the lead-in months (`lead_in`: the 6 observed months before the path's start, needed for the lagged predictors) |
| `path_members.csv`, `path_systems.csv` | |
| `blocks.csv` | the historical blocks $Y_b$, the same for all three sections |
| `observed_monthly_17regions_population.csv`, `..._area.csv` | observed Table 2 variables for the 17 regions |
| `cells.csv`, `weights_coverage.csv`, `variables.csv`, `model_configs.csv` | |
| `run_metadata.json` | the settings, input files, fallbacks and index dates of every step |

### `outputs/shared/skill/`

| File | Content |
|---|---|
| `skill_summary.csv` | per variable and weight set: CV and nested-CV Spearman ρ, share of significant region–months (one-sided test of ρ > 0, Benjamini–Hochberg FDR 10 % per variable), `n_region_months` and `n_significant_negative` (region-months whose hindcast is significantly anti-correlated with the observations in a two-sided test at the same FDR: never counted as skill, shown so that the one-sided test hides nothing; the per region-month tables `skill_<weights>.csv` flag them in `significant_negative`), RPSS, 2AFC, CRPSS, coverage |
| `skill_<weights>.csv` | per variable, month and region (`cv` = plain or nested) |
| `skill_cells.csv` | per cell |
| `hindcasts.csv` | observed and cross-validated standardised anomalies, for checking past episodes |
| `probabilistic.csv` | |
| `joint_check.csv` | the joint model of all variables, against one model per variable |

## Method in brief

For each variable $v$ and target month $m$:

1. **Transform each cell.** Gamma for P and RO, empirical for the counts from hourly data, identity otherwise. Within each training window, remove a trend and standardise. The trend is linear in time for most variables and, from 25 December 2026, proportional to the smoothed global mean temperature for the temperature variables and WBGT (see *Trend* below).
2. **Reduce the cells.** Take the leading EOFs of the cells (the $M_y$ modes).
3. **Fit the CCA.** Run a CCA between those EOFs and the standardised predictors (the $M_c$ modes). The predictors are the indices of `model.predictors` (RONI; RONI and DMI in the `roni_dmi` variant) in the target month, alone (`sync`) or together with their values 1, 3 or 6 months earlier (`sync+lag1`, `sync+lag3`, `sync+lag6`; `model.lag_sets` in `config.yaml`). With RONI alone and one lag, $M_c$ is 1.
4. **Choose the configuration.** $M_y \in 1..6$ and $M_c \in 1..2$ are chosen by the mean leave-5-out CV Spearman ρ over the cells. The lag set is fixed: the target month and 6 months before (`sync+lag6`, `model.lag_candidates`), for every variable and month (see *Lag rules* below). If `model.lag_candidates` lists several lag sets, the lag set is chosen with $M_y$ and $M_c$ (month by month, or shared with the neighbouring months with `model.lag_choice: window`). The transform, trend, standardisation, EOFs and CCA are re-estimated inside every fold; the choice of configuration is made once, on all years. The nested cross-validation (`outputs/shared/skill/`, `*_nested`) repeats the choice inside each outer fold: 5-year blocks of July–June seasons (Jul 1950–Jun 1955, Jul 1955–Jun 1960, …) are held out in turn, so every month of an ENSO season is held out together and no El Niño (1997–98, 2015–16, 2023–24, but also 1994–95 or 2009–10) is split between training and test. January–June targets are counted with the season that began the previous July.
5. **Refit and simulate.** The model is refitted on all years, and the CV residual maps are kept for simulation.

**Weather for path $x$ in draw $b$.** At each cell,

$$W = T^{-1}\big(\mu + \zeta\,t^* + \sigma\,[\hat y(x) + e_b]\big),$$

where:
- $e_b$ is the CV residual map of the same calendar month in block $Y_b$;
- $t^*$ = 2026 is today's climate.

The cell values are then averaged with the section's weights.

**SPEI3.** It is not additive, so it is aggregated as millimetres of 3-month P − PET and re-standardised with the region's 1991–2020 climatology.

**Neutral path.** The neutral path $x = 0$ uses the same residuals. For temperature, the scenario-minus-neutral difference is therefore the same in every draw.

**The path.** It runs from January of the forecast year to the end of the tail:
- before the El Niño onset (`path.zero_before: 2026-04`, onset 2026Q2, decided 3 December 2026), RONI and DMI are zero, the six lead-in months before January included, as in the scenario paths. The 2025–26 La Niña belongs to the baseline: kept in the path, its lags offset part of the El Niño effect until September 2026. The effects of January–March 2026 are therefore exactly zero; from 2026Q4 on nothing changes, since the six-month lag no longer reaches back before the onset. Source in `path.csv`: `zero before the onset (path.zero_before)`. Set it to `null` to keep the observed indices;
- from the onset to the forecast, the observed RONI and DMI;
- then the median of the C3S members, 10 from each system. Each member's SST anomalies are turned into RONI and DMI on the model's scale, and smoothed to centred 3-month means with the observed lead-in;
- then the tail (`path.tail` in `config.yaml`): RONI and DMI fall linearly from the last forecast month to zero, reached in the third month, and stay at zero for 12 months in all. For the November 2026 forecast, which ends in April 2027 at RONI 1.61: May 1.07, June 0.54, and zero from July 2027 to June 2028, the same 12 trailing zero months as the scenario paths. Their source in `path.csv` is `decay to zero (path.tail)` and `zero (path.tail)`, and they have no member range. Every new forecast gets the same tail; a csv path (a scenario) is used as it is.

The longer the path, the fewer historical years can supply residuals for all of it: a path that spans three calendar years (January 2026 to June 2028) has 73 draws with the complete hourly record.

Months between the last observation and the forecast are flagged, and are interpolated if no member covers them. The DMI from PSL lags by about two months.

## Choices to confirm with the section leads

* **RONI alone as the main predictor.** Proposed because the DMI adds no out-of-sample skill (*Where this differs from the v5 text*, *The DMI*). To go back to RONI + DMI, set `model.predictors: [roni, dmi]` and re-run from step 3.
* **MIMAROPA and the Luzon grid.** Mindoro, Palawan, Marinduque and Romblon are not connected to the Luzon grid. The first Batangas–Mindoro submarine cable is due in January 2028. MIMAROPA is therefore left out of the Luzon grid weights by default (`sections.electricity.mimaropa_in_luzon_grid: false`), but its region rows stay in every table. The grid weights with and without it are both in `cell_weights_17regions.csv`.
* **Population weights** for electricity and labour, with area weights as the labour sensitivity, as in the v5 comments. WorldPop 2020 is held fixed.
* **Cropland** is ESA CCI / C3S land cover for 2022:
  - classes 10, 11, 12 (rainfed) and 20 (irrigated) count fully;
  - class 30 (mosaic, cropland > 50 %) counts 0.75, and class 40 (mosaic, cropland < 50 %) counts 0.25.

  Change `weights.cropland_classes` to use other shares.
* **NCR** comes from the same grid fit as everything else, so no separate regression is needed. Step 5 prints the NCR temperature effect next to the mean of Central Luzon and CALABARZON, which is the check named in §3.2 of the electricity note.

## Where this differs from the v5 text

* **Agri §3.3.2, step 2.** Stage 1 is fitted on the cells, and Eq. 7 is applied to its outputs (observed and simulated) rather than to its inputs. Tests on the same data gave the same regional skill either way (Δρ between −0.007 and +0.012). Fitting on the cells lets one fit serve the three sets of weights.
* **Agri §3.3.3.** One model per variable, with the joint model of Eq. 8 run as a check (`skill/joint_check.csv`). The selection criterion is the mean CV Spearman correlation over the cells of that variable.
* **Electricity §3.2, NCR paragraph.** NCR is covered by the grid model (its cells are population-weighted). The multiple regression is no longer needed; the average of Central Luzon and CALABARZON remains as a check.
* **Land mask.** Cells with ERA5 land fraction < 0.5 are dropped, as in the text (349 cells). So are cells without soil water in ERA5, though with the 2020 mask none is.
* **Agri §3.3.3, model selection (predictor lags).** v5 says the lags are chosen for each target month. Since 27 November 2026 the lag set is fixed instead: the RONI of the target month and of 6 months earlier, for every variable and month, and the cross-validation chooses only $M_y$ and $M_c$. The other lag sets (1 or 3 months earlier, or a choice among them month by month) stay available in `config.yaml` (`model.lag_candidates`, and the variant `lags_menu`). A suggested sentence: "The predictors are the RONI in the target month and six months earlier, for every variable and month; M_y and M_c are chosen by cross-validation." See *Lag rules* below for why.
* **Predictors (to be agreed).** The text uses RONI and DMI. The main specification here uses RONI alone, and keeps RONI + DMI as a sensitivity and for stress scenarios (variant `roni_dmi`); see *The DMI* below. A suggested sentence: "The DMI does not improve the out-of-sample hindcasts and is therefore left out of the main specification; a model with both indices is kept for sensitivity analyses and for scenarios that combine El Niño with a positive IOD."

**Predictor lags.** `analysis/lag_analysis.py` compared 19 lag sets (sync; sync + lag 1…k for k ≤ 6; single lags 1–6; sync + one lag of 1–6; sync + lags 3 and 6) with the fit's own cross-validation, on 1951–2025, and tested whole menus of lag sets with nested cross-validation (`outputs/shared/analysis/lags/`). (It was run before the switch to the ERA5 land-sea mask and to RONI alone, on 367 cells with RONI and DMI; the choice of lags it supports does not depend on those changes, but the numbers would move slightly if it were run again.) Averaged over the 10 variables and 12 months, the selection-honest skill over the 16 regions (cropland weights) was:

| Lag sets to choose from | Nested CV ρ |
|---|---|
| sync, sync+lag1 (before) | 0.335 |
| sync + lag 1…k, k ≤ 6 | 0.337 |
| sync, sync + any one lag 1–6 | 0.370 |
| **sync, sync+lag1, sync+lag3, sync+lag6 (now)** | **0.368** |
| all 19 lag sets | 0.363 |

The gain is from March to August (e.g. May 0.40 → 0.48, August 0.01 → 0.11) and largest for soil moisture, runoff, SPEI-3 and temperature; October to February barely change. In those months the selection points back to the RONI of the previous December–February, the ENSO peak: the Philippine weather of spring and summer still responds to the El Niño or La Niña of the past winter. The signal is in the lagged RONI, not the DMI (`analysis/lag_mechanism.py`). Of the menus that gained, the one used here lost more than 0.02 in the fewest variable-months (18 %) and gave the most stable choice across folds. Because lag 6 needs the indices of the second half of 1949, which do not exist, January–June targets are fitted on 1951–2025.

**Lag rules** (`model.lag_choice` and `model.lag_candidates`; `analysis/lag_rules.py`, `outputs/shared/analysis/lag_rules/summary.txt`, local). **Since 27 November 2026 the default is the fixed lag set sync+lag6** (`model.lag_candidates: [sync+lag6]`), for both models and the WBGT fit, following the comparison below. The comparison was run before the switch: in its tables and in `summary.txt`, "main" is the previous default (the menu of four lag sets chosen month by month, now the variant `lags_menu`), `lags_fixed6` is what the main fit now is, and "% significant" counts two-sided tests (now one-sided, see *Switch to sync+lag6* below). The analysis above compared menus of lag sets for the selection to choose from. It did not compare them with a fixed lag set, the same in every month, where the CV chooses only the EOF and CCA modes. This comparison does, on the current setup (RONI alone, 349 cells, 22 variables, 16 regions with cropland weights, selection-honest nested CV).

**Why it matters.** When the lag set is chosen month by month, neighbouring months look back different distances: 186 of the 264 variable-months change lag set from the month before. An effect then drops to zero in any month whose model doesn't look back as far as the last month with a non-zero RONI. In the 1997–98 scenario, the temperature effect is +0.62 °C in May 1998, 0 in June and July, and +0.17 °C in August.

The last column counts, over the four scenario paths, the months with a temperature effect below 0.02 °C in the six months after the El Niño ends:

| Lag sets (variant) | Nested ρ | % significant | CRPSS | T effect ≈ 0 in the 6 months after El Niño (of 24) |
|---|---|---|---|---|
| fixed: sync (`lags_fixed0`) | 0.292 | 59.4 | 0.067 | 24 |
| fixed: sync+lag1 (`lags_fixed1`) | 0.345 | 68.2 | 0.088 | 20 |
| fixed: sync+lag3 (`lags_fixed3`) | 0.352 | 68.2 | 0.091 | 12 |
| fixed: sync+lag6 (`lags_fixed6`) | 0.349 | 69.3 | 0.092 | 1 |
| fixed: sync+lag3+lag6 (`lags_fixed36`) | 0.344 | 67.4 | 0.089 | 1 |
| menu: sync, sync+lag1 (`lags_menu_old`) | 0.342 | 67.9 | 0.086 | 20 |
| menu: sync, sync+lag6 (`lags_sync_or6`) | 0.351 | 68.8 | 0.092 | 2 |
| menu: sync, +lag1, +lag3, +lag6 (main) | 0.349 | 66.5 | 0.090 | 8 |
| the main menu, shared with neighbouring months (`lags_window`) | 0.350 | 67.2 | 0.090 | 6 |

- **Memory of earlier months matters.** Without it (sync only) the skill is 0.292; adding any lag raises it by 0.05–0.06.
- **Choosing the lag month by month adds nothing out of sample.** The best fixed lag set (sync+lag3, 0.352) is as good as any menu. The main menu's plain-CV ρ (0.373) is inflated by the choice itself.
- **Only the rules built on lag 6 keep the effect after the El Niño**, among those within 0.01 of the best skill. A scenario's RONI is zero once its El Niño months end, so a month whose model looks back k months sees only zeros from k months after the end. Six months reaches back to the winter ENSO peak, which spring and summer still respond to. With sync+lag6 the 1997–98 effect fades smoothly: +0.62, +0.43, +0.18 and +0.17 °C from May to August 1998. The one month below 0.02 °C, November 2002 in the unit path, is a small response rather than a missing one.
- **Fixed sync+lag6 against the main menu, by variable.** It raises the skill of T (0.263 → 0.274), TMAX (0.288 → 0.302), TMIN (0.215 → 0.233) and deep soil moisture (0.431 → 0.443), and lowers that of rainfall (0.361 → 0.344), PET (0.383 → 0.370) and evaporation (0.199 → 0.187).

**With RONI + DMI** (`roni_dmi_<rule>` variants and `roni_dmi`; `lag_rules.py --predictors roni dmi`, `outputs/shared/analysis/lag_rules/roni_dmi/summary.txt`), the result is the same:

| Lag sets (RONI + DMI) | Nested ρ | % significant | CRPSS | T effect ≈ 0 in the 6 months after El Niño (of 24) |
|---|---|---|---|---|
| fixed: sync | 0.290 | 58.9 | 0.069 | 24 |
| fixed: sync+lag1 | 0.335 | 65.0 | 0.086 | 20 |
| fixed: sync+lag3 | 0.348 | 67.1 | 0.092 | 12 |
| fixed: sync+lag6 | 0.357 | 70.5 | 0.093 | 1 |
| fixed: sync+lag3+lag6 | 0.346 | 65.4 | 0.088 | 1 |
| menu: sync, sync+lag1 | 0.332 | 65.2 | 0.086 | 20 |
| menu: sync, sync+lag6 | 0.356 | 70.3 | 0.093 | 2 |
| menu: sync, +lag1, +lag3, +lag6 (`roni_dmi`) | 0.351 | 68.2 | 0.090 | 5 |
| the menu, shared with neighbouring months | 0.357 | 69.1 | 0.093 | 2 |

- **Fixed sync+lag6 is tied for the best skill**, has the highest share of significant region-months, and leaves one month near zero.
- **The 1997–98 temperature effect fades** from +0.72 °C in May 1998 to +0.62, +0.42 and +0.29 °C in June, July and August.
- **The DMI adds a little with the fixed lag:** 0.357 against 0.349 with RONI alone.

**Switch to sync+lag6: before and after** (re-run of 27 November 2026). Skill over the 16 regions with cropland weights, selection-honest nested CV. "% significant" is now a one-sided test (Spearman ρ > 0, Benjamini–Hochberg at 10 % within each variable, `verify.py`): before, the test was two-sided, so a region-month whose hindcast was anti-correlated with the observations could count as significant. The "before" column is recomputed with the one-sided test, so the two columns compare like with like. The re-run also includes the monthly mean of hourly VPD (VPD changes for that reason, not because of the lags); without VPD the totals move by at most 0.002.

| | RONI before | RONI after | RONI + DMI before | RONI + DMI after |
|---|---|---|---|---|
| Nested ρ, mean of the 22 variables | 0.349 | 0.348 | 0.351 | 0.357 |
| % significant (one-sided) | 70.6 | 72.1 | 72.0 | 74.7 |
| T effect ≈ 0 in the 6 months after El Niño (of 24) | 8 | 1 | 5 | 1 |

The variables Stage 2 relies on most (nested ρ, and % of region-months significant):

| Variable | RONI before | RONI after | RONI + DMI before | RONI + DMI after |
|---|---|---|---|---|
| Rainfall (P) | 0.361 (79.7) | 0.344 (79.7) | 0.341 (77.6) | 0.348 (77.6) |
| Root-zone soil moisture, all months | 0.429 (82.8) | 0.426 (82.3) | 0.441 (84.9) | 0.442 (84.4) |
| Root-zone soil moisture, each region's driest month¹ | 0.599 (93.8) | 0.560 (87.5) | 0.618 (100) | 0.568 (87.5) |
| Root-zone soil moisture, March–May | 0.611 (93.8) | 0.576 (91.7) | 0.625 (100) | 0.588 (93.8) |
| Runoff (RO) | 0.434 (83.9) | 0.436 (88.0) | 0.456 (88.5) | 0.439 (87.5) |
| Longest dry spell (LDRY) | 0.332 (81.3) | 0.327 (83.3) | 0.311 (75.0) | 0.317 (78.1) |
| Extreme degree-days above 30 °C (EDD30) | 0.285 (65.6) | 0.275 (63.0) | 0.299 (69.8) | 0.312 (78.1) |

¹ The calendar month with the lowest 1991–2020 mean root-zone soil moisture in each region: April in 13 regions, May in Cagayan Valley, Eastern Visayas and Caraga (16 region-months, so one region is 6 percentage points).

With RONI alone, rainfall loses 0.017 and soil moisture in the dry season about 0.035; soil moisture over the year, runoff and the dry spell hold. With RONI + DMI, rainfall gains a little and runoff loses 0.017. For soil moisture the menu chose sync+lag3 in March and April (April is the driest month in most regions), which the fixed lag set gives up. In exchange, the scenario effects no longer drop to zero after an El Niño.

**What `*_fitted`, `*_cv` and `*_nested` are.** All three are the deterministic response $\widehat W(x_{obs}(Y); Y)$ to the observed indices of that month (RONI in the main run, RONI and DMI in the `roni_dmi` variant), with no residual, in physical units and averaged over the region. They differ in what the model saw:

| Column | Model | Use |
|---|---|---|
| `<v>_fitted` | fitted on all years (the model of the simulation) | in-sample: how past episodes look in the model; flatters the skill |
| `<v>_cv` | fitted without the year and the two years on each side; configuration (lag set, $M_y$, $M_c$) chosen once on all years | out of sample, except for the choice of configuration |
| `<v>_nested` | fitted without the 5-year July–June block of the month (e.g. Jul 1995–Jun 2000), and the configuration chosen again without it | fully out of sample: **use this one to validate past episodes** |

`<v>_cv` and `<v>_nested` are the predictions scored in `outputs/shared/skill/` (there as standardised anomalies, here in physical units). For SPEI3, `CWB3_cv` and `CWB3_nested` are the same predictions in mm.

**The DMI.** `analysis/dmi_analysis.py` asks what the DMI adds to the RONI: the nested skill of RONI + DMI against RONI alone with the same lag sets, by variable, quarter and region; the observed effect of a positive IOD holding the RONI fixed, by quarter; and the RONI–DMI correlation by season (`outputs/shared/analysis/dmi/`, with a `summary.txt` and `dmi_summary.png`). In short:

* adding the DMI improves no variable significantly out of sample, and rainfall is slightly worse with it; it hurts in July–September and helps a little, not significantly, in October–December and April–June;
* holding the RONI fixed, a positive IOD dries October–December (about −4.5 % of the national rainfall per standard deviation of the DMI, the same sign in all 16 regions), about a third to a quarter of the El Niño effect, and has no national effect from January to June;
* RONI and DMI correlate at about 0.4 in July–September and 0.45–0.6 in October–December, and hardly at all from January to June; since 1990 only 2019 has a positive IOD without an El Niño in October–December.

This is why RONI alone is the main specification, with the DMI kept in the `roni_dmi` variant.

**Other SST predictors.** `analysis/sst_predictors.py` asks whether more of the ocean than the RONI improves Stage 1, with the nested cross-validation and paired bootstrap of the DMI analysis (`outputs/shared/analysis/sst/`). Every predictor is built from ERSSTv5 anomalies minus the tropical-mean anomaly, like the RONI, so the warming trend cannot enter. Step 1 adds one index to the RONI at a time, then the first three together: the El Niño Modoki index (EMI), the Indian Ocean basin (IOB), the Philippine Sea (125–150°E, 5–20°N, the mean of the three months before the target month only, our choice of box) and the tropical North Atlantic (TNA). Step 2 replaces the indices with the leading EOFs of the tropical Indo-Pacific SST map (30°S–30°N, 40°E–80°W), recomputed in every fold, with the number of EOFs (2–15) chosen along with the lag set, My and Mc; a second run masks the waters around the Philippines (110–135°E, 0–25°N). In short:

* no index improves the hindcasts: over all variables the error changes by −1.6 % (TNA, significantly worse) to +0.3 % (Philippine Sea). Each index moves with the RONI (Philippine Sea −0.6 to −0.9 by season, EMI +0.3 to +0.7), which leaves it little to add;
* the SST field ranks the years better than the RONI alone (mean nested Spearman 0.366 → 0.400), most for temperature (0.26 → 0.35), soil moisture, runoff and SPEI-3, but its error is no smaller (+0.5 %, 90 % interval −2.9 to +3.4 %) and rainfall is worse (−3.8 %, significant). At these skill levels a gain of 0.03 in correlation is worth only a few per cent of the error;
* about 30 % of the field's gain in ranking needs the waters around the Philippines, where the SST partly responds to the local weather (0.390 with them masked);
* the few seasons that look better, such as January–March SPEI-3 with the Philippine Sea, are fewer than chance would give in 280 variable–season–predictor tests, and are mostly accumulated variables, whose accumulation period overlaps the months of the Philippine Sea index.

RONI alone stays the main specification. The field CCA is the linear benchmark that a model of SST patterns (a CNN, for example) would have to beat out of sample.

**Non-linear responses.** `analysis/nonlinear_test.py` asks whether the weather responds to ENSO non-linearly enough for a non-linear model to beat the linear EOF-CCA, with the same nested cross-validation and test (`outputs/shared/analysis/nonlinear/`). It compares four models with the RONI alone: separate El Niño and La Niña parts of the RONI (max and min of RONI and 0); RONI and RONI²; analogues, the mean weather of the k past years closest in RONI (no linearity at all); and analogues in the SST map, the k past years with the closest tropical Indo-Pacific SST map, the Philippine waters masked. In short:

* all four are worse than the linear RONI alone, significantly so over all variables: −1.9 % (El Niño and La Niña parts), −2.3 % (RONI²), −9.3 % (analogues in RONI) and −6.6 % (analogues in the SST map). The analogues in the SST map also rank the years worse than the linear SST field (mean nested Spearman 0.338 against 0.390);
* the observed response is somewhat asymmetric: in January–March a La Niña of one unit of RONI raises the national rainfall by about 47 % of the mean, an El Niño of one unit lowers it by about 28 % (p = 0.06 for equal slopes), with the same pattern in SPEI-3 and runoff. But the two slopes differ at p < 0.1 in only 15 % of 640 region–quarter–variable cases (10 % by chance), and estimating them separately costs more out of sample than it gains.

With 76 years, the extra freedom of a non-linear model costs more than any non-linearity returns. This is why the main specification stays linear, and why a CNN trained on the observations alone would not help.

## Labour: WBGT and productivity shocks (step 06)

These three steps implement the labour note. They reuse the cells, weights, EOF-CCA engine, path and historical blocks of steps 1–5, and they do not change any output of those steps.

```
hourly ERA5 ──► 06 hourly WBGT in working hours (sun, shade) ──► monthly P50, P90, daily max
                                   │                                      │
                                   │                              07 EOF-CCA on the predictors
                                   ▼                                      ▼
        08 shift the hours of each historical block ◄── shifts of P50 and P90 for the path
                                   ▼
        Hothaps capacity per hour ──► month ──► region ──► sector (employment) ──► quarterly shock
```

**Set-up.** The steps need two more packages and the hourly files:

```bash
brew install libomp                      # macOS only: pywbgt compiles C code that uses OpenMP
python -m pip install pywbgt pythermalcomfort openpyxl
```

Set `paths.era5_hourly_dir` in `config.yaml`. The files are one per month, `era5_YYYY_MM.nc`, with `t2m`, `d2m`, `sp`, `u10`, `v10` and `ssrd` (the January 1955 test file has all six). `fdir` and `strd`, listed in Table 3 of the note, are not needed: the Liljegren model estimates the direct share of the radiation itself.

**Running.**

```bash
python scripts/helpers/labour_wbgt_hourly.py        # about 3 s per month of data; can be stopped and resumed
python scripts/helpers/labour_fit_wbgt.py           # about 20 minutes with the nested cross-validation
python scripts/helpers/labour_shocks.py      # needs outputs/shared/path.csv (step 4); a few minutes
```

or all of it with `python scripts/06_labour.py --local` (from the local folder). Steps 6 and 7 are the hindcast side and need no forecast. Step 8 needs the path of step 4, and uses the blocks of step 5 when that has been run, so that each draw has the same historical weather in the three channels.

**In one go, from Azure.** `scripts/06_labour.py` runs the whole labour chain: it downloads every month that is not here from Azure and computes its hourly WBGT (`hourly_wbgt_edd.py --azure --only wbgt`), writes the monthly WBGT statistics and observed tables (`--tables`), fits them on RONI and on RONI + DMI (step 7, main run and `roni_dmi`), and computes the shocks of `outputs/shared/path.csv` with both models (step 8). It computes WBGT only: the hourly variables of Table 2 (EDD and the rest) are Stage 1 variables, computed by step 2 (`python scripts/run_all.py --from 2 --to 2 --azure`; see *Hourly data* above). It can be stopped and run again, and stops before the fit if months are missing.

```bash
python scripts/helpers/sync_era5_hourly.py set-token     # once: the Blob Container SAS URL, with read and list (r, l) permission
python scripts/06_labour.py --delete-raw        # everything; a raw file is removed once WBGT and step 2 have both used it
python scripts/06_labour.py --allow-incomplete  # the same with the months there are (30 years at least)
python scripts/06_labour.py --from shocks       # shocks and members only, e.g. after a new forecast path
```

Without `--delete-raw` the raw files stay in `data/shared/era5/hourly/` (about 26 MB a month). If the files are already on your computer, set `paths.era5_hourly_dir` to their folder: only the months that are not there are downloaded, into the same folder (then leave out `--delete-raw`, which would remove your copies).

### What each step does

**Step 6: WBGT.** WBGT is computed with the Liljegren model of [pywbgt](https://github.com/kwodzicki/pywbgt) at the 349 model cells:

* **sun** (outdoor work): with the solar radiation of ERA5;
* **shade** (indoor work without air conditioning): the same with solar radiation set to zero, which is the note's definition (Section 2).

The working window is 7:00 to 17:00 Philippine Time (`wbgt.working_hours`), split into the ten hourly intervals 7–8, …, 16–17. ERA5 radiation at a time stamp is the energy of the hour that ends there, so each interval uses the radiation of its end stamp, the mean of the two stamps around it for temperature, dewpoint, pressure and wind speed, and the sun's position at the middle of the interval. The 10 m wind is brought to 2 m by the package, with its default minimum of 2 knots.

The hourly values are kept in `outputs/shared/work/wbgt_hourly/` (about 0.3 GB for 1950–2025), because step 8 shifts them. Three monthly statistics are formed per cell and environment:

| Variable | Meaning |
|---|---|
| `WBGTSUN_P50`, `WBGTSHD_P50` | median of WBGT over the working hours of the month |
| `WBGTSUN_P90`, `WBGTSHD_P90` | 90th percentile over the working hours of the month |
| `WBGTSUN_DMAX`, `WBGTSHD_DMAX` | mean over the days of the daily maximum in working hours (Eq. 20 of the note) |

**Step 7: EOF-CCA.** The six statistics are fitted on the predictors of the run (RONI; RONI and DMI with `--variant roni_dmi`) exactly like the Stage 1 variables: one model per statistic and calendar month on the cells, with the same lag sets, numbers of modes and leave-5-years-out selection. They are fitted apart from the Stage 1 variables, so the agricultural and electricity outputs do not change.

**Step 8: shocks.** For every historical block and month of the path, each working hour of the block's month is shifted, the Hothaps function of [pythermalcomfort](https://pythermalcomfort.readthedocs.io) (`work_capacity_hothaps`, Eq. 1 of the note) is applied to every hour, and the capacities are averaged, in the order the note requires (function first, aggregation afterwards):

* **Shift.** For percentile $q \in \{50, 90\}$, $\Delta_q = \widehat W_q(x; t^*) - \widehat W_q(x_{obs}(Y_b); Y_b)$: the fitted effect of the block's own indices and trend is removed, and that of the scenario path $x^S$ (or of the neutral path $x = 0$) in today's climate is added. An hour at percentile $r$ of its cell and month moves by $\Delta_{50} + (\Delta_{90} - \Delta_{50})(r - 50)/40$, linear between and beyond the two percentiles (Section 11.1).
* **Capacity.** Mean over the working hours of the month with equal weights (Eq. 8), for heavy, moderate and light work, in the sun and in the shade.
* **Regions.** Cell capacities are averaged to the 17 regions with the population weights (area weights are a sensitivity case).
* **Sectors.** Regions are combined with each sector's regional employment (Eq. 19a; 2023, from the PSA Statistical Yearbook 2025, Table 11.8, `data/labour/2025_T11_8.xlsx`; the case `data_2021` of `shocks_quarterly.csv` uses 2021, as before December 2026). Agriculture and construction are outdoor and heavy; electricity and industry (mining, manufacturing, water) are indoor and moderate; each services group follows Table 2a (Eq. 17a). Construction, industry and services form the *other* sector with national employment shares (Eq. 18).
* **Quarters.** Monthly capacities are averaged over the complete quarters of the path, weighted by the days of each month, and the shock is 1 − scenario / neutral for each draw (Eqs. 3 and 19).

### The services assumptions (Table 2a)

`data/labour/services_assumptions.csv` holds, for each services group, the share of workers outdoors, the share of indoor workers with air conditioning, and the work intensity. **These are draft assumptions for review, not data.** They were drafted by `scripts/helpers/draft_services_table.py` from the occupation mix of each group and an assumed outdoor share per occupation, written at the top of that script (for example, drivers in transport 100 %, service and sales workers in trade 25 %). Information and communication, and finance and insurance, are air-conditioned, as in the note's central case. In administrative and support services, the air-conditioned share of indoor workers comes from industry employment in 2021: 0.77 with the contact centre and BPM workforce (CCAP, 1.1 million), 0.56 with contact centres alone (0.8 million) and 1 with the whole IT-BPM industry (IBPAP, 1.44 million). In trade it is 0, with 0.5 as the high value (shops in malls). The sources are given under Table 2a of the labour note. Edit the CSV directly, or change the assumptions in the script and re-run it. Step 8 reads only the CSV.

**Air conditioning calibrated to the Jobs and Skills Survey (Alper, 23 December 2026).** The 2025 Jobs and Skills Survey (JSS; PSA and ADB, a rider to the March 2025 Labor Force Survey) asked workers about the amenities of their workplace. Jandoc et al. (2026, UP School of Economics Discussion Paper 2026-02, Table 14) report that 35.7 % of non-platform workers have access to air conditioning at work. In the previous table only about 5 % of all workers were in air-conditioned workplaces, so the table understated air conditioning and overstated the losses of the other sector. I kept the groups with their own evidence (information and communication, finance, administrative and support services, and education at 0.009 from the 2023 ACT survey of public school teachers), and gave the indoor workers of the other services groups one share x that makes the air-conditioned workers 35.7 % of all employment: x = 0.91 for 2023. Access to air conditioning is more than working in it all day, so x is the high value (`aircon_high`), x/2 = 0.455 the central value and 0, the previous central value, the low value (`aircon_low`). Industry, electricity, agriculture and construction keep no air conditioning. The JSS tables are not published by industry; when they are, x should be set group by group. `scripts/helpers/calibrate_aircon_jss.py` writes the columns. With it, the shocks of the C3S forecast of December 2026 are: agriculture 3.32 % (90 % range 2.28 to 5.18; stress path 5.16), electricity 0.28 % (0.13 to 0.56; 0.56), other 0.77 % (0.50 to 1.28; 1.29); the analogues of 1997–98 and 2015–16 give 1.76 % and 1.02 % for the other sector (agriculture and electricity unchanged). The figures above for the November forecast use the earlier shares. In the same run I found that `labour_march_fix.py` started from a member file left over from an earlier run, so the range and the stress path did not follow a new forecast; `labour_members.py` now removes that file.

The occupation mix is for 2023 (`labour.occupation_year`). The PSA's industry × occupation table stops at 2021 (Statistical Yearbook 2022, Table 11.8, `data/labour/2022_T11_8.xlsx`), so the script rakes it (iterative proportional fitting) to the 2023 national employment by industry (Yearbook 2025, Table 11.8) and by occupation (Yearbook 2025, Table 11.9, `data/labour/2025_T11_9.xlsx`). Raking keeps each industry's occupation mix as close to 2021 as the 2023 totals allow. The 2019 table was not used: the share of managers falls steadily from 2017 to 2023 (11 % of employment in 2019, 7.5 % in 2021, 3.6 % in 2023), a change of coding that began before the pandemic, so 2019 is further from today's mix than 2021. The air-conditioned share of administrative and support services is computed in 2021, the year of the industry figures, and kept for 2023. `services_assumptions_2021.csv` is the table with the 2021 occupation mix, for the `data_2021` case:

```bash
python scripts/helpers/draft_services_table.py                                      # 2023 -> services_assumptions.csv
python scripts/helpers/draft_services_table.py --year 2021 --out services_assumptions_2021.csv
```

### Outputs in `outputs/labour/`

| File | Content |
|---|---|
| `observed_wbgt_monthly_17regions.csv` | step 6: the six WBGT statistics and the observed capacity (`CAP_<env>_<intensity>`) by region and month |
| `wbgt_skill_summary.csv`, `wbgt_skill_17regions.csv`, `wbgt_skill_cells.csv` | step 7: hindcast skill of the WBGT statistics (plain and nested cross-validation), with the same significance columns as Stage 1's `skill_summary.csv` |
| `wbgt_model_configs.csv` | step 7: lag set and numbers of modes of each model |
| `wbgt_hist_fitted_17regions.csv` | step 7: fitted next to observed for every month and region |
| `shocks_quarterly.csv` | **step 8, the deliverable**: shock by sector, quarter and case. `shock_mean` is the central estimate and `shock_q90` the 90th percentile of the weather draws (the delivery's stress path replaces it as the stress value; see *Delivery* below). Positive = loss, as DEFINE-PH expects (one minus the shock). The `use` column says which rows go to the model |
| `shocks_monthly.csv`, `shocks_by_draw_quarterly.csv` | the central case by month, and for every draw |
| `shocks_quarterly_boot.csv` (and `shocks_monthly_boot.csv`, `shocks_by_draw_quarterly_boot.csv`) | **the paired draws** (`labour_shocks.py --bootstrap`): the same tables with each draw's own replicate of the four WBGT models (sun and shade, P50 and P90), the replicate of its block year in `outputs/shared/bootstrap_replicates.csv`, as for electricity. Deliver `shock_mean` of `shocks_quarterly.csv` with the quantiles of `shocks_quarterly_boot.csv` |
| `capacity_regional_monthly.csv` | regional capacity by environment and intensity, neutral and scenario |
| `wbgt_shift_monthly.csv` | the shifts of the median and of the 90th percentile, scenario minus neutral, by region |
| `employment_shares.csv` | the employment figures and the shares ω used (central, 2023, and `data_2021`) |
| `shocks_by_draw_quarterly_members.csv.gz`, `shocks_quarterly_members.csv` | **the C3S members** (`scripts/helpers/labour_members.py`; forecast only): every member's path (100 members, 10 per system) with every paired draw, 7,300 draws by sector and quarter, and their mean and quantiles next to the median path's central estimate. The delivery takes the forecast's range and stress path from these draws |

**Delivery.** `scripts/09_deliver_labour_shocks.py` (step 09) writes the labour shocks for SOAS in the format of the agricultural delivery (`outputs/delivery/`: `labour_shocks_define_ph.csv`, `labour_shocks_episode_totals.csv` and `README_labour_shocks.md`): the sectors agriculture, electricity and other, on the paths and quarters of the agricultural delivery, RONI only, with `S` the central shock (`shock_mean`), `S_p05` and `S_p95` from the paired draws, `S_lower` (zero for agriculture, `S_p05` for electricity and other; see the bounds below), and `S_stress`, the stress path: the mean quarterly path of the draws whose total loss over the delivered quarters lies between the 92.5th and 97.5th percentiles of the totals (Alper, 4 Dec 2026; `labour.stress_path`). For the C3S forecast the range and the stress path come from the member draws (Alper, 8 Dec 2026): each of the 100 C3S members' paths with each of the 73 paired draws, so that they include the spread of the forecast as well as the weather and the model uncertainty; `S` stays the mean of the median path's weather draws. In the forecast, 2026Q2 and 2026Q3 are set to zero in every draw (`delivery.labour_zero` in `config.yaml`; Alper, 8 Dec 2026): the model's cooling of WBGT in the months of the onset gives a gain that the recent onsets and the observed July–September 2026 do not support (`analysis/onset_check.py`, `jas2026_check.py`, local), so the central shock, the range and the stress path leave these quarters out until it is tested whether the onset response has changed. `shocks_quarterly.csv` keeps the model's values. It reads the `_boot` draw-level files and the member draws, so run step 06 first: its shocks stage makes the paired draws and its members stage the member draws (about 3 minutes on 4 cores).

**Validation.** The out-of-sample skill of the WBGT models is in `wbgt_skill_summary.csv` and `wbgt_skill_17regions.csv` (above). The DMI test (keep the DMI only if it improves the out-of-sample predictions; Alper, 27 Nov 2026) was run with `analysis/labour_dmi_test.py` (local; `outputs/shared/analysis/dmi_labour/`): adding the DMI lowers the nested-CV mean squared error of no WBGT statistic in any quarter by a significant amount, so the WBGT models use RONI only. `analysis/wbgt_episodes.py` (local, like the next three) leaves each of the 12 El Niño episodes since 1950 (onset year and the next) out of the fit in turn and predicts its WBGT, for March–May after the onset and, for 1997–98, 2015–16 and 2023–24, for every quarter (`outputs/shared/analysis/wbgt_episodes/`). The model captures the average El Niño effect but not the WBGT of a particular episode, and it underpredicts the warming of the three strong episodes. `analysis/onset_check.py` checks the cooling of July–September in onset years (`outputs/shared/analysis/onset_check/`). `analysis/jas2026_check.py` compares the observed July–September 2026 (hourly WBGT of the ERA5/ERA5T files, after `labour_wbgt_hourly.py --months 2026-06 2026-10 --no-tables`) with the model, in °C and in shock units (`outputs/shared/analysis/jas2026/`): it was warmer than the model's neutral year, not cooler as on the forecast path. `analysis/march_response.py` checks the March response behind the smaller 2027Q1 loss of the strong C3S members (`outputs/shared/analysis/march_response/`): over all years the data give the same negative effect of the same-month RONI as the model (lag-6 RONI held fixed), but in the Marches after a strong El Niño the effect is flat, and the strong members' March RONI is beyond anything observed after a strong September.

**Scenarios.** `labour_shocks.py --variant scen_<name>` (or `06_labour.py --from shocks`, which includes the scenarios) computes the shocks of a scenario of the direct approach and writes them to `outputs/shared/scenarios/<name>/<model>/labour/`, next to its agriculture and electricity outputs.

**Cases** in `shocks_quarterly.csv`: `central`; `outdoor_low` and `outdoor_high` (outdoor share of trade and transport at half and at one and a half times the central value); `aircon_low` and `aircon_high` (the low and high air-conditioned shares of Table 2a, for administrative and support services and for trade); `aircon_all_indoor` and `aircon_none` (all, or none, of the indoor services work air-conditioned); `data_2021` (the 2021 employment weights and occupation mix in place of 2023, `labour.data_sensitivity` in `config.yaml`); `area_weights_in_regions`; and `national_area_average` (the area-weighted national mean of the cells in place of regions and regional employment, the note's sensitivity check).

### Where the labour steps differ from the note

* **Section 11.1, the El Niño effect.** The note estimates the effect on the median and the 90th percentile with a panel regression across regions. Here the two percentiles are predicted by the EOF-CCA, cell by cell, with the trend and the lags of Stage 1. The rest of Section 11.1 is unchanged. The comparison with the Stage 1 temperature response that the note asks for can be made with `T_coefficients_quarterly_17regions.csv`.
* **Weights within regions.** The note averages the cells of a region with area weights (Eq. 9). The population weights are used here, as agreed for labour, and the area weights are a sensitivity case.
* **Bounds.** The full shock is the upper bound on the extra labour cost: heat raises the labour input, and so the wage bill, of each sector (Eqs. D101, D162 and D218 of v5). The Hothaps functions do not allow for adaptation, such as moving work to cooler hours or taking longer breaks, which is one reason the full shock is an upper end. **Agriculture** goes to DEFINE-PH as a range with zero as the lower bound (labour note Section 9; agreed 1 Dec 2026): the lower bound assumes that the heat effect on farm work is already in the production shock; the upper bound adds the cost of working longer or hiring help. For **electricity and other**, the heat effect on workers enters DEFINE-PH only through this shock, so a zero lower bound would leave it out altogether: their lower end is the 5th percentile of the 90% range, `S_p05` (Alper, 8 Dec 2026). **Equation 13a** is not needed: SOAS apply the shock to productivity without heat stress, so it lowers productivity only in its own quarter (Eqs. D101, D162 and D218). `shocks_quarterly.csv` holds the shocks before that adjustment.
* **Working-time weights** τ are equal within the window, and every day of the month counts, including weekends.
* **Below the median**, the linear rule of Section 11.1 is applied as written, so the coolest hours shift less than the median hour and can shift the other way when the 90th percentile moves more than the median. These hours have a capacity close to one, so this has almost no effect on the shocks.

### Tests of the strong episodes, the March correction and the analogue stress paths (Alper, 23 December 2026)

*The numbers of this section are those of the linear trend. The section of 25 December 2026 below updates them for the global-temperature trend and the strong El Niños since 1950.*

The WBGT models capture the average El Niño but underpredict the three strong episodes (supplementary report, Section 3.6). Before changing anything, two explanations were tested on the nested cross-validation errors of the outdoor WBGT (median and 90th percentile, national, 2023 agricultural employment weights, 1950–2025, `wbgt_hist_fitted_17regions.csv`):

* **A change in the response after 2000**, as found for rice. The errors of neutral months show no drift over time, and the errors outside the episodes have no trend (−0.009 °C per decade, p = 0.73). Letting the RONI effects change after 2000 gives no significant change over all months. In April–June the lag-6 effect is larger after 2000 (+0.15 °C per unit, p = 0.049, median; +0.13, p = 0.014, 90th percentile), but the result depends on the cut year (0.11 to 0.18, p = 0.02 to 0.14 for 1990–2005) and on 2010 (p = 0.07 without it), and in January–March the same-month and lag-6 changes offset each other.
* **A response that grows faster than RONI.** The excess of RONI above 1 adds nothing to the fit; where it is significant it has the opposite sign (April–June lag 6: −0.30 °C per unit above 1, p = 0.04; October–December, few observations). A linear response at RONI near 3 is therefore more likely to overstate than to understate the effect.

Neither supports a change to the model, so the central shocks are kept. Two changes were made to the range and the stress scenarios instead.

**March correction** (`scripts/helpers/labour_march_fix.py`, between `labour_members.py` and step 09). In January–March 2027 the members differ only through the same-month RONI, and the model's cooler quarter at higher RONI is not supported after a strong El Niño (Section 3.7 of the report). Members whose mean RONI over January–March 2027 is above the median path's (2.47; 49 of 100 members) take the median path's 2027Q1 draw of the same block in place of their own. Members below it keep their own draws, since over all years the data give the model's negative effect. The central shocks do not change. The forecast's range and stress path become: agriculture 2.44 to 5.26 % (stress 5.31 %; before 2.42 to 5.18 %, stress 5.23 %), electricity 0.15 to 0.55 % (0.56 %), other 0.57 to 1.44 % (1.46 %). The model's draws are kept in `shocks_by_draw_quarterly_members_unadjusted.csv.gz`, and `march_fix_members.csv` lists each member's RONI and whether it was corrected.

**Central value.** The central shock stays the mean of the median path's draws: agriculture 3.47 %, electricity 0.29 %, other 0.87 % of a year's productivity. For comparison, the mean over all 7,300 member draws is 3.71 %, 0.33 % and 0.96 % (median 3.61 %, 0.31 %, 0.92 %), after the March correction.

**Analogue stress paths** (`scripts/helpers/labour_shocks_analog.py --analog-onset 1997|2015|2023`, then `scripts/helpers/labour_analog_delivery.py`). The observed WBGT of a strong episode is replayed on the forecast path in today's climate: in each path month the scenario's WBGT is the model's neutral year at t* plus the observed departure of the same calendar month of the episode from the model's neutral year of that year, cell by cell, for the median and the 90th percentile in the sun and in the shade; the onset year is aligned with 2026. The hours of the 73 blocks, the Hothaps functions and the weights are those of the forecast. An analogue carries all the weather of the episode's years, so only 2026Q4–2027Q4 are kept. With the same code and no analogue, the forecast's 3.47 % is reproduced. Total loss (% of a year's productivity), central value of the analogue:

| | Agriculture | Electricity | Other |
|---|---|---|---|
| Forecast, central | 3.47 | 0.29 | 0.87 |
| Forecast, stress path | 5.31 | 0.56 | 1.46 |
| Observed 1997–98 on the forecast path | 5.20 | 0.88 | 1.93 |
| Observed 2015–16 on the forecast path | 4.62 | 0.41 | 1.10 |
| Observed 2023–24 on the forecast path | 3.24 | 0.38 | 0.90 |

The forecast's stress path for agriculture is close to a repeat of 1997–98. For electricity and other, a repeat of 1997–98 is heavier than the stress path, mainly because of the heat of July–August 1998 (+1.2 °C outdoor median WBGT, national, against 1991–2010), after the El Niño had ended in the Pacific. The analogues are single realisations that include weather unrelated to El Niño and assume the episode's timing; they are stress scenarios, not forecasts. They are delivered in `outputs/delivery/labour_shocks_analog_define_ph.csv` and `labour_shocks_analog_episode_totals.csv`, in the format of the labour delivery. The 1997–98 analogue is proposed as the upper stress scenario and the 2015–16 analogue as a middle one.

### Trend: global mean temperature, and the strong El Niños since 1950 (Alper, 25 December 2026)

**Why.** With a linear trend in time, the nested errors of the temperature variables are U-shaped over 1950–2025 (curvature t = 4.9): Philippine temperatures followed the global warming curve, slow before the 1970s and fast after 2000, not a straight line. The linear trend therefore placed today's climate too low (2016–2025 mean error of T +0.23 °C) and the middle of the record too high. The linear trend could not show this in the earlier check of "no trend in the errors", since a straight line had already been taken out.

**What.** For the temperature variables (T, TMAX, TMIN, EDD, EDD30, EDD32, NHOT, NHOT30, NHOT32) and every WBGT variable, the trend term $\zeta(t - 2000)$ of the transform is replaced by $\zeta\,(g(t) - g(2000))$, where $g$ is the smoothed global mean surface temperature: NOAA NOAAGlobalTemp monthly land and ocean anomalies (base 1901–2000, NCEI Climate at a Glance), with the El Niño part taken out (0.072 °C per unit of RONI three months earlier, estimated on the residual from a smooth curve), smoothed by a local linear fit with a tricube kernel over 25 % of the record (about 19 years) and averaged by year (`scripts/helpers/gmst_trend.py`, `data/indices/gmst/gmst_trend.csv`; 1950 −0.04, 1980 0.17, 2000 0.50, 2010 0.69, 2020 1.01, 2026 1.24 °C). The El Niño part is removed so that an El Niño does not enter both the trend and the shock. Today's climate $t^*$ is the global temperature of 2026. Rainfall, soil moisture, runoff, evaporation, radiation, VPD and the indices built on them keep the linear trend: their trends are weak and not tied to the global temperature in the same way. Settings: `model.trend` in `config.yaml` (`covariate: gmst | linear`, the variables, with `*` wildcards, and the file); `covariate: linear` gives back the earlier models exactly.

**Updating the series.** The global temperature series is not refreshed by the monthly forecast run: it is fixed with the fitted models, so that the shocks of one year use one trend. At the yearly refit: (1) run `python scripts/helpers/gmst_trend.py` (it downloads the NOAA series, takes out the El Niño part and smooths it; without network it keeps the stored copy); (2) refit Stage 1 and the WBGT models (`scripts/03_fit_climate_model.py`, with `--variant roni_dmi`, and `scripts/06_labour.py --from fit --to fit`); (3) upload the new `work/` files to the Azure container, as in the one-off workflow `rebuild-gmst` of the tools repository; (4) commit `data/indices/gmst/`. The models of 25 December 2026 were fitted with the series in the repository on that day.

**Results** (nested cross-validation, the same folds; `trend-test` workflow of the tools repository):

| | Linear trend | Global-temperature trend |
|---|---|---|
| Nested ρ, T | 0.274 | 0.314 |
| Nested ρ, TMIN | 0.233 | 0.270 |
| Nested ρ, TMAX | 0.302 | 0.316 |
| Nested ρ, WBGT (mean of the six) | 0.131 | 0.139 |
| Mean error of T, 2016–2025 | +0.23 °C | +0.02 °C |
| Mean absolute error, WBGT, 12 El Niño onsets, March–May | 0.304 | 0.334 |

The global-temperature trend is better on every measure but the last, whose change comes from the neutral year of the episodes at the ends of the record (1957–58 and 2023–24), not from the predictions (which change by about 0.01 °C). Four versions of the series (windows of about 15, 19 and 35 years; without taking out the El Niño part) were all better than the linear trend on every skill measure and gave agriculture labour losses of 3.64 to 3.81 % for the forecast (main version 3.73 %, before the March correction and the delivery quarters); the main version is the 19-year window with the El Niño part taken out, chosen before the results were seen.

**Effect on the December 2026 delivery** (total loss, % of a year's productivity; the workbook of 24 December 2026 used the linear trend): agriculture 3.80 % (90 % range 2.54 to 5.72, stress path 5.77; before 3.32, 2.28 to 5.18, 5.16), electricity 0.38 % (0.18 to 0.69, 0.69; before 0.28), other 0.92 % (0.60 to 1.49, 1.49; before 0.77). Food: the direct shocks do not use Stage 1 and do not change; the two-stage timing paths become rice 8.3 % and corn 11.6 % (before 7.8 and 11.2), still inside the direct 90 % range.

**Strong El Niños since 1950.** The episode check (`analysis/wbgt_episodes.py`) now covers every El Niño with a monthly RONI peak of 2 or more since 1950: 1957–58 (2.10), 1965–66 (2.11), 1972–73 (2.02), 1982–83 (2.50), 1991–92 (2.26), 1997–98 (2.29) and 2015–16 (2.27). 2023–24 peaked at 1.55, a moderate El Niño by RONI, and is kept for comparison only. Outdoor WBGT, median hour, national (agricultural employment weights), mean of Q2 of the onset year to Q4 of the next, observed against the neutral year of the model estimated without the episode (`outputs/labour/strong_episodes_summary.csv`):

| | Observed | Predicted |
|---|---|---|
| Five strong El Niños since 1970 | 0.22 °C | 0.12 °C |
| All seven since 1950 | 0.07 °C | 0.11 °C |
| 1997–98, 2015–16, 2023–24 (the earlier set) | 0.16 °C | 0.10 °C |

Four of the five episodes since 1970 are hotter than predicted (1991–92, after the Pinatubo eruption, is the exception). 1957–58 and 1965–66 come before satellite data, when ERA5 rests on few observations over the Philippines; 1965–66 shows a national cooling of 0.6 °C. The model therefore still underpredicts the strong El Niños, by about half, which is why the analogue stress paths are kept.

**The two tests, again** (`outputs/labour/strong_episode_tests.csv`, the same regressions on the nested errors with both trends):

* *A change in the response after 2000:* unchanged. April–June, lag 6: +0.15 °C per unit, p = 0.035 (median), +0.13, p = 0.023 (90th percentile); January–March: the same-month and lag-6 changes offset each other (−0.43 and +0.49); all months: not significant. Errors outside the episodes have no trend (+0.005 °C per decade, p = 0.71).
* *A response that grows faster than RONI:* with the global-temperature trend, the same-month excess of RONI above 1 is significant in April–June (+0.28 °C per unit above 1, p = 0.03; 90th percentile +0.46, p = 0.001), but it rests on one year: without 1992 it is +0.13 (p = 0.84). There are 11 such months in eight years. The lag-6 excess stays negative in October–December. Neither supports a change to the model.

The March check (`analysis/march_response.py`) is unchanged in substance: the model gives −0.22 °C per unit of same-month RONI in March, the decay years +0.01 (90 % interval −0.55 to +0.58), so the March correction stays.

**Analogues with the global-temperature trend** (agriculture, electricity, other; % of a year's productivity; `outputs/labour/analog_totals_all.csv`):

| | Agriculture | Electricity | Other |
|---|---|---|---|
| Forecast, central (delivered) | 3.80 | 0.38 | 0.92 |
| 1972–73 | 6.92 | 0.91 | 1.69 |
| **1997–98 (upper stress scenario)** | **6.89** | **1.30** | **2.28** |
| **2015–16 (middle stress scenario)** | **4.57** | **0.42** | **0.99** |
| 1982–83 | 4.07 | 0.38 | 1.05 |
| 1991–92 | 1.26 | 0.08 | 0.30 |
| 1957–58 | 0.26 | 0.18 | 0.17 |
| 2023–24 | 0.17 | −0.09 | 0.01 |
| 1965–66 | −8.20 | −1.44 | −2.27 |

The 1997–98 analogue rises from 5.20 to 6.89 % and the 2023–24 one falls from 3.24 to 0.17 %: an analogue measures the episode's heat against the model's neutral year of that year, and the global-temperature trend puts that neutral year lower in the 1990s and higher in the 2020s than the straight line did. 2023–24, a moderate El Niño by RONI whose heat the new trend attributes mostly to warming, is no longer used as a stress scenario. 1972–73 and 1982–83 give almost the same losses as 1997–98 and 2015–16, which supports these two as the upper and middle stress scenarios; only these two are delivered (`labour_analog_delivery.py`). Agreed by Alper on 25 December 2026.
