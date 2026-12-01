# Phân tích lỗi sau evaluation

Chưa có prediction thật nên chỉ phát template. Sau khi tất cả model/checkpoint/threshold được khóa, tạo tối đa 400 mẫu từ **hợp các lỗi của baseline và ViPragSent** trên test; lấy mẫu ngẫu nhiên theo seed cố định. Không chọn riêng lỗi có lợi cho phương pháp.

Input JSONL cho tool: một dòng/ID test, `baseline_predictions`, `vipragsent_predictions` đều là object đủ 8 trường nhãn.

```powershell
python annonator/tools/annotation_workflow.py review --kind errors --gold data/final/v1/test.jsonl --input runs/paired_test_predictions.jsonl --output returned/error_analysis.csv
```

Người đánh giá ghi `error_type`: surface_positive_sarcasm / implicit_event / irony_expectation / idiom_literal_boundary / english_loanword_boundary / mocking_target / missing_context / emotion_polarity / other; chọn loại chính, bổ sung ở notes nếu cần. Ghi cue thật và reviewer/time. Kiểm cả trường hợp baseline đúng–ViPragSent sai, không chỉ chiều ngược lại.

Đây là phân tích sau khóa kết quả. Nếu từ đây sửa model/prompt/threshold, những cải tiến đó cần một holdout mới hoặc phải công bố exploratory; không tiếp tục gọi test cũ là lần đánh giá độc lập.
