# Common timing parameter test: results

Built by `scripts/alper_common_timing.py` (see its docstring). Estimation uncertainty only.

## Central theta by selection

| selection        |   corn |   irrigated |   palay |   rainfed |
|:-----------------|-------:|------------:|--------:|----------:|
| rice_common      |   0.55 |        0.7  |     nan |      0.7  |
| rice_corn_common |   0.65 |        0.65 |     nan |      0.65 |
| separate         |   0.55 |        0.65 |     nan |      0.75 |

## Totals, % of a year's production (central, bootstrap 5th-95th)

| selection        | path                              | crop   |   central |    p05 |   p95 |   width |
|:-----------------|:----------------------------------|:-------|----------:|-------:|------:|--------:|
| rice_common      | 1997-98                           | corn   |      9.06 |  -5.6  | 16.56 |   22.16 |
| rice_common      | 1997-98                           | palay  |      5.83 |  -0.01 | 13.78 |   13.79 |
| rice_common      | 2015-16                           | corn   |      8.39 |  -5.58 | 15.87 |   21.45 |
| rice_common      | 2015-16                           | palay  |      5.54 |   0.04 | 13.06 |   13.02 |
| rice_common      | 2023-24                           | corn   |      5.19 |   1.32 |  8.26 |    6.94 |
| rice_common      | 2023-24                           | palay  |      2.97 |   0.71 |  5.78 |    5.06 |
| rice_common      | C3S forecast (Nov 2026)           | corn   |      9.65 | -11.1  | 20.07 |   31.18 |
| rice_common      | C3S forecast (Nov 2026)           | palay  |      6.99 |  -0.57 | 16.91 |   17.48 |
| rice_common      | unit RONI +1 (4 quarters from Q3) | corn   |      6.89 |  -5.94 | 12.87 |   18.81 |
| rice_common      | unit RONI +1 (4 quarters from Q3) | palay  |      3.47 |  -0.29 |  9.25 |    9.54 |
| rice_corn_common | 1997-98                           | corn   |      6.58 |  -4.47 | 14.03 |   18.51 |
| rice_corn_common | 1997-98                           | palay  |      6    |  -0.35 | 13.43 |   13.79 |
| rice_corn_common | 2015-16                           | corn   |      5.98 |  -4.48 | 13.32 |   17.8  |
| rice_corn_common | 2015-16                           | palay  |      5.68 |  -0.36 | 12.71 |   13.06 |
| rice_corn_common | 2023-24                           | corn   |      4.92 |   1.32 |  8.18 |    6.86 |
| rice_corn_common | 2023-24                           | palay  |      3.02 |   0.29 |  5.79 |    5.49 |
| rice_corn_common | C3S forecast (Nov 2026)           | corn   |      5.76 |  -9.1  | 15.83 |   24.93 |
| rice_corn_common | C3S forecast (Nov 2026)           | palay  |      7.16 |  -1.45 | 16.54 |   17.99 |
| rice_corn_common | unit RONI +1 (4 quarters from Q3) | corn   |      4.27 |  -4.29 | 10.3  |   14.59 |
| rice_corn_common | unit RONI +1 (4 quarters from Q3) | palay  |      3.62 |  -0.34 |  9    |    9.33 |
| separate         | 1997-98                           | corn   |      9.06 |  -5.6  | 16.56 |   22.16 |
| separate         | 1997-98                           | palay  |      5.72 |  -0.34 | 13.67 |   14.01 |
| separate         | 2015-16                           | corn   |      8.39 |  -5.58 | 15.87 |   21.45 |
| separate         | 2015-16                           | palay  |      5.41 |  -0.29 | 12.86 |   13.15 |
| separate         | 2023-24                           | corn   |      5.19 |   1.32 |  8.26 |    6.94 |
| separate         | 2023-24                           | palay  |      2.92 |   0.6  |  5.7  |    5.1  |
| separate         | C3S forecast (Nov 2026)           | corn   |      9.65 | -11.1  | 20.07 |   31.18 |
| separate         | C3S forecast (Nov 2026)           | palay  |      6.79 |  -1.04 | 16.68 |   17.72 |
| separate         | unit RONI +1 (4 quarters from Q3) | corn   |      6.89 |  -5.94 | 12.87 |   18.81 |
| separate         | unit RONI +1 (4 quarters from Q3) | palay  |      3.39 |  -0.33 |  9.53 |    9.85 |

## Mean width of the quarterly 90% ranges of S_D (points) and change against separate

|                                                    |   rice_common |   rice_corn_common |   separate |   rice_common_vs_separate_pct |   rice_corn_common_vs_separate_pct |
|:---------------------------------------------------|--------------:|-------------------:|-----------:|------------------------------:|-----------------------------------:|
| ('1997-98', 'corn')                                |         19.98 |              17    |      19.98 |                          0    |                             -14.94 |
| ('1997-98', 'irrigated')                           |         10.42 |              10.05 |      11.28 |                         -7.66 |                             -10.95 |
| ('1997-98', 'palay')                               |          9.8  |               9.31 |      10.36 |                         -5.44 |                             -10.15 |
| ('1997-98', 'rainfed')                             |         14.65 |              14.15 |      14.44 |                          1.43 |                              -1.97 |
| ('2015-16', 'corn')                                |         19.08 |              16.3  |      19.08 |                          0    |                             -14.56 |
| ('2015-16', 'irrigated')                           |          9.79 |               9.49 |      10.75 |                         -8.94 |                             -11.71 |
| ('2015-16', 'palay')                               |          9.33 |               8.84 |       9.83 |                         -5.18 |                             -10.06 |
| ('2015-16', 'rainfed')                             |         14.02 |              13.58 |      13.82 |                          1.46 |                              -1.75 |
| ('2023-24', 'corn')                                |          9.91 |               8.59 |       9.91 |                          0    |                             -13.34 |
| ('2023-24', 'irrigated')                           |          5.12 |               4.92 |       5.53 |                         -7.45 |                             -11.04 |
| ('2023-24', 'palay')                               |          4.83 |               4.63 |       5.26 |                         -8.18 |                             -11.93 |
| ('2023-24', 'rainfed')                             |          7.47 |               7.33 |       7.36 |                          1.43 |                              -0.49 |
| ('C3S forecast (Nov 2026)', 'corn')                |         22.86 |              19.86 |      22.86 |                          0    |                             -13.13 |
| ('C3S forecast (Nov 2026)', 'irrigated')           |         11.28 |              11.4  |      12.22 |                         -7.67 |                              -6.71 |
| ('C3S forecast (Nov 2026)', 'palay')               |         10.78 |              10.77 |      11.42 |                         -5.58 |                              -5.71 |
| ('C3S forecast (Nov 2026)', 'rainfed')             |         16.25 |              15.79 |      16.15 |                          0.64 |                              -2.23 |
| ('unit RONI +1 (4 quarters from Q3)', 'corn')      |         14.21 |              11.82 |      14.21 |                          0    |                             -16.84 |
| ('unit RONI +1 (4 quarters from Q3)', 'irrigated') |          6.75 |               6.63 |       7.16 |                         -5.66 |                              -7.35 |
| ('unit RONI +1 (4 quarters from Q3)', 'palay')     |          6.39 |               6.31 |       6.89 |                         -7.15 |                              -8.44 |
| ('unit RONI +1 (4 quarters from Q3)', 'rainfed')   |         10.19 |               9.78 |       9.83 |                          3.76 |                              -0.45 |

## Validation, eight episodes (error = predicted - observed, points)

| selection        | series    |   mean_error |   mae_8 |   mae_strong3 |   max_abs_error |
|:-----------------|:----------|-------------:|--------:|--------------:|----------------:|
| rice_common      | corn      |        -0.99 |    5.21 |          4.46 |           13.79 |
| rice_common      | irrigated |        -1.25 |    3.02 |          1.62 |           10.19 |
| rice_common      | rainfed   |         0.15 |    6.88 |          6.78 |           16.22 |
| rice_corn_common | corn      |        -1.17 |    5.45 |          4.17 |           12.92 |
| rice_corn_common | irrigated |        -1.41 |    3.14 |          1.86 |           10.14 |
| rice_corn_common | rainfed   |         0.26 |    7.23 |          8.11 |           17.31 |
| separate         | corn      |        -0.99 |    5.21 |          4.46 |           13.79 |
| separate         | irrigated |        -1.25 |    3.02 |          1.51 |           10.14 |
| separate         | rainfed   |        -0.03 |    6.87 |          6.8  |           16.67 |

## Validation by episode

|                          |   rice_common |   rice_corn_common |   separate |
|:-------------------------|--------------:|-------------------:|-----------:|
| ('corn', '1991-92')      |         10.16 |              10.04 |      10.16 |
| ('corn', '1994-95')      |          2.71 |               0.91 |       2.71 |
| ('corn', '1997-98')      |         -9.46 |              -9.47 |      -9.46 |
| ('corn', '2002-03')      |        -13.79 |             -12.92 |     -13.79 |
| ('corn', '2009-10')      |         -1.57 |              -4.09 |      -1.57 |
| ('corn', '2015-16')      |          1.67 |               0.18 |       1.67 |
| ('corn', '2018-19')      |          0.11 |               3.13 |       0.11 |
| ('corn', '2023-24')      |          2.24 |               2.86 |       2.24 |
| ('irrigated', '1991-92') |          3.27 |               3.27 |       3.37 |
| ('irrigated', '1994-95') |          2.14 |               2.15 |       2.15 |
| ('irrigated', '1997-98') |         -2.9  |              -3.8  |      -2.68 |
| ('irrigated', '2002-03') |         -2.66 |              -2.76 |      -2.76 |
| ('irrigated', '2009-10') |        -10.19 |             -10.14 |     -10.14 |
| ('irrigated', '2015-16') |          1.68 |               1.5  |       1.56 |
| ('irrigated', '2018-19') |         -1.06 |              -1.21 |      -1.21 |
| ('irrigated', '2023-24') |         -0.28 |              -0.28 |      -0.28 |
| ('rainfed', '1991-92')   |          6.16 |               6.16 |       5.82 |
| ('rainfed', '1994-95')   |          7.93 |               7.72 |       7.93 |
| ('rainfed', '1997-98')   |        -16.22 |             -17.31 |     -16.67 |
| ('rainfed', '2002-03')   |          8.56 |               8.02 |       8.56 |
| ('rainfed', '2009-10')   |        -10.73 |             -10.57 |     -10.91 |
| ('rainfed', '2015-16')   |          1    |               3.89 |       0.33 |
| ('rainfed', '2018-19')   |          1.33 |               1.04 |       1.33 |
| ('rainfed', '2023-24')   |          3.13 |               3.13 |       3.41 |
