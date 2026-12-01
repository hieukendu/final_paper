"""Generate independent, blank human tasks from real, decontaminated records."""
import argparse
from collections import Counter
import shutil
import random
from data_common import *

RUBRIC = "vipragsent-rubric-v1.0"
ANSWER_FIELDS = FIELDS + ['surface_polarity','requires_context','uncertain_fields','decision',
    'human_rationale','cue_texts','annotator_id','started_at','submitted_at','notes']
PACKET_FIELDS = ['example_id','batch_id','rubric_version','text','text_sha256'] + ANSWER_FIELDS
PRIVACY_FIELDS = ['example_id','phase','text','text_sha256','privacy_status','text_after_review','redaction_reason','reviewer_id','reviewed_at']

def excel_safe(s):
    return "'"+s if s.startswith(('=', '+', '-', '@')) else s

def safe_csv(path, fields, rows):
    if path.exists():
        old = read_csv(path)
        human = set(ANSWER_FIELDS + ['privacy_status','text_after_review','reviewer_id','reviewed_at']) & set(old[0] if old else [])
        if any(str(r.get(k,'')).strip() for r in old for k in human):
            raise RuntimeError(f'Refusing to overwrite human work: {path}')
    write_csv(path,fields,rows)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'annonator')
    parser.add_argument('--privacy-reviewed',type=Path)
    args=parser.parse_args()
    out=args.output.resolve()
    main_items=list(read_jsonl(ROOT/'data/candidates/main_12622.jsonl'))
    calibration=list(read_jsonl(ROOT/'data/candidates/calibration_300.jsonl'))
    all_items=main_items+calibration
    if args.privacy_reviewed:
        privacy=read_csv(args.privacy_reviewed)
        idx={r['example_id']:r for r in privacy}
        if len(idx)!=len(privacy) or set(idx)!={r['example_id'] for r in all_items}:
            raise ValueError('Privacy return IDs must equal all main+calibration IDs exactly.')
        for r in all_items:
            q=idx[r['example_id']]
            if q['text']!=excel_safe(r['text']) or q['text_sha256']!=r['text_sha256']:
                raise ValueError('Privacy input text/hash was edited; use text_after_review instead.')
            if q['privacy_status'] not in {'keep','edit','remove'} or not q['reviewer_id'] or not q['reviewed_at']:
                raise ValueError('Privacy review incomplete: '+r['example_id'])
            if q['privacy_status']=='remove':
                raise ValueError('Removed candidate needs replacement from reserve and a new version: '+r['example_id'])
            if q['privacy_status']=='edit':
                text, flags=clean_text(q['text_after_review'])
                if not text or not q['redaction_reason'] or 'empty_or_contact_only' in flags:
                    raise ValueError('Invalid privacy edit: '+r['example_id'])
                r['text']=text;r['text_sha256']=text_digest(text)
                r['text_lexical_conservative']=conservative_lexical_view(text)
                # Segmentation must be recomputed for the edited view, never carry stale tokens.
                r.pop('text_phobert_segmented',None)
                r['privacy_review']='human_edited'
            else:r['privacy_review']='human_kept'
        write_jsonl(ROOT/'data/candidates/privacy_reviewed_main.jsonl',main_items)
        write_jsonl(ROOT/'data/candidates/privacy_reviewed_calibration.jsonl',calibration)
    batches=[]
    for name,items in [('calibration',calibration),('pilot',main_items[:2000]),('main',main_items[2000:])]:
        step=300 if name=='calibration' else 500
        for start in range(0,len(items),step):
            batch=f'{name}_{start//step+1:03d}'
            subset=items[start:start+step]
            for role in ['A','B']:
                order=list(subset)
                random.Random(int(sha(f'{SEED}|{batch}|{role}')[:16],16)).shuffle(order)
                rows=[dict(example_id=r['example_id'],batch_id=batch,rubric_version=RUBRIC,
                           text=excel_safe(r['text']),text_sha256=r['text_sha256'],**{k:'' for k in ANSWER_FIELDS}) for r in order]
                path=out/f'01_annotator_{role}'/f'{batch}.csv'
                safe_csv(path,PACKET_FIELDS,rows)
            batches.append({'batch_id':batch,'phase':name,'num_examples':len(subset),
                            'A':f'01_annotator_A/{batch}.csv','B':f'01_annotator_B/{batch}.csv',
                            'ids':[r['example_id'] for r in subset]})
    safe_csv(out/'00_privacy_review/review_all.csv',PRIVACY_FIELDS,
        [dict(example_id=r['example_id'],phase=r['role'],text=excel_safe(r['text']),text_sha256=r['text_sha256'],
              privacy_status='',text_after_review='',redaction_reason='',reviewer_id='',reviewed_at='') for r in all_items])
    # Source keys stay coordinator-only; never distribute alongside independent A/B tasks.
    write_jsonl(out/'COORDINATOR_ONLY/source_key.jsonl',all_items)
    if args.privacy_reviewed:
        shutil.copyfile(args.privacy_reviewed,out/'COORDINATOR_ONLY/privacy_review_return.csv')
    write_json(out/'COORDINATOR_ONLY/task_manifest.json',{'rubric_version':RUBRIC,'preprocessing_version':VERSION,
        'selected_main':len(main_items),'calibration_excluded':len(calibration),'batches':batches,
        'privacy_review_state':'completed' if args.privacy_reviewed else 'pending',
        'privacy_review_sha256':file_sha(args.privacy_reviewed) if args.privacy_reviewed else None,
        'main_split_state':'unassigned_until_gold_freeze','source_distribution':dict(Counter(r['dataset'] for r in main_items))})
    safe_csv(out/'02_adjudicator/disagreements_TEMPLATE.csv',
        ['example_id','batch_id','text','field','A','B','final_label','decision_reason','adjudicator_id','reviewed_at'],[])
    safe_csv(out/'03_rationale_audit/audit_TEMPLATE.csv',
        ['example_id','text','gold_labels_json','rationale','teacher_model','prompt_hash','faithful','supported_cues','hallucination','decision','corrected_rationale','reviewer_id','reviewed_at'],[])
    safe_csv(out/'04_error_analysis/errors_TEMPLATE.csv',
        ['example_id','text','gold_labels_json','baseline_predictions_json','vipragsent_predictions_json','error_type','cue_evidence','reviewer_id','reviewed_at','notes'],[])
    safe_csv(out/'05_qualitative_review/cases_TEMPLATE.csv',
        ['example_id','text','gold_labels_json','predictions_json','gloss','gloss_verified','privacy_ok','case_type','reviewer_id','reviewed_at','notes'],[])
    print('PACKETS',len(batches),'unique main',len(main_items),'calibration',len(calibration),flush=True)

if __name__=='__main__':main()
