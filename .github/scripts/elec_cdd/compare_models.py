#!/usr/bin/env python3
"""Compare two pickled model sets (the Stage 1 models on Azure and the same models refitted here).

Step 3 is re-run only to write the historical fitted values (hist_fitted_17regions.csv, cells_hist_fitted.csv.gz)
with the global-temperature trend; the models it refits must be the ones on Azure, or the fitted values would not
belong to the models that the simulation uses. Walks both objects and reports the largest absolute difference of
the numbers they hold.

  python compare_models.py SRC_DIR AZURE.pkl REFIT.pkl
Exit status 0 if every array agrees within 1e-8 (relative), 4 otherwise.
"""
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(sys.argv[1]).resolve()))
worst = [0.0, ""]
issues = []


def walk(a, b, where, depth=0):
    if depth > 12:
        return
    if isinstance(a, dict):
        if set(a) != set(b):
            issues.append(f"{where}: keys differ"); return
        for k in a:
            walk(a[k], b[k], f"{where}[{k!r}]", depth + 1)
    elif isinstance(a, (list, tuple)):
        if len(a) != len(b):
            issues.append(f"{where}: lengths differ"); return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{where}[{i}]", depth + 1)
    elif isinstance(a, np.ndarray):
        if a.shape != b.shape:
            issues.append(f"{where}: shapes {a.shape} {b.shape}"); return
        if a.dtype.kind in "fiuc" and a.size:
            d = np.nanmax(np.abs(a.astype(float) - b.astype(float)) / (1 + np.abs(a.astype(float))))
            if d > worst[0]:
                worst[:] = [float(d), where]
        elif a.dtype.kind not in "fiuc" and not np.array_equal(a, b):
            issues.append(f"{where}: values differ")
    elif isinstance(a, (float, int, np.floating, np.integer)) and not isinstance(a, bool):
        d = abs(float(a) - float(b)) / (1 + abs(float(a)))
        if d > worst[0]:
            worst[:] = [d, where]
    elif hasattr(a, "__dict__"):
        walk(vars(a), vars(b), where, depth + 1)
    elif a != b:
        issues.append(f"{where}: {a!r} != {b!r}")


A = pickle.load(open(sys.argv[2], "rb"))
B = pickle.load(open(sys.argv[3], "rb"))
walk(A, B, "models")
print(f"largest relative difference {worst[0]:.3g} at {worst[1]}")
for i in issues[:20]:
    print("  ", i)
ok = worst[0] < 1e-8 and not issues
print("SAME" if ok else "DIFFERENT")
sys.exit(0 if ok else 4)
