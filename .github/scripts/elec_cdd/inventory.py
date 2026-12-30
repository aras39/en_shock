#!/usr/bin/env python3
"""Inventory of the Azure working files downloaded to WORK: files and size by top folder, and the months stored in
electricity_hourly/ (the hourly 2 m temperature by cell that the electricity simulation reads).

  python inventory.py WORK OUT_TXT
Exit status 0 if electricity_hourly/ holds stored months, 3 if it is missing or empty.
"""
import collections
import pathlib
import re
import sys

work, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
n, size = collections.Counter(), collections.Counter()
for f in work.rglob("*"):
    if f.is_file():
        top = f.relative_to(work).parts[0] if len(f.relative_to(work).parts) > 1 else "(top level)"
        n[top] += 1
        size[top] += f.stat().st_size
lines = ["Azure working files (work/), by top folder:"]
for k in sorted(n):
    lines.append(f"  {k:40s} {n[k]:7d} files {size[k] / 1e9:8.2f} GB")
eh = work / "electricity_hourly"
files = sorted(p.name for p in eh.glob("*")) if eh.exists() else []
lines.append("")
lines.append(f"electricity_hourly/: {len(files)} files")
if files:
    lines.append(f"  first {files[0]}, last {files[-1]}")
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if files else 3)
