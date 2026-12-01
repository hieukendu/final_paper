# Kiểm tra ví dụ định tính

Sau evaluation, lấy ví dụ test thật có source ID, gold và output đã lưu. Chọn ít nhất: một trường hợp ViPragSent sửa lỗi baseline; một trường hợp baseline sửa lỗi ViPragSent; một code-switch/idiom boundary. Không tự bịa confidence hoặc nhãn.

Điền gloss/dịch nghĩa nếu dùng trong paper, xác nhận `gloss_verified`, `privacy_ok`, `case_type`, reviewer/time. Giữ text khớp view đã rà PII. Rationale dùng minh họa phải phân biệt rõ người viết, teacher sinh hay model sinh.

ViGoEmotions có điều khoản không tái phân phối văn bản. Không tự đưa nguyên văn source bị hạn chế lên paper/repo chỉ vì đã khử tên. Khi chưa có quyền trích dẫn cần thiết, dùng phân tích không thể tái dựng câu hoặc ví dụ biên soạn được ghi rõ là minh họa; không gọi ví dụ biên soạn là test case thật.
