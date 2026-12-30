#!/usr/bin/env python3
"""Collect public copies of historical WESM prices and NGCP hourly load (30 Dec 2026) into clean CSV files.

The sources are public GitHub repositories of student and research projects (see wesm_data_README.md); the data in
them come from IEMOP/PEMC and NGCP. Only this code is kept in the repository; the files go to Azure.

  python collect_wesm_data.py SRC_DIR OUT_DIR      # SRC_DIR holds the cloned repositories, one folder each
"""
import glob
import pathlib
import sys

import pandas as pd

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

v = pd.read_csv(src / "vankler/data/wesm_dataset.csv", parse_dates=["Date_Interval"])
v.columns = ["hour_start", "effective_gwap_php_mwh", "rolling_average_php_mwh"]
v.to_csv(out / "wesm_hourly_effective_gwap_2015-01_2021-06.csv", index=False)

c = pd.read_excel(src / "alfredo3robles/Data/wesm_db_ave (Timeseries~2021).xlsx")
c["hour_start"] = pd.to_datetime(c["Date"]) + pd.to_timedelta(c["Interval"] - 1, unit="h")
c[["hour_start", "Price"]].rename(columns={"Price": "price_php_mwh"}).to_csv(
    out / "wesm_hourly_price_2020-12_2024-12.csv", index=False)

x = pd.ExcelFile(src / "jstnphlp/data/raw/Hourly Demand per Grid.xlsx")
rows = []
for s in x.sheet_names:
    d = x.parse(s, header=None)
    r = [i for i in range(6) if str(d.iloc[i, 0]).strip().upper() == "DATE"][0]
    d = d.iloc[r + 1:, :25]
    d.columns = ["date"] + list(range(1, 25))
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    d = d.dropna(subset=["date"])
    l = d.melt(id_vars="date", var_name="hour_ending", value_name="load_mw")
    l["grid"] = s.replace(" HOURLY LOAD 2013-2025", "").replace(" LOAD 2013-2025", "").title()
    l["load_mw"] = pd.to_numeric(l["load_mw"], errors="coerce")
    rows.append(l)
pd.concat(rows).dropna(subset=["load_mw"]).sort_values(["grid", "date", "hour_ending"]).to_csv(
    out / "ngcp_hourly_load_per_grid_2013_2025.csv", index=False)

L = pd.read_csv(src / "jdumali/PROD_RAW_NMMS_PUB_LWAP_122022_062023.csv", parse_dates=["TIME_INTERVAL"])
L["hour_start"] = (L["TIME_INTERVAL"] - pd.Timedelta(minutes=5)).dt.floor("h")
L.groupby(["hour_start", "REGION_NAME"])["LWAP"].mean().unstack().reset_index().to_csv(
    out / "wesm_hourly_lwap_by_region_2022-12_2023-06.csv", index=False)

fs = sorted(glob.glob(str(src / "Superbi12/data/20*_*.csv")))
S = pd.concat([pd.read_csv(f) for f in fs] + [pd.read_csv(src / "Superbi12/data/Historical WESM DATA.csv")])
S = S.drop_duplicates("Date and Time")
S["ts"] = pd.to_datetime(S["Date and Time"], format="mixed")
S["hour_start"] = (S["ts"] - pd.Timedelta(minutes=5)).dt.floor("h")
S.groupby("hour_start")[["BOTOLAN", "OLONGAPO"]].mean().reset_index().to_csv(
    out / "wesm_hourly_luzon_nodes_php_kwh_2023-11_2025-08.csv", index=False)
for f in sorted(out.glob("*.csv")):
    print(f.name, f.stat().st_size)
