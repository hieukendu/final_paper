# Rà quyền riêng tư trước khi giao nhãn

`review_all.csv` có 12.922 dòng thật: main 12.622 và calibration 300. Máy đã che email, URL, @handle, số điện thoại khớp quy tắc và một số cụm địa chỉ rõ; chưa xác minh đầy đủ tên người/tất cả địa chỉ hoặc nội dung có thể nhận dạng.

Điền `privacy_status`:

- `keep`: không cần sửa thêm; `text_after_review` để trống.
- `edit`: điền toàn bộ câu sau khi thay tên cá nhân bằng `[PER]`, thông tin liên hệ bằng token thích hợp; không xóa emoji, dấu câu, English slang hoặc thái độ. Ghi `redaction_reason`.
- `remove`: không thể khử nhận dạng mà giữ được ý nghĩa, không được phép dùng hoặc không còn câu đủ nghĩa. Điều phối viên dùng mẫu dự phòng và phát phiên bản mới, không thay bằng câu tự tạo.

Điền `reviewer_id`, `reviewed_at`. Không sửa text/hash/ID đầu vào. Đây là task rà chất lượng, không điền nhãn sentiment/pragmatic trong file này.

Rà xong trước khi bắt đầu A/B. Nếu có thay đổi view, chạy `build_annotation_packets.py --privacy-reviewed ... --output annonator_reviewed`; cả A/B phải dùng cùng view đã rà. Giữ `annonator` ban đầu làm bản version v1, không chép đè kết quả đang làm. Bản xuất mới có `COORDINATOR_ONLY/task_manifest.json` đánh dấu privacy đã hoàn thành để công cụ freeze kiểm tra.

Nếu cần loại/thay mẫu: lấy một cluster chưa sử dụng từ `../../data/candidates/reserve.jsonl`, chọn theo thứ tự đã khóa, rà PII, ghi ID bị thay/ID thay/lý do trong decision log; export lại cả A/B theo một version mới. Sau thay mẫu phải chạy lại kiểm tra cross-source và loại cluster thay mới khỏi auxiliary train. Không chạy train trên `data/clean` cũ nếu vừa thay candidate.
