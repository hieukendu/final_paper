"""Download pinned dataset files, never execute remote dataset/model code.

HF_TOKEN is read from workspace .env/environment and never written to logs/manifests.
Run from any cwd: python codex/scripts/download_datasets.py
"""
from __future__ import annotations

import concurrent.futures
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import time
from datetime import datetime, timezone

import requests
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
TOKEN = os.getenv("HF_TOKEN") or dotenv_values(ROOT / ".env").get("HF_TOKEN")

HF_SOURCES = [
    ("uit_vsfc", "uitnlp/vietnamese_students_feedback", "main", "canonical_metadata"),
    ("uit_vsfc_parquet", "uitnlp/vietnamese_students_feedback", "refs/convert/parquet", "canonical_data_conversion"),
    ("uit_vsmec", "tridm/UIT-VSMEC", "main", "community_mirror"),
    ("uit_vsmec_crosscheck", "visolex/UIT-VSMEC", "main", "secondary_mirror_crosscheck"),
    ("vigoemotions", "uitnlp/vigoemotions", "main", "author_source"),
    ("vihsd_hf", "uitnlp/vihsd", "main", "author_source_crosscheck"),
    ("vihos", "phusroyal/ViHOS", "main", "author_source"),
    ("vilexnorm_hf", "visolex/ViLexNorm", "main", "secondary_mirror_crosscheck"),
    ("viisa_hf", "HiAmNear/ViISA", "main", "unverified_mirror_not_gold"),
    ("aivivn_hf", "HelloWorld2307/aivivn_test", "main", "unverified_mirror_crosscheck"),
]

GH_SOURCES = [
    ("vigoemotions_github", "ricardo-tran/ViGoEmotions", ["README.md", "LICENSE*", "corpus/*", "annotation/*"], "author_public_source"),
    ("aivivn", "VietHoang1512/aivivn-sentiment-classification", ["README.md", "LICENSE*", "data/*"], "competition_participant_archive"),
    ("viisa", "HuyGiaLuu/ViISA", ["README.md", "LICENSE*", "Implicit_Sentiment_VietNamese/*.csv", "Implicit_Sentiment_VietNamese/README.md"], "author_source"),
    ("vihsd", "sonlam1102/vihsd", ["README.md", "LICENSE*", "data/*"], "author_source"),
    ("vilexnorm", "ngxtnhi/ViLexNorm", ["README.md", "LICENSE*", "data/*", "dataset/*", "datasets/*"], "author_source"),
    ("visolex_dictionary", "HaDung2002/visolex", ["README.md", "LICENSE*", "dict/*"], "author_resource"),
    ("visolex_resources", "AnhHoang0529/ViSoLex-Resources", ["README.md", "LICENSE*", "data/*", "raw_data/ViLexNorm/*"], "author_resource"),
]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def metadata(url: str, hf: bool = False):
    headers = {"Authorization": f"Bearer {TOKEN}"} if hf and TOKEN else {}
    r = requests.get(url, headers=headers, timeout=60)
    if not r.ok:
        raise RuntimeError(f"metadata HTTP {r.status_code}: {url.split('?')[0]}")
    return r.json()


def prepare_sources():
    sources, tasks = [], []
    for name, repo, revision, role in HF_SOURCES:
        api_url = f"https://huggingface.co/api/datasets/{repo}/revision/{requests.utils.quote(revision, safe='')}"
        try:
            info = metadata(api_url, hf=True)
            sha = info["sha"]
            source = {"name": name, "provider": "huggingface", "repo": repo,
                      "requested_revision": revision, "revision": sha, "role": role,
                      "gated": info.get("gated"), "card_data": info.get("cardData", {}),
                      "url": f"https://huggingface.co/datasets/{repo}", "files": []}
            for x in info.get("siblings", []):
                p = x["rfilename"]
                if p.endswith((".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".parquet", ".py", ".zip")) or "LICENSE" in p:
                    tasks.append((source, p, f"https://huggingface.co/datasets/{repo}/resolve/{sha}/{p}", True))
            sources.append(source)
            print(f"PINNED {name}: {sha}", flush=True)
        except Exception as e:
            sources.append({"name": name, "provider": "huggingface", "repo": repo,
                            "role": role, "status": "metadata_failed", "error": str(e), "files": []})
            print(f"METADATA_FAILED {name}: {type(e).__name__}", flush=True)
    for name, repo, patterns, role in GH_SOURCES:
        try:
            meta = metadata(f"https://api.github.com/repos/{repo}")
            branch = meta["default_branch"]
            tree = metadata(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1")
            if tree.get("truncated"):
                raise RuntimeError("GitHub tree truncated; refusing incomplete inventory")
            sha = tree["sha"]
            source = {"name": name, "provider": "github", "repo": repo, "revision": sha,
                      "role": role, "url": f"https://github.com/{repo}", "files": []}
            for x in tree.get("tree", []):
                p = x["path"]
                if x["type"] == "blob" and any(fnmatch.fnmatch(p, pattern) for pattern in patterns):
                    tasks.append((source, p, f"https://raw.githubusercontent.com/{repo}/{sha}/{requests.utils.quote(p, safe='/')}", False))
            sources.append(source)
            print(f"PINNED {name}: {sha}", flush=True)
        except Exception as e:
            cached = [json.loads(p.read_text(encoding="utf-8"))
                      for p in (DATA / "raw" / name).rglob("*.source.json")]
            valid_cache = cached and all((ROOT / x["path"]).exists() and digest(ROOT / x["path"]) == x["sha256"] for x in cached)
            sources.append({"name": name, "provider": "github", "repo": repo,
                            "role": role, "status": "cached_pinned_snapshot_verified" if valid_cache else "metadata_failed",
                            "revision": cached[0]["revision"] if valid_cache else None,
                            "metadata_refresh_error": str(e), "files": cached if valid_cache else []})
            print(f"METADATA_FAILED {name}: {type(e).__name__}", flush=True)
    return sources, tasks


def download(task):
    source, relative, url, hf = task
    target = DATA / "raw" / source["name"] / relative
    # Do not overwrite any already acquired raw bytes with a different version.
    stamp = target.parent / (target.name + ".source.json")
    result = {"path": str(target.relative_to(ROOT)).replace("\\", "/"),
              "source_path": relative, "url": url, "revision": source["revision"]}
    if target.exists() and stamp.exists():
        old = json.loads(stamp.read_text(encoding="utf-8"))
        if old.get("revision") != source["revision"]:
            result.update(status="revision_conflict", error="existing raw revision differs; keep old bytes")
            return source, result
        if old.get("sha256") == digest(target):
            return source, old
        raise RuntimeError(f"Raw checksum changed: {target.relative_to(ROOT)}")
    headers = {"Authorization": f"Bearer {TOKEN}"} if hf and TOKEN else {}
    for attempt in range(3):
        try:
            with requests.get(url, headers=headers, timeout=(20, 90), stream=True) as resp:
                if not resp.ok:
                    if resp.status_code in (401, 403, 404):
                        result.update(status="access_failed", http_status=resp.status_code)
                        return source, result
                    resp.raise_for_status()
                target.parent.mkdir(parents=True, exist_ok=True)
                part = target.with_name(target.name + ".part")
                with part.open("wb") as f:
                    for chunk in resp.iter_content(1024 * 1024):
                        f.write(chunk)
                part.replace(target)
            result.update(status="downloaded", bytes=target.stat().st_size, sha256=digest(target),
                          downloaded_at_utc=datetime.now(timezone.utc).isoformat())
            stamp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return source, result
        except Exception as e:
            if attempt == 2:
                result.update(status="download_failed", error=type(e).__name__)
                return source, result
            time.sleep(1 + attempt)


def author_vsmec_source():
    """Original spreadsheets linked by the UIT NLP authors, no Google sign-in used."""
    import gdown
    folder='1HooABJyrddVGzll7fgkJ6VzkG_XuWfRu'
    directory=DATA/'raw/uit_vsmec_author_drive'
    expected=['train_nor_811.xlsx','valid_nor_811.xlsx','test_nor_811.xlsx']
    if not all((directory/p).exists() for p in expected):
        gdown.download_folder(id=folder,output=str(directory),quiet=True,use_cookies=False)
    source={'name':'uit_vsmec_author_drive','provider':'google_drive_author_link',
            'role':'canonical_author_source','url':f'https://drive.google.com/drive/folders/{folder}',
            'revision':'download_snapshot_2026-12-01','revision_kind':'captured_content_hashes_not_remote_version_id','files':[]}
    for name in expected:
        path=directory/name
        if not path.exists():raise FileNotFoundError('Author VSMEC file missing: '+name)
        result={'path':str(path.relative_to(ROOT)).replace('\\','/'),'source_path':name,'url':source['url'],
                'revision':source['revision'],'status':'downloaded','sha256':digest(path),'bytes':path.stat().st_size,
                'downloaded_at_utc':datetime.now(timezone.utc).isoformat()}
        stamp=path.parent/(path.name+'.source.json')
        if stamp.exists():
            old=json.loads(stamp.read_text(encoding='utf-8'))
            if old['sha256']!=result['sha256']:raise RuntimeError('Author VSMEC raw bytes changed')
            result=old
        else:stamp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        source['files'].append(result)
    source['status']='downloaded'
    return source


def main():
    DATA.mkdir(exist_ok=True)
    (DATA / "manifests").mkdir(exist_ok=True)
    sources, tasks = prepare_sources()
    print(f"FILES_TO_FETCH {len(tasks)}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for source, result in pool.map(download, tasks):
            source["files"].append(result)
            print(f"{result['status']} {result['path']} {result.get('bytes', '')}", flush=True)
    for source in sources:
        if "status" not in source:
            source["status"] = "downloaded" if source["files"] and all(x["status"] == "downloaded" for x in source["files"]) else "incomplete"
    sources.append(author_vsmec_source())
    manifest = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "credential_values_logged": False,
                "sources": sources, "scope": "Paper datasets and Vietnamese auxiliary/normalization resources; not every dataset cited in related work"}
    path = DATA / "manifests" / "downloads.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SUMMARY", {s["name"]: s["status"] for s in sources}, flush=True)


if __name__ == "__main__":
    main()
