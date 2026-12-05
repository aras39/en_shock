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


SEED = 20261206


def member_pairing(members, reps, seed=SEED):
    """Assign one C3S member to each bootstrap draw: every member equally often, in random order."""
    import numpy as np
    k = -(-len(reps) // len(members))
    order = np.random.default_rng(seed).permutation(np.tile(np.arange(len(members)), k))[:len(reps)]
    return {rep: members[i] for rep, i in zip(reps, order)}


def joint_shocks(path_name, path, member_paths):
    """Shocks with forecast and estimation uncertainty together (methodology v5, Section 3.5): the central
    shock is that of the median path; each bootstrap draw uses one member path (member_pairing). Also
    returns, for each series, the totals of every member with the central estimates (forecast uncertainty
    alone). member_paths: member id -> quarterly path."""
    res, fc = {}, {}
    names = sorted(member_paths)
    for name, crop, drop in CONFIGS:
        spec, data = prepare_all(crop, drop)
        fits = load_fits(name)

        def one(p, f):
            d, _ = S.shocks(f, data, crop, spec, {path_name: p})
            return d[d.crop == MAIN[name]]
        central = one(path, fits[-1])
        reps = sorted(r for r in fits if r >= 0)
        pair = member_pairing(names, reps)
        draws = pd.concat([one(member_paths[pair[r]], fits[r]).assign(rep=r) for r in reps], ignore_index=True)
        fc[name] = pd.concat([one(member_paths[m], fits[-1]).assign(member=m) for m in names], ignore_index=True)
        res[name] = (central, draws)
    return res, fc
