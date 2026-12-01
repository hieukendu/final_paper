"""Independent checks against raw bytes, parsed data, actual tasks and overlap.

--near uses a different MinHash seed from preparation and checks text similarity
between candidate/clean training records and protected holdouts. No model runs.
"""
from __future__ import annotations
import argparse
import json
from collections import Counter,defaultdict
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
from datasketch import MinHash,MinHashLSH
from rapidfuzz.fuzz import ratio
from data_common import *

DS=['uit_vsfc','uit_vsmec','aivivn','vigoemotions','vihsd','vihos','vilexnorm','viisa']

def near_audit(training,holdout):
    held={dedup_key(r['text']):r for r in holdout if len(dedup_key(r['text']))>=40}
    lsh=MinHashLSH(threshold=.70,num_perm=64)
    index={}
    for i,(text,r) in enumerate(sorted(held.items())):
        m=MinHash(num_perm=64,seed=SEED+97)
        m.update_batch(list({text[k:k+5].encode() for k in range(len(text)-4)}))
        lsh.insert(str(i),m);index[str(i)]=(text,r)
    print('INDEPENDENT_NEAR holdout_texts',len(index),flush=True)
    pairs=[];seen=set()
    for i,r in enumerate(training):
        text=dedup_key(r['text'])
        if len(text)<40 or text in seen:continue
        seen.add(text)
        m=MinHash(num_perm=64,seed=SEED+97)
        m.update_batch(list({text[k:k+5].encode() for k in range(len(text)-4)}))
        for key in sorted(lsh.query(m)):
            other,item=index[key];score=ratio(text,other)/100
            if score>=.97:
                pairs.append({'training':r['example_id'],'protected':item['example_id'],'similarity':score})
        if i and i%10000==0:print('INDEPENDENT_NEAR train',i,'pairs',len(pairs),flush=True)
    return pairs

def run(near=False,annotation_root=None):
    annotation_root=annotation_root or ROOT/'annonator'
    failures=[];checks={}
    # Every actual raw file must have a matching acquisition sidecar.
    raw=list((ROOT/'data/raw').rglob('*.source.json'))
    bad=[]
    for meta in raw:
        d=json.loads(meta.read_text(encoding='utf-8'));p=ROOT/d['path']
        if not p.exists() or file_sha(p)!=d['sha256'] or p.stat().st_size!=d['bytes']:bad.append(d['path'])
    checks['raw_file_hashes']={'files_checked':len(raw),'mismatches':bad}
    if bad:failures.append('raw_hash_mismatch')
    canonical=[];clean=[]
    for ds in DS:
        for p in (ROOT/f'data/normalized/{ds}').glob('*.jsonl'):canonical.extend(read_jsonl(p))
        for p in (ROOT/f'data/clean/{ds}').glob('*.jsonl'):clean.extend(read_jsonl(p))
    index={r['example_id']:r for r in canonical}
    if len(index)!=len(canonical):failures.append('canonical_ids_not_unique')
    invalid=[]
    for r in canonical:
        if r['text_sha256']!=text_digest(r['text']):invalid.append(r['example_id'])
        if not all(r['labels'][f] is None and not r['label_mask'][f] for f in PRAG):invalid.append(r['example_id']+':pragmatic_gold_invented')
        if not isinstance(r.get('text_phobert_segmented'),str):invalid.append(r['example_id']+':missing_segmentation')
        if any(r['label_mask'][k]!=(r['labels'][k] is not None) for k in FIELDS):invalid.append(r['example_id']+':mask_mismatch')
    checks['canonical_integrity']={'rows':len(canonical),'unique_ids':len(index),'errors':invalid[:100]}
    if invalid:failures.append('canonical_integrity')
    protected=[r for r in canonical if r['split']!='train']
    tests=[r for r in canonical if r['split'] in {'test','official_test_unlabeled'}]
    candidate_path=ROOT/'data/candidates/privacy_reviewed_main.jsonl'
    calibration_path=ROOT/'data/candidates/privacy_reviewed_calibration.jsonl'
    candidates=list(read_jsonl(candidate_path if candidate_path.exists() else ROOT/'data/candidates/main_12622.jsonl'))
    calibration=list(read_jsonl(calibration_path if calibration_path.exists() else ROOT/'data/candidates/calibration_300.jsonl'))
    reserve=list(read_jsonl(ROOT/'data/candidates/reserve.jsonl'))
    train=[r for r in clean if r['split']=='train']
    dev=[r for r in clean if r['split']=='dev']
    candidate_ids=[r['example_id'] for r in candidates]
    if len(candidates)!=12622 or len(set(candidate_ids))!=12622:failures.append('candidate_count_ids')
    if len({r['group_id'] for r in candidates+calibration+reserve})!=len(candidates+calibration+reserve):failures.append('candidate_calibration_reserve_group_overlap')
    if any(any(r['labels'][f] is not None for f in FIELDS) for r in candidates+calibration):failures.append('prefilled_main_labels')
    cross={}
    for label,left,right in [('aux_train_vs_protected',train,protected),('candidate_vs_protected',candidates,protected),
                             ('calibration_vs_protected',calibration,protected),('aux_train_vs_candidates_calibration',train,candidates+calibration),
                             ('dev_vs_test',dev,tests)]:
        cross[label]={}
        for key,fn in [('group_id',lambda r:r['group_id']),('exact_recomputed',lambda r:dedup_key(r['text'])),
                       ('template_recomputed',lambda r:leakage_template_key(r['text']))]:
            n=len({fn(r) for r in left}&{fn(r) for r in right});cross[label][key]=n
            if n:failures.append(label+':'+key)
    checks['cross_source_leakage']=cross
    if near:
        pairs=near_audit(train+candidates+calibration,protected)
        write_jsonl(ROOT/'data/audit/independent_near_overlap_pairs.jsonl',pairs)
        checks['independent_near_audit']={'pairs':len(pairs),'train_and_candidates':len(train+candidates+calibration),
             'protected_records':len(protected),'threshold':.97,'min_length':40,'retrieval':'MinHash64 char5 seed different from preparation','exhaustive':False}
        if pairs:failures.append('independent_near_overlap')
    else:
        prev=ROOT/'data/audit/validation.json'
        if prev.exists():checks['previous_near_audit_not_rerun']=json.loads(prev.read_text()).get('checks',{}).get('independent_near_audit')
    task=annotation_root/'COORDINATOR_ONLY/task_manifest.json'
    if task.exists():
        manifest=json.loads(task.read_text(encoding='utf-8'))
        key={r['example_id']:r for r in read_jsonl(annotation_root/'COORDINATOR_ONLY/source_key.jsonl')}
        from build_annotation_packets import ANSWER_FIELDS,excel_safe
        errors=[];roles={'A':set(),'B':set()};files=0
        for b in manifest['batches']:
            for role in roles:
                p=annotation_root/b[role];rows=read_csv(p);files+=1
                if {x['example_id'] for x in rows}!=set(b['ids']) or len(rows)!=len(b['ids']):errors.append(str(p))
                for r in rows:
                    if r['text']!=excel_safe(key[r['example_id']]['text']) or r['text_sha256']!=key[r['example_id']]['text_sha256']:errors.append(r['example_id']+':packet_text')
                    if any(r[f] for f in ANSWER_FIELDS):errors.append(r['example_id']+':prefilled_answer')
                    if any(f in r for f in ['source_labels_for_audit_only','original_labels','dataset']):errors.append(r['example_id']+':unblinded')
                    if b['phase']!='calibration':roles[role].add(r['example_id'])
        checks['annotation_packets']={'files':files,'main_A':len(roles['A']),'main_B':len(roles['B']),'calibration':len(calibration),'errors':errors[:100]}
        if errors or roles['A']!=set(candidate_ids) or roles['B']!=set(candidate_ids):failures.append('annotation_packet_integrity')
        selected_map={r['example_id']:r for r in candidates+calibration}
        if set(key)!=set(selected_map) or any(key[sid]['text_sha256']!=selected_map[sid]['text_sha256'] for sid in set(key)&set(selected_map)):
            failures.append('annotation_packets_use_stale_candidate_view')
    else:failures.append('annotation_packets_missing')
    checks['main_gold_status']={'human_labels_available':False,'main_training_ready':False,'expected_next_step':'human_privacy_review_then_independent_annotation'}
    out={'status':'PASS_MACHINE_PREPARATION' if not failures else 'FAIL','failures':sorted(set(failures)),'checks':checks,
         'limitation':'No thread/author metadata; semantic/context leakage cannot be proven absent. Near retrieval is approximate. Raw contains original sensitive text; human privacy review remains a required task.'}
    write_json(ROOT/'data/audit/validation.json',out)
    print('VALIDATION',out['status'],out['failures'],flush=True)
    if failures:raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--near',action='store_true');p.add_argument('--annotation-root',type=Path);args=p.parse_args();run(args.near,args.annotation_root)
