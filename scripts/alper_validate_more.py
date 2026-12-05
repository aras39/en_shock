"""Leave-one-episode-out validation on the moderate El Nino episodes as well (Alper Aras, December 2026).

The strict validation of scripts/validate_strict.py tests the three strong episodes (1997-98, 2015-16,
2023-24). Quarterly RONI (ERSST, the index of the estimation) has five more El Nino episodes inside the
production data (quarters with RONI >= 0.5):
  1991-92 (1991Q1-1992Q2, peak 2.08), 1994-95 (1994Q3-1995Q1, 1.23), 2002-03 (2002Q3-2002Q4, 1.32),
  2009-10 (2009Q4-2010Q1, 1.29), 2018-19 (2018Q4-2019Q1, 0.82).
1986-87 starts before the data (1987Q1) and is left out.
Same procedure as validate_strict.py (held-out window = the episode and the three quarters after it, plus
four more quarters kept out of the training data; break year chosen inside each fold; trends set on the
training years), for the delivered specification (RONI only). VR and PF have data from 2010, so only
2018-19 is added for them. Ginevra's script is imported, not changed.

Run:  python scripts/alper_validate_more.py
Writes outputs/alper_validation_more/validation_more.csv and README.md
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import validate_strict as vs  # noqa: E402

MORE = {"1991-92": ("1991Q1", "1993Q1"), "1994-95": ("1994Q3", "1995Q4"), "2002-03": ("2002Q3", "2003Q3"),
        "2009-10": ("2009Q4", "2010Q4"), "2018-19": ("2018Q4", "2019Q4")}
vs.EPISODES.update(MORE)
DELIVERED = {"rice": "recommended, no DMI (nested break)", "corn": "recommended, no DMI (nested break)",
             "vr": "recommended, no DMI", "pf": "recommended, no DMI"}
OUT = ROOT / "outputs/alper_validation_more"


def jobs():
    out = []
    for crop, series in vs.SERIES.items():
        for eco in series:
            for ep, (a, _) in MORE.items():
                if crop in ("vr", "pf") and a < "2010Q1":
                    continue
                out.append((crop, eco, DELIVERED[crop], ep))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "4"))) as ex:
        t = pd.DataFrame(list(ex.map(vs.run, jobs())))
    t = t.drop(columns=["ic_by_break"]).round(3)
    t.to_csv(OUT / "validation_more.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
