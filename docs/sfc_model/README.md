# Philippines SFC macro-fiscal model: specification

Quarterly stock-flow consistent (SFC) macro-fiscal model of the Philippines, developed by UNDRR for the Department of
Finance (DOF), the Department of Budget and Management (DBM), the Bureau of the Treasury (BTr), the Office of Civil
Defense (OCD), PAGASA and other institutions.

## Files

- `PH_SFC_Model_Specification_Nov2026_original.docx`: the November 2026 specification.
- `PH_SFC_Model_Specification_tracked.docx`: December 2026 revision as Word tracked changes, with a comment giving the
  reason for each change.
- `PH_SFC_Model_Specification_clean.docx`: the same revision with all changes accepted.
- `scripts/edit_all.py`: rebuilds the tracked revision from the original, so every change is reproducible.
  `scripts/tbltools.py` is a helper it uses.
- `figures/waterfall.py`, `figures/figA1.dot`: sources of the redrawn Figure 1 (financing waterfall) and Figure A.1
  (solver workflow).

## Main changes in the December 2026 revision

- Ninth sector: social security institutions and insurers (GSIS, SSS, PCIC, private insurers), equations SI1 to SI5.
- BSP closes on its own liquidity instruments (Z); BSP dividends left out of the deficit (RA 11954).
- Catastrophe results (Oasis flood, KatRisk typhoon) enter as AAL baseline, return-period stress tests and Monte Carlo.
- El Niño enters as central, 1997-98-type and worst-case quarterly paths.
- Rice tariff rule of EO 105 with safeguard and import-suspension switches; RCEF earmark (RA 12078).
- Forward-looking inflation expectations, solved by the Fair-Taylor method.
- GOCC disaster liabilities (G16), National Tax Allotment (G17), demand surge in building costs (P12).
- New Section 6.4 on validation; hydropower removed.
- Public risk reduction investment (G18 to G20): protective capital lowers damage and downtime; paired runs with and
  without a programme give its benefit-cost ratio, macroeconomic return and fiscal leverage (Section 5), over Monte
  Carlo draws, with maintenance and the financing choice included.
