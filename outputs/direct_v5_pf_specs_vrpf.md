# v5 direct approach for pf: specification tests and validation (PROVISIONAL)

Built by `scripts/compare_direct_v5_rice.py --crop pf --set vrpf`. VR / PF set: v5 as written, the rice/corn candidate (El Niño / La Niña split + season shift + spline trends + regional effects) and the candidate with one choice changed (linear trends, no season shift, effects pooled by island group or nationally, lags 1-6). Calorie index from 2010; only the 2015-16 and 2023-24 episodes are in the data. `ic_minus_base` (relative to `base`) < 0 means a better fit after charging for extra parameters (BIC for log-LS, deviance + k ln n for Poisson). El Niño effect = production-weighted national total effect of a sustained +1 °C RONI (log points; the El Niño part when El Niño and La Niña are split; a negative La Niña coefficient on RONI- means La Niña raises production).

## Specification tests

| ecosystem | model | spec | k | ic_minus_base | theta_R | theta_D | El Nino effect | t | B_RN | t_RN | B_RP_wet | t_RP_wet |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pf | ols | base | 122 | 0.000 | 0.450 | 0.350 | -0.010 | -2.148 |  |  |  |  |
| pf | ols | candidate | 173 | 137.249 | 0.900 | 0.950 | -0.015 | -1.085 | 0.019 | 0.903 | -0.006 | -0.352 |
| pf | ols | candidate_linear_trend | 141 | 102.457 | 0.800 | 0.950 | -0.015 | -1.377 | 0.022 | 1.346 | -0.004 | -0.162 |
| pf | ols | candidate_no_season | 170 | 150.662 | 0.800 | 0.950 | -0.016 | -1.953 | -0.016 | -1.240 |  |  |
| pf | ols | candidate_island | 134 | -97.307 | 0.900 | 0.950 | -0.008 | -0.661 | 0.033 | 1.711 | 0.000 | 0.019 |
| pf | ols | candidate_national | 128 | -135.181 | 0.900 | 0.950 | -0.011 | -0.789 | 0.027 | 1.236 | -0.003 | -0.135 |
| pf | ols | candidate_lags_1_6 | 173 | 132.455 | 0.150 | 0.950 | -0.017 | -1.470 | -0.003 | -0.131 | 0.008 | 0.348 |
| pf | ols | candidate_island_lags_1_6 | 134 | -95.465 | 0.950 | 0.950 | -0.009 | -0.697 | 0.033 | 1.763 | 0.001 | 0.042 |
| pf | ppml | base | 122 | 0.000 | 0.700 | 0.950 | -0.015 | -3.657 |  |  |  |  |
| pf | ppml | candidate | 173 | 165.447 | 0.550 | 0.950 | -0.012 | -1.118 | -0.013 | -0.798 | 0.002 | 0.154 |
| pf | ppml | candidate_linear_trend | 141 | 98.587 | 0.550 | 0.900 | -0.016 | -2.194 | -0.014 | -1.162 | -0.003 | -0.203 |
| pf | ppml | candidate_no_season | 170 | 149.004 | 0.550 | 0.950 | -0.009 | -1.313 | -0.019 | -1.727 |  |  |
| pf | ppml | candidate_island | 134 | -63.622 | 0.600 | 0.750 | -0.009 | -0.790 | -0.009 | -0.586 | -0.001 | -0.079 |
| pf | ppml | candidate_national | 128 | -100.876 | 0.200 | 0.650 | -0.018 | -1.607 | -0.002 | -0.099 | -0.002 | -0.209 |
| pf | ppml | candidate_lags_1_6 | 173 | 162.186 | 0.150 | 0.950 | -0.007 | -0.894 | -0.012 | -0.878 | 0.003 | 0.205 |
| pf | ppml | candidate_island_lags_1_6 | 134 | -72.231 | 0.100 | 0.800 | -0.008 | -0.925 | -0.013 | -0.863 | 0.004 | 0.305 |

## Leave-one-episode-out validation (Poisson)

Loss in % of the model's neutral path over the episode's quarters, all regions; obs = observed, pred = predicted by the model estimated without the episode.

| ecosystem | spec | obs 2015-16 | pred 2015-16 | obs 2023-24 | pred 2023-24 | mean abs error (pts) |
|---|---|---|---|---|---|---|
| pf | base | -0.3 | 2.1 | -0.4 | -1.5 | 1.8 |
| pf | candidate | -0.3 | -1.3 | -2.7 | -1.2 | 1.3 |
| pf | candidate_linear_trend | -0.1 | 2.1 | -0.5 | -1.5 | 1.6 |
| pf | candidate_no_season | -0.1 | -0.6 | -2.5 | -1.0 | 1.0 |
| pf | candidate_island | -0.5 | -0.3 | -2.3 | -0.4 | 1.1 |
| pf | candidate_national | -0.5 | -0.1 | -1.9 | -0.1 | 1.1 |
| pf | candidate_lags_1_6 | 0.5 | 0.8 | -1.7 | -1.5 | 0.2 |
| pf | candidate_island_lags_1_6 | 0.6 | 2.0 | -1.5 | -1.3 | 0.8 |