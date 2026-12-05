"""Download official ACL style and bibliographic metadata, recording URLs and hashes."""
from pathlib import Path
from urllib.request import Request, urlopen
import json, hashlib, concurrent.futures
ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT/'sources';SOURCES.mkdir(exist_ok=True)
papers=['2025.inlg-main.14','2024.findings-acl.784','2026.lrec-1.422',
        '2026.eacl-long.129','2020.findings-emnlp.92','2020.acl-main.747',
        '2023.emnlp-main.315','2023.findings-acl.507','2026.findings-aacl.1','N18-5012']
assets={**{f'{p}.bib':f'https://aclanthology.org/{p}.bib' for p in papers},
        'acl.sty':'https://raw.githubusercontent.com/acl-org/acl-style-files/master/acl.sty',
        'acl_natbib.bst':'https://raw.githubusercontent.com/acl-org/acl-style-files/master/acl_natbib.bst',
        'formatting.md':'https://raw.githubusercontent.com/acl-org/acl-style-files/master/formatting.md'}
def fetch(item):
    name,url=item
    data=urlopen(Request(url,headers={'User-Agent':'Academic manuscript preparation'}),timeout=40).read()
    assert len(data)>50
    target=ROOT/name if name in ['acl.sty','acl_natbib.bst'] else SOURCES/name
    target.write_bytes(data)
    return {'file':str(target.relative_to(ROOT)),'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool: manifest=list(pool.map(fetch,assets.items()))
(SOURCES/'official_assets.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(manifest,indent=2))
