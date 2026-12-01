# Dữ liệu ViPragSent đã tải và chuẩn bị

Đường gốc: `D:\final_paper\data`. Mọi raw giữ nguyên; dữ liệu xử lý được tạo từ script trong `../codex/scripts/`. Đây là **chuẩn bị dữ liệu**, chưa phải dataset pragmatic đã có gold người thật.

## Bắt đầu ở đâu?

- Xem bảng số lượng hiện tại ở `DATA_SUMMARY.md` và số máy đọc được tại `audit/data_quality.json`.
- Xem kiểm tra chất lượng/leakage thực thi tại `audit/validation.json`; đọc cả scope và limitation, không chỉ chữ PASS.
- Giao nhãn từ `../annonator/README.md`; không đưa raw hoặc coordinator key cho A/B.
- Protocol khoa học và ngân sách một tuần ở `../codex/resolve.md` và `../codex/one_week_protocol.json`.

## Cấu trúc

| Thư mục | Nội dung | Dùng train ngay? |
|---|---|---|
| `raw/` | Bản byte gốc từ HF/GitHub + sidecar URL/revision/SHA256 | Không nạp trực tiếp vào training; giữ để truy vết |
| `normalized/` | Schema chung, sạch kỹ thuật, text gốc an toàn cơ bản, nhãn source đúng task, mọi split nguồn; có cả record bị cách ly | Không coi toàn bộ là dữ liệu sạch train; có thể chứa trùng/holdout và nhãn thiếu |
| `clean/` | Đã bỏ invalid/duplicate/label-conflict và các giao train–holdout; có split auxiliary/evaluation riêng | Chỉ dùng đúng nguồn/task có `label_mask=true`; main pragmatic chưa có gold |
| `candidates/main_12622.jsonl` | 12.622 mẫu thật để hai người gán lại, mọi nhãn mới null | **Chưa**; không có train/dev/test chính thức trước gold |
| `candidates/calibration_300.jsonl` | 300 mẫu hiệu chỉnh rubric, tách cluster khỏi corpus chính | Không bao giờ vào train/dev/test chính |
| `candidates/reserve.jsonl` | Mẫu dự phòng theo thứ tự hash đã khóa | Chỉ dùng sau rà/label và cập nhật decontamination |
| `resources/` | VnCoreNLP runtime wseg + model/checksum; raw dictionary ở raw | Tool/tài nguyên; không tự động biến thành gold pragmatic |
| `cache/` | Cache segmentation theo text hash, input/output batch nội bộ | Có thể tái tạo; không cần gửi annotator |
| `audit/` | Count, lý do loại, duplicate graph, canonical index, mirror differences và validation | Để kiểm chứng; không dùng metric mô phỏng của paper |
| `manifests/` | Download revisions/hash và inventory đầu ra | Metadata |

`text` là input chính sau UTF-8/NFC, HTML/space cleanup, masking liên hệ rõ. Giữ emoji, dấu lặp, chữ hoa, tiếng Anh và phủ định. `text_phobert_segmented` là view word segmentation bằng **VnCoreNLP thật**, không sửa `text`. `text_lexical_conservative` là view mapping nhỏ được khai báo trong code; primary experiment không dùng view này để tránh xóa cue. Chưa huấn luyện lại ViSoLex hoặc dùng normalized target từ test để sửa input train.

`labels` có 6 cờ pragmatic + polarity + emotion; `label_mask` chỉ true cho trường thật sự có nhãn source. Không có pragmatic gold mới do máy tự điền. ViGoEmotions 27+neutral không bị ép thành emotion-7; phải gán lại. ViHSD không bị chuyển thành mocking; ViHOS không bị chuyển thành sarcasm. Span ViHOS gốc được giữ trong `original_labels`, chỉ có nghĩa trên raw chưa biến đổi.

## Quy tắc không leakage

1. Duyệt chung 8 corpus chuẩn, không lọc từng dataset biệt lập. Gom exact (NFC/case/space), template lexical cho grouping và near-copy bằng MinHash + so sánh chuỗi. Text đưa model vẫn giữ cue đầy đủ; group chung không có nghĩa gold giống nhau.
2. Mọi cluster có dev/test nguồn hoặc AIVIVN official-test-unlabeled được bảo vệ. Không lấy thành viên train của cluster đó làm candidate hoặc auxiliary train. Dev sạch cũng không giao cluster với test.
3. Main candidates chỉ từ **train ViGoEmotions/UIT-VSMEC**. Loại toàn bộ 12.622 candidate +300 calibration khỏi auxiliary train, dù split chính chưa được gán.
4. Kiểm lại exact/template từ text, không chỉ tin group ID. Có lượt near audit độc lập dùng seed khác; các cặp còn sót được bổ sung và kiểm lại.
5. Trước train, phải freeze gold và split bằng nhãn người, kiểm lại mọi overlap; nếu đổi text qua privacy review hoặc đổi candidate, kiểm tra lại. Không dùng test chọn threshold, epoch, teacher prompt hoặc demonstration.

Near-copy retrieval là xấp xỉ; không có thread/author metadata nên không thể chứng minh không có mọi quan hệ ngữ cảnh/tác giả giữa các mẫu. Manifest ghi rõ phạm vi kiểm tra. Không có cam kết “zero leakage ngữ nghĩa tuyệt đối”; các giao ID/text/template/group và near pairs trong phạm vi kiểm tra phải bằng 0 trước training.

## Chạy lại

```powershell
python -m pip install -r codex/requirements-data.lock.txt
python codex/scripts/download_datasets.py
python codex/scripts/download_segmenter.py
python codex/scripts/prepare_datasets.py
python codex/scripts/segment_prepared_data.py
python codex/scripts/build_annotation_packets.py
python codex/scripts/build_guidance_examples.py
python codex/scripts/verify_data_package.py --near
```

Các script chạy ở workspace root, dùng đường tuyệt đối nội bộ. `.env` chỉ cung cấp HF_TOKEN; không in giá trị. `build_annotation_packets.py` từ chối ghi đè file có câu trả lời người. `prepare_datasets.py` sẽ tái tạo dữ liệu dẫn xuất, vì vậy không chạy đè phiên bản đã chỉnh/label; giữ phiên bản và decision log riêng. Khi mang lên Linux dùng JDK 8+ và dependencies ở lockfile; Java classpath trong script tự chọn theo hệ điều hành.

Xem `THIRD_PARTY_NOTICES.md` trước khi chia sẻ gói này. Không dùng script simulator ở `../08_vipragsent_emnlp/scripts/make_artifacts.py` để ghi đè những dữ liệu/kết quả thật.
