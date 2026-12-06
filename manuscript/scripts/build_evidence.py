"""Recompute manuscript evidence from frozen data and saved predictions; no training."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, json, hashlib, statistics
import numpy as np
from sklearn.metrics import f1_score, cohen_kappa_score

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'manuscript' / 'evidence'
OUT.mkdir(parents=True, exist_ok=True)
RUNS = ROOT / 'result/result after run/viPragSent_final_20261203/runs'
LIGHT = ROOT / 'result/result after run/viPragSent_final_light_20261204'
DATA = ROOT / 'huh/data/final/v1'
PRAG = ['implicit','sarcasm','irony','idiom','code_switch','mocking']
FIELDS = PRAG + ['polarity_intended','emotion']
CLASSES = [['negative','neutral','positive'],['anger','disgust','enjoyment','fear','sadness','surprise','other']]
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def jl(p): return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]
def write(name, x): (OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def ms(v): return [statistics.mean(v),statistics.stdev(v) if len(v)>1 else 0.]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

splits = {s:jl(DATA/f'{s}.jsonl') for s in ['train','dev','test']}
gold = {r['example_id']:r for rows in splits.values() for r in rows}
ids = sorted(r['example_id'] for r in splits['test'])
y = np.array([[gold[i]['labels'][k] for k in PRAG] for i in ids])
stats={}
for s, rows in splits.items():
    z=np.array([[r['labels'][k] for k in PRAG] for r in rows])
    stats[s]={'n':len(rows),'sources':dict(Counter(r['dataset'] for r in rows)),
              'positive_counts':dict(zip(PRAG,z.sum(0).tolist())),
              'label_cardinality':dict(sorted(Counter(z.sum(1).tolist()).items())),
              'polarity':dict(Counter(r['labels']['polarity_intended'] for r in rows)),
              'emotion':dict(Counter(r['labels']['emotion'] for r in rows)),
              'cooccurrence':(z.T@z).tolist(), 'sha256':sha(DATA/f'{s}.jsonl')}
write('dataset_statistics.json',stats)

# Recompute agreement on the exact final IDs, excluding calibration, duplicates and skip/uncertain.
returns={}
for side in ['A','B']:
    byid={}
    for p in (DATA/f'annotation_returns/{side}').glob('*.csv'):
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            i=r['example_id']
            if i in gold:
                assert i not in byid, ('duplicate annotation',side,i)
                byid[i]=r
    assert set(byid)==set(gold)
    returns[side]=byid
agreement={}
for k in FIELDS:
    pairs=[(returns['A'][i][k],returns['B'][i][k]) for i in sorted(gold)
           if returns['A'][i].get('decision')=='label' and returns['B'][i].get('decision')=='label'
           and returns['A'][i][k]!='' and returns['B'][i][k]!='']
    a,b=map(list,zip(*pairs)); n=len(pairs)
    pooled=Counter(a+b); de=1-sum(v*(v-1) for v in pooled.values())/(2*n*(2*n-1))
    do=sum(x!=z for x,z in pairs)/n
    agreement[k]={'paired_n':n,'agreement':1-do,'kappa':float(cohen_kappa_score(a,b)),
                  'alpha_nominal':1-do/de if de else 1.,'A_counts':dict(Counter(a)),'B_counts':dict(Counter(b))}
write('agreement_recomputed.json',agreement)

records=[]; preds={}; groups=defaultdict(list); provenance=[]
for p in sorted(RUNS.rglob('test_metrics.json')):
    d=p.parent;c=read(d/'config.json');m=read(p);f=read(d/'freeze.json')
    z={r['example_id']:r for r in read(d/'test_predictions.json')}
    assert len(z)==len(ids) and set(z)==set(ids)
    for i in ids:
        expected=[gold[i]['labels'][k] for k in PRAG]+[CLASSES[j].index(gold[i]['labels'][k]) for j,k in enumerate(FIELDS[6:])]
        assert z[i]['labels']==expected
    pred=np.array([[z[i]['probabilities'][j][0]>=f['thresholds'][j] for j in range(6)] for i in ids],dtype=int)
    heads={PRAG[j]:float(f1_score(y[:,j],pred[:,j],labels=[0,1],average='macro',zero_division=0)) for j in c['active_heads'] if j<6}
    assert abs(statistics.mean(heads.values())-m['macro_f1'])<1e-12
    for h in m['per_head']: assert abs(heads[h['head']]-h['macro_f1'])<1e-12
    key=f"{c['group']}/{c['variant']}"
    rec={'key':key,'seed':c['seed'],'run_id':c['run_id'],'macro_f1':m['macro_f1'],'heads':heads,
         'positive_f1':{h['head']:h['positive_f1'] for h in m['per_head']},
         'polarity':m.get('polarity_intended',{}),'emotion':m.get('emotion',{}),'config':c,
         'thresholds':f['thresholds'],'metrics_path':str(p.relative_to(ROOT))}
    records.append(rec); groups[key].append(rec); preds[(key,c['seed'])]=pred
    provenance.append({'run_id':c['run_id'],'prediction_sha256':sha(d/'test_predictions.json'),
                       'metrics_sha256':sha(p),'config_sha256':sha(d/'config.json'),
                       'freeze_sha256':sha(d/'freeze.json'),'training_provenance':read(d/'provenance.json')})
# Anonymize machine names for review: hosts become node-1..N in sorted order (same mapping as huh/public_release).
hosts=sorted({x['training_provenance']['host'] for x in provenance if x['training_provenance'].get('host')})
for x in provenance:
    if x['training_provenance'].get('host'):x['training_provenance']['host']=f"node-{hosts.index(x['training_provenance']['host'])+1}"
write('run_evidence.json',records);write('source_hashes.json',provenance)
aggregate={}
for key,rs in groups.items():
    aggregate[key]={'macro':ms([r['macro_f1'] for r in rs]),
      'heads':{h:ms([r['heads'][h] for r in rs]) for h in rs[0]['heads']},
      'positive_f1':{h:ms([r['positive_f1'][h] for r in rs]) for h in rs[0]['heads']},
      'polarity':ms([r['polarity']['macro_f1'] for r in rs]) if rs[0]['polarity'] else None,
      'emotion':ms([r['emotion']['macro_f1'] for r in rs]) if rs[0]['emotion'] else None,
      'ece':ms([r['polarity']['ece10'] for r in rs]) if rs[0]['polarity'] else None}
write('aggregate.json',aggregate)

# Exploratory post-hoc hierarchical paired bootstrap: same IDs and matched seeds.
# Comparisons fixed here before running resampling; no model/prompt/threshold changes.
comparisons=[('7b/vipragsent_vistral','7b/vistral_sft'),
 ('full/vipragsent','multilabel/target_only'),
 ('full/vipragsent','ablation/no_aux_pragmatic_only'),
 ('full/vipragsent','ablation/no_rationale'),
 ('full/vipragsent','ablation/no_emotion'),
 ('full/vipragsent','ablation/no_uncertainty'),
 ('low_resource/full_64','low_resource/multilabel_64'),
 ('low_resource/full_256','low_resource/multilabel_256')]
seeds=[17,29,43]; B=5000; rng=np.random.default_rng(20261204)
keys=sorted(set(k for pair in comparisons for k in pair))
features=[]
for k in keys:
    for s in seeds:
        z=preds[(k,s)]
        features.append(np.stack([(y==1)&(z==1),(y==0)&(z==0),(y==0)&(z==1),(y==1)&(z==0)],axis=-1))
features=np.stack(features).transpose(1,0,2,3).reshape(len(ids),-1).astype(float)
scores=[]; seed_weights=[]
for start in range(0,B,100):
    n=min(100,B-start)
    weights=rng.multinomial(len(ids),np.full(len(ids),1/len(ids)),size=n).astype(float)
    counts=(weights@features).reshape(n,len(keys),3,6,4)
    tp,tn,fp,fn=np.moveaxis(counts,-1,0)
    score=.5*(np.divide(2*tp,2*tp+fp+fn,out=np.zeros_like(tp),where=(2*tp+fp+fn)!=0)+np.divide(2*tn,2*tn+fp+fn,out=np.zeros_like(tn),where=(2*tn+fp+fn)!=0))
    sw=rng.multinomial(3,[1/3]*3,size=n)/3
    scores.append((score.mean(-1)*sw[:,None,:]).sum(-1))
boot=np.concatenate(scores); estimates=[]
for a,b in comparisons:
    dist=boot[:,keys.index(a)]-boot[:,keys.index(b)]
    delta=aggregate[a]['macro'][0]-aggregate[b]['macro'][0]
    estimates.append({'a':a,'b':b,'delta':delta,'ci95':np.quantile(dist,[.025,.975]).tolist(),
                      'seed_deltas':[float((aggregate[a]['macro'][0]*0)+next(r['macro_f1'] for r in groups[a] if r['seed']==s)-next(r['macro_f1'] for r in groups[b] if r['seed']==s)) for s in seeds]})
write('exploratory_bootstrap.json',{'method':'paired hierarchical percentile bootstrap over test IDs and matched training seeds',
 'resamples':B,'random_seed':20261204,'post_hoc':True,'multiplicity_adjusted':False,
 'interpretation':'Exploratory intervals; not preregistered, no confirmatory significance claim; three training seeds.',
 'comparisons':estimates})

ret=defaultdict(lambda:defaultdict(list));ret_n={}
run_map={r['run_id']:r['key'] for r in records}
for p in (LIGHT/'audit/retention/offload').rglob('*_metrics.json'):
    m=read(p);key=run_map[p.parents[1].name];corpus=m['corpus']
    ret[key][corpus].append(m['macro_f1']);ret_n[corpus]=m['rows']
write('retention_by_condition.json',{'rows':ret_n,'conditions':{k:{c:ms(v) for c,v in cs.items()} for k,cs in ret.items()}})
errors=list(csv.DictReader((ROOT/'huh/annonator/04_error_analysis/error_analysis.csv').open(encoding='utf-8-sig')))
write('error_analysis_summary.json',{'n':len(errors),'types':dict(Counter(r['error_type'] for r in errors)),
 'sampling_warning':'Selected error set, not an unbiased estimate of test-set error prevalence.'})
summary={'runs_recomputed':len(records),'conditions':len(groups),'gold_rows':len(gold),
 'test_rows':len(ids),'retention_tasks':sum(len(v) for cs in ret.values() for v in cs.values()),
 'bootstrap':estimates,'dataset':stats,'agreement':agreement,'retention':{k:{c:ms(v) for c,v in cs.items()} for k,cs in ret.items()}}
write('verification_summary.json',summary)
print(json.dumps(summary,ensure_ascii=True,indent=2))
