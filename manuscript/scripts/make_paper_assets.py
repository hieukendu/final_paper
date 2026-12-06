"""Generate paper tables/figures from evidence JSON, keeping results out of prose code."""
from pathlib import Path
import json, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1]
T=R/'tables';F=R/'figures'
T.mkdir(exist_ok=True);F.mkdir(exist_ok=True)
def read(name):return json.loads((R/'evidence'/name).read_text(encoding='utf-8'))
def tex(name,text):(T/name).write_text(text.rstrip().removesuffix(r'\\')+'\n',encoding='utf-8')
def fs(v):return f'{100*v[0]:.2f} $\\pm$ {100*v[1]:.2f}' if v else 'n/a'
def fe(v):return f'{v[0]:.4f} $\\pm$ {v[1]:.4f}' if v else 'n/a'
A=read('aggregate.json'); D=read('dataset_statistics.json'); I=read('agreement_recomputed.json')
P=['implicit','sarcasm','irony','idiom','code_switch','mocking']
N=['Implicit','Sarcasm','Irony','Idiom/figurative','Code-switch','Mocking']
keys=['multilabel/target_only','full/vipragsent','xlmr/auxiliary_matched','7b/sailor_sft','7b/vistral_sft','7b/vipragsent_vistral']
names=['PhoBERT joint target','PhoBERT full','XLM-R auxiliary-matched','Sailor-7B classifier','Vistral-7B classifier','Vistral-7B full']
lines=[]
for h,n in zip(P,N):
    counts=[D[s]['positive_counts'][h] for s in ['train','dev','test']]
    lines.append(n+' & '+' & '.join(map(str,counts))+f" & {I[h]['kappa']:.3f} \\\\")
tex('dataset.tex','\n'.join(lines))
lines=[]
for k,n in zip(keys,names):
    a=A[k];lines.append(n+' & '+' & '.join([fs(a['macro']),fs(a['polarity']),fs(a['emotion']),fe(a['ece'])])+r' \\')
tex('systems.tex','\n'.join(lines))
lines=[]
for k,n in zip(keys,names):lines.append(n+' & '+' & '.join(f"{A[k]['heads'][h][0]*100:.2f}" for h in P)+r' \\')
tex('per_head.tex','\n'.join(lines))
tex('per_head_sd.tex','\n'.join(n.replace('auxiliary-matched','aux.')+' & '+' & '.join(fs(A[k]['heads'][h]) for h in P)+r' \\' for k,n in zip(keys,names)))
abl=[('full/vipragsent','Full PhoBERT'),('multilabel/target_only','Target labels only'),
('ablation/no_aux_pragmatic_only','No external auxiliary / auxiliary heads'),
('ablation/no_rationale','No rationale'),('ablation/no_emotion','No emotion'),
('ablation/no_polarity','No intended polarity'),('ablation/no_uncertainty','Fixed task weighting'),
('ablation/hard_label_distillation','Teacher hard labels')]
tex('ablation.tex','\n'.join(n+' & '+fs(A[k]['macro'])+f" & {(A[k]['macro'][0]-A['full/vipragsent']['macro'][0])*100:+.2f}"+r' \\' for k,n in abl))
ret=read('retention_by_condition.json')
# All six evaluated conditions; the no-rationale ablation was previously omitted from the rendered table.
rk=[keys[1],'ablation/no_rationale',*keys[2:]];rn=[names[1],'PhoBERT no rationale',*names[2:]]
assert set(rk)==set(ret['conditions']), 'retention table must show every evaluated condition'
tex('retention.tex','\n'.join(n+' & '+' & '.join(fs(ret['conditions'][k][c]) for c in ['uit_vsfc','uit_vsmec','aivivn'])+r' \\' for k,n in zip(rk,rn)))
B=read('exploratory_bootstrap.json')
comparison_labels=['Vistral full vs. classifier','PhoBERT full vs. target-only','Full vs. no auxiliary','Full vs. no rationale','Full vs. no emotion','Full vs. fixed weighting','Budget 64: full vs. target-only','Budget 256: full vs. target-only']
tex('bootstrap.tex','\n'.join(f"{label} & {x['delta']*100:+.2f} & [{x['ci95'][0]*100:+.2f}, {x['ci95'][1]*100:+.2f}] \\\\" for label,x in zip(comparison_labels,B['comparisons'])))
tex('all_conditions.tex','\n'.join(k.replace('_',r'\_')+' & '+fs(v['macro'])+(' & one head' if k.startswith('single_task/') else ' & six heads')+r' \\' for k,v in A.items()))
tex('positive_f1.tex','\n'.join(n.replace('auxiliary-matched','aux.')+' & '+' & '.join(fs(A[k]['positive_f1'][h]) for h in P)+r' \\' for k,n in zip(keys,names)))
# Positive-class precision/recall per run, recovered exactly from stored binary macro-F1, positive F1 and test supports:
# F1+ = 2TP/(TP+FP+P) and F1- = 2TN/(TN+FN+N) have one integer solution (checked against seed-17 prediction files).
def confusion(macro,pos,n_pos,n):
    f1n=2*macro-pos;best=None
    for tp in range(n_pos+1):
        fps=[round(2*tp/pos-tp-n_pos)] if pos>0 else (range(n-n_pos+1) if tp==0 else [])
        for fp in fps:
            if not 0<=fp<=n-n_pos:continue
            fn,tn=n_pos-tp,n-n_pos-fp
            err=abs((2*tp/(2*tp+fp+fn) if tp else 0)-pos)+abs(2*tn/(2*tn+fn+fp)-f1n)
            if best is None or err<best[0]:best=(err,tp,fp)
    assert best[0]<1e-9,'no exact confusion counts';return best[1],best[2]
sup=D['test']['positive_counts'];pr={}
for r in read('run_evidence.json'):
    if r['key'] in keys:
        for h in P:
            tp,fp=confusion(r['heads'][h],r['positive_f1'][h],sup[h],D['test']['n'])
            pr.setdefault((r['key'],h),[]).append((tp/(tp+fp) if tp+fp else 0.0,tp/sup[h]))
assert all(len(v)==3 for v in pr.values()) and len(pr)==len(keys)*len(P)
ms=lambda v:(float(np.mean(v)),float(np.std(v,ddof=1)))
# Two files: a \multicolumn label row cannot start an \input inside tabular, so the panel labels live in the appendix .tex.
for j,f in enumerate(['positive_precision.tex','positive_recall.tex']):
    tex(f,'\n'.join(n.replace('auxiliary-matched','aux.')+' & '+' & '.join(fs(ms([p[j] for p in pr[(k,h)]])) for h in P)+r' \\' for k,n in zip(keys,names)))
# Annotation flow (copied from huh/annonator/annotation_flow_stats.json): agreement by stage and reserve prevalence.
AF=read('annotation_flow_stats.json');ic=AF['iaa_comparison'];pv=AF['prevalence_shift_check']
lines=[]
for h,n in zip(P+['polarity_intended','emotion'],N+['Polarity','Emotion']):
    k=[f"{ic[s][h]['kappa']:.3f}" for s in ['calibration_300','initial_pilot_main_paired_complete','retained_gold_12622']]
    p=[f"{100*pv[s][h]:.2f}" if h in P else 'n/a' for s in ['pilot_main_retained_10839','reserve_replacement_1783']]
    lines.append(n.replace('Idiom/figurative','Idiom')+' & '+' & '.join(k+p)+r' \\')
tex('annotation_flow.tex','\n'.join(lines))
tex('single_task.tex','\n'.join(n+' & '+fs(A[f'single_task/{h}']['macro'])+' & '+fs(A['multilabel/target_only']['heads'][h])+' & '+fs(A['full/vipragsent']['heads'][h])+r' \\' for h,n in zip(P,N)))
tex('budget.tex','\n'.join(f"{b} & {8412-(522-b)} & "+fs(A[f'low_resource/multilabel_{b}']['macro'])+' & '+fs(A[f'low_resource/full_{b}']['macro'])+r' \\' for b in [64,256]))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
co=np.array(D['train']['cooccurrence'])+np.array(D['dev']['cooccurrence'])+np.array(D['test']['cooccurrence'])
conditional=co/np.diag(co)[:,None]
fig,ax=plt.subplots(figsize=(3.45,3.05));im=ax.imshow(conditional,vmin=0,vmax=1,cmap='Blues')
short=['Impl.','Sarc.','Irony','Idiom','Code','Mock.']
ax.set_xticks(range(6),short,rotation=35,ha='right');ax.set_yticks(range(6),short)
for i in range(6):
    for j in range(6):ax.text(j,i,f'{conditional[i,j]*100:.0f}',ha='center',va='center',fontsize=7,color='white' if conditional[i,j]>.55 else '#172033')
ax.set_xlabel('Other positive label');ax.set_ylabel('Conditioning positive label')
fig.colorbar(im,ax=ax,fraction=.045,pad=.03,label='Conditional proportion')
fig.tight_layout();fig.savefig(F/'label_overlap.pdf',bbox_inches='tight');fig.savefig(F/'label_overlap.png',dpi=220,bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(figsize=(3.45,2.8))
x=np.arange(6);a=A['7b/vipragsent_vistral']
ax.bar(x-.18,[a['heads'][h][0]*100 for h in P],.36,label='Binary macro-F1',color='#0072b2')
ax.bar(x+.18,[a['positive_f1'][h][0]*100 for h in P],.36,label='Positive-class F1',color='#d55e00')
ax.set_xticks(x,short,rotation=30,ha='right');ax.set_ylim(0,100);ax.set_ylabel('F1 (0-100)');ax.legend(frameon=False,fontsize=7,loc='upper left');ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
fig.tight_layout();fig.savefig(F/'minority_f1.pdf',bbox_inches='tight');fig.savefig(F/'minority_f1.png',dpi=220,bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(figsize=(3.45,2.9))
labels=['Vistral full\nvs. classifier','PhoBERT full\nvs. target-only','PhoBERT full\nvs. no rationale','PhoBERT full\nvs. no emotion']
chosen=[B['comparisons'][i] for i in [0,1,3,4]]
for i,d in enumerate(chosen):
    ax.plot([v*100 for v in d['ci95']],[i,i],color='#0072b2',lw=2)
    ax.scatter(d['delta']*100,i,color='#0072b2',s=25,zorder=3)
ax.axvline(0,color='#777777',ls='--',lw=.8);ax.set_yticks(range(4),labels,fontsize=7);ax.invert_yaxis();ax.set_xlabel('Macro-F1 difference (points)');ax.grid(axis='x',alpha=.15)
fig.tight_layout();fig.savefig(F/'paired_effects.pdf',bbox_inches='tight');fig.savefig(F/'paired_effects.png',dpi=220,bbox_inches='tight');plt.close(fig)
with (R/'evidence/condition_summary.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['condition','mean_macro_f1','sample_sd','aggregation'])
    for k,v in A.items():w.writerow([k,*v['macro'],'one_head' if k.startswith('single_task/') else 'six_heads'])
# Keep original verified metadata separate; assemble without paraphrasing author names.
refs='\n'.join(p.read_text(encoding='utf-8') for p in sorted((R/'sources').glob('*.bib')))
refs+='\n'+(R/'references_extra.bib').read_text(encoding='utf-8')
(R/'references.bib').write_text(refs,encoding='utf-8')
print('Generated tables, three vector PDF figures, CSV and bibliography.')
