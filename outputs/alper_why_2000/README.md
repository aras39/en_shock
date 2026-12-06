# Why is the El Nino effect on rice smaller after 2000? (Alper Aras, 6 December 2026)

`scripts/alper_why_2000.py` (see its docstring). The step in 2000 of the rice model is replaced, or complemented,
by interactions of the El Nino terms with two variables measured by region and year in the PSA data: the
irrigated share of palay area and log palay yield (both lagged three years, standardised).

Information criterion against the delivered model (step in 2000); negative = better:

| model | irrigated palay | rainfed palay |
|---|---|---|
| no change | +141.8 | +50.7 |
| irrigated share instead of the step | +80.2 | +46.1 |
| yield instead of the step | -6.7 | -22.3 |
| linear decline | +48.0 | +32.0 |
| step + irrigated share | -2.3 (share t = 0.3) | -51.3 (share t = -2.6, wrong sign) |
| step + yield | -23.9 (step t = 1.9, yield t = 1.2) | -17.1 (step t = 0.1, yield t = 2.0) |

- Regional yield explains the smaller effect as well as the step for irrigated palay and fully for rainfed
  palay (with yield in the model the step disappears). It also beats a linear decline, so it is not just a
  smooth time trend: the effect fell where and when yields rose.
- The irrigated share does not explain it: alone it fits much worse than the step, and next to the step it
  adds nothing for irrigated palay and has the wrong sign for rainfed palay.
- Regional averages: irrigated share of area 61% (1987-1999), 67% (2000-2009), 68% (2010-2025); yield 2.7,
  3.4 and 3.8 t/ha.
- Yield is a measure of technology as a whole (varieties, inputs, practices), so the test points to
  productivity rather than to any single cause. Under the yield model the reduction by 2022-2025 is somewhat
  larger than the step (0.14 against 0.11 log points for irrigated, 0.16 against 0.12 for rainfed), so the
  central shock does not overstate the decline.
