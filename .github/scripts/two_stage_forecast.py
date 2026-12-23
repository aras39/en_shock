"""Two-stage timing paths (rice, corn) for a newer C3S forecast: chain_two_stage.py, C3S path only,
with the stage-1 weather of that forecast. Usage: python two_stage_dec.py AGRI_REPO SIM_CSV OUTDIR"""
import sys, shutil, pathlib
repo, sim, outdir = map(pathlib.Path, sys.argv[1:4])
sys.path.insert(0, str(repo / "scripts")); sys.path.insert(0, str(repo / "src"))
import chain_two_stage as m
outdir.mkdir(parents=True, exist_ok=True)
for c in ("rice", "corn", "vr", "pf"):
    shutil.copy(repo / "outputs/tables" / f"shocks_{c}.csv", outdir / f"shocks_{c}.csv")
m.SCEN = {"c3s": "C3S forecast (Nov 2026)"}   # quarters of the direct shocks' forecast path (the same quarters)
m.FORECAST_SIM = sim
m.TAB = m.FIG = m.OUT = outdir
m.figure = lambda *a, **k: None
m.main("roni")
