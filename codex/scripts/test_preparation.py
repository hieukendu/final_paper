"""Meaningful workflow smoke tests. Synthetic fixtures stay in temporary storage.

This does NOT create human annotation evidence or model performance results.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
from data_common import *
from build_annotation_packets import PACKET_FIELDS
from budget_gate import resolve

def expect_fail(fn):
    try:fn()
    except (ValueError,RuntimeError,AssertionError):return
    raise AssertionError('Negative control was accepted')

def main():
    spec=importlib.util.spec_from_file_location('annotation_workflow',ROOT/'annonator/tools/annotation_workflow.py')
    w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
    protocol=json.loads((ROOT/'codex/one_week_protocol.json').read_text(encoding='utf-8'))
    assert resolve({'full_run_hours':{'phobert':1.2,'xlmr':2.,'qlora7b':4.}},protocol)['mode']=='full_three_seed'
    assert resolve({'full_run_hours':{'phobert':1.5,'xlmr':3.,'qlora7b':6.}},protocol)['mode']=='encoder_three_seed_heavy_group_all_deferred'
    expect_fail(lambda:resolve({'full_run_hours':{'phobert':4.,'xlmr':3.,'qlora7b':6.}},protocol))
    for text in ['hay lắm =))','đỉnh vibe GG anh em!!!','không tốt :))','❤️‍🔥 tuyệt!!!']:
        cleaned,_=clean_text(text);assert cleaned==text
    cleaned,_=clean_text('Liên hệ a@example.com hoặc 0901234567 @someone')
    assert 'example.com' not in cleaned and '0901234567' not in cleaned and '@someone' not in cleaned
    with tempfile.TemporaryDirectory(prefix='vipragsent_workflow_smoke_') as tmp:
        base=Path(tmp);items=[];a=[];b=[]
        for i in range(12622):
            sid=f'fixture_{i:05d}';text=f'Đây là câu kiểm thử số {i}, không phải dữ liệu nghiên cứu.'
            item=dict(example_id=sid,text=text,text_sha256=text_digest(text),dataset='fixture',role='main_reannotation',group_id=sid,
                      labels={f:None for f in FIELDS},duplicate_cluster_id=sid,split='unassigned')
            items.append(item)
            labs={f:str(int((i+j)%7==0)) for j,f in enumerate(PRAG)}
            pol='negative' if labs['sarcasm']=='1' else POLARITIES[i%3]
            row={k:'' for k in PACKET_FIELDS}
            row.update(example_id=sid,batch_id='pilot_001',rubric_version='fixture-rubric',text=text,text_sha256=item['text_sha256'],**labs,
                polarity_intended=pol,emotion=EMOTIONS[i%7],surface_polarity='positive' if labs['sarcasm']=='1' else '',
                requires_context='no',decision='label',human_rationale='Chỉ là fixture kiểm thử workflow.',cue_texts='kiểm thử',
                annotator_id='FIXTURE_A',submitted_at='2026-12-01T12:00:00+07:00')
            a.append(row);br=dict(row);br['annotator_id']='FIXTURE_B';b.append(br)
        b[0]['emotion']='anger' if a[0]['emotion']!='anger' else 'enjoyment'
        write_jsonl(base/'COORDINATOR_ONLY/source_key.jsonl',items)
        write_json(base/'COORDINATOR_ONLY/task_manifest.json',{'rubric_version':'fixture-rubric','privacy_review_state':'completed',
            'batches':[{'batch_id':'pilot_001','phase':'pilot','ids':[x['example_id'] for x in items]}]})
        write_csv(base/'COORDINATOR_ONLY/privacy_review_return.csv',['fixture'],[{'fixture':'not_real_privacy_evidence'}])
        ap,bp=base/'A/pilot_001.csv',base/'B/pilot_001.csv'
        write_csv(ap,PACKET_FIELDS,a);write_csv(bp,PACKET_FIELDS,b)
        assert len(w.validate(ap,base))==12622
        changed=[dict(a[0])];changed[0]['text']='tampered'
        # Keep full batch IDs so the negative control reaches the immutable-text check.
        tamper=[dict(x) for x in a];tamper[0]['text']='tampered'
        write_csv(base/'tamper.csv',PACKET_FIELDS,tamper)
        expect_fail(lambda:w.validate(base/'tamper.csv',base))
        expect_fail(lambda:w.paired(ap,ap,base))
        args=argparse.Namespace(a=ap,b=bp,base=base,output=base/'adjudication')
        w.prepare_adjudication(args)
        ds=read_csv(base/'adjudication/disagreements.csv')
        assert len(ds)==1 and ds[0]['field']=='emotion'
        ds[0].update(final_label=a[0]['emotion'],decision_reason='FIXTURE only',adjudicator_id='FIXTURE_C',reviewed_at='2026-12-01T13:00:00+07:00')
        write_csv(base/'adjudication/completed.csv',list(ds[0]),ds)
        args=argparse.Namespace(base=base,a_dir=ap.parent,b_dir=bp.parent,adjudication=base/'adjudication/completed.csv',output=base/'frozen')
        w.freeze(args)
        counts={s:sum(1 for _ in read_jsonl(base/f'frozen/{s}.jsonl')) for s in ['train','dev','test']}
        assert counts=={'train':8412,'dev':2104,'test':2106}
        tr=list(read_jsonl(base/'frozen/train.jsonl'))
        # Later rationale review really samples 5% of training IDs, not a test-gold file.
        write_jsonl(base/'rationale.jsonl',({'example_id':r['example_id'],'rationale':'Fixture, không phải rationale nghiên cứu.',
                    'teacher_model':'FIXTURE','prompt_hash':'fixture'} for r in tr))
        args=argparse.Namespace(kind='rationale',gold=base/'frozen/train.jsonl',input=base/'rationale.jsonl',output=base/'rationale_audit.csv')
        w.later_review(args);assert len(read_csv(args.output))==421
    write_json(ROOT/'data/audit/workflow_smoke_test.json',{'status':'PASS','fixture_only':True,
        'not_human_annotation_or_model_results':True,'tests':['cue_preservation','PII_patterns','immutable_text_rejection','same_A_B_rejection',
        'actual_12622_fixture_freeze_8412_2104_2106','pre_adjudication_metrics','train_only_rationale_sample_421','budget_full_core_reject'],
        'temporary_fixture_files_retained':False})
    print('WORKFLOW_SMOKE_PASS')

if __name__=='__main__':main()
