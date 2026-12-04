# El Niño labour-productivity shocks for DEFINE-PH, by sector

Built by `scripts/deliver_labour_shocks.py` (labour note in methodology v5, Sections 9 to 12). Hourly WBGT, shifted
by the El Niño effect of the WBGT EOF-CCA (RONI only), through the Hothaps capacity functions, aggregated to
regions, sectors and quarters. All shocks are national, quarterly, against the neutral path (RONI = 0), under
today's climate. Same paths and quarters as the agricultural delivery (`food_shocks_define_ph.csv`).

## Files
- `labour_shocks_define_ph.csv`: one row per sector, path and quarter.
  - `S`: the share of labour productivity lost in the quarter, 1 − capacity(El Niño) / capacity(neutral)
    (positive = loss, negative = gain). DEFINE-PH applies it as λ = λ_N (1 − S) (equations of November 2026,
    Eqs. 39 and 40), in its own quarter only, so no adjustment for persistence (Eq. 13a) is needed.
  - `S_p05`, `S_p95`: 90% range of the 73 paired draws: each draw has the weather of one historical year and
    its own refit of the WBGT models on a bootstrap resample of the years (the draws of the electricity channel).
  - `S_stress`: the stress path (below).
  - `S_lower`: the lower bound, zero (below).
  - `step`: quarters since the start of the path; `in_path`: quarter inside the El Niño path.
- `labour_shocks_episode_totals.csv`: total loss over the delivered quarters, % of one year's labour
  productivity (Σ S / 4), with the 90% range of the draws, the stress path's total and the historical years of the
  draws that make up the stress path.

## Sectors
The three sectors of DEFINE-PH: `agriculture` (outdoor, heavy work), `electricity` (indoor, moderate) and `other`
(construction, outdoor heavy; industry, indoor moderate; services by group with the outdoor and air-conditioned
shares of Table 2a), combined with national employment shares (PSA Table 11.9, 2021).

## Upper and lower bounds
`S` is the full productivity loss. It is the upper bound on the extra labour cost: in DEFINE-PH heat raises the
labour input, and so the wage bill, of each sector (Eqs. 40 and 41). Zero (`S_lower`) is the lower bound. SOAS run
the model with both (agreed 1 and 2 December 2026).
- **Agriculture.** The lower bound assumes that the heat effect on farm work is already in the agricultural
  production shock, so that passing it again would count it twice; the upper bound adds the cost of working
  longer hours or hiring help to keep production up, which the production shock does not include.
- **Electricity and other sectors.** Zero is the case where the hours lost to heat are not paid for, the full
  shock the case where they all are.

## Stress path
For each sector and path, `S_stress` is the mean quarterly path of the draws whose total loss over the delivered
quarters lies between the 92.5th and 97.5th percentiles of the totals (4 of the 73 draws). It is
one consistent path: combining the upper ends of the quarterly ranges (`S_p95`) into one path would overstate the
stress, since all quarters are unlikely to be at the upper end at the same time. The total is the signed sum, so
gains offset losses.

## Paths
The El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed under today's conditions, a unit path (RONI +1 for
four quarters from Q3) and the **C3S forecast of November 2026**, which starts at the El Niño onset (2026Q2), with
the 2025–26 La Niña left out of the path and of the lags, as in the agricultural delivery. Each path continues
for the quarters after the El Niño, through the six-month lag of the WBGT model.

## Results in brief
- C3S forecast: agriculture 2.53% (1.38 to 3.59), stress path 3.62%; electricity 0.20% (0.06 to 0.41), stress path 0.41%; other
  0.59% (0.29 to 0.94), stress path 0.97% (total over 2026Q2–2028Q2, % of a year).
- 1997–98: agriculture 1.77% (0.84 to 2.73), stress path 2.72%; other 0.41% (0.17 to 0.71), stress path 0.72%.

## Caveats
- **Gains in the onset quarter.** The forecast gives a gain in 2026Q3 (agriculture 4.1%,
  other 1.1%): in July–September of an onset year the model cools WBGT while the RONI rises. In July–September of the 12 El Niño onset years since 1950, outdoor WBGT was 0.24 °C below the model's neutral year (90% interval 0.08 to 0.40 °C) and the model gives 0.21 °C, so the gain is supported on average, but the three most recent onsets (1997, 2015, 2023) cooled less than the model (scripts/helpers/analysis/onset_check.py).
- **Services assumptions.** The outdoor and air-conditioned shares of the services groups (Table 2a) are documented
  assumptions; `outputs/labour/shocks_quarterly.csv` has the sensitivity cases (outdoor shares, air conditioning,
  area weights).
- **The forecast is above the record.** The forecast RONI peak is above anything in the data; the WBGT model is
  linear in RONI and extrapolates. The shocks use the median C3S path only.
- **The stress path rests on few draws** (4 of 73); it is a guide to the shape of a stress path, not a
  precise percentile.
