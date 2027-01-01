# NGCP monthly gross generation per plant type, January 2013 to September 2026

Source: National Grid Corporation of the Philippines (NGCP), "Gross Energy Generation Per Plant Type" workbook,
www.ngcp.ph/operations (file Attachment-Uploads/operations/Gross Energy Generation Per Plant Type.xlsx), downloaded
by Alper Aras on 1 January 2027 and kept here as `NGCP_Gross_Energy_Generation_Per_Plant_Type_2013_2026.xlsx`
(one sheet per year, exported from Apple Numbers).

| File | Content |
|---|---|
| `ngcp_monthly_generation_by_plant_type_2013_2026.csv` | Long table: `month`, `grid` (Luzon, Visayas, Mindanao, Philippines), `plant_type` (Coal, Diesel, Gas Turbine, Geothermal, Hydro, Combined Cycle / Natural Gas, Natural Gas, Thermal, wind, solar, biomass, bio-gas, battery, and `Total`), `gross_generation_mwh`. 4,801 rows |
| `ngcp_monthly_hydro_gwh_by_grid_2013_2026.csv` | **Series for the model.** Monthly hydro generation (GWh) by grid and in total, 165 months |
| `parse_ngcp_generation.py`, `make_hydro_wide.py` | Rebuild the two tables from the workbook |

Checks:
- In every grid-month the plant types add up to the grid total. The Philippines total equals the sum of the three
  grids except April-June 2022 (differences of 0.3-0.6% in NGCP's own sheet).
- Hydro against DOE monthly gross generation (grid coverage, `../doe_monthly_gross_generation_2020_2025.csv`), annual
  ratio NGCP/DOE: Luzon 0.97-1.01, Mindanao 0.99-1.01, Visayas 0.92-1.01 (Visayas hydro is very small).
- October-December 2026 are not yet reported (zeros in the sheet) and are left out.

Caveats:
- Coverage changes in 2021: up to 2020 NGCP counts plants connected to its transmission system; from 2021 it also
  counts embedded generation that it monitors. For hydro the effect looks small (the DOE comparison holds in both
  periods), but treat 2020/2021 as a possible break for other plant types.
- Hydro includes pumped storage (Kalayaan) where NGCP counts it as hydro; the sheet does not separate it.
- Hydro capacity grew over the period, most in Mindanao; compare El Niño years with nearby years or scale by capacity.

Hydro generation in the dry season (March-June, GWh), Luzon / Mindanao: 2015 944 / 1,310; 2016 1,172 / 791;
2017 1,473 / 1,253; 2019 1,240 / 700; 2023 1,137 / 1,466; 2024 963 / 1,370; 2025 1,551 / 2,047.
