# Validation on all El Niño episodes in the data (Alper Aras, 6 December 2026)

`scripts/alper_validate_more.py` runs the strict leave-one-episode-out test of `scripts/validate_strict.py`
(unchanged, imported) on the five El Niño episodes that the earlier validation did not use: 1991-92, 1994-95,
2002-03, 2009-10 and 2018-19 (quarters with quarterly RONI >= 0.5; 1986-87 starts before the data), for the
delivered specification (RONI only).

- `validation_more.csv`: the five added episodes.
- `validation_all_episodes.csv`: all eight episodes (the three strong ones from `outputs/tables/validation_strict_*.csv`).
- `validation_summary.csv`: mean error and mean absolute error by series.

Result: over eight episodes the errors go both ways and average about zero (irrigated -1.2, rainfed 0.0, corn
-1.0 points); mean absolute errors 3.0, 6.9 and 5.2 points. 1997-98 and 2009-10 are under-predicted, 1991-92
(Pinatubo year) over-predicted. Supplementary report, section 8.4.
