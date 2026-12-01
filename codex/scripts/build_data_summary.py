"""Summarize actual artifacts and hash the prepared dataset, not planned counts."""
import json
from collections import Counter
from pathlib import Path
from data_common import *

def main():
    q=json.loads((ROOT/'data/audit/data_quality.json').read_text(encoding='utf-8'))
    d=json.loads((ROOT/'data/manifests/downloads.json').read_text(encoding='utf-8'))
    lines=['# Số liệu dữ liệu thực tế đã chuẩn bị','',
           'Ngày kiểm tra: 01/12/2026. Nguồn số: `audit/data_quality.json`, `manifests/downloads.json`, không phải số trong PDF.','',
           '| Dataset / split | Normalized (giữ source) | Clean sau QC / embargo |','|---|---:|---:|']
    for k,v in q['datasets'].items():lines.append(f"| {k} | {v['normalized_rows']:,} | {v['clean_rows']:,} |")
    lines+=['',f"**Tổng corpus chuẩn:** {q['canonical_rows']:,} bản ghi trước dedup/quarantine; {sum(x['clean_rows'] for x in q['datasets'].values()):,} ở clean views, gồm train/dev/test/unlabeled khác nhau. Không cộng clean rows để gọi đó là số main gold.",'',
            '## Corpus giao nhãn','',f"- Main: {q['candidate_selection']['selected']:,}; calibration riêng: {q['candidate_selection']['calibration']:,}; reserve: {q['candidate_selection']['reserve']:,}.",
            '- Source main: '+', '.join(f'{k}={v:,}' for k,v in q['candidate_selection']['source_distribution'].items())+'.',
            '- Mọi nhãn pragmatic mới và intended/emotion của main đều null; chưa có người trả phiếu, chưa có main train/dev/test gold.','',
            '## Dữ liệu khác đã normalize nhưng không vào gold chuẩn','', '| Nguồn / split | Bản ghi |','|---|---:|']
    for k,v in q['additional_normalized'].items():lines.append(f'| {k} | {v:,} |')
    lines+=['','## Trạng thái nguồn tải','', '| Nguồn | Trạng thái | File dữ liệu/metadata đã lấy |','|---|---|---:|']
    for s in d['sources']:lines.append(f"| {s['name']} | {s['status']} | {sum(x.get('status')=='downloaded' for x in s['files'])} |")
    lines+=['','Hai nguồn HF tác giả còn gated được thay bằng bản GitHub công khai của chính tác giả; xem THIRD_PARTY_NOTICES. Trạng thái cached_pinned_snapshot_verified nghĩa là metadata refresh bị giới hạn nhưng byte đã tải được kiểm lại checksum, không phải dữ liệu giả.','',
            '## Kiểm tra','',
            '- `audit/validation.json`: raw SHA, ID/mask/text, blinding phiếu và cross-source exact/template/group/near kiểm độc lập.',
            '- `audit/duplicate_edges.jsonl`: cạnh trùng và gần trùng; `confirmed_additional_near_pairs.jsonl`: cặp được phát hiện bổ sung.',
            '- `audit/mirror_comparison.json`: khác biệt text mirror; không dùng mirror có provenance sai làm gold.',
            '- `audit/segmentation.json`: số text/view đã word-segment thật.',
            '- `audit/workflow_smoke_test.json`: kiểm công cụ bằng fixture trong thư mục tạm; **không phải human annotation hay model results**.','']
    (ROOT/'data/DATA_SUMMARY.md').write_text('\n'.join(lines),encoding='utf-8')
    inventory=[]
    folders=[ROOT/'data/normalized',ROOT/'data/clean',ROOT/'data/candidates',ROOT/'annonator/01_annotator_A',ROOT/'annonator/01_annotator_B']
    for folder in folders:
        for p in sorted(folder.rglob('*')):
            if p.is_file():inventory.append({'path':str(p.relative_to(ROOT)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':file_sha(p)})
    write_json(ROOT/'data/manifests/prepared_files.json',{'files':inventory,'num_files':len(inventory),'total_bytes':sum(x['bytes'] for x in inventory),
         'raw_manifest':'data/manifests/downloads.json','pipeline_version':VERSION,'human_gold_available':False})
    print('SUMMARY',len(inventory),'files',sum(x['bytes'] for x in inventory),'bytes')

if __name__=='__main__':main()
