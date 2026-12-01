# World rice price shock (price note, Section 2)

The world rice price shock of the DEFINE-PH methodology (v5, price note "El Niño and food prices", Section 2, Eqs. 1–2a): how much an El Niño raises the real world rice price, quarter by quarter, for a RONI path. It uses the same direct approach as the crop models on `ginevra-agriculture`: lagged RONI with a binomial lag profile (K = 6 quarters, timing chosen by profile estimation), Newey–West errors and a block bootstrap for the range. RONI only, as agreed for all channels.

## Run

Step 08 of the main run (needs numpy, pandas, openpyxl; matplotlib for the figures):

```bash
python scripts/08_prices.py                    # Eq. 1 with its checks and validation, then Eq. 2 with its range (about a minute)
python scripts/08_prices.py --reps 200         # a quicker bootstrap; --block-years sets the block length (default 5)
python scripts/08_prices.py --ban-form share   # ban variable as the share of the quarter's days (outputs/prices/world_rice_ban_share/)
python scripts/08_prices.py --ban-form both    # both forms of the ban variable, one after the other
```

The two parts are `scripts/helpers/prices_estimate_rice.py` and `scripts/helpers/prices_shocks_rice.py`; each also runs alone. The shocks include the C3S forecast path of Stage 1 (`outputs/shared/path.csv`, step 04) when it is there; `prices_shocks_rice.py --no-forecast` leaves it out. Run step 08 again after each new forecast.

## Method

**Eq. (1), estimation.** For the quarterly log real price of Thai 5% broken white rice, 1960Q1–2025Q4:

$$\ln p_q = \alpha + B^R \sum_{j=1}^{K} w_j(\theta^R)\,\mathrm{RONI}_{q-j} + \lambda_u \ln \mathrm{urea}_q + \lambda_o \ln \mathrm{oil}_q + \lambda_b B_q + s_{\mathrm{qtr}(q)} + \tau t_q + e_q$$

- $p$, urea and oil: World Bank Pink Sheet prices in US dollars, deflated by the MUV index.
- $\mathrm{RONI}_q$: the quarterly mean of the monthly relative Niño-3.4.
- $s$: quarter-of-year effects; $t$: a linear trend in decades from 2000.
- $B_q$: the export ban variable. **Main form:** 1 if India, Thailand or Viet Nam had a ban on its main traded rice in force on any day of quarter $q$, else 0. **Check:** the share of the quarter's days with at least one such ban in force (`--ban-form share`).
- **Lag weights (binomial profile, A5),** with $K = 6$ quarters:

$$w_j(\theta) = \binom{K-1}{j-1}\,\theta^{K-j}\,(1-\theta)^{j-1}, \qquad \sum_j w_j = 1$$

  $\theta$ near 1 puts the weight on lag 1, and $\theta$ near 0 on lag $K$. The mean lag is $1 + (K-1)(1-\theta)$ quarters.
- **Timing ($\theta^R$, A6):** chosen on the grid 0.05, 0.10, …, 0.95 by profile estimation, i.e. the value with the smallest residual sum of squares. Given $\theta^R$, the equation is OLS.
- **Standard errors:** Newey–West (Bartlett), bandwidth $\lfloor 4(T/100)^{2/9} \rfloor$.

Because the weights sum to one, a sustained +1 RONI changes the real price by $e^{B^R} - 1$.

**Eq. (2), the shock for a RONI path $\mathrm{RONI}^S$.** The controls are held at their neutral values, so the shock excludes export bans. Quarters before and after the path have RONI = 0 (scenarios), or the observed RONI before the path (the forecast):

$$S_q = \exp\!\Big(B^R \sum_{j=1}^{K} w_j(\theta^R)\,\mathrm{RONI}^S_{q-j}\Big) - 1$$

**Upper estimate.** The same with an export ban added in the El Niño quarters of the path: $B^S_q = 1$ in every path quarter of a scenario, and in the forecast quarters with RONI ≥ 0.5. The note does not say how long a ban lasts.

$$S^{\mathrm{ban}}_q = \exp\!\Big(B^R \sum_{j} w_j(\theta^R)\,\mathrm{RONI}^S_{q-j} + \lambda_b B^S_q\Big) - 1$$

**Eq. (2a), into DEFINE-PH.** $S^{\mathrm{imp}}_q = S_q \cdot v^{\mathrm{RICE}}\,\mathrm{IMP}^{\mathrm{RICE}}_q / \mathrm{IMP}^{\mathrm{AGR}}_q$. Rice's share of real agricultural imports comes from the model (SOAS); the shock delivered here is $S$.

**Range.** A moving-block bootstrap over calendar years (blocks of 5 years drawn with replacement, 1,000 replications) re-estimates Eq. (1), $\theta^R$ included, in every draw. The 5th and 95th percentiles of $S$ across draws give the 90% range.

**Paths.**
- **The C3S forecast:** Stage 1's path (`outputs/shared/path.csv`). Each month takes the observed monthly RONI where there is one (the scale Eq. 1 is fitted on); the remaining months come from the path, i.e. the median of the 100 C3S members (centred 3-month means), then the tail that decays to zero in 3 months and stays at zero for 12. Quarters are the means of their three months. The $1+K$ quarters before the path take the observed RONI, so its lags see the observed indices, as Stage 1 does.
- **The three episodes:** 1997–98, 2015–16 and 2023–24, each replayed over its quarters with RONI ≥ 0.5.
- **A unit path:** RONI +1 for four quarters.

## Inputs

| File | What | Source |
|---|---|---|
| `data/prices/CMO-Historical-Data-Monthly.xlsx` | Thai 5% (main price, from 1960), Viet Nam 5% (check, from Dec 2003), urea (from 1960), DAP (from Jan 1967), crude oil average | World Bank Pink Sheet, sheet "Monthly Prices" |
| `data/prices/CMO-Historical-Data-Annual.xlsx` | MUV index, the deflator (annual, 1960–2025) | World Bank Pink Sheet, sheet "Annual Prices (Real)" |
| `data/prices/fred_CPIAUCNS.csv` | US CPI, the alternative deflator of one check | FRED, series CPIAUCNS |
| `data/prices/rice_export_bans.csv` | Rice export bans, one row per ban, with sources; column `dataset` says where each row comes from | IFPRI Food and Fertilizer Export Restrictions Tracker from 2007, compiled by hand (`vans_rice_export_restrictions.csv`), and bans before 2007 from the literature (`vans_rice_export_bans_pre2007.csv`); merged, the two files are not edited |
| `data/indices/roni/roni_nino34_monthly_ersst.csv` | RONI (monthly relative Niño-3.4), averaged to quarters | NOAA CPC; same file as the crop models |
| `data/indices/dmi/dmi_had.csv` | DMI, only for the DMI variant check | NOAA PSL |

## Outputs (`outputs/prices/world_rice/`)

| File | Content |
|---|---|
| `shocks.csv` | **The deliverable.** Shock `S` by path and quarter (path quarters and the 6 after), its 90% range (`S_p05`, `S_p95`), and the upper estimate with an export ban (`S_upper_ban`, with the ban in the quarters where `ban_quarter` is True). Values are fractions (−0.072 = −7.2%). Paths: the C3S forecast (`C3S forecast (...)`), the three episodes and the unit path |
| `summary_estimation.txt`, `summary_shocks.txt` | Readable summaries of both runs |
| `coefficients.csv`, `lag_profile.csv`, `profile.csv` | Eq. 1 coefficients, the lag weights, and the fit for each timing parameter |
| `checks.csv` | The note's checks (year-on-year changes, lagged price, Viet Nam 5%, from 1990, test after 1990) and further ones |
| `validation.csv`, `validation_2026.csv` | Each episode left out and predicted (note Section 4); real-time check for 2026 |
| `shocks_bootstrap.csv`, `shocks_block1_check.csv` | Every bootstrap draw; the range with 1-year blocks as a check |
| `figure_price.png`, `figure_shocks.png`, `estimation_data.csv` | Figures and the quarterly estimation data |

## Results (run of 1 December 2026; ban variable: any day; November 2026 C3S forecast)

**Eq. (1).** n = 264 quarters, R² = 0.628.

| Term | Coefficient | s.e. | p | In % |
|---|---|---|---|---|
| $B^R$ (sustained +1 RONI) | −0.0298 | 0.0268 | 0.27 | −2.9 (90%: −7.1 to +1.4) |
| $\theta^R$ (mean lag 1.25 quarters; weight 0.77 on lag 1, 0.20 on lag 2) | 0.95 | | | grid edge |
| ln urea | 0.512 | 0.069 | <0.001 | |
| ln oil | −0.165 | 0.060 | 0.006 | |
| Ban quarter, $\lambda_b$ | 0.159 | 0.070 | 0.02 | +17.3 |
| Trend (per decade) | −0.076 | 0.023 | 0.001 | |

With the share of days as the ban variable: $B^R$ −2.8% (p = 0.28), ban +25.2% for a fully banned quarter, R² 0.637.

**The RONI effect is not identified.** The profile over $\theta^R$ has two minima less than 0.5% apart in the sum of squares:
- a long lag ($\theta^R$ ≈ 0.1, mean about 5 quarters), with a small rise of about +3%;
- a short lag ($\theta^R$ = 0.95), with a small fall of about −3%.

Small changes to the ban variable move the choice between them. The earlier restriction file gave +3.0% ($\theta^R$ = 0.15). Adding the pre-2007 Viet Nam bans, or starting India's 2022–24 ban in July 2023, gives about −2.7%. The checks with a long lag are positive: year-on-year changes +3.9% (p = 0.09), lagged price +19.5% long run (p = 0.09), DAP +4.3%, US CPI +3.2%. No version is significant at 5%. Read the shocks below with their ranges: the bootstrap draws take both timings ($\theta^R$ from 0.05 to 0.95).

**Eq. (2), the C3S forecast.** Shock in %, with the 90% range; RONI is the quarterly mean used in Eq. (2).

| Quarter | RONI | $S$ | 90% range | $S^{\mathrm{ban}}$ |
|---|---|---|---|---|
| 2026Q1 | −0.76 | +2.7 | −5.4 to +7.9 | +2.7 |
| 2026Q2 | 0.49 | +2.4 | −5.8 to +7.3 | +2.4 |
| 2026Q3 | 1.66 | −0.6 | −5.1 to +2.0 | +16.6 |
| 2026Q4 | 2.81 | −4.0 | −10.9 to +0.4 | +12.6 |
| 2027Q1 | 2.47 | −7.2 | −19.3 to +0.7 | +8.8 |
| 2027Q2 | 1.07 | −7.2 | −19.8 to +2.9 | +8.8 |
| 2027Q3 | 0 | −4.1 | −12.1 to +7.6 | −4.1 |
| 2027Q4 | 0 | −0.8 | −4.3 to +13.4 | −0.8 |
| 2028Q1 | 0 | −0.1 | −3.6 to +17.8 | −0.1 |
| 2028Q2 | 0 | 0.0 | −1.2 to +18.6 | 0.0 |
| 2028Q3–2029Q4 | 0 | 0.0 | up to +12.3 (2028Q3) | 0.0 |

- **2026Q1–Q2: +2–3%.** The lags still see the 2025–26 La Niña.
- **2027Q1–Q2: −7% at the trough.** El Niño peaks at RONI 2.8 in 2026Q4.
- **The upper ends of the ranges rise in 2027Q4–2028Q3, to +13–19%.** These are the long-lag draws, which put the El Niño effect 4–6 quarters later and with a positive sign. That is the timing question above, not noise.
- **Export bans** add +17% in each quarter with RONI ≥ 0.5 (2026Q3–2027Q2), if one is imposed.

**Check against 2026.** For the quarters already observed, the model predicted +2.7%, +2.4% and −0.6% for 2026Q1–Q3. The price was 6.7% and 5.3% below 2025Q4 in Q1 and Q2, then 32.6% above it in Q3 (`validation_2026.csv`).

**The episodes** (largest shock and its quarter): 1997–98 −6.2% (1998Q1), 2015–16 −5.8% (2016Q1), 2023–24 −3.7% (2024Q1), unit path −2.9%. The upper estimates are +10% to +17% in the path quarters. Every number here comes from `summary_estimation.txt` and `summary_shocks.txt`, and changes when step 08 is run again.

## Choices to confirm

- **Timing of the RONI effect (to decide with Alper).** $\theta^R$ is estimated, and its two near-equal optima give opposite signs (see Results). The alternatives are to fix a long lag in advance, from the harvest channel, or to report both timings.

- **Fertiliser control: urea alone from 1960.** The note names fertiliser prices; DAP starts only in January 1967, and requiring it would start the sample in 1967 and drop the 1963 and 1965–66 El Niños. DAP is added as a check from 1967 (`CONTROLS_WITH_DAP` in `world_rice.py`), next to the main model on the same years.
- **Export bans: India, Thailand and Viet Nam, main traded rice only (agreed with Alper, Nov 2026).** The indicator is 1 in any quarter in which one of the three had a ban in force (`ban_indicator` in `world_rice.py`). India's main traded rice is non-basmati white rice: its broken-rice ban and 20 % duty of September 2022 enter only the robustness check *India's restriction from Sep 2022*. Bans by other countries stay in the file and enter only the check *bans of all countries and rice types*. Limitations: the indicator covers bans on main rice types by the three largest exporters, and dates before 2007 are compiled from the literature rather than from the IFPRI tracker.
- **Deflator: MUV** (the note says "a world price index"); annual, interpolated to quarters and extended through 2026 at its 2025 growth. US CPI is an added check.
- **Bootstrap: moving blocks of 5 years**, not single years as for the crops, because the price moves in long swings (residual autocorrelation 0.84); 1-year blocks are reported as a check.
- **Upper estimate: the ban lasts for the quarters of the path.** The note does not say how long.
- **FAO All Rice Price Index: not used.** FAO only publishes 2022–2026 in its dashboard, which holds one El Niño.
- **Eq. 2a** needs rice's share of real agricultural imports in DEFINE-PH (SOAS); the shock here is S, to be multiplied by that share.
