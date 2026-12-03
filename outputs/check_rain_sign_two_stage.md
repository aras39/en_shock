# Two-stage totals with and without the 10 wetter-observed region-months (diagnostic)

Van's rainfall sign check (dev_Van 40db708, rainfall_sign_check_16regions.csv, copied untracked to
data/reference/van/40db708/): RONI model, region-months with obs_el_nino_wetter and not
model_el_nino_wetter (10: June in XII and BARMM, July in VII-XIII and BARMM).

|                                               |   as delivered |   rain neutralised |   all water neutralised | direct (90% range)   |
|:----------------------------------------------|---------------:|-------------------:|------------------------:|:---------------------|
| ('corn', '1997-98')                           |           9.18 |               9.17 |                    9.13 | 9.1 (-5.6 to 16.6)   |
| ('corn', '2015-16')                           |           8.83 |               8.85 |                    8.81 | 8.4 (-5.6 to 15.9)   |
| ('corn', '2023-24')                           |           4.58 |               4.59 |                    4.58 | 5.2 (1.3 to 8.3)     |
| ('corn', 'C3S forecast (Nov 2026)')           |          10.06 |              10.05 |                   10    | 9.6 (-11.1 to 20.1)  |
| ('corn', 'unit RONI +1 (4 quarters from Q3)') |           4.65 |               4.62 |                    4.6  | 6.9 (-5.9 to 12.9)   |
| ('rice', '1997-98')                           |           6.17 |               6.16 |                    6.09 | 5.7 (-0.3 to 13.7)   |
| ('rice', '2015-16')                           |           5.75 |               5.75 |                    5.68 | 5.4 (-0.3 to 12.9)   |
| ('rice', '2023-24')                           |           2.75 |               2.76 |                    2.73 | 2.9 (0.6 to 5.7)     |
| ('rice', 'C3S forecast (Nov 2026)')           |           7.69 |               7.67 |                    7.6  | 6.8 (-1.0 to 16.7)   |
| ('rice', 'unit RONI +1 (4 quarters from Q3)') |           3.05 |               3.04 |                    2.99 | 3.4 (-0.3 to 9.5)    |

Any two-stage total above the direct 95th percentile: False
