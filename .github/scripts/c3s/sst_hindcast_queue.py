#!/usr/bin/env python3
"""Fetch the C3S seasonal hindcasts of sea surface temperature over the tropical band (20S-20N, all longitudes;
1993-2016, all start months, leads 1-6), to compute the hindcast Nino-3.4 and RONI of each member and calibrate the
probabilities of the C3S forecast (January 2027 revision; Alper, 27 Dec 2026). Copied from hindcast_queue.py
(2 m temperature, dew point and rainfall over the Philippines): few, large requests that are submitted
once and collected later, so neither the Copernicus queue (one request of this account runs at a time; each waits
hours) nor the six-hour limit of a GitHub job matters.

One request per system: all twelve start months, sea surface temperature. A request
that fails is split into two halves of its start months and sent again (at most three tries for a single month).
The state (request ids and what is done) is a JSON file that the workflow keeps on a branch.

  python hindcast_queue.py STATE_JSON OUT_DIR
Each call: on the first call, deletes this account's queued or running requests for the hindcast dataset that are
not in the state (left over from the earlier one-request-per-month runs); submits what has no request yet; checks
every open request and downloads finished ones to OUT_DIR as {centre}_{system}_c{first}-{last}.nc. Prints a summary
and writes 'all_done' into the state once every system is complete.

The key is read from the environment (ECMWF_DATASTORES_URL, ECMWF_DATASTORES_KEY) and never printed.
"""
import json
import pathlib
import shutil
import sys
import zipfile

from ecmwf.datastores import Client

DATASET = "seasonal-monthly-single-levels"
SYSTEMS = [("ecmwf", "51"), ("ukmo", "610"), ("meteo_france", "9"), ("dwd", "22"), ("cmcc", "4"), ("ncep", "2"),
           ("jma", "4"), ("eccc", "4"), ("eccc", "5"), ("bom", "2")]
VARIABLES = ["sea_surface_temperature"]
MAX_TRIES = 3
# Systems moved to the end of the queue: their open request is deleted once (so the next systems can start), they are
# sent again as one request (split in halves only if it fails, as for any system) once every other system is complete.
DEFER = {"ukmo_610"}

state_path, out_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out_dir.mkdir(parents=True, exist_ok=True)
state = json.loads(state_path.read_text()) if state_path.exists() else {}
state.setdefault("systems", {})
state.setdefault("cleaned", True)   # never delete other requests of the account
client = Client(progress=False, maximum_tries=5)


def request(centre, system, months):
    return {"originating_centre": centre, "system": system, "variable": VARIABLES, "product_type": ["monthly_mean"],
            "year": [str(y) for y in range(1993, 2017)], "month": [f"{m:02d}" for m in months],
            "leadtime_month": [str(i) for i in range(1, 7)], "area": [20, -180, -20, 180],
            "data_format": "netcdf", "download_format": "unarchived"}


def save(path_tmp: pathlib.Path, stem: str) -> list[str]:
    """Netcdf as is; a zip of several netcdf files is unpacked as stem_a.nc, stem_b.nc, ..."""
    if zipfile.is_zipfile(path_tmp):
        names = []
        with zipfile.ZipFile(path_tmp) as z:
            for i, n in enumerate(x for x in z.namelist() if x.endswith(".nc")):
                dest = out_dir / f"{stem}_{chr(97 + i)}.nc"
                with z.open(n) as a, open(dest, "wb") as b:
                    shutil.copyfileobj(a, b)
                names.append(dest.name)
        path_tmp.unlink()
        return names
    dest = out_dir / f"{stem}.nc"
    path_tmp.rename(dest)
    return [dest.name]


# 1. the leftovers of the earlier runs (once)
if not state.get("cleaned"):
    ours = {c["id"] for s in state["systems"].values() for c in s if c.get("id")}
    old = []
    for status in ("accepted", "running"):
        jobs = client.get_jobs(limit=100, status=status)
        for rid in jobs.request_ids:
            r = client.get_remote(rid)
            if r.collection_id == DATASET and rid not in ours:
                old.append(rid)
    if old:
        client.delete(*old)
    print(f"deleted {len(old)} queued or running hindcast requests left over from the earlier runs")
    state["cleaned"] = True

# 1b. move the deferred systems to the end of the queue (once)
for key in DEFER:
    flag = f"deferred_{key}"
    if state.get(flag):
        continue
    chunks = state["systems"].get(key, [])
    if any(c.get("done") for c in chunks):
        state[flag] = True
        continue
    open_ids = [c["id"] for c in chunks if c.get("id")]
    if open_ids:
        try:
            client.delete(*open_ids)
        except Exception as e:  # already finished or gone
            print(f"{key}: could not delete the open request ({type(e).__name__})")
    state["systems"][key] = [{"months": list(range(1, 13)), "tries": 0}]
    state[flag] = True
    print(f"{key}: open request deleted; moved to the end of the queue")

# an earlier version split the deferred system into four parts; merge them back into one request if none was sent
for key in DEFER:
    chunks = state["systems"].get(key, [])
    if len(chunks) > 1 and not any(c.get("id") or c.get("done") or c.get("gave_up") for c in chunks):
        state["systems"][key] = [{"months": list(range(1, 13)), "tries": 0}]
        print(f"{key}: the four waiting parts merged back into one request")


def others_done(skip):
    return all(all(c.get("done") or c.get("gave_up") for c in state["systems"].get(f"{c_}_{s_}", [{}]))
               for c_, s_ in SYSTEMS if f"{c_}_{s_}" not in skip)


# 2. submit, check, download
for centre, system in SYSTEMS:
    key = f"{centre}_{system}"
    chunks = state["systems"].setdefault(key, [{"months": list(range(1, 13)), "tries": 0}])
    new = []
    for ch in chunks:
        if ch.get("done") or ch.get("gave_up"):
            new.append(ch)
            continue
        if not ch.get("id"):
            if key in DEFER and not others_done(DEFER):
                print(f"{key} months {ch['months'][0]}-{ch['months'][-1]}: waiting for the other systems")
                new.append(ch)
                continue
            ch["id"] = client.submit(DATASET, request(centre, system, ch["months"])).request_id
            ch["tries"] = ch.get("tries", 0) + 1
            print(f"{key} months {ch['months'][0]}-{ch['months'][-1]}: submitted")
            new.append(ch)
            continue
        r = client.get_remote(ch["id"])
        st = r.status
        ch["status"] = st
        if st == "successful":
            tmp = out_dir / f"{key}.part"
            r.download(str(tmp))
            ch["files"] = save(tmp, f"{key}_c{ch['months'][0]:02d}-{ch['months'][-1]:02d}")
            ch["done"] = True
            print(f"{key} months {ch['months'][0]}-{ch['months'][-1]}: downloaded {ch['files']}")
            new.append(ch)
        elif st in ("failed", "rejected", "dismissed", "deleted"):
            msg = ""
            try:
                msg = str(r.json.get("metadata", {}).get("log", ""))[-300:]
            except Exception:
                pass
            print(f"{key} months {ch['months'][0]}-{ch['months'][-1]}: {st} {msg}")
            m = ch["months"]
            if len(m) > 1:
                new += [{"months": m[: len(m) // 2], "tries": 0}, {"months": m[len(m) // 2:], "tries": 0}]
            elif ch["tries"] < MAX_TRIES:
                new.append({"months": m, "tries": ch["tries"]})
            else:
                ch["gave_up"] = True
                new.append(ch)
        else:
            print(f"{key} months {ch['months'][0]}-{ch['months'][-1]}: {st}")
            new.append(ch)
    state["systems"][key] = new

done = {k: all(c.get("done") or c.get("gave_up") for c in v) for k, v in state["systems"].items()}
state["all_done"] = all(done.values()) and len(done) == len(SYSTEMS)
print(f"complete: {sum(done.values())} of {len(SYSTEMS)} systems"
      + ("; ALL DONE" if state["all_done"] else ""))
gave = [f"{k} {c['months']}" for k, v in state["systems"].items() for c in v if c.get("gave_up")]
if gave:
    print("given up after three tries:", "; ".join(gave))
state_path.write_text(json.dumps(state, indent=1))
