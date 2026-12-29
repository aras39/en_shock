"""Manifest of the raw electricity downloads, which stay outside the repo (~/data_tmp): one row per file with
its source, download date, size and SHA-256 checksum, so that a re-run can confirm it uses exactly the same
inputs (IEMOP and the World Bank revise recent values, so re-downloading may not give the same files).

Files (paths relative to the root, default ~/data_tmp):
- electricity/raw/iemop/{finallwap,RTDREG,AP}/   scripts/download_iemop.py
- era5_2026/era5_YYYY_MM.nc                       scripts/download_era5_hourly_t2m_2026.py (the .old.nc
                                                  files, months re-downloaded once complete, are not used
                                                  and not listed)
- electricity/raw/fuel_fx_YYYY-MM-DD/             World Bank Pink Sheet and BSP peso-dollar Excel files,
                                                  downloaded by hand (data/electricity/README.md)
- electricity/raw/sources/                        source documents (DOE power statistics, ERC resolutions,
                                                  IES report) behind data/electricity/*.csv, saved by hand
- era5_2025_check/full/era5_2025_MM.nc            hourly ERA5 Nov-Dec 2025 from Van's Azure container, used
                                                  only to check that our CDD reproduces his (check 9)
Van's CDD files are not listed: they are fixed by their commit on dev_Van (data/electricity/README.md).
The IEMOP download_log.csv is not listed: it grows with every run.

Download date: from the IEMOP download log for the IEMOP files; the file's modification date otherwise.

Run:  python scripts/build_raw_manifest.py [--root ~/data_tmp]           writes data/electricity/raw_manifest.csv
      python scripts/build_raw_manifest.py --check [--root DIR]          checks a local copy against it
"""
import argparse
import csv
import hashlib
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/electricity/raw_manifest.csv"
RAW = Path.home() / "data_tmp"
IEMOP = "electricity/raw/iemop"
IEMOP_URL = "https://www.iemop.ph/wp-content/uploads/downloads/data/"
FIELDS = ["path", "dataset", "source", "downloaded", "bytes", "sha256"]
FX_SOURCES = {
    "CMO-Historical-Data-Monthly": "World Bank Commodity Price Data (Pink Sheet), "
                                   "https://www.worldbank.org/en/research/commodity-markets",
    "pesodollar": "BSP, Philippine Peso per US Dollar - Daily (Excel), https://www.bsp.gov.ph (Statistics, "
                  "Exchange Rates), downloaded in a browser",
}


def sha256(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iemop_dates(root):
    """Last successful download time of each IEMOP file, from the download log."""
    out = {}
    log = root / IEMOP / "download_log.csv"
    if log.exists():
        for r in csv.DictReader(open(log)):
            if r["status"] == "ok":
                out[r["file"]] = r["time"][:10]
    return out


def files(root):
    """(path, dataset, source, downloaded) for every raw file."""
    log = iemop_dates(root)
    mdate = lambda f: datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d")
    for folder in ("finallwap", "RTDREG", "AP"):
        for f in sorted((root / IEMOP / folder).glob("*")):
            if f.suffix in (".csv", ".zip"):
                rel = f"{folder}/{f.name}"
                yield f, f"IEMOP {folder}", IEMOP_URL + rel, log.get(rel, mdate(f))
    for f in sorted((root / "era5_2026").glob("era5_*.nc")):
        if not f.name.endswith(".old.nc"):
            yield (f, "ERA5 hourly 2m temperature", "Copernicus CDS reanalysis-era5-single-levels "
                   "(request in scripts/download_era5_hourly_t2m_2026.py)", mdate(f))
    for d in sorted((root / "electricity/raw").glob("fuel_fx_*")):
        for f in sorted(d.glob("*.xlsx")):
            src = next((v for k, v in FX_SOURCES.items() if f.name.startswith(k)), "")
            yield f, "fuel and exchange rate", src, mdate(f)
    for f in sorted((root / "electricity/raw/sources").glob("*")):
        if f.is_file() and not f.name.startswith("."):
            yield f, "source document", "saved by hand; see data/electricity/README.md", mdate(f)
    for f in sorted((root / "era5_2025_check/full").glob("era5_*.nc")):
        yield (f, "ERA5 hourly Nov-Dec 2025 (check only)", "Van's Azure Blob container (hourly era5_YYYY_MM.nc)",
               mdate(f))


def build(root):
    rows = [{"path": str(f.relative_to(root)), "dataset": ds, "source": src, "downloaded": dt,
             "bytes": f.stat().st_size, "sha256": sha256(f)} for f, ds, src, dt in files(root)]
    with open(MANIFEST, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    by = {}
    for r in rows:
        n, b = by.get(r["dataset"], (0, 0))
        by[r["dataset"]] = (n + 1, b + r["bytes"])
    for ds, (n, b) in by.items():
        print(f"{ds}: {n} files, {b / 1e6:.1f} MB")
    print(f"{len(rows)} files written to {MANIFEST.relative_to(ROOT)}")


def check(root):
    bad = 0
    rows = list(csv.DictReader(open(MANIFEST)))
    for r in rows:
        f = root / r["path"]
        if not f.exists():
            print(f"[MISSING] {r['path']}")
            bad += 1
        elif f.stat().st_size != int(r["bytes"]) or sha256(f) != r["sha256"]:
            print(f"[CHANGED] {r['path']}")
            bad += 1
    print(f"{len(rows) - bad} of {len(rows)} files match the manifest")
    sys.exit(1 if bad else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(RAW))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).expanduser()
    check(root) if a.check else build(root)


if __name__ == "__main__":
    main()
