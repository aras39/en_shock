"""Download ERA5 monthly means for Jan-Nov 2026 (same dataset, variables and area as
scripts/01_download_era5.py) and save them as compact CSV files, one per variable, for the
check of the 2026Q3 production losses. The NetCDF files are not kept."""
import sys, time
from pathlib import Path
import cdsapi, xarray as xr

VARS = {"2m_temperature": "t2m", "2m_dewpoint_temperature": "d2m", "total_precipitation": "tp",
        "volumetric_soil_water_layer_1": "swvl1", "volumetric_soil_water_layer_2": "swvl2",
        "volumetric_soil_water_layer_3": "swvl3", "volumetric_soil_water_layer_4": "swvl4",
        "potential_evaporation": "pev", "evaporation": "e",
        "surface_solar_radiation_downwards": "ssrd", "runoff": "ro"}
OUT = Path("era5_2026"); OUT.mkdir(exist_ok=True)
c = cdsapi.Client()
for var, short in VARS.items():
    for last in (11, 10, 9):
        req = {"product_type": ["monthly_averaged_reanalysis"], "variable": [var], "year": ["2026"],
               "month": [f"{m:02d}" for m in range(1, last + 1)], "time": ["00:00"],
               "data_format": "netcdf", "download_format": "unarchived", "area": [22, 116, 4, 127.5]}
        nc = Path(f"/tmp/{short}.nc")
        try:
            c.retrieve("reanalysis-era5-single-levels-monthly-means", req, str(nc)); break
        except Exception as e:
            print(var, "months to", last, "failed:", str(e)[:200]); time.sleep(5)
    else:
        sys.exit(f"{var}: download failed")
    ds = xr.open_dataset(nc)
    df = ds.to_dataframe().reset_index()
    keep = [k for k in df.columns if k in ("valid_time", "time", "latitude", "longitude", "expver", short)]
    df[keep].to_csv(OUT / f"era5_mean_{var}_2026.csv.gz", index=False, float_format="%.6g")
    print(var, short, len(df), sorted(df[[k for k in ("valid_time", "time") if k in df][0]].astype(str).unique())[-1])
