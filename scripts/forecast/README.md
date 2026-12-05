# Monthly El Niño forecast update (agricultural shocks)

Every month the Copernicus Climate Change Service (C3S) publishes new seasonal forecasts (on the 10th at
12:00 UTC). The GitHub Actions workflow `El Nino forecast update` (file
`.github/workflows/elnino-forecast-update.yml` on `main`) then:

1. downloads the new C3S forecast and rebuilds the monthly Relative Oceanic Niño Index (RONI) path with
   Van's Stage 1 code (branch `dev_Van`: `scripts/00_download_inputs.py --c3s` and
   `scripts/helpers/make_path.py`, with the settings of its `config.yaml`: onset April 2026, linear decay to
   zero over three months after the last forecast month);
2. recomputes the agricultural shocks of the forecast path for rice, corn (net and timing-adjusted gross),
   vegetables, fruits and the rice upper bound (`update_forecast.py`): the central shocks from the median
   path, and 200 draws in which each bootstrap draw is combined with the path of one C3S member (each member
   equally often, `--members path_members.csv`), so that the ranges and stress paths include the uncertainty of
   the forecast as well as that of the estimates; the spread of the members alone is reported in the summary
   and in the 'Forecast uncertainty' note;
3. writes a new workbook from version 2 of the delivered file (6 December 2026, with the sensitivity
   and stress paths), with only the forecast
   rows and the texts that describe the forecast changed; the past episodes and the unit path are kept as
   they are. In the 'Sensitivity paths' sheet, the vegetable and fruit 1998 stress paths are recomputed
   from the new central paths (factors 8.1 and 4.5); the rice and corn two-stage timing paths are not recomputed monthly,
   so they are kept for the November 2026 forecast (rows labelled 'C3S forecast, Nov 2026') and the Notes say so;
4. opens a pull request into `forecast-auto` with a summary against the previous forecast. Nothing is
   sent to anyone automatically.

Outputs of a month (on its pull request branch `forecast/YYYY-MM`):
- `outputs/forecast/YYYY-MM/ElNino_agricultural_shocks_DEFINE-PH_C3S_YYYY-MM.xlsx`: the workbook;
- `outputs/forecast/YYYY-MM/summary.md`: totals and yearly losses against the previous forecast;
- `outputs/forecast/YYYY-MM/*.csv`: the four tables of the workbook;
- `data/processed/forecast/c3s_path_YYYY-MM.csv`: the monthly RONI path;
- `data/processed/forecast/history.csv`: the totals of every forecast so far.

## Why it is fast: stored fits

The estimates of the direct approach do not depend on the El Niño path. They are estimated once, with
the same grids and seeds as `scripts/shocks_direct.py`, by `build_fit_cache.py` and stored in
`data/processed/forecast/fit_cache/`. Each month only the shocks of the new path are computed from them, in a few
minutes. With the November 2026 path they reproduce the delivered shocks, ranges and stress paths to
the fifth decimal.

**Rebuild the stored fits** whenever the estimation data or the specification change (new PSA
quarters, a new recommended specification): `python scripts/forecast/build_fit_cache.py` (about an
hour on four cores), then commit `data/processed/forecast/fit_cache/`.

## Setup (once)

1. Create a free account at https://cds.climate.copernicus.eu.
2. Accept the licence of the dataset "Seasonal forecast monthly statistics on single levels"
   (`seasonal-postprocessed-single-levels`), on its page, Download tab.
3. Copy the personal access token from your CDS profile page.
4. In GitHub: repository Settings > Secrets and variables > Actions > New repository secret, name
   `CDSAPI_KEY`, value: the token.
5. In GitHub: Settings > Actions > General > Workflow permissions: tick "Allow GitHub Actions to create
   and approve pull requests" and save (the workflow opens a pull request each month).
6. Test: Actions > El Nino forecast update > Run workflow, with forecast month `2026-11`. The pull
   request should show the November numbers of the delivered workbook (rice 6.8%, corn 9.6%).

## Schedule and checks

- The 10th at 14:00 UTC (21:00 Bangkok), with all ten forecasting systems required; if some are not out
  yet, the run stops.
- The 11th at 02:00 UTC (09:00 Bangkok): a second try, accepting at least eight of the ten systems (the
  summary states how many were used).
- A month that already has a branch `forecast/YYYY-MM` is skipped.
- It can also be started by hand (Run workflow), for any forecast month.

## Limits

- Only the agricultural shocks are updated. The labour productivity and electricity shocks need the
  ERA5 hourly record and Van's Stage 1 simulations, and the world rice price is not updated.
- The two-stage check is not repeated; the workbook notes say so.
- The workflow uses Van's code on `dev_Van`, as synchronised from his repository. If that branch
  changes its path settings, the forecast path changes with it.
- GitHub pauses scheduled workflows in a public repository after 60 days without activity. The daily
  sync and the monthly pull requests normally count as activity; if the workflow shows as disabled under
  Actions, enable it again there.
- If Van's repository is later transferred to the aras39 account, this fork must be renamed first
  (GitHub does not allow two repositories with the same name in one account); the workflow keeps working
  under the new name.
