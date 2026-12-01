"""Create a separate PhoBERT input view without changing the original safe text."""
import base64
from pathlib import Path
import subprocess
import sqlite3
import os
from data_common import *

RES = ROOT / 'data/resources/vncorenlp'
CACHE = ROOT / 'data/cache/segmentation.sqlite3'

def run():
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(CACHE)
    db.execute('CREATE TABLE IF NOT EXISTS segments (hash TEXT PRIMARY KEY, text TEXT NOT NULL)')
    files = sorted((ROOT/'data/normalized').glob('*/*.jsonl')) + sorted((ROOT/'data/clean').glob('*/*.jsonl')) + sorted((ROOT/'data/candidates').glob('*.jsonl'))
    known = {x[0] for x in db.execute('SELECT hash FROM segments')}
    todo = {}
    for p in files:
        for r in read_jsonl(p):
            if r['text_sha256'] not in known:
                todo[r['text_sha256']] = r['text']
    infile = ROOT/'data/cache/segment_input.tsv'
    outfile = ROOT/'data/cache/segment_output.tsv'
    if todo:
        with infile.open('w', encoding='utf-8') as f:
            for key, text in sorted(todo.items()):
                f.write(key+'\t'+base64.b64encode(text.encode()).decode()+'\n')
        script = ROOT/'codex/scripts/SegmentBatch.java'
        subprocess.run(['javac','-encoding','UTF-8','-cp',str(RES/'VnCoreNLP-1.2.jar'),'-d',str(RES),str(script)], check=True)
        subprocess.run(['java','-Xmx3g','-cp',str(RES)+os.pathsep+str(RES/'VnCoreNLP-1.2.jar'),'SegmentBatch',str(infile),str(outfile)],cwd=RES,check=True)
        rows = []
        for line in outfile.read_text(encoding='utf-8').splitlines():
            key,value = line.split('\t',1)
            rows.append((key,base64.b64decode(value).decode('utf-8')))
        assert len(rows)==len(todo) and {x[0] for x in rows}==set(todo)
        db.executemany('INSERT OR REPLACE INTO segments VALUES (?,?)',rows)
        db.commit()
    segment_map = dict(db.execute('SELECT hash,text FROM segments'))
    for p in files:
        def add():
            for r in read_jsonl(p):
                r['text_phobert_segmented'] = segment_map[r['text_sha256']]
                r['word_segmenter'] = 'VnCoreNLP-1.2-wseg'
                yield r
        temp = p.with_suffix('.jsonl.segmenting')
        write_jsonl(temp,add())
        temp.replace(p)
    write_json(ROOT/'data/audit/segmentation.json',{'unique_texts_cached':len(segment_map),'files':len(files),
             'runtime_manifest':'data/resources/vncorenlp/manifest.json',
             'original_text_preserved':True,'segmented_field':'text_phobert_segmented'})
    print('SEGMENTATION_COMPLETE',len(segment_map),len(files),flush=True)

if __name__=='__main__':run()
