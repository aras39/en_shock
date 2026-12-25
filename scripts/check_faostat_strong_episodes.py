"""Strong El Ninos before and inside the production data against the FAOSTAT national annual data (Alper Aras,
25 December 2026). A rough check, for information only: it does not change any estimate.

The regional quarterly data start in 1987, so the strong El Ninos of 1965-66, 1972-73 and 1982-83 (peak monthly
RONI 2.11, 2.02, 2.50) cannot enter the estimation or the leave-one-out validation. FAOSTAT has national annual
rice (paddy) and maize production from 1961.

Observed: loss in the onset year and the next year against a log-linear trend fitted over the episode's onset year
-7 to +8, leaving out every year with a monthly RONI of 0.8 or more and the year after it. % of the year's trend.
Model: the episode's RONI quarters (RONI >= 0.5 from Q1 of the onset year to Q4 of the next) replayed through
the direct model under today's conditions (scripts/shocks_direct.py, central estimate, RONI only), the scaled
shocks S_D summed by calendar year / 4 (% of a year's production).

Limits: annual national data mix El Nino with typhoons, floods, the 1990-91 earthquake and Pinatubo, prices and
policy; the trend is crude; the model replays today's response (for rice the effect after 2000), not the response
of the 1960s-80s, when irrigation and varieties were different.

Run:  python scripts/check_faostat_strong_episodes.py
Needs data/faostat/Production_Crops_Livestock_E_Asia.zip (see scripts/check_faostat_vrpf.py).
Writes outputs/tables/faostat_strong_episodes.csv
"""
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import shocks_direct as sd

ROOT = Path(__file__).resolve().parents[1]
FAO = ROOT / "data/faostat/Production_Crops_Livestock_E_Asia.zip"
ONSETS = [1965, 1972, 1982, 1987, 1991, 1997, 2015]
ITEMS = {"Rice": "rice", "Maize (corn)": "corn"}


def fao():
    d = pd.read_csv(zipfile.ZipFile(FAO).open("Production_Crops_Livestock_E_Asia.csv"), encoding="latin-1")
    d = d[(d.Area == "Philippines") & (d.Element == "Production") & d.Item.isin(ITEMS)]
    yc = [c for c in d.columns if c.startswith("Y") and c[1:].isdigit()]
    t = d.melt(id_vars=["Item"], value_vars=yc, var_name="year", value_name="t").dropna()
    t["year"] = t.year.str[1:].astype(int)
    return t.pivot(index="year", columns="Item", values="t")


def observed(f):
    roni = sd.quarterly("roni")
    peak = pd.Series(roni.values, index=[p.year for p in roni.index]).groupby(level=0).max()
    el = set(peak[peak >= 0.8].index) | {y + 1 for y in peak[peak >= 0.8].index}
    rows = []
    for item, crop in ITEMS.items():
        s = np.log(f[item])
        for y in ONSETS:
            win = [v for v in range(y - 7, y + 9) if v in s.index and v not in el]
            b = np.polyfit(win, s.loc[win], 1)
            for k in (0, 1):
                rows.append({"crop": crop, "onset": y, "rel": k,
                             "faostat_loss_pct": 100 * (1 - f.loc[y + k, item] / np.exp(np.polyval(b, y + k)))})
    return pd.DataFrame(rows)


def model():
    q = pd.DataFrame({"roni": sd.quarterly("roni"), "dmi": sd.quarterly("dmi")})
    paths = {}
    for y in ONSETS:
        s = q.loc[pd.Period(f"{y}Q1", "Q"):pd.Period(f"{y + 1}Q4", "Q")]
        on = s[s.roni >= 0.5].index
        paths[y] = q.loc[on.min():on.max()]
    rows = []
    for crop in ("rice", "corn"):
        spec = sd.spec_of(crop)
        data = {e: sd.prepare(e, spec) for e in sd.CONF[crop]["series"]}
        fits = {e: sd.fit_params(*data[e], "ppml", sd.THETA_GRID, spec) for e in sd.CONF[crop]["series"]}
        nat, _ = sd.shocks(fits, data, crop, spec, path_set=paths)
        nat = nat[nat.crop == sd.CONF[crop]["main"]]
        for (y, sq), v in nat.groupby(["path", "scenario_q"]).S_D.sum().items():
            rows.append({"crop": crop, "onset": y, "rel": pd.Period(sq, "Q").year - y, "S_D": v})
    m = pd.DataFrame(rows)
    return m.groupby(["crop", "onset", "rel"]).S_D.sum().div(4).mul(100).rename("model_loss_pct").reset_index()


def main():
    t = observed(fao()).merge(model(), on=["crop", "onset", "rel"], how="left").fillna({"model_loss_pct": 0.0})
    w = t.pivot_table(index=["crop", "onset"], columns="rel", values=["faostat_loss_pct", "model_loss_pct"])
    w.columns = [f"{a}_{'onset_year' if b == 0 else 'next_year'}" for a, b in w.columns]
    w["faostat_two_years"] = w.faostat_loss_pct_onset_year + w.faostat_loss_pct_next_year
    w["model_two_years"] = w.model_loss_pct_onset_year + w.model_loss_pct_next_year
    w = w.round(1).reset_index()
    w.to_csv(ROOT / "outputs/tables/faostat_strong_episodes.csv", index=False)
    print(w.to_string(index=False))


if __name__ == "__main__":
    main()
