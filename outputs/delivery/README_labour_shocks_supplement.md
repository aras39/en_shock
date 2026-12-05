# Supplement to the El Niño labour productivity shocks for DEFINE-PH

Alper Aras, 5 December 2026. Built by `scripts/helpers/analysis/labour_review.py`; details and checks in
`outputs/shared/analysis/labour_review/`. Same format and units as `labour_shocks_define_ph.csv`: `S` is the share
of work capacity lost in the quarter (positive = loss), the total is Σ S / 4, % of one year.

## File
`labour_shocks_define_ph_supplement.csv`: three sectors of DEFINE-PH, the quarters of the C3S forecast path
(2026Q2 to 2028Q2), for four paths:

| Path | What it is |
|---|---|
| median El Niño | the delivered forecast (median RONI of the 100 C3S members) |
| weak (10th percentile) El Niño | the 10 members around the 10th percentile of the mean RONI of Nov 2026 - Apr 2027 (mean 1.98) |
| strong (90th percentile) El Niño | the 10 members around the 90th percentile (mean 3.55; median 2.52) |
| onset gain removed | the delivered median with the gains of 2026Q2 and 2026Q3 set to zero |

`S_lower` is zero for agriculture only; for electricity and the other sectors it equals `S`, since the heat
productivity shock is the only channel for heat in these sectors (the delivered file has zero for all three).

## Strength of the El Niño
The 90% range of the delivered file covers weather and model parameters, not the strength of the El Niño. The
weak and strong paths add it. The hourly WBGT and the fitted WBGT models are not in the repository, so they are
computed with an emulator of the labour channel built from the four scenario runs:
- the WBGT shifts are linear in RONI(t) and RONI(t−6) (lag set sync+lag6); their coefficients are recovered exactly;
- the change in regional capacity is a linear function of the shifts of the median and the 90th percentile
  (leave-one-scenario-out RMSE 0.0004, against 0.0075 for the changes themselves);
- regions are combined into sectors and quarters with `src/stage1/labour.py`, as in the scenario runs.

The emulator reproduces the delivered C3S median, which it was not fitted on, to within 0.09 percentage point in
every quarter. Being linear in the shift, it slightly understates the loss as the shift grows (agriculture total
2.47% against 2.53%), so the weak and strong shocks are the delivered median plus the emulated difference.

| Total, % of a year | Weak | Median | Strong |
|---|---|---|---|
| Agriculture (upper bound) | 2.18 | 2.53 | 3.28 |
| Electricity | 0.19 | 0.20 | 0.24 |
| Other sectors | 0.51 | 0.59 | 0.76 |

The response is not symmetric across quarters: a stronger El Niño raises the losses of 2026Q4 and 2027Q2-Q3 but
lowers that of 2027Q1, because in March the WBGT model gives a cooler month when the RONI of the same month is
higher (drier air).

## Onset quarter
The model gives a gain in 2026Q3 (agriculture −4.1%), from a cooling of July-September of the onset year. These
months are now observed. The Philippine Atmospheric, Geophysical and Astronomical Services Administration
(PAGASA) reported slightly above- to above-average mean temperatures over most of the country in July, August and
September 2026, with new maximum temperature records at several stations in each month (El Niño advisories 3 to 5).
The model gives a cooling of the mean temperature of 0.05 to 0.18 °C in these months. PAGASA compares with the
1991-2020 normal and the model with today's climate, so this does not disprove the cooling, but it does not
support it. The path "onset gain removed" sets the two gains to zero, so that the forecast does not rest on a
cooling that the observations do not show. The two quarters are in the past; the choice matters for runs that
start at the onset.

| Total, % of a year | Median, delivered | Onset gain removed |
|---|---|---|
| Agriculture (upper bound) | 2.53 | 3.59 |
| Electricity | 0.20 | 0.28 |
| Other sectors | 0.59 | 0.88 |
