# El Niño shocks for a macro-financial model of the Philippines

![Python](https://img.shields.io/badge/python-3.12-blue)

This repository estimates the effects of El Niño on the Philippine economy and turns them into
quarterly shocks for the DEFINE-PH macro-financial model. It was developed for the UNDRR Regional
Office for Asia and the Pacific.

The shocks come through three channels:

| Channel | Shock delivered to DEFINE-PH | Status |
|---|---|---|
| Agriculture | Share of planned food production lost, by quarter, for each food type | **Complete** |
| Labour productivity | Productivity loss from heat stress, by quarter and sector | In progress |
| Electricity | Rise in the marginal generation (spot) price, by quarter | In progress (price equation estimated) |

The driver is the relative Oceanic Niño Index (RONI, NOAA). The Indian Ocean Dipole (DMI) is kept
as a variant and for stress scenarios.

## Agriculture: what is delivered

The shocks are in `outputs/delivery/`:

- `food_shocks_define_ph.csv`: the quarterly shocks, one row per food type, path and quarter.
  The input to DEFINE-PH is the column `S_D` (the share of production lost, scaled to the model's
  quarters), with its 90% range in `S_D_p05` and `S_D_p95`.
- `food_shocks_episode_totals.csv`: the total loss over each path, as a share of one year's
  production.
- `README_food_shocks.md`: what each column and series means. **Read this first.**
- `comparison/`: the two-stage estimates next to the direct ones. These are for comparison only and
  are not an input to DEFINE-PH.

**Food types**: rice (irrigated and rainfed palay), corn (white and yellow), vegetables (a calorie
index of vegetables, root crops and pulses), fruits (a calorie index of banana, pineapple, mango and
calamansi), and other food, which has no El Niño shock.

**Paths**: the El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed under today's conditions;
the C3S forecast of November 2026 for the current episode; and a unit path (RONI +1 for four
quarters). Each shock runs over the path and the four quarters after it.

**Series**: the main shocks are net effects, for runs with DEFINE-PH's supply response switched off.
For runs with the supply response on there is a gross corn series (`corn_gross_timing_adjusted`).
The rice shock also has an upper bound (`rice_sensitivity_no_luzon2015`).

The full report is `outputs/writeup/agriculture_results.docx`. It covers the data, the
specification tests, the validation on past episodes, the effects, the shocks, the role of the DMI
and the two-stage check.

## Method in brief (agriculture)

- **Outcome**: quarterly production, not yield, by region. PSA provincial data are rebuilt on 16
  regions with fixed boundaries (the structure before the Negros Island Region).
- **Direct approach** (the delivered shocks): a Poisson regression of production on lagged RONI,
  with separate El Niño and La Niña effects, a constrained lag profile, region-specific seasonal
  effects, smooth regional trends, and controls for typhoons, floods, earthquakes and eruptions.
  For rice, the El Niño effect is allowed to change from 2000, and the shocks use today's effect.
  Vegetables and fruits (data from 2010) use one RONI effect and one national effect.
- **Shock**: the share of production lost against a neutral path (RONI = 0), with the hazard
  controls set to "no event" in both runs, so that the shock can be combined with catastrophe (CAT)
  damage without double counting.
- **Uncertainty**: a block bootstrap over years (200 draws) that re-estimates the timing of the
  effect in each draw.
- **Two-stage check**: stage 1 predicts regional ERA5 weather from RONI; stage 2 relates production
  to the weather in each crop's growing window (gradient boosting, compared out of sample with a
  regression). The two are chained over 73 simulated weather draws. The two-stage totals lie inside
  the direct 90% range on every path, so the direct shocks are delivered.
- **Validation**: each strong episode is left out in turn and predicted by the model estimated
  without it. Standard errors are Driscoll–Kraay, since the climate index is common to all regions.

## Repository layout

```
data/            raw inputs, one folder per source (read-only)
data/processed/  derived panels and controls, rebuilt by the scripts
src/             shared code: climate indices and ERA5 (climate/), crop data and regions
                 (agriculture/), hazard controls (hazards/), estimation (estimation/),
                 electricity (electricity/)
scripts/         one script per step (build, estimate, check, deliver)
outputs/tables/  result tables
outputs/figures/ figures
outputs/delivery/ the shocks for DEFINE-PH
outputs/writeup/ the agriculture report
notebooks/       exploration
```

## Setup

Python 3.12 with: `pandas`, `numpy`, `scipy`, `statsmodels`, `patsy`, `scikit-learn`,
`matplotlib`, `xarray`, `netCDF4`, `geopandas`, `shapely`, `rasterio`, `python-docx`, `holidays`
and, for the ERA5 downloads, `cdsapi` (with a Copernicus CDS key in `~/.cdsapirc`).

```bash
git clone https://github.com/vantran1/en_shock.git
cd en_shock
cp config/paths.example.toml config/paths.toml   # then set era5_monthly_dir
```

The gridded ERA5 files are not in the repository. Their folder is set in `config/paths.toml`, and
scripts that read ERA5 also take `--era5-dir`.

## Reproducing the agriculture results

Every result can be rebuilt from `data/` by running the scripts in this order (from the repository
root):

```bash
# 1. inputs and controls
python scripts/make_regions.py                # 16-region boundaries (downloads geoBoundaries)
python scripts/download_hazards.py            # IBTrACS tracks and ADM2 boundaries
python scripts/01_download_era5.py            # ERA5 monthly (needs a CDS key)
python scripts/build_rice_panel.py
python scripts/build_crop_panel.py
python scripts/build_weather_monthly.py
python scripts/build_typhoon_exposure.py
python scripts/build_flood_exposure.py        # needs the EM-DAT extract (not redistributed)
python scripts/build_geophysical_controls.py
python scripts/report_panel.py                # checks the panels against the PSA national totals

# 2. direct approach, for each crop: rice, corn, vr (vegetables), pf (fruits)
python scripts/estimate_direct.py --crop rice
python scripts/shocks_direct.py --crop rice
python scripts/shocks_direct.py --crop rice --drop luzon2015   # rice upper bound
python scripts/validate_strict.py --crop rice

# 3. shocks for DEFINE-PH
python scripts/deliver_food_shocks.py

# 4. two-stage check (needs the stage 1 outputs, see below)
python scripts/build_rice_calendar.py
python scripts/build_corn_calendar.py
python scripts/build_stage2_features.py
python scripts/estimate_stage2.py
python scripts/select_stage2.py              # add --vrpf for vegetables and fruits
python scripts/chain_two_stage.py
python scripts/validate_two_stage.py

# 5. report
python scripts/build_writeup.py
```

Add `--with-dmi` to `estimate_direct.py` and `shocks_direct.py` for the variant with the DMI. The
other `check_*`, `test_*` and `compare_*` scripts are the sensitivity checks reported in the write-up.

The bootstrap and the stage 2 cross-validation take several hours; they run in parallel.

Stage 1 (RONI to regional weather) is developed on the branch `dev_Van`. The two-stage scripts read
its outputs from `data/reference/van/<commit>/`, which is not committed because of its size.

## Data sources

| Data | Source |
|---|---|
| Palay and corn production and area, by province and quarter, 1987– | PSA OpenSTAT, tables 2E4EVCP0 and 2E4EAHC0 |
| Vegetables, root crops and fruit crops, by province and quarter, 2010– | PSA OpenSTAT |
| Calorie factors | FNRI Philippine Food Composition Tables, compiled by UNDRR ROAP |
| RONI, ONI | NOAA Climate Prediction Center (ERSST; OISST for robustness) |
| DMI | NOAA Physical Sciences Laboratory (HadISST) |
| Weather | ECMWF ERA5 single levels, 0.25°, 1950– (Copernicus CDS) |
| Typhoon tracks | IBTrACS v04r01, NOAA NCEI |
| Floods | EM-DAT, CRED / UCLouvain (not redistributed) |
| Earthquakes | USGS ComCat, M ≥ 6.5 |
| Eruptions | Smithsonian Global Volcanism Program |
| Rice and corn calendars | RiceAtlas (Laborte et al. 2017); GGCMI Phase 3 (Jägermeyr et al. 2021) |
| Boundaries | geoBoundaries (Runfola et al. 2020) |
| 1997–98 check | FAOSTAT |
| Electricity inputs | DOE Power Statistics, World Bank Pink Sheet, WESM price caps (see `data/electricity/README.md`) |

## Attribution and licences

- ERA5 (CC-BY 4.0): contains modified Copernicus Climate Change Service information [2026].
  Neither the European Commission nor ECMWF is responsible for any use of this information.
- Boundaries: geoBoundaries (Runfola et al. 2020), CC BY 3.0 IGO.
- Typhoon tracks: IBTrACS v04r01 (Knapp et al. 2010; Gahtan et al. 2024), NOAA NCEI.
- Floods: EM-DAT, CRED / UCLouvain, www.emdat.be. The event extracts are not redistributed.
- Earthquakes: U.S. Geological Survey, ANSS Comprehensive Earthquake Catalog (ComCat).
- Volcanoes: Global Volcanism Program, 2026. Volcanoes of the World (v. 5.4.0). Smithsonian
  Institution. https://doi.org/10.5479/si.GVP.VOTW5-2026.5.4
- Rice calendar: Laborte, A. G. et al. (2017), RiceAtlas, Harvard Dataverse.
- Maize calendar: Jägermeyr, J. et al. (2021), GGCMI Phase 3 crop calendar, Zenodo.
- Calorie factors: FNRI Philippine Food Composition Tables and Food Exchange List.
