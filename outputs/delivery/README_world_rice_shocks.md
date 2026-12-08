# El Niño world rice price shock for DEFINE-PH, without and with an export ban

Built by `scripts/10_deliver_world_rice_shocks.py` (price note in methodology v5, Section 2; `src/prices/README.md`). The
real export price of Thai 5% broken rice (MUV-deflated, 1960Q1–2025Q4) regressed on the lagged RONI, with urea, oil, an
export ban indicator, quarter effects and a trend (Eq. 1). All shocks are quarterly, against the neutral path
(RONI = 0, no ban). Same paths and quarters as the agricultural and labour deliveries (`food_shocks_define_ph.csv`,
`labour_shocks_define_ph.csv`). The pass-through to domestic rice prices is not part of this delivery.

## Files
- `world_rice_shocks_define_ph.csv`: one row per case, path and quarter, with the value columns of the labour
  delivery and the case in place of the sector.
  - `case`: `no ban` or `ban` (below).
  - `S`: the relative change of the world rice price from the neutral path (positive = rise). Zero in every
    quarter of the no-ban case; exp(λ_b) − 1 in the ban quarters of the ban case and zero in the others.
  - `S_p05`, `S_p95`: 90% range over 1000 moving-block bootstrap draws (blocks of 5 years; Eq. 1, timing included,
    re-estimated in each draw).
  - `S_stress`: the stress path (below).
  - `ban`: an export ban is in force in the quarter (ban case only).
  - `roni_path`: the quarterly RONI of the path; `step`: quarters since the start of the path; `in_path`: quarter
    inside the El Niño path.
  - Values are fractions (0.219 = 21.9%). They are relative changes, so they are the same for the real and the
    nominal price.
- `world_rice_shocks_episode_totals.csv`: by case and path, the total over the delivered quarters, Σ S / 4: the
  extra cost of rice imports as % of one year's import bill at the neutral price, with import volumes unchanged and
  spread evenly over the year. With the 90% range of the draws, the stress path's total, the number of ban quarters
  and the shock in each ban quarter with its range.

## Into DEFINE-PH
The El Niño rice import price shock: it raises the food import bill (Eq. D99) and lowers the importers' margin
(Eq. D224). SOAS apply it to rice imports only, so it is not scaled by the share of rice in agricultural imports
(Eq. 2a of the price note is dropped; Alper, Nov 2026). SOAS run both cases: the no-ban case, and the ban case on its
own or together with the El Niño scenarios of the other channels.

## The two cases
- **No ban, S = 0.** A sustained one-unit rise in RONI changes the real price by -3.0%
  (90% interval -7.2 to 1.3, p = 0.25), and the sign depends on the
  timing of the response: the two best timings fit almost equally well and give opposite signs. The RONI coefficient
  is therefore set to zero (Alper, 3 Dec 2026): apart from export bans, El Niño has no robust effect on the world
  rice price.
- **Ban.** S = (1 + S_no ban) exp(λ_b b) − 1 = exp(λ_b) − 1 in each ban quarter, since S_no ban = 0: it depends
  only on the ban coefficient, and the insignificant RONI effect does not enter it. It is a separate stress scenario,
  not an effect of El Niño, since bans are no more frequent in El Niño quarters. A ban was in force in 11.1% of El Niño quarters (RONI ≥ 0.5) and 11.4% of the others, 1960–2025. It can be combined with the
  El Niño scenario, as in 2023, when India's ban was partly a response to expected El Niño losses.

## The ban: definition, estimate and duration
- **Definition.** The ban indicator of Eq. 1 is 1 in any quarter in which India, Thailand or Viet Nam had a ban in
  force, on any day of the quarter, on exports of its main traded rice (for India, non-basmati white rice)
  (`data/prices/rice_export_bans.csv`: the IFPRI tracker from 2007, the literature before).
- **Estimate.** λ_b = 0.198 in the main specification (Newey–West s.e. 0.067,
  p = 0.003), so exp(λ_b) − 1 = 21.9% in each ban quarter: 90% bootstrap range
  2.6 to 39.9%, Newey–West 95% interval 6.9 to
  39.1%. It is the average effect over the 30 ban quarters of 1960–2025. Split by exporter, the effect comes from bans by India alone (34.6%, 12 quarters) and by several exporters at once (29.0%, 9 quarters, 2007–09); short bans by Thailand or Viet Nam alone (9 quarters) show none (3.3%, p = 0.74). The ban case therefore represents a ban by India, or by several large exporters at once.
- **Duration.** The ban lasts for the quarters of the path with RONI ≥ 0.5: 1997-98: 4 quarters, 1997Q2–1998Q1; 2015-16: 4 quarters, 2015Q2–2016Q1; 2023-24: 3 quarters, 2023Q3–2024Q1; C3S forecast (Nov 2026): 4 quarters, 2026Q3–2027Q2; unit RONI +1 (4 quarters from Q3): 4 quarters, 2001Q3–2002Q2. India's bans lasted
  16 quarters from 2007Q4 and 5 quarters from 2023Q3. The shock is the same in every ban quarter, so a longer or shorter ban only changes the number of quarters
  in which it applies.

## Stress path
For each path, `S_stress` of the ban case is the mean quarterly path of the draws whose total over the delivered
quarters lies between the 92.5th and 97.5th percentiles of the totals (50 of the 1000 draws), as for labour. Each
draw has one λ_b for all its ban quarters, so here, unlike for labour, the stress path is close to the upper end of
the quarterly range (`S_p95`). The no-ban case has no stress path (zero).

## Paths
The El Niño quarters of 1997–98, 2015–16 and 2023–24, replayed, a unit path (RONI +1 for four quarters from Q3) and
the **C3S forecast of November 2026**, each continued through the quarters after the El Niño, as in the agricultural
delivery. In the forecast the quarterly RONI is the observed index where there is one (through 2026Q2), then the
median of the C3S members (Stage 1's path, `outputs/shared/path.csv`).

## Results in brief
- No ban: 0 in every path and quarter.
- Ban, C3S forecast: 21.9% (2.6 to
  39.9) in each of the 4 quarters 2026Q3–2027Q2;
  total 21.9% of a year's rice import bill (2.6 to 39.9), stress path
  40.3%. The same in 1997–98, 2015–16 and the unit path (4 ban quarters each);
  2023–24 has 3 ban quarters, total 16.5%.

## Caveats
- **The RONI effect is not robust, either way.** With the estimated coefficient the C3S forecast would give
  -7.3% in 2027Q2 (-19.6 to
  2.7); this is a sensitivity only (`S_roni_est` in
  `outputs/prices/world_rice/shocks.csv`). The checks that move the timing to longer lags give positive effects, two
  of them significant at 10%, and in 1997–98 and 2015–16 the price rose while the model predicts a fall, so a small
  positive effect cannot be ruled out.
- **The ban coefficient is an average** of India's bans, the multi-exporter episode of 2007–09 and short bans with no
  effect; the split by exporter rests on few episodes.
- **The duration of a ban is an assumption** (above).
- **The forecast's first path quarter has no ban.** 2026Q2 is inside the El Niño path, but its RONI (0.49) is just below 0.5, so the ban starts in 2026Q3. A ban from 2026Q2 would add one more quarter of the same size.
- **The forecast is above the record.** The forecast RONI peak is above anything in 1960–2025; it only sets which
  quarters have a ban.
