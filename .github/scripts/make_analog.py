#!/usr/bin/env python3
"""Write scripts/helpers/labour_shocks_analog.py: Van's labour_shocks.py (branch dev_Van) with one change.

With --analog-onset Y (onset year of a past El Nino, e.g. 1997), the scenario's WBGT response in path month d is the
observed WBGT of the same calendar month of the analogue episode, minus the model's neutral year of that year:
    W_scen(d; t*) = W_neutral(d; t*) + [W_obs(Y + (d.year - onset), m) - W_hat(0; Y + (d.year - onset))]
cell by cell, for the median and the 90th percentile in the sun and in the shade. The rest (the replayed hourly WBGT
of the 73 historical blocks, the Hothaps capacity, the regional and sector weights) is unchanged. The path's onset year
is that of the forecast (2026). Outputs go to outputs/labour/analog_<Y>/.

  python .github/scripts/make_analog.py van/scripts/helpers/labour_shocks.py
"""
import pathlib, sys

src = pathlib.Path(sys.argv[1])
s = src.read_text()

old_arg = '    a = ap.parse_args(argv)\n'
new_arg = ('    ap.add_argument("--analog-onset", type=int, help="onset year of the past El Nino to replay as the scenario")\n'
           '    ap.add_argument("--path-onset", type=int, default=2026, help="onset year of the path (default 2026)")\n'
           '    a = ap.parse_args(argv)\n')
old_out = '        if scen is None:\n            return C.out(cfg, "labour", name)\n'
new_out = ('        if a.analog_onset:\n'
           '            dd = C.out(cfg, "labour", name).parent / f"analog_{a.analog_onset}"\n'
           '            dd.mkdir(parents=True, exist_ok=True)\n'
           '            return dd / name\n'
           '        if scen is None:\n            return C.out(cfg, "labour", name)\n')
old_resp = ('                    resp[(ke, q)] = [mdl.physical(simulate.x_vector(mdl, path, d, neutral), t_star)[0] '
            'for neutral in (False, True)]\n')
new_resp = old_resp + (
    '                    if a.analog_onset:\n'
    '                        ya = d.year - a.path_onset + a.analog_onset\n'
    '                        obs = D.fields[f"WBGT{e}_P{int(q)}"].loc[pd.Timestamp(ya, d.month, 1)].to_numpy(float)\n'
    '                        neu = mdl.physical(simulate.x_vector(mdl, path, d, True), float(ya))[0]\n'
    '                        resp[(ke, q)][0] = resp[(ke, q)][1] + (obs - neu)\n')
for o, n in [(old_arg, new_arg), (old_out, new_out), (old_resp, new_resp)]:
    if s.count(o) != 1:
        raise SystemExit(f"patch point not found exactly once: {o[:60]!r}")
    s = s.replace(o, n)
dst = src.with_name("labour_shocks_analog.py")
dst.write_text(s)
print(f"wrote {dst}")
