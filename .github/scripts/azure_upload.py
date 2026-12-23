#!/usr/bin/env python3
"""Upload a local folder to the Azure Blob container given by AZURE_SAS_URL, under a prefix.

  python .github/scripts/azure_upload.py LOCAL_DIR REMOTE_PREFIX

Every file below LOCAL_DIR goes to <container>/REMOTE_PREFIX/<relative path>. Existing blobs with the same name
are replaced (the token has no delete right, so nothing else is ever removed). The SAS URL is read from the
environment and never printed.
"""
import base64, hashlib, os, pathlib, sys, urllib.parse, urllib.request

def main() -> int:
    sas = os.environ.get("AZURE_SAS_URL", "").strip()
    if "?" not in sas:
        print("::error::AZURE_SAS_URL is not set"); return 1
    base, token = sas.split("?", 1)
    token = token.lstrip("?")
    local, prefix = pathlib.Path(sys.argv[1]), sys.argv[2].strip("/")
    files = sorted(p for p in local.rglob("*") if p.is_file())
    if not files:
        print(f"::error::No files in {local}"); return 1
    for p in files:
        rel = p.relative_to(local).as_posix()
        name = f"{prefix}/{rel}"
        data = p.read_bytes()
        url = f"{base.rstrip('/')}/{urllib.parse.quote(name)}?{token}"
        req = urllib.request.Request(url, data=data, method="PUT", headers={
            "x-ms-blob-type": "BlockBlob",
            "Content-MD5": base64.b64encode(hashlib.md5(data).digest()).decode(),
            "Content-Length": str(len(data)),
        })
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            print(f"::error::Upload of {name} failed: HTTP {e.code} {e.reason}"); return 1
        print(f"Uploaded {name} ({len(data)/1e3:.1f} kB, HTTP {status})")
    print(f"{len(files)} files written to Azure under {prefix}/")
    return 0

if __name__ == "__main__":
    sys.exit(main())
