# Alternatives to the lag structure of the direct approach (rice and corn)

Alper Aras, 6 December 2026. Branch `alper-agri-growing-window`, made from Ginevra's `ginevra-agriculture`.
Ginevra's code, estimates and delivery files are not changed. Everything here is in this folder and in two new
scripts, `scripts/alper_growing_window.py` and `scripts/alper_lag_window_test.py`.

## Question

With the C3S forecast path, the delivered corn shock is a 16.9% loss in 2028Q1 (DEFINE-scaled), when the RONI
path has been zero since July 2027. It comes from lags 3 and 4 of the recommended specification (four quarters of
RONI lags with binomial weights common to every quarter of the year), which carry the 2027Q1-Q2 peak into 2028Q1.
The 2028Q1 crop is planted in October-December 2027. Observed corn in 1999Q1 and 2017Q1, a year after the 1997-98
and 2015-16 peaks, was above trend (+8% and +9%), but La Niña followed both episodes, so this is not decisive.

## Alternatives tested

1. **Growing window** (`alper_growing_window.py`): the lagged RONI is replaced by the mean RONI over the growing
   window of the crop harvested in each quarter and region (`data/processed/rice_growing_window.csv`,
   `corn_growing_window.csv`, rainfed calendar for corn). A crop responds only to the conditions while it is in
   the ground. Everything else is the recommended specification.
2. **Shorter lag window** (`alper_lag_window_test.py`): the recommended specification with 3 quarters of lags
   instead of 4 (2 quarters also tested).

Both are checked with the stricter leave-one-episode-out validation of `validate_strict.py` (RONI only).

## Out-of-sample error (predicted minus observed loss, percentage points)

| Series | Model | 1997-98 | 2015-16 | 2023-24 | Mean abs. error |
|---|---|---|---|---|---|
| corn | Ginevra (4 quarters, delivered) | -9.5 | 1.7 | 2.2 | 4.5 |
| corn | 3 quarters | -9.2 | 2.9 | 1.0 | 4.4 |
| corn | growing window | -2.4 | -15.1 | 1.1 | 6.2 |
| irrigated palay | Ginevra (4 quarters, delivered) | -2.7 | 1.6 | -0.3 | 1.5 |
| irrigated palay | 3 quarters | -2.9 | 0.8 | -0.3 | 1.3 |
| irrigated palay | growing window | -7.9 | 3.7 | -0.4 | 4.0 |
| rainfed palay | Ginevra (4 quarters, delivered) | -16.7 | 0.3 | 3.4 | 6.8 |
| rainfed palay | 3 quarters | -17.4 | 0.2 | 3.6 | 7.1 |
| rainfed palay | growing window | -18.6 | -5.0 | 1.8 | 8.5 |

## C3S shocks (DEFINE-scaled, % of a quarter-average of annual production)

| | 2026Q3 | 2026Q4 | 2027Q1 | 2027Q2 | 2027Q3 | 2027Q4 | 2028Q1 | Total |
|---|---|---|---|---|---|---|---|---|
| corn, Ginevra (delivered) | -0.8 | -3.1 | 33.7 | 27.8 | -27.1 | -10.5 | 16.9 | 9.65 |
| corn, 3 quarters | -0.5 | -2.5 | 32.5 | 28.1 | -26.2 | -9.7 | 12.9 | 8.68 |
| corn, growing window | -10.5 | -7.3 | 29.9 | 10.9 | -1.8 | 0.0 | 0.0 | 5.59 |
| rice, Ginevra (delivered) | 0.3 | 1.1 | 10.3 | 10.9 | 2.2 | 0.4 | 1.8 | 6.79 |
| rice, 3 quarters | 0.2 | 0.3 | 9.8 | 10.4 | 1.4 | -0.5 | 1.4 | 5.70 |
| rice, growing window | 2.5 | 5.5 | 16.5 | 11.2 | 0.6 | 0.2 | 0.0 | 9.21 |

Total: sum over the path and the quarters after it / 4, % of one year's production.

## Findings

- The **growing window** removes the loss a year after the episode, but it predicts the held-out episodes worse
  for all three series (corn 2015-16: a 13% gain predicted against a 2% loss observed). It also moves the corn
  shock into the onset quarters (a 10.5% gain in 2026Q3) through the wet-season term.
- **Three quarters of lags** predict about as well as four (corn and irrigated palay slightly better, rainfed
  slightly worse) and reduce the 2028Q1 corn loss from 16.9% to 12.9%, without removing it.
- Two quarters remove it but predict worse (corn 4.6, rainfed palay 8.3) and cut the rice total to 2.2%.
- None of the alternatives is clearly better than Ginevra's specification on the out-of-sample test, so the
  delivered shocks stay as they are. The 2028Q1 corn loss is a feature of the lag structure that the data do not
  reject; whether it is real cannot be settled with three episodes.

## Files

- `validation_growing_window.csv`, `validation_lag_window.csv`: out-of-sample results.
- `shocks_growing_window.csv`: shocks of the growing-window model for all paths (rice, corn).
- `shocks_lag_window_c3s.csv`: C3S shocks with 2, 3 and 4 quarters of lags.
- `coefficients_growing_window.csv`: climate coefficients of the growing-window model.
- `comparison_validation.csv`, `comparison_shocks_c3s.csv`: the two tables above.
