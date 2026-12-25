# Validation of the two-stage chain on past episodes (PROVISIONAL)

Each episode left out of Stage 2 (with the 4 quarters after it); Stage 1 weather from Van's nested hindcast (out of sample, from RONI alone). Loss over the episode window, % of production at average weather. Direct: strict validation of the direct approach (recommended, no DMI; its own reference is RONI = 0). See scripts/validate_two_stage.py.

| series | episode | observed_loss_pct | stage2_obs_weather_pct | chain_pct | chain_error_pts | direct_observed_pct | direct_predicted_pct | direct_error_pts |
|---|---|---|---|---|---|---|---|---|
| palay | 1991-92 | 6.2 | 6.8 | 6.9 | 0.7 | nan | nan | nan |
| palay | 1997-98 | 14.0 | 16.1 | 9.0 | -4.9 | nan | nan | nan |
| palay | 2015-16 | 4.6 | 3.7 | 1.6 | -3.0 | nan | nan | nan |
| palay | 2023-24 | 3.8 | 4.9 | 1.6 | -2.2 | nan | nan | nan |
| irrigated | 1991-92 | 5.2 | 4.7 | 5.5 | 0.3 | nan | nan | nan |
| irrigated | 1997-98 | 11.1 | 13.8 | 9.5 | -1.6 | 13.8 | 11.1 | -2.7 |
| irrigated | 2015-16 | 2.9 | 2.7 | 0.8 | -2.1 | 2.0 | 3.5 | 1.6 |
| irrigated | 2023-24 | 3.8 | 4.4 | 0.9 | -2.9 | 0.9 | 0.6 | -0.3 |
| rainfed | 1991-92 | 8.7 | 12.0 | 10.2 | 1.5 | nan | nan | nan |
| rainfed | 1997-98 | 22.3 | 22.6 | 7.8 | -14.5 | 27.8 | 11.1 | -16.7 |
| rainfed | 2015-16 | 9.8 | 6.7 | 3.8 | -6.0 | 8.0 | 8.4 | 0.3 |
| rainfed | 2023-24 | 3.9 | 6.5 | 3.7 | -0.1 | 0.2 | 3.6 | 3.4 |
| corn | 1991-92 | -6.8 | 13.2 | 3.9 | 10.6 | nan | nan | nan |
| corn | 1997-98 | 4.4 | 7.2 | 0.3 | -4.1 | 4.7 | -4.8 | -9.5 |
| corn | 2015-16 | 10.3 | 8.1 | 5.8 | -4.5 | 11.9 | 13.6 | 1.7 |
| corn | 2023-24 | 7.7 | 8.6 | 4.3 | -3.4 | -0.3 | 1.9 | 2.2 |

## Mean absolute error over 1997-98, 2015-16 and 2023-24 (points; last column: the chain with 1991-92 too)

| series | chain_error_pts | direct_error_pts | chain_error_pts_with_1991_92 |
|---|---|---|---|
| corn | 4.0 | 4.5 | 5.7 |
| irrigated | 2.2 | 1.5 | 1.7 |
| palay | 3.4 | nan | 2.7 |
| rainfed | 6.9 | 6.8 | 5.5 |
