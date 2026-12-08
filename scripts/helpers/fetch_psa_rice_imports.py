"""Download monthly Philippine rice imports from PSA OpenSTAT (PxWeb API).

Pulls three PSA tables for every year 1991 onward:
  CIF  Monthly CIF Value of Philippine Import (US dollars)
  QPI  Monthly Quantity of Philippine Import (net quantity, kg)
  GKI  Monthly Gross Kilo of Philippine Import (kg, includes packaging)

Rice codes: HS/AHTN 1006* from 2007; PSA's older SITC-based PSCC codes 042*
for 1991-2006 (0421 paddy, 0422 husked, 04231 milled, 04232 broken).

Writes
  psa_rice_imports_long.csv   one row per measure x code x country x month
  psa_rice_imports_agg.csv    monthly totals, same columns as psa_compact.csv

Aggregation rules (same as the delivered file):
  - paddy (1006.10 / 0421, mostly seed) excluded from totals;
  - quantity = net quantity (QPI), or gross kilos (GKI) where PSA left QPI
    blank (all of Sep 2024);
  - "matched" columns keep only code x country cells that have both a value
    and a quantity. Unit value = cif_usd / qty_kg_matched.

Usage: python scripts/helpers/fetch_psa_rice_imports.py [first_year]   (writes the two files in the current folder;
data/prices/psa_rice_imports_monthly.csv and f8_inputs_monthly.csv were built from them, see
data/prices/README_f8_data.md)
Needs: requests. PSA sits behind Cloudflare; if requests are refused, run it
from a normal desktop network or a browser session.
"""
import csv
import sys
import time

import requests

BASE = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2L/IMT/"
FOLDERS = ["CIF", "QPI", "GKI"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def group_of(code):
    if code.startswith("100610") or code.startswith("0421"):
        return "paddy"
    if code.startswith("100620") or code.startswith("0422"):
        return "husked"
    if code.startswith("100630") or code.startswith("04231"):
        return "milled"
    if code.startswith("100640") or code.startswith("04232"):
        return "broken"
    return "other"


def country_of(name):
    n = name.lower()
    for key, pats in [("vietnam", ["viet"]), ("thailand", ["thai"]), ("india", ["india"]),
                      ("pakistan", ["pakistan"]), ("myanmar", ["myanmar", "burma"]),
                      ("cambodia", ["cambodia", "kampuchea"]), ("usa", ["united states"])]:
        if any(p in n for p in pats):
            return key
    if "china" in n and "taiwan" not in n:
        return "china"
    return "other"


def fetch_table(session, path):
    """Return (rice_rows, header) for one PxWeb table; rows = [code, country, v1..vN]."""
    meta = session.get(BASE + path, timeout=60).json()
    var = {v["code"]: v for v in meta["variables"]}
    ccode = next(c for c in var if "commodity" in c.lower())
    query = [{"code": ccode, "selection": {"filter": "all", "values": ["*"]}},
             {"code": "Country", "selection": {"filter": "item", "values": [var["Country"]["values"][0]]}}]
    if "Period" in var:
        query.append({"code": "Period", "selection": {"filter": "item", "values": [var["Period"]["values"][0]]}})
    js = session.post(BASE + path, json={"query": query, "response": {"format": "json-stat2"}}, timeout=120).json()
    cat = js["dimension"][ccode]["category"]
    labels = cat["label"]  # value code (an index) -> commodity code text
    rice = [k for k in cat["index"] if labels[k].startswith("1006")]
    if not rice:
        rice = [k for k in cat["index"] if labels[k].startswith("042")]
    body = {"query": [{"code": ccode, "selection": {"filter": "item", "values": rice}},
                      {"code": "Country", "selection": {"filter": "all", "values": ["*"]}}],
            "response": {"format": "csv"}}
    text = session.post(BASE + path, json=body, timeout=120).text
    reader = csv.reader(text.splitlines())
    header = next(reader)
    rows = [r for r in reader if r and any(x not in ("..", "") for x in r[2:])]
    return rows, header


def to_long(measure, rows, header):
    out = []
    for r in rows:
        code, country = r[0], r[1]
        for h, v in zip(header[2:], r[2:]):
            if v in ("..", ""):
                continue
            year, month_name = h.split(" ")
            out.append(dict(measure=measure, year=int(year), month=MONTHS.index(month_name) + 1,
                            code=code, country=country, value=float(v)))
    return out


def aggregate(long_rows):
    cells = {}
    for r in long_rows:
        key = (r["year"], r["month"], r["code"], r["country"])
        cells.setdefault(key, {})[r["measure"]] = r["value"]
    agg = {}
    for (y, m, code, ctry), c in cells.items():
        g = group_of(code)
        a = agg.setdefault(f"{y}-{m:02d}", {})
        q = c.get("QPI", c.get("GKI"))

        def add(k, v):
            a[k] = a.get(k, 0.0) + (v or 0.0)
        add(f"cif_{g}", c.get("CIF"))
        add(f"qty_{g}", q)
        if g == "paddy":
            continue
        add("cif_total", c.get("CIF"))
        add("qty_total", q)
        if c.get("CIF") is not None and q:
            add("cif_matched", c["CIF"])
            add("qty_matched", q)
        if c.get("CIF") is not None and "QPI" not in c and "GKI" in c:
            add("qty_from_gross", c["GKI"])
        cc = country_of(ctry)
        if cc in ("vietnam", "thailand"):
            add(f"cif_{cc}", c.get("CIF"))
            add(f"qty_{cc}", q)
    return agg


def main():
    first_year = int(sys.argv[1]) if len(sys.argv) > 1 else 1991
    s = requests.Session()
    long_rows = []
    for folder in FOLDERS:
        for t in s.get(BASE + folder, timeout=60).json():
            path = f"{folder}/{t['id']}"
            rows, header = fetch_table(s, path)
            year = int(header[2].split(" ")[0])
            if year < first_year:
                continue
            long_rows += to_long(folder, rows, header)
            print(path, year, len(rows), "rows", flush=True)
            time.sleep(0.3)
    with open("psa_rice_imports_long.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["measure", "year", "month", "code", "country", "value"])
        w.writeheader()
        w.writerows(long_rows)
    agg = aggregate(long_rows)
    cols = ["cif_total", "qty_total", "cif_matched", "qty_matched", "qty_from_gross", "cif_milled", "qty_milled",
            "cif_broken", "qty_broken", "cif_vietnam", "qty_vietnam", "cif_thailand", "qty_thailand"]
    names = ["cif_usd", "qty_kg", "cif_usd_matched", "qty_kg_matched", "qty_kg_from_gross", "cif_usd_milled",
             "qty_kg_milled", "cif_usd_broken", "qty_kg_broken", "cif_usd_vietnam", "qty_kg_vietnam",
             "cif_usd_thailand", "qty_kg_thailand"]
    with open("psa_rice_imports_agg.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month"] + names)
        for ym in sorted(agg):
            w.writerow([ym] + [round(agg[ym].get(c, 0.0)) for c in cols])
    print("wrote psa_rice_imports_long.csv and psa_rice_imports_agg.csv")


if __name__ == "__main__":
    main()
