# en_shock — El Niño shock framework, Philippines (UNDRR)

Produces quarterly El Niño shocks for the DEFINE-PH macro model through three channels:
agriculture (food production), labour productivity (heat) and electricity (demand and
price). Driver: RONI (NOAA); the DMI is a variant (see each channel). Deadline for results: 30 Jan 2027;
rolling delivery agreed: agriculture ~8 Dec 2026, electricity by 18 Dec 2026.
Scope frozen from 1 Dec 2026 (Ginevra): only the v5 update with what Alper agreed, and the electricity fit on
the BSP data. New requests or checks go to the next round.

## Reference documents (local only, in docs/ — gitignored, never commit)
- docs/Reply_to_Van_Ge.docx — Alper's reply (Oct 2026) defining the AGREED SCOPE and
  methods for all three channels. This is the most recent and authoritative reference.
- docs/UNDRR_comments_DEFINE-PH_manual_VT.docx — UNDRR comments on the DEFINE-PH manual:
  how the El Niño shocks plug into the model (comment numbers referenced below).
- El Niño paper (Bringing El Niño into the Central Bank's Macro-Financial Framework) —
  methodological background; "paper eq. X" refers to it.
- The DEFINE-PH manual is confidential and NOT in this repo; refer to model equations by
  number only.
- Methodology v5 (~/Desktop/ENSO_IOD_Methodology_DEFINE-PH_track_full_v5_AA.docx, confidential, not in repo)
  is the working reference; docs/methodology_change_log.md records every change to it as proposed or
  agreed (Alper's decisions of 27 Nov and 2 Dec 2026). v5 holds only what Alper agreed; proposed items
  are documented in the agriculture write-up (section 2.7) until confirmed.
- SOAS's DEFINE-PH equations (Nov 2026, Desktop, confidential) say how each shock enters the model.
- Order of precedence: Alper's latest decisions (change log) > v5 > Alper's Oct reply > UNDRR comments
  > paper.

## Team split
- Agriculture: Van = stage 1 of the two-stage approach (RONI -> regional weather, also the input to
  labour and electricity); Ginevra = direct model and stage 2 (weather -> production).
- Electricity: Ginevra (demand and price fit); Van provides the CDD by grid from stage 1.
- Labour: Van (services assumptions reviewed by the labour lead).
- Prices: Van (world rice price, total food price response, F8 pass-through).
- Shared: climate-index loader, ERA5 processing, uncertainty method (Van's paired bootstrap
  replicates, dev_Van e93de77), output format.

## Channel 1 — Agriculture
Output: quarterly share of planned production lost, one shock for each of DEFINE-PH's five
food types (SOAS equations Nov 2026, Section 4.1; confirmed by Alper 27 Nov 2026):
- rice = irrigated + rainfed palay (estimated separately, combined with production shares);
- corn = white + yellow;
- vegetables = VR calorie index (vegetables, root crops, pulses: mung bean, potato, cabbage,
  eggplant, tomato, bitter gourd, onion, sweet potato, cassava);
- fruits = PF calorie index (banana, pineapple, mango, calamansi);
- other food = no El Niño production shock (zero).
Nothing is combined across crops (the old VR + PF and two-food-type fallback are dropped).
Rice also carries an upper bound (estimated without the Luzon quarters of late 2015).
Net effects are the main shocks (for runs with DEFINE-PH's supply response off); gross = net for rice,
vegetables and fruits; for corn a timing-adjusted gross series (`corn_gross_timing_adjusted`: losses kept,
the harvest-shift gain right after a loss quarter kept up to that loss, other gains dropped; Alper 2 Dec).
Paths: 1997-98, 2015-16, 2023-24, a unit path, and the C3S forecast, which starts at the onset 2026Q2
(the 2025-26 La Nina before it left out of the path and the lags; Alper 2 Dec).
Calories: our FNRI Excel (data/agriculture/FNRI_calorie_factors_DEFINE-PH.xlsx) feeds DEFINE-PH for all
food types and the CAT rice shocks; any later change is sent to SOAS (Alper 2 Dec).
Method:
- Outcome is PRODUCTION, not yield. Regions rebuilt from provinces with fixed boundaries.
- Direct model (main): log production on region effects, region-specific seasonals and
  smooth trends, lagged RONI (El Niño and La Niña separately), constrained lag profile,
  typhoon/flood controls (needed to avoid double counting with CAT, comment 4); rice effect
  changes from 2000, corn's does not. RONI only: DMI dropped for agriculture and Stage 1
  (agreed with Alper 27 Nov 2026), kept as a variant and for stress scenarios.
  Lags ~4 quarters for rice/corn, longer for the vegetable-and-fruit index.
- Two-stage (check): stage 1 RONI -> regional weather (ERA5, from 1950; one fixed lag set, target
  month + 6 months before, agreed 2 Dec, change log B6); stage 2 weather -> production (regression vs
  gradient boosting, compared out of sample; compact boosting chosen, proposed). Combine by SIMULATION
  (draw weather outcomes, average losses). v5 Section 3.5 rule: two-stage becomes the upper end of the
  range only if above the direct 90% range; so far inside it for every path, so the direct approach is
  delivered. Not applicable to vegetables and fruits (weather adds no out-of-sample skill).
- Reliability flag: mark scenario results where simulated weather goes beyond the
  extremes observed in the production period (by region and quarter).
Data: PSA OpenSTAT 2E4EVCP0 / 2E4EAHC0 (palay and corn by ecosystem/croptype, province,
quarterly, 1987–); vegetable/fruit crops quarterly from 2010; PSA annual 1990–2009 and
DA damage records for validation only.

## Channel 2 — Labour productivity
Output: quarterly productivity loss for agriculture, electricity and other sectors.
Method: ERA5 hourly -> WBGT (Liljegren outdoor, Bernard indoor; cross-check pywbgt
vs PyWBGT) -> El Niño effect on WBGT -> Hothaps loss functions (Kjellstrom 2018 /
Bröde 2018; heavy/moderate/light) hourly -> daily loss -> quarterly average.
Sectors: agriculture outdoor heavy; electricity indoor moderate; other = construction
(outdoor heavy) + industry (indoor moderate) + services (indoor light), weighted by LFS
employment. Dasgupta et al. (2021) as sensitivity. Deliver per quarter (comment 3.5.2).
DMI: kept in labour and electricity until tested there; kept only if it improves
out-of-sample predictions (Alper, 27 Nov 2026).
SOAS: the heat shock lowers productivity only in its own quarter, so Eq. 13a of the heat-productivity
note is not needed (coefficient 0.7566, negative inputs accepted). Full shock = upper bound on the extra
labour cost, zero = lower bound; SOAS run both (Alper 2 Dec).

## Channel 3 — Electricity
Outputs: the rise in the marginal generation price (DEFINE-PH Eq. 168) as ONE national spot-price
series (the model has no grids), central value and range. SOAS: theta = 0.11 is theirs (ours a check
only); the demand shock is not a model input. Hydropower dropped.
Method: RONI -> CDD (Van's stage 1, ERA5, population-weighted, by grid; paired bootstrap ranges) ->
daily spot price on CDD with a reserve-margin interaction (available capacity), fuel prices as controls,
censoring at the WESM caps -> quarterly values. Fit on the BSP/IEMOP history (promised by 15 Dec 2026).
DMI kept only if it improves out-of-sample prediction. The forecast CDD must start at the onset
2026Q2, as for agriculture (asked of Van 2 Dec).
Fallback if El Niño -> CDD is too weak: scenario assumptions based on 2024.

## Food price response (Van; SOAS equations Nov 2026, agreed by Alper 27 Nov)
Price note in v5, Section 3: Equation (3) = food CPI relative to overall CPI on lagged RONI (food and
rice separately), controls oil, exchange rate, Rice Tariffication Law dummy, typhoon/flood exposure
(national series from scripts/build_national_hazard_controls.py, food weights with the FNRI factors);
total response E_q (Eq. 4). SOAS prefer endogenous prices and want E_q (quarterly profile) as a check;
the residual R_q = E_q - M_q (Eq. 5) only as a last resort. F8 pass-through: Van.

## World rice price shock (in scope: Van, agreed with Alper Nov 2026)
Price note in v5, Section 2: Equation (1) = Thai 5% broken export price (World Bank, 1960–;
Viet Nam 5% and FAO index as checks) on lagged RONI, controls fertiliser, crude oil and an
export-ban indicator. Indicator = 1 in quarters with a ban on main rice types by India,
Thailand or Viet Nam (Thailand 1973–74 from the literature; 2008; Viet Nam 2020; India Jul
2023–Sep 2024; robustness: India from Sep 2022). No typhoon/flood controls in this equation.
Delivery: quarterly % change in the world rice price vs baseline, main shock (no ban) and
upper estimate (+ ban effect); SOAS applies it to rice imports only (no rice-share scaling).

## Not in current scope (to be confirmed with Alper)
El Niño public spending.

## Data
- data/ holds raw inputs: read-only, never modify. Write derived data to data/processed/.
- Climate indices: RONI from ERSST (main; from 1950); OISST and legacy ONI for robustness
  only. DMI: dmi_had. Treat -9999 as missing. Check whether a file is monthly relative
  Niño-3.4 or the 3-month RONI before use.
- ERA5 single levels (Copernicus CDS), 0.25 deg grid, for all weather variables (not ERA5-Land): monthly
  means and hourly files (era5_YYYY_MM.nc, on Van's Azure Blob container); Stage 1 keeps the 349 cells
  with land fraction >= 0.5. No PAGASA station requests.
- One shared loader for climate indices and ERA5 (src/climate/), used by every module.

## Conventions
- Python; reusable code in src/, exploration in notebooks/, figures and tables in outputs/.
- Every result must be reproducible from data/ by re-running scripts or notebooks.
- Climate indices are common to all regions and autocorrelated: use Driscoll–Kraay or
  quarter-clustered SEs, never naive p-values.
- Nonlinear steps (two-stage, WBGT loss, price curve): simulate and average outcomes,
  never plug in average conditions.
- Uncertainty: one shared method (block bootstrap by year, or Bayesian draws).
- Output format for DEFINE-PH: quarterly shocks, central value plus range.
- Never add the DEFINE-PH manual, the UNDRR comments, Alper's reply or any BSP material
  to the repo (confidential).