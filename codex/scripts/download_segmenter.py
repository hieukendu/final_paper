"""Acquire the official VnCoreNLP word-segmentation runtime; no model training."""
from pathlib import Path
import concurrent.futures
import requests
from data_common import ROOT, file_sha, write_json

OUT = ROOT / "data/resources/vncorenlp"
BASE = "https://raw.githubusercontent.com/vncorenlp/VnCoreNLP/master/"
PATHS = ["VnCoreNLP-1.2.jar", "models/wordsegmenter/vi-vocab", "models/wordsegmenter/wordsegmenter.rdr", "Readme.md", "LICENSE.md"]

def get(p):
    dest = OUT / p
    if not dest.exists():
        r = requests.get(BASE + p, timeout=120)
        if not r.ok:
            if p == "LICENSE.md":
                return {"file": p, "status": "not_found", "http_status": r.status_code}
            raise RuntimeError(f"VnCoreNLP {p}: HTTP {r.status_code}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
    return {"file": p, "url": BASE + p, "sha256": file_sha(dest), "bytes": dest.stat().st_size, "status": "downloaded"}

if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(get, PATHS))
    write_json(OUT / "manifest.json", {"version": "VnCoreNLP-1.2", "files": results})
    print(results)
