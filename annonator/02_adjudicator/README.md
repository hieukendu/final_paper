# Phân xử sau hai lượt độc lập

Không có đáp án/bất đồng thật trước khi A/B nộp. `disagreements_TEMPLATE.csv` là template trống, không giả lập quyết định của người thứ ba.

Điều phối viên chạy `tools/annotation_workflow.py adjudicate` theo README chính để tạo file từ hai phiếu đã khóa. Giao file bất đồng cho người thứ ba có năng lực tiếng Việt/dụng học; không để A hoặc B phân xử chính câu mình vừa gán.

Mỗi dòng tương ứng một trường bất đồng, có A/B để tham khảo. Giữ nguyên ID, text, field, A, B. Điền `final_label`, `decision_reason`, `adjudicator_id`, `reviewed_at`. Với `record_status`, dùng `include` hoặc `exclude`; với trường nhãn dùng đúng codebook. Người thứ ba có thể không đồng ý cả hai nhưng phải ghi lý do. Trường hợp thiếu context thật nên exclude/chuyển bucket, không đoán.

Giữ phiếu A/B nguyên bản, log trước/sau và version rubric. Không dùng số “92% theo majority của hai người” trong bản PDF vì hai người bất đồng không tạo majority; báo tỷ lệ theo A, theo B và override-both theo định nghĩa rõ.

Sau khi hợp nhất tất cả batch và rà PII hoàn tất, công cụ freeze kiểm đủ nhãn/provenance rồi chia 8.412/2.104/2.106. Tập calibration bị loại khỏi bước này. Nếu có mẫu bị exclude, thay bằng mẫu dự phòng đã qua cùng hai lượt + phân xử; không điền máy để đủ count.
