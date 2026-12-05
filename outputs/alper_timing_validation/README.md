# Quarterly timing check, direct and two-stage approaches (Alper Aras, 6 December 2026)

`scripts/alper_timing_validation.py` (see its docstring). Out of sample, all eight El Nino episodes. Van's
nested hindcast is read from his commit 40db708:
`git show 40db708:outputs/agriculture/hist_fitted_16regions.csv > data/reference/van/40db708/agriculture/hist_fitted_16regions.csv`

Mean over episodes (corr = correlation of predicted with observed quarterly losses; RMSE in points of the
quarter's production; peak = share of episodes where the quarter of the largest loss is matched):

| series | approach | corr, 8 ep. | corr, 3 strong | RMSE, 8 ep. | RMSE, 3 strong | peak, 8 ep. |
|---|---|---|---|---|---|---|
| palay | direct | 0.35 | 0.37 | 10.1 | 10.7 | 0.12 |
| palay | two-stage | 0.62 | 0.59 | 10.1 | 8.0 | 0.38 |
| corn | direct | 0.51 | 0.67 | 14.8 | 15.5 | 0.75 |
| corn | two-stage | 0.76 | 0.83 | 14.7 | 13.9 | 0.75 |

The two-stage approach places the loss in the right quarters more often; the direct approach is closer on
the total loss over the episode (validate_two_stage.py: the two-stage chain under-predicts the totals,
most in 2015-16 and 2023-24).
