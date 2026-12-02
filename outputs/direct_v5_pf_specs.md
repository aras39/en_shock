# v5 direct approach for pf: specification tests and validation (PROVISIONAL)

Built by `scripts/compare_direct_v5_rice.py --crop pf --set one_change`. Each variant changes one choice of the base specification (v5 Eq. 4). `ic_minus_base` (relative to `base`) < 0 means a better fit after charging for extra parameters (BIC for log-LS, deviance + k ln n for Poisson). El Niño effect = production-weighted national total effect of a sustained +1 °C RONI (log points; the El Niño part when El Niño and La Niña are split; a negative La Niña coefficient on RONI- means La Niña raises production).

## Specification tests

| ecosystem | model | spec | k | ic_minus_base | theta_R | theta_D | El Nino effect | t | B_RN | t_RN | B_R_wet | t_R_wet |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pf | ols | base | 122 | 0.000 | 0.450 | 0.350 | -0.010 | -2.148 |  |  |  |  |
| pf | ols | split | 138 | 96.466 | 0.400 | 0.350 | -0.013 | -1.402 | -0.007 | -0.646 |  |  |
| pf | ols | season | 124 | -1.964 | 0.800 | 0.950 | 0.002 | 0.253 |  |  | -0.034 | -2.176 |
| pf | ols | trend_rq | 170 | -183.696 | 0.850 | 0.950 | -0.012 | -2.775 |  |  |  |  |
| pf | ols | trend_spline | 154 | 49.884 | 0.800 | 0.950 | -0.016 | -3.017 |  |  |  |  |
| pf | ols | lags_0_4 | 122 | -2.491 | 0.950 | 0.900 | -0.006 | -1.205 |  |  |  |  |
| pf | ols | lags_1_6 | 122 | -11.535 | 0.200 | 0.100 | -0.007 | -1.250 |  |  |  |  |
| pf | ols | pool_island | 96 | -157.952 | 0.550 | 0.450 | 0.003 | 0.388 |  |  |  |  |
| pf | ols | pool_national | 92 | -179.526 | 0.050 | 0.400 | -0.005 | -0.731 |  |  |  |  |
| pf | ppml | base | 122 | 0.000 | 0.700 | 0.950 | -0.015 | -3.657 |  |  |  |  |
| pf | ppml | split | 138 | 81.833 | 0.600 | 0.950 | -0.014 | -1.938 | -0.018 | -1.480 |  |  |
| pf | ppml | season | 124 | 10.392 | 0.700 | 0.950 | -0.013 | -3.395 |  |  | -0.014 | -1.355 |
| pf | ppml | trend_rq | 170 | 120.100 | 0.750 | 0.950 | -0.014 | -3.196 |  |  |  |  |
| pf | ppml | trend_spline | 154 | 60.739 | 0.700 | 0.950 | -0.014 | -3.577 |  |  |  |  |
| pf | ppml | lags_0_4 | 122 | 2.399 | 0.550 | 0.750 | -0.015 | -3.087 |  |  |  |  |
| pf | ppml | lags_1_6 | 122 | 0.361 | 0.800 | 0.950 | -0.016 | -3.456 |  |  |  |  |
| pf | ppml | pool_island | 96 | -150.266 | 0.750 | 0.950 | -0.015 | -3.823 |  |  |  |  |
| pf | ppml | pool_national | 92 | -169.852 | 0.650 | 0.950 | -0.014 | -3.170 |  |  |  |  |

## Leave-one-episode-out validation (Poisson)

Loss in % of the model's neutral path over the episode's quarters, all regions; obs = observed, pred = predicted by the model estimated without the episode.

| ecosystem | spec | obs 2015-16 | pred 2015-16 | obs 2023-24 | pred 2023-24 | mean abs error (pts) |
|---|---|---|---|---|---|---|
| pf | base | -0.3 | 2.1 | -0.4 | -1.5 | 1.8 |
| pf | split | -0.0 | 1.9 | -0.5 | -1.4 | 1.5 |
| pf | season | -0.4 | 2.0 | -0.3 | -1.5 | 1.8 |
| pf | trend_rq | -0.6 | 1.9 | 0.1 | -1.7 | 2.2 |
| pf | trend_spline | 0.3 | 1.5 | -2.1 | -0.9 | 1.3 |
| pf | lags_0_4 | -0.3 | 2.0 | -0.4 | -1.4 | 1.7 |
| pf | lags_1_6 | -0.3 | 2.1 | -0.4 | -1.5 | 1.8 |
| pf | pool_island | -0.3 | 2.1 | -0.4 | -1.7 | 1.9 |
| pf | pool_national | -0.3 | 2.1 | -0.4 | -1.6 | 1.8 |