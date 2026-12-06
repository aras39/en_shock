# Rice and corn shocks against national annual production since 1961 (Alper Aras, 6 December 2026)

`scripts/alper_faostat_long_check.py` (see its docstring). Data: FAOSTAT, Philippines, rice (paddy) and maize,
1961-2024 (`data/faostat/faostat_phl_rice_maize.csv`). FAOSTAT equals PSA in every year 1987-2024 except
1990 (FAOSTAT 6% higher for palay, 5% for corn).

Strong episodes (peak quarterly RONI about 2): 1965-66, 1972-73 and 1982-83 (before 1987, out of the
estimation sample), 1991-92, 1997-98 and 2015-16. Total loss, % of a year's production (mean over episodes):

| | palay observed (trend / interp) | palay model, conditions before 2000 | palay model, today | corn observed (trend / interp) | corn model |
|---|---|---|---|---|---|
| 5 strong episodes before 2000 | 18.3 / 20.2 | 20.8 | 5.2 | 6.6 / 11.9 | 8.2 |
| 3 strong episodes before 1987 (out of sample) | 13.9 / 15.1 | 19.7 | 5.0 | 10.5 / 15.6 | 8.2 |

- Rice: under the conditions before 2000, the model matches the average loss of the strong episodes
  and is above it out of sample; there is no sign that it understates strong episodes on average. Single
  episodes range from about -2% to 33% (1972-73 also had the July-August 1972 Luzon floods).
- The effect today is about a quarter of the effect before 2000 (the change from 2000 in the rice
  model). The long series cannot test it: after 2000 only 2015-16 is strong, with a small loss
  (-2% / 10.5%), in line with today's effect.
- Corn: observed losses are 7-16% on average, depending on the baseline, against a model total of 8%:
  the model may be somewhat low for corn, but the baselines disagree by 5 points or more.
- Stress paths for the C3S forecast (rice 17.4%, corn 20.4%): rice is close to the average strong
  episode before 2000 and below the worst (1972-73 and 1997-98, about 33%); corn is near the largest
  corn losses (1982-83, 16-24%).
- National annual data are noisy and the two baselines differ by up to 20 points for single episodes;
  only averages are informative.
