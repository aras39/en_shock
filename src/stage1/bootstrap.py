"""Parameter bootstrap shared by every channel: one set of resampled years per historical block year.

The weather draws of Stage 1 replay historical block years (outputs/shared/blocks.csv). The parameter bootstrap
pairs each draw with one replicate of the EOF-CCA: the model refitted on a resample of the training years, drawn
with replacement, the same resampled years in every month and variable, the configuration (lag set, My, Mc) held
fixed, as in fit.bootstrap_coefficients. The replicate belongs to the draw's block year, so a draw carries the same
weather AND the same replicate in every channel that uses it (electricity note Section 3.2, labour note Section
11.1): draw d = (historical weather of block year Y_d, replicate of Y_d).

The resampled years live in outputs/shared/bootstrap_replicates.csv (one row per block year), drawn once with
model.seed and read by every channel, so that agriculture, labour and electricity use identical replicates. It is
rewritten only when the training years or the seed change.

Ranges from the paired draws cover the weather (the block) and the parameters (the replicate) together; the
central value stays that of the model fitted on all years. Holding the configuration fixed makes the range a
little narrow.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from . import engine as E
from .simulate import x_vector

FILE = "bootstrap_replicates.csv"


def replicate_path(cfg: dict):
    """Always the main run's shared folder: one set of replicates for the main run, the variants and the scenarios."""
    p = C._main_out(cfg, ("shared", FILE))
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def replicates(cfg: dict) -> pd.DataFrame:
    """block_year -> resampled training years (np.ndarray). Read from the shared file, or drawn and written."""
    y0, y1 = (int(v) for v in cfg["period"]["train"])
    years = np.arange(y0, y1 + 1)
    seed = int(cfg["model"].get("seed", 42))
    p = replicate_path(cfg)
    if p.exists():
        t = pd.read_csv(p)
        ok = (set(t["block_year"]) == set(years) and int(t["seed"].iloc[0]) == seed
              and int(t["train_first"].iloc[0]) == y0 and int(t["train_last"].iloc[0]) == y1)
        if ok:
            t["years"] = [np.array(s.split(), int) for s in t["years"]]
            return t.set_index("block_year")
        print(f"  {p.name}: training years or seed changed; drawing the replicates again")
    rng = np.random.default_rng(seed)
    rows = [dict(block_year=int(y), replicate=k, seed=seed, train_first=y0, train_last=y1,
                 years=" ".join(map(str, rng.choice(years, len(years), replace=True))))
            for k, y in enumerate(years)]
    t = pd.DataFrame(rows)
    t.to_csv(p, index=False)
    print(f"  wrote {p} ({len(t)} replicates, seed {seed})")
    t["years"] = [np.array(s.split(), int) for s in t["years"]]
    return t.set_index("block_year")


def refit(model, years: np.ndarray, Y: np.ndarray, X: np.ndarray, kind: str, resampled: np.ndarray,
          detrend_x: bool):
    """The model of one variable and calendar month refitted on the resampled years (configuration fixed).
    Years of the resample that the month does not have (e.g. 1950 for January-June with lag 6) drop out."""
    yi = years.astype(int)
    pos = np.clip(np.searchsorted(yi, resampled), 0, len(yi) - 1)
    idx = pos[yi[pos] == resampled]
    py, Ys = E.prep_y(Y[idx], years[idx], [kind] * Y.shape[1])
    pxx, Xs = E.prep_x(X[idx], years[idx], detrend_x)
    G, _ = E.cca_operator(Xs, Ys, model.My, model.Mc)
    return py, pxx, G


def predict(rep, x: np.ndarray, t: float) -> np.ndarray:
    """A replicate's (prep, prepx, G) deterministic response at the cells, physical units: W(x; t)."""
    py, pxx, G = rep
    return py.to_physical(pxx.standardize(x, t) @ G.T, np.atleast_1d(float(t)))[0]


class CellReplicates:
    """Replicate models of some variables at the cells, refitted once per (block year, variable, month) and kept:
    the response to a path month and the fitted value of a historical month, per draw. Used by labour, whose
    shifts are cell by cell."""

    def __init__(self, D, models: dict, reps: pd.DataFrame):
        self.D, self.models, self.reps = D, models, reps
        self._data, self._fit = {}, {}

    def data(self, v: str, m: int):
        if (v, m) not in self._data:
            years, Y, X = self.D.month_data(v, m)
            self._data[(v, m)] = (years, Y, X[self.models[(v, m)].lagset])
        return self._data[(v, m)]

    def model(self, block_year: int, v: str, m: int):
        k = (block_year, v, m)
        if k not in self._fit:
            years, Y, Xl = self.data(v, m)
            self._fit[k] = refit(self.models[(v, m)], years, Y, Xl, C.PREDICTANDS[v][3],
                                 self.reps.loc[block_year, "years"], self.D.S.get("detrend_predictors", False))
        return self._fit[k]

    def response(self, block_year: int, v: str, d: pd.Timestamp, path: pd.DataFrame, t_star: float,
                 neutral: bool) -> np.ndarray:
        """Wr(x; t*) at the cells for path month d (x = the path, or 0 for the neutral path)."""
        mdl = self.models[(v, d.month)]
        return predict(self.model(block_year, v, d.month), x_vector(mdl, path, d, neutral), t_star)

    def fitted(self, block_year: int, v: str, m: int, year: int) -> np.ndarray:
        """Wr(x_obs(Y); Y) at the cells: the replicate's response to the observed indices of historical month (Y, m)."""
        years, _, Xl = self.data(v, m)
        yi = years.astype(int)
        k = int(np.searchsorted(yi, year))
        if k >= len(yi) or yi[k] != year:
            raise SystemExit(f"{v}, month {m}: no observed predictors for {year}")
        return predict(self.model(block_year, v, m), Xl[k], float(year))

    def replicate(self, block_year: int) -> int:
        return int(self.reps.loc[block_year, "replicate"])


def shift_table(D, models: dict, path: pd.DataFrame, blocks: pd.DataFrame, reps: pd.DataFrame, ws: str,
                t_star: float, variables=("T",), identity: bool = False) -> pd.DataFrame:
    """Eq. 3's shift for every draw, path month and region, each draw with its own replicate:
    Wr(x^S; t*) - Wr(x_obs(Y_d); Y_d) and Wr(0; t*) - Wr(x_obs(Y_d); Y_d), Wr = the replicate's model, aggregated
    to the regions of weight set `ws`. identity=True uses the model fitted on all years for every draw, which must
    reproduce the shifts of step 04 (a check of this function)."""
    _, codes = D.regions(ws)
    Wm = D.W(ws)                                                        # (regions, cells)
    dates = path.index[~path["lead_in"].astype(bool).to_numpy()]
    out = []
    for v in variables:
        kind = C.PREDICTANDS[v][3]
        for m in sorted({d.month for d in dates}):
            mdl = models[(v, m)]
            years, Y, X = D.month_data(v, m)
            Xl = X[mdl.lagset]
            yi = years.astype(int)
            md = [d for d in dates if d.month == m]
            xs = {d: x_vector(mdl, path, d) for d in md}
            x0 = x_vector(mdl, path, md[0], neutral=True)
            for _, b in blocks.iterrows():
                by, sh = int(b["block_year"]), int(b["shift_years"])
                if identity:
                    py, pxx, G = mdl.prep, mdl.prepx, mdl.G
                else:
                    py, pxx, G = refit(mdl, years, Y, Xl, kind, reps.loc[by, "years"], D.S.get("detrend_predictors", False))
                pred = lambda x, t: py.to_physical(pxx.standardize(x, t) @ G.T, np.atleast_1d(t))[0] @ Wm.T
                neutral = pred(x0, t_star)
                for d in md:
                    hy = d.year - sh
                    k = int(np.searchsorted(yi, hy))
                    if k >= len(yi) or yi[k] != hy:
                        raise SystemExit(f"{v}, month {m}: no observed predictors for {hy} (block {by})")
                    fitted = pred(Xl[k], float(hy))
                    scen = pred(xs[d], t_star)
                    out.append(pd.DataFrame({
                        "var": v, "draw": int(b["draw"]), "block_year": by,
                        "replicate": -1 if identity else int(reps.loc[by, "replicate"]),
                        "date": d, "hist_date": pd.Timestamp(hy, m, 1), "code": codes,
                        "shift_scenario": scen - fitted, "shift_neutral": neutral - fitted}))
    x = pd.concat(out, ignore_index=True)
    x = x.pivot_table(index=["draw", "block_year", "replicate", "date", "hist_date", "code"], columns="var",
                      values=["shift_scenario", "shift_neutral"])
    x.columns = [f"{v}_{k}" for k, v in x.columns]
    return x.reset_index().sort_values(["draw", "date", "code"]).reset_index(drop=True)
