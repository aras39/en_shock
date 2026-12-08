# Data for the F8 pass-through estimate

Built 1 December 2026. Monthly data, 1991 onward. Location: `en_shock/data/prices/`.

| File | What it holds | Coverage |
|---|---|---|
| `psa_rice_imports_monthly.csv` | Rice import value (CIF, USD), net quantity (kg), unit value, quality flag, Vietnam/Thailand split | Jan 1991 – Sep 2026 |
| `bsp_php_per_usd_monthly.csv` | PHP per USD, monthly average (BSP) | Jan 1990 – Oct 2026 |
| `rice_tariff_monthly.csv` | Trade regime, MAV, MFN in/out-quota, ASEAN and applied tariff, legal basis | Jan 1991 – Nov 2026 |
| `rice_policy_events.csv` | 22 dated rice trade and price policy events, with sources | 1995 – Nov 2026 |
| `rice_policy_monthly.csv` | Monthly policy variables built from the events (share of days in force) | Jan 1991 – Nov 2026 |
| `f8_inputs_monthly.csv` | The above merged: unit value in USD and PHP, landed cost with tariff, dummies | Jan 1991 – Oct 2026 |
| `scripts/helpers/fetch_psa_rice_imports.py` | Re-downloads the PSA tables (for the Oct 2026 release and later) | — |

## 1. Rice imports (PSA OpenSTAT)

**Source.** PSA OpenSTAT, International Merchandise Trade Statistics, three tables per year:
"Monthly CIF Value of Philippine Import" (USD), "Monthly Quantity of Philippine Import" (net, kg) and
"Monthly Gross Kilo of Philippine Import" (kg). Pulled through the PxWeb API on 1 Dec 2026, all 108 tables (1991–2026).

**Codes.** HS/AHTN 1006 from January 2007. Before that PSA uses its SITC-based PSCC codes: 0421 paddy,
0422 husked, 04231 milled, 04232 broken. `classification` records which.

**Rules.**
- Totals cover husked, milled and broken rice. Paddy (1006.10 / 0421, mostly hybrid seed at about $3,000/t) is left out.
- `qty_kg` is net quantity. PSA left net quantity blank for every rice line in **September 2024**, so that month uses gross kilos (which equal net quantity in the months where both exist). Flagged `qty_from_gross_kilos`.
- `unit_value_usd_per_t = cif_usd / qty_kg_matched × 1000`. Here `qty_kg_matched` is the quantity of code × country cells that also carry a value. This rule handles two PSA quirks:
  - In 1997, 2002–04 and 2014–15, PSA books the value and the quantity of the same shipments under different partner countries (e.g. April 2015: value under Vietnam, quantity under Thailand). Totals agree; cells don't. `share_value_without_qty_same_cell` shows how much this happens each month.
  - In 2012, the value table is missing rows that the quantity table has. Those quantities are dropped. All twelve 2012 months are flagged (seven with more than 10% of tonnes lacking a value, five with 4–9%), and 2012 is best left out or treated with care.
- **October 2026** is not released yet (all blank in PSA's table). Rerun `scripts/helpers/fetch_psa_rice_imports.py` after release.

**`uv_flag`.** `ok` (313 months), `low_volume_lt_5kt` (93), `no_imports` (10), `qty_without_value_gt_10pct` (7, all 2012),
`check_2012_value_qty_mismatch` (5), `qty_from_gross_kilos` (1). Low-volume months are mostly 1991–2007 and the off-season
months of the NFA era, when unit values reflect a few specialty shipments.

**Checks.** Annual volumes: 3.11 Mt (2019), 3.85 Mt (2022), 4.74 Mt (2024), 3.47 Mt (2025). These are in line with reported
totals (about 4.7–5 Mt in 2024 per DA; 3.37 Mt reported for 2025).

Unit value against the World Bank Pink Sheet (Vietnam 5% from 2004, Thai 5% before), `ok` months only:

| Period | Median of unit value ÷ export quote | Likely reason |
|---|---|---|
| 1995–1997 | 0.98 | |
| 1998–2007 | 1.13 | CIF includes freight and insurance |
| 2008–2010 | 1.43 | NFA government-to-government contracts priced during the 2008 spike, delivered later |
| 2011–2019 | 1.03 | |
| 2020–2024 | 0.85 | CIF below FOB: lagged contracts, lower grades (25% broken), or under-declared customs values |
| 2025–2026 | 1.16 | |

CIF should normally sit above FOB, so the 2020–24 gap matters for the first link (world price → import price). Comparing with BOC's own valuations would help tell these causes apart.

## 2. PHP/USD (BSP)

BSP "Philippine Peso Cross Rates – Period Averages" (`pesocross.xlsx`, sheet *period ave monthly*, US dollar column).
Matches BSP Table 12 for 2022–2026 to the fourth decimal (a few months differ by 0.0001 from rounding). Monthly average of daily rates.

## 3. Rice tariff (`rice_tariff_monthly.csv`)

Each month takes the regime in force for most of its days.

- `applied_main_pct` is the rate on the bulk of commercial imports, which come from Vietnam and Thailand: the in-quota rate during the quantitative restriction (QR) period, and the lower of the ASEAN and MFN rates after March 2019. It is 50% (1995 – Jun 2005), 40% (Jul 2005 – 2014), 35% (2015 – Jun 2024) and 15% (Jul 2024 onward).
- **Before March 2019 the tariff was not a market price wedge for most imports.** The NFA imported most rice as a state trader. Its import duties were covered by government tax subsidies: DOF puts these at ₱187 billion over 2005–2015. For that reason `f8_inputs_monthly.csv` leaves `landed_php_per_kg_incl_tariff` empty before March 2019.
- **Open points:**
  - Out-quota rate for Jul 2017 – Feb 2019: 50% (USDA GAIN 2018) vs 40% (one news report).
  - The MAV ramp 1995–2005 is given only as end points (59,730 t → 119,460 t → 238,940 t).
  - 2026 is coded 15% throughout. That rests on statements for Q1 (USDA), early August (the safeguard petition "on top of the current 15%") and 9–11 November (Tariff Commission hearing). No quarterly circular after Q1 was found.
  - DA announced 20% from 1 (later 16) January 2026, but it was never implemented.

## 4. Policy events and monthly variables

`rice_policy_events.csv` lists each event with start and end dates, category, scope, legal basis and a source URL.
`rice_policy_monthly.csv` turns them into monthly variables, each the share of days in force (0–1):

| Variable | Events |
|---|---|
| `d_rtl`, `d_rtl_share` | Rice Tariffication Law, from 5 Mar 2019 (`d_rtl` = 1 from March 2019) |
| `qr_in_force` | Quantitative restriction / NFA import control, to Feb 2019 |
| `d_import_suspension` | EO 93 / EO 102: regular and well-milled rice, 1 Sep – 31 Dec 2025 (specialty rice still entered) |
| `d_price_ceiling` | EO 39 (5 Sep – 4 Oct 2023); EO 118 on imported 5% broken (13 May – 13 Jun 2026) |
| `d_spsic_restriction` | Import clearances withheld or tightened: Sep–Dec 2019, 20 Nov – Dec 2020, Sep – ~17 Nov 2026 (Vietnam, Thailand, Myanmar; dates approximate) |
| `d_import_volume_cap` | Jan–Feb 2026 reopening window (500,000 t of clearances) |
| `d_grade_restriction` | 5% broken imports halted, 1 Jul 2026 onward |
| `d_msrp_imported` | Suggested retail price on imported rice from 20 Jan 2025; empty after Jan 2026 (end date not found) |
| `d_food_security_emergency` | Declared 3 Feb 2025; empty after Feb 2025 (lifting date not found) |

**Not covered:**
- NFA-era interventions before 2017 (e.g. the 2008 crisis tenders and rationing).
- Export restrictions by suppliers (see `rice_export_bans.csv` in this folder).
- Typhoon and flood exposure.
- The pending rice safeguard case (event E19; no duty as of the latest sources).

## 5. Using these in F8

- $P^M$: `unit_value_php_per_kg` (CIF) or `landed_php_per_kg_incl_tariff` (from March 2019). Drop or interpolate flagged months.
- The post-2019 sample runs Mar 2019 – Sep 2026, 91 months.
- First link (world → import price): regress the log change of `unit_value_usd_per_t` on the Pink Sheet Vietnam/Thai 5% quote, then add PHP/USD.

## Sources
- PSA OpenSTAT PxWeb API: https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2L/IMT/
- BSP exchange rates: https://www.bsp.gov.ph/SitePages/Statistics/External.aspx?TabId=9 (`pesocross.xlsx`)
- World Bank Pink Sheet (check only): https://www.worldbank.org/en/research/commodity-markets
- WTO Schedule LXXV, WT/Let/1024: https://goods-schedules.wto.org/system/files/2020-08/1024_0.pdf
- Tariff and event sources: see `rice_policy_events.csv` and `legal_basis` in `rice_tariff_monthly.csv`
- DOF on NFA tax subsidies: https://business.inquirer.net/242719/rice-imports-tariff-kilo-prices-dof-department-of-finance-economy-trade

`scripts/helpers/fetch_psa_rice_imports.py` follows the same steps as the browser pull. It was tested on mocked PSA responses, not against the live API.
