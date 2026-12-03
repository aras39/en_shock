"""Shocks of a new El Nino path from the stored fits (no re-estimation)."""
import pandas as pd

from common import CONFIGS, S, load_fits, prepare_all

MAIN = {"rice": "palay", "rice_no_luzon2015": "palay", "corn": "corn", "vr": "vr", "pf": "pf"}


def shocks_for_path(name, crop, drop, path_name, path):
    """Central national shocks and the bootstrap draws (rep, scenario_q, S, S_D) of the main series of
    `name` for one path, as shocks_direct.py computes them."""
    spec, data = prepare_all(crop, drop)
    fits = load_fits(name)
    one = {path_name: path}
    nat, _ = S.shocks(fits[-1], data, crop, spec, one)
    nat = nat[nat.crop == MAIN[name]]
    draws = []
    for rep in sorted(r for r in fits if r >= 0):
        b, _ = S.shocks(fits[rep], data, crop, spec, one)
        draws.append(b[b.crop == MAIN[name]].assign(rep=rep))
    return nat, pd.concat(draws, ignore_index=True)


def all_shocks(path_name, path):
    return {name: shocks_for_path(name, crop, drop, path_name, path) for name, crop, drop in CONFIGS}
