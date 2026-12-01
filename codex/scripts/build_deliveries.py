"""Separate annotator hand-offs; never include coordinator key, source labels or .env."""
import argparse
import json
from pathlib import Path
import zipfile
from data_common import *

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=ROOT/'annonator');args=p.parse_args();base=args.base.resolve()
    manifest=json.loads((base/'COORDINATOR_ONLY/task_manifest.json').read_text(encoding='utf-8'))
    dest=base/'deliveries';dest.mkdir(parents=True,exist_ok=True)
    packages=[]
    for role in ['A','B']:
        start=f'''# Người gán nhãn {role}: bắt đầu ở đây

Chỉ bắt đầu khi điều phối viên xác nhận view đã rà PII và cho phát batch.
Trạng thái của phiên bản gói lúc xuất: {manifest['privacy_review_state']} privacy review.

1. Đọc rubric_v1.md, CODEBOOK.md, examples_36.csv.
2. Làm 01_annotator_{role}/calibration_001.csv, trả rồi chờ chốt rubric.
3. Làm pilot_001 đến pilot_004, sau đó main_001 đến main_022 theo lịch được giao.
4. Giữ nguyên ID/batch/rubric/text/hash. Chỉ điền nhãn và cột người làm.
5. Điền decision=label/uncertain/skip. Nếu label: đủ 8 nhãn, requires_context=no.
6. Sarcasm/mocking=1 cần rationale Việt ngắn và cue; sarcasm còn cần surface_polarity trái intended.
7. Điền mã người thật được cấp và submitted_at ISO 8601; không tự điền thời điểm giả.
8. Không dùng LLM, không xem câu trả lời của người kia, không tra nhãn nguồn trên mạng.
9. Thiếu context/PII cần rà: uncertain/skip và ghi notes; không sửa cột text.
10. Trả đúng CSV UTF-8 có tên file cũ; đừng xuất ảnh/PDF thay bảng dữ liệu.

Đây là dữ liệu nghiên cứu riêng theo điều kiện nguồn, không đăng công khai.
Các ví dụ trong examples_36 là minh họa biên soạn, không phải dữ liệu test/gold.
'''
        path=dest/f'annotator_{role}_v1.zip'
        files=[base/'rubric_v1.md',base/'CODEBOOK.md',base/'examples_36.csv']+sorted((base/f'01_annotator_{role}').glob('*.csv'))
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('START_HERE.md',start)
            for file in files:z.write(file,str(file.relative_to(base)).replace('\\','/'))
            z.writestr('package_manifest.json',json.dumps({'role':role,'rubric_version':manifest['rubric_version'],
                'privacy_review_state':manifest['privacy_review_state'],'files':{str(f.relative_to(base)).replace('\\','/'):file_sha(f) for f in files}},ensure_ascii=False,indent=2))
        with zipfile.ZipFile(path) as z:
            names=z.namelist()
            assert not any('COORDINATOR' in n or '.env' in n or f'01_annotator_{"B" if role=="A" else "A"}' in n for n in names)
        packages.append({'path':str(path.relative_to(ROOT)).replace('\\','/'),'sha256':file_sha(path),'bytes':path.stat().st_size,
                         'privacy_review_state':manifest['privacy_review_state'],'label_task_files':len(files)-3,'coordinator_key_included':False})
    write_json(dest/'manifest.json',packages)
    print('HANDOFF_PACKAGES',packages)

if __name__=='__main__':main()
