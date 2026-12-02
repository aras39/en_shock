# v5 direct approach for pf: specification tests and validation (PROVISIONAL)

Built by `scripts/compare_direct_v5_rice.py --crop pf --set vrpf_national`. VR / PF, second round: smooth regional trends with one national effect (best in the first round), and with one choice changed (El Niño / La Niña split, season shift, lags 1-6, effects by island group or by region). `ic_minus_base` (relative to `base`) < 0 means a better fit after charging for extra parameters (BIC for log-LS, deviance + k ln n for Poisson). El Niño effect = production-weighted national total effect of a sustained +1 °C RONI (log points; the El Niño part when El Niño and La Niña are split; a negative La Niña coefficient on RONI- means La Niña raises production).

## Specification tests

| ecosystem | model | spec | k | ic_minus_base | theta_R | theta_D | El Nino effect | t | B_RN | t_RN | B_R_wet | t_R_wet |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pf | ols | base | 122 | 0.000 | 0.450 | 0.350 | -0.010 | -2.148 |  |  |  |  |
| pf | ols | spline_national | 124 | -130.001 | 0.050 | 0.050 | -0.012 | -1.349 |  |  |  |  |
| pf | ols | spline_national_split | 125 | -123.285 | 0.050 | 0.950 | -0.014 | -1.056 | -0.004 | -0.246 |  |  |
| pf | ols | spline_national_season | 126 | -141.338 | 0.900 | 0.950 | 0.006 | 0.686 |  |  | -0.045 | -2.090 |
| pf | ols | spline_national_lags_1_6 | 124 | -132.245 | 0.150 | 0.650 | -0.013 | -1.907 |  |  |  |  |
| pf | ols | spline_island | 128 | -104.572 | 0.050 | 0.050 | -0.004 | -1.068 |  |  |  |  |
| pf | ols | spline_region | 154 | 49.884 | 0.800 | 0.950 | -0.016 | -3.017 |  |  |  |  |
| pf | ppml | base | 122 | 0.000 | 0.700 | 0.950 | -0.015 | -3.657 |  |  |  |  |
| pf | ppml | spline_national | 124 | -121.805 | 0.600 | 0.950 | -0.013 | -3.302 |  |  |  |  |
| pf | ppml | spline_national_split | 125 | -115.086 | 0.550 | 0.950 | -0.008 | -1.191 | -0.018 | -1.555 |  |  |
| pf | ppml | spline_national_season | 126 | -113.636 | 0.200 | 0.650 | -0.010 | -1.133 |  |  | -0.011 | -1.986 |
| pf | ppml | spline_national_lags_1_6 | 124 | -121.858 | 0.700 | 0.950 | -0.013 | -3.305 |  |  |  |  |
| pf | ppml | spline_island | 128 | -96.958 | 0.650 | 0.950 | -0.014 | -3.682 |  |  |  |  |
| pf | ppml | spline_region | 154 | 60.739 | 0.700 | 0.950 | -0.014 | -3.577 |  |  |  |  |

## Leave-one-episode-out validation (Poisson)

Loss in % of the model's neutral path over the episode's quarters, all regions; obs = observed, pred = predicted by the model estimated without the episode.

| ecosystem | spec | obs 2015-16 | pred 2015-16 | obs 2023-24 | pred 2023-24 | mean abs error (pts) |
|---|---|---|---|---|---|---|
| pf | base | -0.3 | 2.1 | -0.4 | -1.5 | 1.8 |
| pf | spline_national | 0.1 | 1.5 | -2.1 | -0.8 | 1.3 |
| pf | spline_national_split | -0.2 | -0.5 | -2.5 | -1.2 | 0.8 |
| pf | spline_national_season | -0.2 | 1.8 | -1.9 | -0.0 | 1.9 |
| pf | spline_national_lags_1_6 | 0.1 | 1.6 | -1.6 | -0.1 | 1.5 |
| pf | spline_island | 0.1 | 1.6 | -2.0 | 0.4 | 1.9 |
| pf | spline_region | 0.3 | 1.5 | -2.1 | -0.9 | 1.3 |