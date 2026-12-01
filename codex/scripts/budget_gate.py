"""Lock a fair experiment scope from measured throughput BEFORE test evaluation."""
import argparse
import json
from pathlib import Path
from data_common import ROOT,write_json,file_sha

def resolve(bench,protocol):
    per=bench['full_run_hours']
    if any(not isinstance(per.get(k),(float,int)) or per[k]<=0 for k in ['phobert','xlmr','qlora7b']):
        raise ValueError('Need positive measured/extrapolated full-run hours for all three families')
    allowance=protocol['benchmark_setup_allowance_hours']+protocol['evaluation_api_allowance_hours']
    def cost(groups):return allowance+sum(g['checkpoints']*per[g['family']] for g in groups)
    groups=protocol['run_groups'];full=cost(groups)
    if full<=protocol['maximum_planned_hours']:chosen=groups;mode='full_three_seed'
    else:chosen=[g for g in groups if g['tier']=='core'];mode='encoder_three_seed_heavy_group_all_deferred'
    total=cost(chosen)
    if total>protocol['maximum_planned_hours']:
        raise ValueError(f'Even fair encoder scope needs {total:.2f}h; optimize throughput or reduce scope in a new protocol before test. Refusing a fictitious 1-week promise.')
    return {'mode':mode,'planned_hours':round(total,3),'full_scope_hours':round(full,3),
            'groups':chosen,'reserve_hours':protocol['max_wall_hours']-total,
            'maximum_wall_hours':protocol['max_wall_hours'],'status':'locked_before_test_not_executed'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--benchmark',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--runs-root',type=Path,default=ROOT/'runs');args=p.parse_args()
    if args.output.exists():raise ValueError('Locked plan exists; do not overwrite it after viewing test')
    if args.runs_root.exists() and any(args.runs_root.rglob('test_predictions*')):
        raise ValueError('Test predictions already exist; budget scope must be locked beforehand')
    protocol_path=ROOT/'codex/one_week_protocol.json'
    protocol=json.loads(protocol_path.read_text(encoding='utf-8'))
    bench=json.loads(args.benchmark.read_text(encoding='utf-8'))
    result=resolve(bench,protocol)
    result.update(protocol_sha256=file_sha(protocol_path),benchmark_sha256=file_sha(args.benchmark),
                  gpu=bench.get('gpu'),evidence=bench.get('measurement'))
    write_json(args.output,result);print(result['mode'],result['planned_hours'])

if __name__=='__main__':main()
