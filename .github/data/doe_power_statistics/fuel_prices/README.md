# Monthly fuel prices for the electricity model, January 2000 to November 2026

Source: World Bank Commodity Price Data (the "Pink Sheet"), monthly prices in nominal US dollars, workbook
`CMO-Historical-Data-Monthly.xlsx`, version "Updated on December 02, 2026" (data to November 2026), official page
www.worldbank.org/commodities. The World Bank site is not reachable from the working environment, so the workbook was
taken from a public copy in the GitHub repository mcvelcarrera/commodity-common-factor-prices (data/raw/) and kept here
as `WorldBank_CMO_Historical_Data_Monthly_Dec2026.xlsx`. That copy has one extra sheet ("Mismatch Details") added by
the repository owner; the "Monthly Prices" sheet is used unchanged.

Checked against the World Bank's own published figures: Australian coal for February-April 2026 (118.4, 138.6, 130.9
$/mt, May 2026 Pink Sheet) and the 2024 and 2025 annual averages of Australian coal (136.1, 108.4) and Brent (80.7,
69.0) all match (2024 coal 136.2 from the monthly values, rounding).

`worldbank_monthly_fuel_prices_2000_2026.csv` (323 months, no gaps): `crude_oil_avg_usd_bbl` (average of Brent,
Dubai, WTI), `brent_usd_bbl`, `dubai_usd_bbl`, `wti_usd_bbl`, `coal_australia_usd_mt` (Newcastle, 6,000 kcal/kg, the
usual benchmark for Philippine coal imports), `coal_south_africa_usd_mt`, `natgas_us_usd_mmbtu`,
`natgas_europe_usd_mmbtu`, `lng_japan_usd_mmbtu` (the usual proxy for Asian LNG import prices). Rebuilt by
`extract_fuel_prices.py`. Prices are in US dollars; convert with the PHP/USD rate for peso costs.

Use in the model: cost controls in the WESM price equation (coal about 60% of Philippine generation; natural gas from
Malampaya and, since 2023, imported LNG; oil for peaking and off-grid).
