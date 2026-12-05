# Sensitivity and stress shocks for DEFINE-PH (Alper Aras, December 2026)

These files sit next to the delivery (`outputs/delivery/`), which is unchanged and remains the
central shock. They use the same columns as `food_shocks_define_ph.csv`, so DEFINE-PH can read them the
same way (`S_D` is the input, Eq. 13b). Losses are positive.

## 1. Corn: two-stage timing (`corn_two_stage_timing_define_ph.csv`)

The corn shock from the two-stage approach (Stage 1 RONI, 73 weather draws; Stage 2 boosting, response
from 2000), taken from `outputs/tables/two_stage_shocks.csv`, main variant. `S_D_p05` and `S_D_p95` are
the two-stage 5th and 95th percentiles of `S` scaled by the same quarter factor as `S_D`.

Why: the direct approach gives a 16.9% corn loss in 2028Q1 (C3S path) and a 27.1% gain in 2027Q3. Both
come from its lag structure: two alternative lag specifications did not fit past episodes better
(`outputs/alper_growing_window/`), and the two-stage approach, which works through rainfall and
temperature, gives neither. The total is almost the same.

Total loss, % of annual production (`corn_totals_direct_vs_two_stage.csv`):

| path | direct (central) | two-stage timing |
|---|---|---|
| 1997-98 | 9.06 | 9.18 |
| 2015-16 | 8.40 | 8.83 |
| 2023-24 | 5.19 | 4.58 |
| C3S forecast (Nov 2026) | 9.65 | 10.06 |
| unit RONI +1 | 6.89 | 4.65 |

C3S path, `S_D` in %:

| quarter | direct | two-stage timing |
|---|---|---|
| 2026Q2 | 0.0 | -4.0 |
| 2026Q3 | -0.8 | -3.9 |
| 2026Q4 | -3.1 | 2.4 |
| 2027Q1 | 33.7 | 13.8 |
| 2027Q2 | 27.8 | 16.7 |
| 2027Q3 | -27.1 | 15.0 |
| 2027Q4 | -10.5 | 0.3 |
| 2028Q1 | 16.9 | 0.0 |
| 2028Q2 | 1.7 | 0.0 |

Suggested use: a second DEFINE-PH run, to show how much the macro results depend on the timing of the
corn loss rather than its size. The two-stage approach fits past episodes slightly worse than the direct
one (mean absolute error 5.1 against 4.5 points, `outputs/validation_two_stage.md`), so it is not
proposed as the central shock. Note that it starts with small gains in 2026Q2-Q3, where the direct path
is set to zero at the start.

## 1b. Rice: two-stage timing (`rice_two_stage_timing_define_ph.csv`)

The same for rice (palay), main variant of the two-stage approach. C3S totals: two-stage 7.69%, direct 6.79%;
the two-stage path places more of the loss in the wet-season harvests (2027Q3 9.4% against 2.2%, 2027Q4 4.2%
against 0.4%, S_D) and less in the dry-season ones (2027Q1-Q2 7.9% and 9.3% against 10.3% and 10.9%).

## 2. Vegetables and fruits: 1997-98 stress (`vegetables_fruits_stress_1998_define_ph.csv`)

Quarterly vegetable and fruit data start in 2010, so the model learns only from 2015-16 and 2023-24,
when losses were small. The FAOSTAT annual check (`outputs/tables/faostat_check_vrpf.csv`) shows larger
losses in 1998 than the model gives for that year:

| index | FAOSTAT 1998, below trend | model 1998 loss | factor |
|---|---|---|---|
| vegetables (VR) | 3.17% | 0.39% | 8.13 |
| fruits (PF) | 6.32% | 1.41% | 4.48 |

The stress path is the direct path multiplied by this factor, for the C3S path and, for reference,
1997-98. C3S totals: vegetables 4.53% (central 0.56%), fruits 9.09% (central 2.03%).

Caveats, to state when the stress path is used:

- The 1998 vegetable deviation is within one standard deviation of the trend residuals (3.62%), so it
  may be partly noise. The fruit deviation is over three standard deviations (1.92%).
- The 1998 fruit loss comes from bananas: without bananas, fruit production was 10.7% above trend.
- Recent episodes do not show these losses, which is consistent with adaptation since 1998. The stress
  path describes a 1998-type outcome, not the expected one.
- Scaling keeps the quarterly profile of the direct model, which is the least certain part.

Note (6 December 2026): for the C3S forecast, the 90% ranges of the stress paths (`S_D_p05`, `S_D_p95`) are
scaled from the delivered ranges, which include the spread of the C3S members as well as the uncertainty of
the estimates (supplementary report, section 8.3).
