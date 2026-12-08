# El Niño labour-productivity shocks for DEFINE-PH, by sector

Built by `scripts/deliver_labour_shocks.py` (labour note in methodology v5, Sections 9 to 12). Hourly WBGT, shifted
by the El Niño effect of the WBGT EOF-CCA (RONI only), through the Hothaps capacity functions, aggregated to
regions, sectors and quarters. All shocks are national, quarterly, against the neutral path (RONI = 0), under
today's climate. Same paths and quarters as the agricultural delivery (`food_shocks_define_ph.csv`).

## Files
- `labour_shocks_define_ph.csv`: one row per sector, path and quarter.
  - `S`: the share of labour productivity lost in the quarter, 1 − capacity(El Niño) / capacity(neutral)
    (positive = loss, negative = gain). DEFINE-PH applies it as λ = λ_N (1 − S) (Eqs. D101, D162 and D218 of
    the methodology v5, Table 1), in its own quarter only, so no adjustment for persistence (Eq. 13a) is needed.
  - `S_p05`, `S_p95`: 90% range of the 73 paired draws: each draw has the weather of one historical year and
    its own refit of the WBGT models on a bootstrap resample of the years (the draws of the electricity channel).
    For the C3S forecast, each of these draws is run with each of the 100 C3S members' paths (7300 draws), so
    that the range includes the spread of the forecast.
  - `S_stress`: the stress path (below).
  - `S_lower`: the lower bound: zero for agriculture, `S_p05` for electricity and other (below).
  - `step`: quarters since the start of the path; `in_path`: quarter inside the El Niño path.
- `labour_shocks_episode_totals.csv`: total loss over the delivered quarters, % of one year's labour
  productivity (Σ S / 4), with the 90% range of the draws, the stress path's total, the lower bound's total, the
  draws used (`draws`, `n_draws`) and the historical years (and, for the forecast, the number of members) of the
  draws that make up the stress path; `total_before_zeroing` and `zeroed_quarters` give the model's total and the
  quarters set to zero (below).

## Sectors
The three sectors of DEFINE-PH: `agriculture` (outdoor, heavy work), `electricity` (indoor, moderate) and `other`
(construction, outdoor heavy; industry, indoor moderate; services by group with the outdoor and air-conditioned
shares of Table 2a), combined with national employment shares. Employment is for 2023: regional employment by
industry from the PSA Statistical Yearbook 2025, Table 11.8; the occupation mix behind Table 2a is the 2021
industry × occupation table (PSA Statistical Yearbook 2022, Table 11.8, the latest published) raked to the 2023
employment by industry and by occupation (Yearbook 2025, Tables 11.8 and 11.9).

## Upper and lower bounds
`S` is the full productivity loss. It is the upper bound on the extra labour cost: in DEFINE-PH heat raises the
labour input, and so the wage bill, of each sector (Eqs. D101, D162 and D218). The Hothaps functions do not allow
for adaptation, such as moving work to cooler hours or taking longer breaks, which is one reason the full shock is
an upper end. SOAS run the model with both bounds (agreed 1, 2 and 8 December 2026).
- **Agriculture.** The lower bound (`S_lower`) is zero: it assumes that the heat effect on farm work is already in
  the agricultural production shock, so that passing it again would count it twice; the upper bound adds the cost
  of working longer hours or hiring help to keep production up, which the production shock does not include.
- **Electricity and other.** The heat effect on workers enters DEFINE-PH only through this shock, so a zero lower
  bound would leave it out altogether. The lower bound (`S_lower`) is the lower end of the 90% range, `S_p05`.

## Stress path
For each sector and path, `S_stress` is the mean quarterly path of the draws whose total loss over the delivered
quarters lies between the 92.5th and 97.5th percentiles of the totals (4 of the 73 draws for the
past episodes and the unit path, 365 of the 7300 member draws for the C3S forecast). It is
one consistent path: combining the upper ends of the quarterly ranges (`S_p95`) into one path would overstate the
stress, since all quarters are unlikely to be at the upper end at the same time. The total is the signed sum, so
gains offset losses.

## Paths
The El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed under today's conditions, a unit path (RONI +1 for
four quarters from Q3) and the **C3S forecast of November 2026**, which starts at the El Niño onset (2026Q2), with
the 2025–26 La Niña left out of the path and of the lags, as in the agricultural delivery. Each path continues
for the quarters after the El Niño, through the six-month lag of the WBGT model.

## Results in brief
- C3S forecast: agriculture 3.58% (2.44 to 5.35), stress path 5.41%; electricity 0.30% (0.14 to 0.55), stress path 0.56%; other
  0.89% (0.57 to 1.45), stress path 1.47% (total over 2026Q2–2028Q2, % of a year, with 2026Q2 and 2026Q3 set to zero).
- 1997–98: agriculture 1.77% (0.84 to 2.72), stress path 2.72%; other 0.42% (0.17 to 0.72), stress path 0.73%.

## Caveats
- **Gains in the onset quarters, set to zero.** The model gives a gain in 2026Q2 and 2026Q3 (agriculture
  0.2% in 2026Q2 and 4.0% in 2026Q3; other 0.1% in 2026Q2 and 1.1% in 2026Q3): in the months of an onset the model cools WBGT while the RONI
  rises. In July–September of the 12 El Niño onset years since 1950, outdoor WBGT was 0.24 °C below the model's neutral year (90% interval 0.08 to 0.40 °C) and the model gives 0.21 °C, so the gain is supported on average, but the three most recent onsets (1997, 2015, 2023) cooled less than the model (scripts/helpers/analysis/onset_check.py). July–September 2026 is now observed and was warmer than the model's neutral year: the observed hours give a loss in 2026Q3 (agriculture 1.6%, other 0.1%) where the forecast path gives a gain; for agriculture the difference is larger than the model's error in all but one year since 1951 (`scripts/helpers/analysis/jas2026_check.py`). In the delivered forecast these quarters are therefore set to zero in every draw (`S`, the range and
  the stress path; Alper, 8 Dec 2026) until it is tested whether the onset response has changed in recent episodes;
  `outputs/labour/shocks_quarterly.csv` keeps the model's values. Without the gains the forecast totals are
  agriculture 3.58% (model 2.53%),
  electricity 0.30% (0.22%) and
  other 0.89% (0.60%).
- **Services assumptions.** The outdoor and air-conditioned shares of the services groups (Table 2a) are documented
  assumptions; `outputs/labour/shocks_quarterly.csv` has the sensitivity cases (outdoor shares, air conditioning,
  area weights).
- **Employment year.** With the 2021 employment weights and occupation mix in place of 2023 (case `data_2021` in
  `outputs/labour/shocks_quarterly.csv`), the forecast totals are agriculture 2.53% (central 2.53%); electricity
  0.20% (central 0.22%); other 0.59% (central 0.60%).
- **The forecast is above the record.** The forecast RONI peak is above anything in the data; the WBGT model is
  linear in RONI and extrapolates. `S` is the mean of the weather draws on the median C3S path; the range and the
  stress path of the forecast include the spread of the 100 members.
- **Episodes.** The model is fitted on all El Niño episodes and gives their average effect. With each of the 12 El Niño episodes since 1950 left out of the fit in turn, the outdoor median WBGT of March–May after the onset is predicted with a mean absolute error of 0.30 °C, about the spread of the observed anomalies (0.36 °C): the model captures the average El Niño effect, not the WBGT of a particular episode. Over the quarters of 1997–98, 2015–16 and 2023–24 it predicts 0.09 °C against 0.21 °C observed, so it underpredicts the warming of the strong episodes (`outputs/shared/analysis/wbgt_episodes/`, `scripts/helpers/analysis/wbgt_episodes.py`).
- **The stress path of the past episodes rests on few draws** (4 of 73); it is a guide to the shape of a
  stress path, not a precise percentile. The forecast's rests on 365.
