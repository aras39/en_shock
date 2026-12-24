"""National quarterly palay and corn production (t) from PSA OpenSTAT table 2E4EVCP0 (PXWeb API, plain JSON).
'..' (not yet published) is dropped. Usage: python psa_national.py [OUT.csv]"""
import json
import subprocess
import sys

import pandas as pd

URL = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2E/CS/0012E4EVCP0.px"


def _curl(*args, data=None):
    cmd = ["curl", "-sf", "-m", "120", *args, URL]
    r = subprocess.run(cmd, input=data, capture_output=True, check=True)
    return json.loads(r.stdout)


def fetch():
    meta = _curl()
    var = {v["code"]: v for v in meta["variables"]}
    code = {k: dict(zip(v["valueTexts"], v["values"])) for k, v in var.items()}
    year = dict(zip(var["Year"]["values"], var["Year"]["valueTexts"]))
    per = {code["Period"][f"Quarter {i}"]: i for i in (1, 2, 3, 4)}
    crop = {code["Ecosystem/Croptype"]["Palay"]: "palay", code["Ecosystem/Croptype"]["Corn"]: "corn"}
    q = {"query": [
        {"code": "Ecosystem/Croptype", "selection": {"filter": "item", "values": list(crop)}},
        {"code": "Geolocation", "selection": {"filter": "item", "values": [code["Geolocation"]["PHILIPPINES"]]}},
        {"code": "Year", "selection": {"filter": "item", "values": var["Year"]["values"]}},
        {"code": "Period", "selection": {"filter": "item", "values": list(per)}}],
        "response": {"format": "json"}}
    js = _curl("-H", "Content-Type: application/json", "--data-binary", "@-", data=json.dumps(q).encode())
    rows = []
    for r in js["data"]:
        c, _, y, p = r["key"]
        v = r["values"][0]
        if v.strip(". ") == "":
            continue
        rows.append({"crop": crop[c], "year": int(year[y]), "q": per[p], "t": float(v)})
    d = pd.DataFrame(rows)
    d["period"] = d.year.astype(str) + "Q" + d.q.astype(str)
    return d.sort_values(["crop", "year", "q"]).reset_index(drop=True)


if __name__ == "__main__":
    d = fetch()
    if len(sys.argv) > 1:
        d.to_csv(sys.argv[1], index=False)
    print(d.groupby("crop").tail(5).to_string(index=False))
