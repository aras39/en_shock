# Stage 2: nested choice of the model (VR and PF) (PROVISIONAL)

Candidates fixed in advance: regression (T, SM_RZ hinges), compact boosting (9 features), full boosting (30 features), no change in the response (data from 2010). In every outer fold the candidate is chosen by inner cross-validation on the training years only. See scripts/select_stage2.py.

## Nested out-of-sample skill (% of the no-weather deviance removed; the whole procedure)

| series | block | episode |
|---|---|---|
| pf | -2.2 | -3.1 |
| vr | -3.0 | -7.6 |

## Choice for the chain (inner CV on all years)

| series | config |
|---|---|
| vr | reg, no change |
| pf | reg, no change |

## How often each candidate is chosen in the outer folds (6 per series: four 5-year blocks with data, from 2007-2011 (only 2010-2011), and two episodes)

| series | config | folds_chosen |
|---|---|---|
| pf | gbm_compact, no change | 6 |
| vr | gbm_compact, no change | 5 |
| vr | reg, no change | 1 |

## Each candidate's own outer skill (for reference; not nested)

| series | config | block | episode |
|---|---|---|---|
| pf | gbm_compact, no change | -2.2 | -3.1 |
| pf | gbm_full, no change | -10.0 | -14.4 |
| pf | reg, no change | 0.2 | -1.3 |
| vr | gbm_compact, no change | -3.0 | -10.7 |
| vr | gbm_full, no change | -5.7 | -12.8 |
| vr | reg, no change | -0.9 | -2.0 |

## Episodes held out, chosen model: national production vs no-weather model (%)

| series | episode | observed_% | chosen_% |
|---|---|---|---|
| pf | 2015-16 | -0.6 | -0.7 |
| pf | 2023-24 | 1.2 | -1.1 |
| vr | 2015-16 | 2.3 | -1.1 |
| vr | 2023-24 | 1.1 | -2.1 |

## Grouped importance (boosting, no change): rise in held-out deviance when a mechanism's features are shuffled, % (mean, min, max over the outer folds)

| series | model | group | mean | min | max |
|---|---|---|---|---|---|
| pf | gbm_compact | soil water | 1.6 | -1.8 | 3.5 |
| pf | gbm_compact | heat | 1.4 | -5.9 | 6.0 |
| pf | gbm_compact | night heat | 1.1 | -1.7 | 4.0 |
| pf | gbm_compact | rainfall | 0.4 | -0.2 | 1.8 |
| pf | gbm_compact | dry spells | 0.2 | -1.8 | 2.3 |
| pf | gbm_compact | runoff (irrigation water) | -0.5 | -3.2 | 0.3 |
| pf | gbm_full | radiation | 11.6 | 4.2 | 26.2 |
| pf | gbm_full | heat | 10.6 | 0.9 | 34.7 |
| pf | gbm_full | rainfall | 3.1 | -2.7 | 8.2 |
| pf | gbm_full | soil water | 1.9 | -4.7 | 6.9 |
| pf | gbm_full | air dryness (VPD) | 1.0 | -1.2 | 3.8 |
| pf | gbm_full | dry spells | -0.1 | -1.3 | 1.5 |
| pf | gbm_full | runoff (irrigation water) | -0.1 | -0.8 | 0.3 |
| pf | gbm_full | night heat | -0.3 | -2.3 | 2.0 |
| vr | gbm_compact | heat | 2.1 | -1.5 | 5.7 |
| vr | gbm_compact | night heat | 1.2 | -1.1 | 4.2 |
| vr | gbm_compact | soil water | 0.7 | -1.1 | 3.0 |
| vr | gbm_compact | dry spells | -0.0 | -0.9 | 0.6 |
| vr | gbm_compact | rainfall | 0.0 | -1.4 | 1.4 |
| vr | gbm_compact | runoff (irrigation water) | -0.2 | -1.5 | 1.4 |
| vr | gbm_full | radiation | 22.3 | 4.4 | 37.3 |
| vr | gbm_full | heat | 13.7 | 4.1 | 30.9 |
| vr | gbm_full | rainfall | 2.9 | -0.1 | 12.3 |
| vr | gbm_full | night heat | 1.8 | -0.4 | 3.9 |
| vr | gbm_full | soil water | 1.8 | -1.3 | 6.8 |
| vr | gbm_full | air dryness (VPD) | 0.5 | -0.6 | 1.9 |
| vr | gbm_full | dry spells | 0.0 | -0.9 | 0.6 |
| vr | gbm_full | runoff (irrigation water) | -0.5 | -1.4 | 0.1 |
