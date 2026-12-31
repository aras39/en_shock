"""Download Alper's electricity CDD files of 30 Dec 2026 (aras39/en_shock, public) into data/reference/alper/.

Two branches, each pinned to its commit (Alper's email of 31 Dec 2026; change log E22):
- electricity-cdd-2026-12-racc (central): Stage 1 temperature with the 12-month accumulated positive RONI (racc),
  the global-temperature trend and the corrected December forecast (k = 0.78);
- electricity-cdd-2026-12 (sensitivity): the current Stage 1 temperature model (RONI, and RONI + DMI).
Only the files the electricity simulation and its checks use are fetched (no 16-region monthly tables, no cell
files). Files are saved unchanged under data/reference/alper/<branch>_<sha7>/<path>; existing files of the right
size are skipped. Local only, not committed (as data/reference/van/).

Run:  python scripts/download_alper_cdd.py
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/reference/alper"
REPO = "aras39/en_shock"
BRANCHES = {"electricity-cdd-2026-12-racc": "58a8e6d", "electricity-cdd-2026-12": "1d1dc2f"}
KEEP = ("effect_quarterly_3grids.csv", "simulated_daily_3grids.csv.gz", "simulated_daily_3grids_boot.csv.gz",
        "shift_by_block_3grids.csv", "shift_by_block_3grids_boot.csv", "path_response_17regions.csv",
        "hist_fitted_17regions.csv", "path.csv", "blocks.csv", "path_forecast_corrected.csv",
        "cell_weights_17regions.csv", "region_grid_map.csv", "shift_by_block_17regions.csv")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "en_shock"}), timeout=600) as r:
        return r.read()


def main():
    for branch, short in BRANCHES.items():
        info = json.loads(get(f"https://api.github.com/repos/{REPO}/commits/{branch}"))
        sha = info["sha"]
        if not sha.startswith(short):
            sys.exit(f"{branch} has moved to {sha[:7]} (pinned {short}): check with Alper before using it")
        tree = json.loads(get(f"https://api.github.com/repos/{REPO}/git/trees/{sha}?recursive=1"))["tree"]
        files = [t for t in tree if t["type"] == "blob" and (t["path"].split("/")[-1] in KEEP
                 or t["path"].startswith(("members/", "hist_fitted/", "logs/")))
                 and "labour" not in t["path"] and "/work/" not in t["path"]]
        dest = OUT / f"{branch}_{short}"
        n, mb = 0, 0.0
        for t in files:
            p = dest / t["path"]
            if p.exists() and p.stat().st_size == t["size"]:
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(get(f"https://raw.githubusercontent.com/{REPO}/{sha}/{t['path']}"))
            n, mb = n + 1, mb + t["size"] / 1e6
        print(f"{branch} ({short}): {len(files)} files, {n} downloaded ({mb:.0f} MB) -> {dest}")


if __name__ == "__main__":
    main()
