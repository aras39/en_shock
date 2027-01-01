"""Combine IEMOP daily LWAP files (final and original) into one 5-minute table and an hourly table by region.
Usage: python build_iemop_lwap.py <finallwap_dir> <origlwap_dir> <out_dir>"""
import glob, sys, pandas as pd
fdir, odir, out = sys.argv[1:4]
def load(folder, tag):
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{folder}/*.csv"))])
    d = d[d.RUN_TIME != "EOF"].loc[:, lambda x: ~x.columns.str.startswith("Unnamed")]
    t = d.TIME_INTERVAL.astype(str)
    d["interval_end"] = pd.to_datetime(t.where(t.str.contains(":"), t + " 12:00:00 AM"), format="%m/%d/%Y %I:%M:%S %p")
    d["version"] = tag
    return d[["interval_end", "REGION_NAME", "LWAP", "version"]]
F, O = load(fdir, "final"), load(odir, "original")
A = pd.concat([F, O[O.interval_end > F.interval_end.max()]]).sort_values(["interval_end", "REGION_NAME"])
A.rename(columns={"REGION_NAME": "region", "LWAP": "lwap_php_mwh"}).to_csv(f"{out}/iemop_lwap_5min_by_region_2026.csv", index=False)
A["hour_start"] = (A.interval_end - pd.Timedelta(minutes=5)).dt.floor("h")
H = A.pivot_table(index=["hour_start", "version"], columns="REGION_NAME", values="LWAP", aggfunc="mean").reset_index()
H.columns.name = None
H = H.rename(columns={"CLUZ": "lwap_luzon", "CVIS": "lwap_visayas", "CMIN": "lwap_mindanao", "SYSTEM": "lwap_system"})
H.round({c: 2 for c in H.columns if c.startswith("lwap")}).to_csv(f"{out}/iemop_lwap_hourly_by_region_2026.csv", index=False)
print(len(A), len(H), A.interval_end.min(), A.interval_end.max())
