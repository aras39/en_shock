#!/usr/bin/env python3
"""Labour review (January 2027): monthly observed WBGT and weather by region and nationally, for the tests of the
El Nino-to-heat link (why the WBGT model underpredicts strong El Ninos, and whether the C3S temperature and
dew point forecasts can replace it).

Run from Van's repository (branch alper-labour-fixes) with AZURE_SAS_URL set. Fetches only
work/fields_wbgt.pkl and work/fields_monthly.pkl from Azure, then writes to OUT_DIR:
  regional_monthly.csv   date, code, variable, value   (population weights within each of the 17 regions)
  national_monthly.csv   date, variable, value          (population weights over the country)
  variables.txt          the variables found

  python extract_series.py TOOLS_DIR OUT_DIR
"""
import pathlib
import sys
import urllib.request

tools, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.path.insert(0, str(tools / ".github/scripts"))
sys.path.insert(0, "src")
import azure_blob as AB  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from stage1 import config as C  # noqa: E402

cfg = C.load()
work = C.work(cfg, "")
work.mkdir(parents=True, exist_ok=True)
for name in ("fields_wbgt.pkl", "fields_monthly.pkl"):
    dest = C.work(cfg, name)
    with urllib.request.urlopen(AB._url("work/" + name), timeout=900) as r, open(dest, "wb") as f:
        while chunk := r.read(8 * 1024 * 1024):
            f.write(chunk)
    print("fetched", name, dest.stat().st_size)

FW = C.load_pickle(C.work(cfg, "fields_wbgt.pkl"), "wbgt")
FM = C.load_pickle(C.work(cfg, "fields_monthly.pkl"), "monthly")
frames = dict(FW["fields"])
fm = FM["fields"]
for k, v in (fm.items() if isinstance(fm, dict) else []):
    if isinstance(v, pd.DataFrame):
        frames[k] = v
out.mkdir(parents=True, exist_ok=True)
(out / "variables.txt").write_text("\n".join(f"{k}\t{getattr(v, 'shape', '')}" for k, v in frames.items()))
print("variables:", list(frames))

cw = pd.read_csv("outputs/labour/cell_weights_17regions.csv")
cw["col"] = "c" + cw["cell"].astype(str)
reg_rows, nat_rows = [], []
# A cell can lie in two regions (rows split by area), so weights are applied row by row with numpy.
for var, df in frames.items():
    ok = cw["col"].isin(df.columns)
    if not ok.any():
        print(f"{var}: no matching cell columns (first: {list(df.columns)[:3]}); skipped")
        continue
    sub = cw[ok]
    X = df.astype(float)
    for code, g in sub.groupby("code"):
        w = (g["population"] / g["population"].sum()).to_numpy()
        s = np.nansum(X[g["col"].tolist()].to_numpy() * w, axis=1)
        reg_rows.append(pd.DataFrame({"date": X.index, "code": code, "variable": var, "value": s}))
    w = (sub["population"] / sub["population"].sum()).to_numpy()
    s = np.nansum(X[sub["col"].tolist()].to_numpy() * w, axis=1)
    nat_rows.append(pd.DataFrame({"date": X.index, "variable": var, "value": s}))
pd.concat(reg_rows).to_csv(out / "regional_monthly.csv", index=False, float_format="%.4f")
pd.concat(nat_rows).to_csv(out / "national_monthly.csv", index=False, float_format="%.4f")
print("written", out)
