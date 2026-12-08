"""The paths and quarters of the deliveries to SOAS, from `delivery:` in config.yaml; shared by
scripts/09_deliver_labour_shocks.py and scripts/10_deliver_world_rice_shocks.py."""
from __future__ import annotations

import datetime as dt
import json

from . import config as C


def _issue(cfg: dict) -> dt.datetime:
    return dt.datetime.strptime(str(cfg["delivery"]["forecast_issue"]), "%Y-%m")


def forecast_label(cfg: dict) -> str:
    """The forecast path's name in the delivery files, e.g. 'C3S forecast (Nov 2026)'."""
    return f"C3S forecast ({_issue(cfg):%b %Y})"


def forecast_month(cfg: dict) -> str:
    """The forecast's issue month in words, e.g. 'November 2026'."""
    return f"{_issue(cfg):%B %Y}"


def paths(cfg: dict) -> list[dict]:
    """The delivered paths, in the order of config.yaml: label (the name in the delivery files), key ('forecast', or
    the scenario folder and world rice path), first quarter, quarters, in_path (quarters inside the El Nino path) and
    labour_zero (quarters set to zero in the labour delivery)."""
    d = cfg["delivery"]
    zero = d.get("labour_zero") or {}
    out = []
    for p in d["paths"]:
        key = str(p["name"])
        out.append(dict(label=forecast_label(cfg) if key == "forecast" else str(p.get("label", key)), key=key,
                        first=str(p["first"]), quarters=int(p["quarters"]), in_path=int(p["in_path"]),
                        labour_zero=tuple(str(q) for q in zero.get(key, ()))))
    return out


def check_forecast(cfg: dict) -> None:
    """Stops if the C3S forecast of outputs/shared/path.csv (as step 04 recorded it in run_metadata.json) is not
    delivery.forecast_issue: the label and the quarters of the forecast path would then be wrong."""
    want = f"{_issue(cfg):%Y-%m}"
    meta = C.path(cfg, "outputs_dir") / "shared" / "run_metadata.json"
    got = json.loads(meta.read_text()).get("04_make_path", {}).get("forecast_start") if meta.exists() else None
    if got is None:
        print(f"note: no forecast recorded in {meta.name}; the forecast path is labelled {forecast_label(cfg)} "
              "(delivery.forecast_issue)")
    elif got != want:
        raise SystemExit(f"outputs/shared/path.csv is the C3S forecast of {got}, but delivery.forecast_issue in "
                         f"config.yaml is {want}: update delivery: (forecast_issue and the forecast quarters) first")
