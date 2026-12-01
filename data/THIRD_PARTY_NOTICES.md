# Nguồn và điều kiện sử dụng dữ liệu

Tải ngày 01/12/2026, dùng HF_TOKEN được người dùng cấp trong `.env`; token không có trong manifest hoặc gói giao annotator. Mỗi file raw có sidecar `.source.json` ghi URL, revision, SHA256 và dung lượng. `manifests/downloads.json` ghi cả nguồn tải thành công và endpoint không đủ quyền.

## Nguồn chuẩn đã chọn

| Dataset/tài nguyên | Nguồn tải chuẩn | Điều kiện và cách xử lý |
|---|---|---|
| UIT-VSFC | [uitnlp/vietnamese_students_feedback](https://huggingface.co/datasets/uitnlp/vietnamese_students_feedback), parquet conversion của cùng repo | Card ghi license unknown; Apache của loader không phải license văn bản. Giữ nghiên cứu nội bộ, cần xác nhận terms trước phát hành text |
| UIT-VSMEC | [Ba file XLSX tác giả](https://drive.google.com/drive/folders/1HooABJyrddVGzll7fgkJ6VzkG_XuWfRu) được dẫn tại [UIT NLP](https://sites.google.com/uit.edu.vn/uit-nlp/datasets); thêm các mirror HF để đối chiếu | Đã đối chiếu toàn bộ 6.927 dòng text và tên emotion của mirror tridm với ba file tác giả. Terms phát hành text vẫn phải theo nguồn tác giả, không suy từ khả năng tải công khai |
| AIVIVN 2019 | [archive của người dự thi](https://github.com/VietHoang1512/aivivn-sentiment-classification), raw `train.crash`/`test.crash` | Nguồn thứ ba lưu cuộc thi, không phải bản được chứng nhận mới bởi ban tổ chức; không có gold test trong raw. Terms tái phân phối chưa xác minh; dùng nghiên cứu riêng, báo nguồn này chính xác |
| ViGoEmotions | [GitHub công khai của tác giả](https://github.com/ricardo-tran/ViGoEmotions), `corpus/*.csv` | README/card body: nghiên cứu phi lợi nhuận/giáo dục, không thương mại, **không tái phân phối cả bản sửa**. Tag MIT ở metadata không được dùng để bỏ qua các điều khoản body |
| ViHSD | [GitHub của tác giả](https://github.com/sonlam1102/vihsd), `data/vihsd.zip` | README nói research-only. Endpoint HF tác giả trả 403 cho token hiện tại; dùng bản tác giả đã công khai ở repo của họ |
| ViHOS | [HF của tác giả](https://huggingface.co/datasets/phusroyal/ViHOS) | Card khai MIT; vẫn giữ nguồn và không suy rộng quyền đối với nội dung cá nhân. Lưu span gốc với alignment raw, không tự coi offsets còn đúng sau sửa text |
| ViLexNorm | [GitHub của tác giả](https://github.com/ngxtnhi/ViLexNorm) | CC BY-NC-SA 4.0 theo README tác giả; giữ attribution và điều kiện khi dùng/phát hành bản dẫn xuất |
| ViISA | [GitHub của tác giả](https://github.com/HuyGiaLuu/ViISA) | Bản truy cập được có 302 dòng, sentiment Positive/Negative; README chưa nêu rõ license corpus. Không tự suy rộng quyền phát hành |
| ViSoLex dictionary/resources | [HaDung2002/visolex](https://github.com/HaDung2002/visolex), [ViSoLex-Resources](https://github.com/AnhHoang0529/ViSoLex-Resources) | Lưu dictionary, tập normalization và unlabeled. MIT phần code/dictionary không tự cấp lại license cho mọi corpus nguồn |
| VnCoreNLP | [repo tác giả](https://github.com/vncorenlp/VnCoreNLP) | Lưu runtime wseg và LICENSE.md, checksum trong `resources/vncorenlp/manifest.json` |

ViGoEmotions và ViHSD trên Hugging Face từ chối truy cập data bằng token hiện tại. Không tự xác nhận acceptance thay người dùng. File tương ứng được lấy từ **nguồn công khai khác do chính tác giả phát hành**; không phải truy cập trái quyền vào endpoint gated. Những lần metadata GitHub hết hạn mức được ghi là dùng lại pinned snapshot đã tải, có kiểm SHA256.

## Các bản khác đã tải nhưng không dùng làm gold chuẩn

- `raw/viisa_hf`: HF `HiAmNear/ViISA` có 9.098 dòng, 3 sentiment gồm Neutral và toàn bộ `is_implicit=true`; khác rõ với bản tác giả 302 dòng/2 lớp. Chưa đủ provenance để gộp, nằm ở `normalized/viisa_hf_unverified`, `training_allowed=false`.
- `raw/aivivn_hf`: HF `HelloWorld2307/aivivn_test` có 14.877 train và 10.094 test cùng nhãn; không khớp raw cuộc thi. Không dùng nhãn test này làm gold hay supervision. Giữ riêng để audit.
- `raw/vilexnorm_hf`: mirror merged có 10.463 dòng và nhiều text khác bản tác giả; không thay bản tác giả bằng mirror này.
- `raw/uit_vsmec_crosscheck`: 6.927 dòng; 6.921 text unique khớp sau chuẩn hóa cơ bản. Text match một mình không xác minh mapping nhãn. Canonical dùng ba XLSX tác giả ở `raw/uit_vsmec_author_drive`; mirror tridm được kiểm đủ từng dòng text **và emotion** với các XLSX này. Giữ các mirror để audit, không làm ba bản sao tăng số mẫu.

Không gửi thư xin quyền, không phát hành công khai, không đăng dataset lên dịch vụ khác trong lần chuẩn bị này. Bộ raw có thể còn thông tin cá nhân; chỉ giao view đã rà cho annotator. Không gán license CC-BY-NC-4.0 chung lên tất cả text như bản PDF cũ.
