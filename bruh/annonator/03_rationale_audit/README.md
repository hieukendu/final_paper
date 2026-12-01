# Audit rationale huấn luyện

Task này chỉ có dữ liệu sau khi gold train được khóa và teacher đã sinh rationale. Hiện chỉ có template; không dùng hai ví dụ mô phỏng của paper làm rationale thật.

Chỉ audit **train**, không dùng gold dev/test để sinh supervision. Sample cố định 5% train: nếu có 8.412 train thì 421 mẫu. Lấy mẫu theo hash seed đã khóa; người audit xem đủ text, gold và rationale để kiểm chứng.

```powershell
python annonator/tools/annotation_workflow.py review --kind rationale --gold data/final/v1/train.jsonl --input runs/teacher/train_rationales.jsonl --output returned/rationale_audit.csv
```

Input rationale cần một dòng/mỗi ID train, `rationale`, `teacher_model`, `prompt_hash`; lưu decoding/token usage bên log generator. Tool từ chối ID ngoài train hoặc thiếu provenance.

Điền `faithful=yes/no`, `supported_cues=yes/no`, `hallucination=yes/no`, `decision=accept/reject/rewrite`, rationale sửa nếu rewrite, reviewer/time. Reject khi bịa context, cue không có trong câu hoặc giải thích không hỗ trợ gold. Không dùng rationale để lật gold chỉ vì teacher nghe có vẻ hợp lý; gửi tranh chấp về coordinator nếu thấy gold sai.

Quy tắc đã chốt: nếu lỗi audit ≤5%, bỏ các rationale bị reject đã biết, các mẫu không có rationale vẫn giữ classification loss và mask explanation loss; công bố tỷ lệ sample/denominator thật. Nếu >5%, dừng sử dụng toàn bộ rationale cho tới khi sửa prompt và sinh lại/audit lại sample mới, hoặc kiểm toàn bộ. Không nói đã “loại 8,7% toàn corpus” dựa vào việc review 5%.

Gold test và rationale audit không được dùng để tuning teacher prompt hoặc chọn mô hình. Việc gửi dữ liệu ra dịch vụ ngoài chỉ thực hiện khi điều kiện nguồn/nhóm nghiên cứu cho phép; HF_TOKEN không phải API key cho teacher.
