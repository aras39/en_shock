#!/usr/bin/env python3
"""Copy files between a local folder and the Azure Blob container of the SAS URL in AZURE_SAS_URL.

  python .github/scripts/azure_blob.py download PREFIX LOCAL_DIR   # blobs PREFIX/... -> LOCAL_DIR/...
  python .github/scripts/azure_blob.py upload LOCAL_DIR PREFIX     # LOCAL_DIR/... -> blobs PREFIX/...
  python .github/scripts/azure_blob.py count PREFIX                # number of blobs under PREFIX

The SAS URL is read from the environment only: it is never printed, written to a file or put on a command line.
Large files are sent in 32 MB blocks, so any size works. Uploads replace blobs of the same name; nothing is deleted.
"""
from __future__ import annotations

import base64
import concurrent.futures as cf
import hashlib
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BLOCK = 32 * 1024 * 1024


def _sas() -> tuple[str, str]:
    sas = os.environ.get("AZURE_SAS_URL", "").strip()
    if "?" not in sas:
        raise SystemExit("AZURE_SAS_URL is not set")
    base, token = sas.split("?", 1)
    return base.rstrip("/"), token.lstrip("?")


def _url(name: str, extra: str = "") -> str:
    base, token = _sas()
    return f"{base}/{urllib.parse.quote(name)}?{token}{extra}"


def _req(url: str, method: str = "GET", data: bytes | None = None, headers: dict | None = None, tries: int = 4) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise SystemExit(f"Azure answered HTTP {e.code} ({e.reason}) for {method}")
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise SystemExit(f"Network error for {method} after {tries} tries")
    return b""


def list_blobs(prefix: str) -> list[tuple[str, int]]:
    base, token = _sas()
    out, marker = [], ""
    while True:
        q = f"&restype=container&comp=list&maxresults=5000&prefix={urllib.parse.quote(prefix)}"
        if marker:
            q += f"&marker={urllib.parse.quote(marker)}"
        root = ET.fromstring(_req(f"{base}?{token}{q}"))
        for b in root.iter("Blob"):
            out.append((b.findtext("Name"), int(b.findtext("Properties/Content-Length") or 0)))
        marker = root.findtext("NextMarker") or ""
        if not marker:
            return out


def download(prefix: str, local: pathlib.Path) -> None:
    prefix = prefix.strip("/") + "/"
    blobs = list_blobs(prefix)

    def one(item):
        name, size = item
        dest = local / name[len(prefix):]
        if dest.exists() and dest.stat().st_size == size:
            return 0
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(_url(name), timeout=600) as r, open(tmp, "wb") as f:
            while chunk := r.read(8 * 1024 * 1024):
                f.write(chunk)
        tmp.replace(dest)
        return size

    with cf.ThreadPoolExecutor(8) as ex:
        total = sum(ex.map(one, blobs))
    print(f"Downloaded {len(blobs)} blobs under {prefix} ({total / 1e9:.2f} GB new) to {local}")


def _put_file(path: pathlib.Path, name: str) -> int:
    size = path.stat().st_size
    if size <= BLOCK:
        data = path.read_bytes()
        _req(_url(name), "PUT", data, {"x-ms-blob-type": "BlockBlob", "Content-Length": str(size),
                                        "Content-MD5": base64.b64encode(hashlib.md5(data).digest()).decode()})
        return size
    ids = []
    with open(path, "rb") as f:
        i = 0
        while chunk := f.read(BLOCK):
            bid = base64.b64encode(f"{i:08d}".encode()).decode()
            _req(_url(name, f"&comp=block&blockid={urllib.parse.quote(bid)}"), "PUT", chunk,
                 {"Content-Length": str(len(chunk)),
                  "Content-MD5": base64.b64encode(hashlib.md5(chunk).digest()).decode()})
            ids.append(bid)
            i += 1
    body = ('<?xml version="1.0" encoding="utf-8"?><BlockList>'
            + "".join(f"<Latest>{b}</Latest>" for b in ids) + "</BlockList>").encode()
    _req(_url(name, "&comp=blocklist"), "PUT", body, {"Content-Length": str(len(body))})
    return size


def upload(local: pathlib.Path, prefix: str) -> None:
    prefix = prefix.strip("/")
    files = sorted(p for p in local.rglob("*") if p.is_file() and not p.name.endswith(".part"))
    existing = dict(list_blobs(prefix + "/")) if files else {}

    def one(p):
        name = f"{prefix}/{p.relative_to(local).as_posix()}"
        if existing.get(name) == p.stat().st_size and p.stat().st_size > BLOCK:
            return 0   # large file already there with the same size (the scripts write each file once)
        return _put_file(p, name)

    with cf.ThreadPoolExecutor(8) as ex:
        total = sum(ex.map(one, files))
    print(f"Uploaded {len(files)} files from {local} to {prefix}/ ({total / 1e9:.2f} GB sent)")


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "download":
        download(sys.argv[2], pathlib.Path(sys.argv[3]))
    elif cmd == "upload":
        upload(pathlib.Path(sys.argv[2]), sys.argv[3])
    elif cmd == "count":
        print(len(list_blobs(sys.argv[2].strip("/") + "/")))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
