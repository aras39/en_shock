# Fiji El Niño framework

Part of UNDRR's work on fiscal risk assessment through budget stress testing for Fiji. This folder holds the El Niño framework, kept apart from the Philippines work in this repository.

**Scope.** Agriculture first: sugar cane (and sugar), root crops (cassava, taro, sweet potato, yams) and kava. Other sectors (energy, possibly tourism) are to be chosen with the Government.

**Method.** The same as for the Philippines (ENSO methodology v5): the El Niño effect on production is estimated directly from the Relative Oceanic Niño Index (RONI), and through the weather (RONI to weather, then weather to production) for timing and checks. Shocks show the El Niño effect only, against a neutral path, and are driven by the C3S seasonal forecasts. In Fiji, El Niño mainly brings drought, above all in the dry season (May to October), when the cane crush also takes place.

**Where things are.**
- Code and small data: this branch (`fiji-elnino`), folder `fiji/`.
- Large data (ERA5, C3S): Azure Blob Storage, under `fiji/`. The workflow `fiji-azure-sync` copies `fiji/data` to Azure on each push.

See `data/sources.md` for the data and their status.

## First results: sugar cane (26 December 2026)

Script: `scripts/sugar_cane_direct_model.py`; results in `results/`.

**Model.** Annual direct model, crop years 1962-2024 (cane crushed: Fiji Sugar Corporation (FSC) mill records for the crushing seasons 1997-2023, FAOSTAT for the other years; see the FSC check below): log cane crushed on a smooth trend (natural spline, 5 degrees of freedom), the El Nino index averaged from June of the previous year to April (positive part only, so only El Nino counts) and a dummy for severe cyclones (96 kt or more within 200 km of Fiji, IBTrACS). The window is the growing season before the June to December crush: El Nino brings a dry season in the onset year and a weak wet season after it, which cuts the next crush (1998 after 1997). This window gives the lowest leave-one-out error among the six tried, with both data versions (22.2 against 27.2 without the index, in units of 1e-3; next best June to December of the previous year, 22.6; `results/sugar_cane_windows.csv`); the crush of the onset year itself (June to November RONI) shows no effect.

**Estimate** (`scripts/sugar_cane_model_stats.py`, `results/sugar_cane_model_stats.csv`). -0.147 per unit of the index (standard error 0.036; 99.95% of 2,000 block-bootstrap draws below zero). Stable across trend choices (spline with 3 to 7 degrees of freedom: -0.132 to -0.147) and halves of the sample (1962-1993: -0.122; 1994-2024: -0.186). Severe cyclones: -0.086 (t = -1.7). With FAOSTAT data only, the estimate was -0.136 (standard error 0.035).

**Validation** (each El Nino crop year left out with its neighbours, `results/sugar_cane_episode_validation.csv`): on average the model matches the El Nino part of the observed loss (strong episodes, window 1.4 or more: -20.2% predicted against -22.9% observed; weaker ones -10.9% against -9.3%), but it understates the two worst years (1983: -19% against -33%; 1998: -18% against -43%). A quadratic form fits slightly better out of sample (leave-one-out error 21.0 against 22.2, in units of 1e-3; with FAOSTAT only, 19.3 against 20.6) and is reported as an alternative.

**Shocks on the C3S December 2026 path** (% of the crop year's cane crush against the same year without El Nino): crop year 2026 none (the window June 2025 to April 2026 had no El Nino); 2027 -23.2% (90% range -10.2 to -34.4, stress path -34.4); quadratic form -29.7% (range -13.9 to -44.2); 2028 -1.2%. The C3S path is corrected for its amplitude (see below): the 2027 window is 1.80 (2.03 before the correction), slightly above the highest in the data (1.76 in 1998), so the model extrapolates a little. With FAOSTAT data only, 2027 is -21.7% (range -9.6 to -31.5, stress -31.7; quadratic -28.0%); `results/*_faostat_only.csv`, from `--faostat-only`. Before the correction: -25.8% (range -11.2 to -38.0, stress -38.1; quadratic -36.2%).

**Correction of the forecast amplitude (27 December 2026).** In the C3S hindcasts of 1993-2016 (ten systems, 288 starts), the multi-system median overstates a strong El Nino forecast near its peak. With S_m = sum over the six forecast months of max(RONI_m,t, 0) and H the hindcast starts within one month of the issue month whose median strength is 3 or more, k = sum_H S_obs / sum_H S_med, and every member, the median and the 10th and 90th percentile paths take RONI' = k RONI in the forecast months where RONI > 0 (applied when the forecast's median strength is 3 or more and H has at least ten starts). For December 2026, k = 0.78 (90% interval 0.70 to 0.85; observed below the median in 17 of 20 starts). `data/enso/c3s_roni_path_2026-12.csv` is the corrected path (from the monthly Philippines run, `amplitude_correction.py`); `c3s_roni_path_2026-12_uncorrected.csv` keeps the raw one.

**Root crops** (cassava, taro, all roots and tubers): no El Nino effect is found with any window (leave-one-out error no better than without the index); about a fifth of their FAOSTAT years are FAO estimates. **Kava**: no annual series; to be requested from the Ministry of Agriculture.


## Check with the Fiji Sugar Corporation reports (27 December 2026)

Script: `scripts/fsc_check.py`; data `data/fsc/fsc_national_1997_2023.csv` (the 10-year statistical review tables of the FSC annual reports tabled in Parliament, 2007-2024; links in `data/fsc/fsc_annual_report_urls.txt`); results `results/fsc_check_coefficients.csv`.

FSC cane crushed matches FAOSTAT in most years (median ratio 1.00), but differs by 5-10% in 1997-2003 and 2009; in 1998 FSC has 2.10 Mt against 2.26 Mt in FAOSTAT. On 1997-2023 alone (same window and cyclone dummy; centred spline, 4 degrees of freedom, as the sample is short), El Nino lowers cane crushed by 0.191 per unit of the index (t = -3.6; FAOSTAT, same years: -0.163), mainly through cane per hectare (-0.124, t = -3.2); active growers fall slightly (-0.016, t = -2.7); sugar content (POCS) and crushing time show no significant effect. The 1998 crush was 37% below the no-El-Nino path in FSC data (32% in FAOSTAT). The sample has five El Nino crop years (1998, 2003, 2005, 2010, 2016), and 2016 also had Cyclone Winston.

Decision (27 December 2026): the direct model uses FSC figures for 1997-2023 and FAOSTAT for the other years.

## Weather check of 2026 (26 December 2026)

Script: `scripts/sugar_cane_weather_check.py`; results `results/sugar_cane_weather_check.csv` and `results/sugar_cane_weather_model.csv`. Weather: ERA5 monthly over the cane belt (west Viti Levu 63%, Labasa 37%), workflow `fiji-era5`.

The 2026 crush (1.127 Mt, Fiji Sugar Corporation) was well below expectations. Its growing season was wet (November 2025 to June 2026; root-zone soil water +1.8 points in November to April); the dry spell came in July to November 2026, during the harvest (rain -48%, soil water -4.4 points), after the El Nino onset. The weather model puts the effect of all 2026 weather on the crush at about zero, and its El Nino part at +4.0% (the growing season had no El Nino). In 1979-2024 El Nino dries the wet-season soil strongly (-1.4 points per unit of the index, t = -8.5) but not the harvest season (t = 0.0). If the whole harvest-season dry spell were taken as El Nino, the effect would be -9.2%, an upper bound; the shortfall against the no-El-Nino path is about -26% to -33% (depending on the trend period), the rest being late mill starts (63 days), the Rarawai mill closure, lower cane quality and labour shortages, as reported. Decision (26 December 2026): no central El Nino shock for 2026; -9.2% noted as an upper bound. The dry spell of mid-2026 enters the 2027 crop, which the direct model puts at -23.2%.

## Documents (26 December 2026)

- Methodology note with Annexes A-D (data sources, severe cyclones, equations and coefficients, code): "Fiji El Nino framework: agriculture methodology".
- Supplementary report (window choice, robustness, out-of-sample check by crop year, onset-year test, weather check and the 2026 crush, root crops): "Fiji El Nino framework: agriculture supplementary report".

Both are kept as Claude Docs; Word copies are in `docs/` (updated 27 December 2026, FSC data). Every number in them comes from the scripts and results in this folder. The workflow fiji-azure-sync copies README, data, results and docs to Azure (folder fiji/) on each push.

## Two-stage model with the global-temperature trend (26 December 2026)

Stage B of the weather check now includes the global-temperature trend, zeta (g(t) - g(2000)), with g the smoothed global mean surface temperature with its El Nino part removed (`data/enso/gmst_trend.csv`). El Nino lowers wet-season root-zone soil water by 1.36 points per unit of the index (t = -8.3; -1.42 without the trend). Two-stage El Nino paths on the corrected C3S December 2026 forecast (`results/sugar_cane_two_stage_paths_C3S_2026-12.csv`): 2026 +4.0%, 2027 -9.1% (90% range -16.7% to -2.6%; -10.9% before the correction), 2028 -0.1%. The two-stage path is a sensitivity path; it would replace the upper end of the shock only if its loss were above the direct model's 90% range, which it is not, so the direct shocks stand.
