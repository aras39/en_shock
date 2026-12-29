# El Niño labour-productivity shocks for DEFINE-PH, by sector

Built by `scripts/09_deliver_labour_shocks.py` (labour note in methodology v5, Sections 9 to 12). Hourly WBGT, shifted
by the El Niño effect of the WBGT EOF-CCA (RONI only), through the Hothaps capacity functions, aggregated to
regions, sectors and quarters. All shocks are national, quarterly, against the neutral path (RONI = 0), under
today's climate. Same paths and quarters as the agricultural delivery (`food_shocks_define_ph.csv`).

## Files
- `labour_shocks_define_ph.csv`: one row per sector, path and quarter.
  - `S`: the share of labour productivity lost in the quarter, 1 − capacity(El Niño) / capacity(neutral)
    (positive = loss, negative = gain). DEFINE-PH applies it as λ = λ_N (1 − S) (Eqs. D101, D162 and D218 of
    the methodology v5, Table 1), in its own quarter only, so no adjustment for persistence (Eq. 13a) is needed.
  - `S_p05`, `S_p95`: 90% range of the 72 paired draws: each draw has the weather of one historical year and
    its own refit of the WBGT models on a bootstrap resample of the years (the draws of the electricity channel).
    For the C3S forecast, each of these draws is run with each of the 101 C3S members' paths (7300 draws), so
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
quarters lies between the 92.5th and 97.5th percentiles of the totals (4 of the 72 draws for the
past episodes and the unit path, 365 of the 7300 member draws for the C3S forecast). It is
one consistent path: combining the upper ends of the quarterly ranges (`S_p95`) into one path would overstate the
stress, since all quarters are unlikely to be at the upper end at the same time. The total is the signed sum, so
gains offset losses.

## Paths
The El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed under today's conditions, a unit path (RONI +1 for
four quarters from Q3) and the **C3S forecast of December 2026**, which starts at the El Niño onset (2026Q2), with
the 2025–26 La Niña left out of the path and of the lags, as in the agricultural delivery. Each path continues
for the quarters after the El Niño, through the 12-month accumulated RONI of the WBGT model.

## Results in brief
- C3S forecast: agriculture 5.51% (3.16 to 9.29), stress path 9.38%; electricity 0.46% (0.13 to 1.03), stress path 1.03%; other
  1.32% (0.69 to 2.40), stress path 2.42% (total over 2026Q2–2028Q2, % of a year, with 2026Q2 and 2026Q3 set to zero).
- 1997–98: agriculture 4.79% (2.89 to 7.70), stress path 7.62%; other 1.14% (0.64 to 1.92), stress path 1.93%.

## Caveats
- **Onset quarters, set to zero.** In 2026Q2 and 2026Q3 the model gives (loss positive) agriculture
  0.3% in 2026Q2 and 0.9% in 2026Q3; other 0.1% in 2026Q2 and 0.2% in 2026Q3. The earlier WBGT model (RONI of the month and six months before)
  gave a gain in the months of an onset, which the recent onsets (1997, 2015, 2023) and the observed July–September
  2026 do not support, and these quarters were set to zero (Alper, 8 Dec 2026). With the accumulated RONI of the
  January 2027 revision the model gives small losses there instead; the quarters have passed and the observed
  July–September 2026 gave no loss, so they stay at zero in every draw (`S`, the range and the stress path).
  `outputs/labour/shocks_quarterly.csv` keeps the model's values. With the zero quarters the forecast totals are
  agriculture 5.51% (model 5.79%),
  electricity 0.46% (0.49%) and
  other 1.32% (1.40%).
- **Services assumptions.** The outdoor and air-conditioned shares of the services groups (Table 2a) are documented
  assumptions; `outputs/labour/shocks_quarterly.csv` has the sensitivity cases (outdoor shares, air conditioning,
  area weights).
- **Employment year.** With the 2021 employment weights and occupation mix in place of 2023 (case `data_2021` in
  `outputs/labour/shocks_quarterly.csv`), the forecast totals are agriculture 5.82% (central 5.79%); electricity
  0.48% (central 0.49%); other 1.38% (central 1.40%).
- **The forecast is above the record.** The forecast RONI peak is above anything in the data; the WBGT model is
  linear in RONI and extrapolates. `S` is the mean of the weather draws on the median C3S path; the range and the
  stress path of the forecast include the spread of the 101 members.
- **Episodes.** The model is fitted on all El Niño episodes and gives their average effect.
- **The stress path of the past episodes rests on few draws** (4 of 72); it is a guide to the shape of a
  stress path, not a precise percentile. The forecast's rests on 365.
