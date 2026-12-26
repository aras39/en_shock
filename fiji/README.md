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

**Model.** Annual direct model, crop years 1962-2024 (FAOSTAT cane, all official figures): log cane crushed on a smooth trend (natural spline, 5 degrees of freedom), the El Nino index averaged from June of the previous year to April (positive part only, so only El Nino counts) and a dummy for severe cyclones (96 kt or more within 200 km of Fiji, IBTrACS). The window is the growing season before the June to December crush: El Nino brings a dry season in the onset year and a weak wet season after it, which cuts the next crush (1998 after 1997). This window gave the lowest leave-one-out error among the six tried; the crush of the onset year itself (June to November RONI) shows no effect.

**Estimate.** -0.136 per unit of the index (standard error 0.035; 99.9% of 2,000 block-bootstrap draws below zero). Stable across trend choices (-0.120 to -0.136) and halves of the sample (1962-1993: -0.122; 1994-2024: -0.161). Severe cyclones: -0.085 (t = -1.8).

**Validation** (each El Nino crop year left out with its neighbours, `results/sugar_cane_episode_validation.csv`): on average the model matches the El Nino part of the observed loss (strong episodes: -18.8% predicted against -21.8% observed; weaker ones -10.1% against -8.4%), but it understates the two worst years (1983: -17% against -33%; 1998: -17% against -38%). A quadratic form fits slightly better out of sample (leave-one-out error 19.3 against 20.6, in units of 1e-3) and is reported as an alternative.

**Shocks on the C3S December 2026 path** (% of the crop year's cane crush against the same year without El Nino): crop year 2026 none (the window June 2025 to April 2026 had no El Nino); 2027 -24.1% (90% range -10.7 to -35.0, stress path -35.2); quadratic form -34.2% (range -16.1 to -50.3); 2028 -1.5%. The window for 2027 (2.03) is above the highest in the data (1.76 in 1998), so the model extrapolates.

**Root crops** (cassava, taro, all roots and tubers): no El Nino effect is found with any window (leave-one-out error no better than without the index); about a fifth of their FAOSTAT years are FAO estimates. **Kava**: no annual series; to be requested from the Ministry of Agriculture.

## Weather check of 2026 (26 December 2026)

Script: `scripts/sugar_cane_weather_check.py`; results `results/sugar_cane_weather_check.csv` and `results/sugar_cane_weather_model.csv`. Weather: ERA5 monthly over the cane belt (west Viti Levu 63%, Labasa 37%), workflow `fiji-era5`.

The 2026 crush (1.127 Mt, Fiji Sugar Corporation) was well below expectations. Its growing season was wet (November 2025 to June 2026; root-zone soil water +1.8 points in November to April); the dry spell came in July to November 2026, during the harvest (rain -48%, soil water -4.4 points), after the El Nino onset. The weather model puts the effect of all 2026 weather on the crush at about zero, and its El Nino part at +3.6% (the growing season had no El Nino). In 1979-2024 El Nino dries the wet-season soil strongly (-1.4 points per unit of the index, t = -8.5) but not the harvest season (t = 0.0). If the whole harvest-season dry spell were taken as El Nino, the effect would be -7.4%, an upper bound; the shortfall against the no-El-Nino path is about -26% to -34% (depending on the trend period), the rest being late mill starts (63 days), the Rarawai mill closure, lower cane quality and labour shortages, as reported. Decision (26 December 2026): no central El Nino shock for 2026; -7.4% noted as an upper bound. The dry spell of mid-2026 enters the 2027 crop, which the direct model puts at -24.1%.

## Documents (26 December 2026)

- Methodology note with Annexes A-D (data sources, severe cyclones, equations and coefficients, code): "Fiji El Nino framework: agriculture methodology".
- Supplementary report (window choice, robustness, out-of-sample check by crop year, onset-year test, weather check and the 2026 crush, root crops): "Fiji El Nino framework: agriculture supplementary report".

Both are kept as Claude Docs (exportable to Word or PDF); every number in them comes from the scripts and results in this folder.

## Two-stage model with the global-temperature trend (26 December 2026)

Stage B of the weather check now includes the global-temperature trend, zeta (g(t) - g(2000)), with g the smoothed global mean surface temperature with its El Nino part removed (`data/enso/gmst_trend.csv`). El Nino lowers wet-season root-zone soil water by 1.36 points per unit of the index (t = -8.3; -1.42 without the trend). Two-stage El Nino paths on the C3S December 2026 forecast (`results/sugar_cane_two_stage_paths_C3S_2026-12.csv`): 2026 +3.7%, 2027 -10.4% (90% range -18.6% to -3.7%), 2028 -0.1%. The two-stage path is a sensitivity path; it would replace the upper end of the shock only if its loss were above the direct model's 90% range, which it is not, so the direct shocks stand.
