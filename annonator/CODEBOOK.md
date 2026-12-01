# Mã nhãn và cột phải điền

| Cột | Giá trị | Ý nghĩa |
|---|---|---|
| `implicit` | `0` hoặc `1` | Có sentiment cần suy ra mà không dựa vào từ biểu lộ sentiment trực tiếp ở cách đọc intended |
| `sarcasm` | `0` hoặc `1` | Theo phạm vi chặt của bài: polarity bề mặt dương/âm đối nghịch polarity intended âm/dương |
| `irony` | `0` hoặc `1` | Bất tương xứng kỳ vọng/thực tế, có thể không đảo polarity |
| `idiom` | `0` hoặc `1` | Thành ngữ/cách diễn đạt phi nghĩa đen; gộp đúng task của bài |
| `code_switch` | `0` hoặc `1` | Có English content word theo rubric, trừ tên riêng và danh sách ngoại lệ cố định |
| `mocking` | `0` hoặc `1` | Có đối tượng/hành vi bị chế giễu |
| `polarity_intended` | `negative`, `neutral`, `positive` | Thái độ người nói thực muốn thể hiện; neutral là không có hướng dương/âm rõ, không phải không biết |
| `emotion` | `enjoyment`, `sadness`, `anger`, `fear`, `disgust`, `surprise`, `other` | Một emotion trội tương thích UIT-VSMEC |
| `surface_polarity` | `negative`, `neutral`, `positive` hoặc trống khi không cần | Cách đọc trực tiếp/bề mặt; bắt buộc khi sarcasm=1 |
| `requires_context` | `yes` hoặc `no` | Có cần thông tin ngoài văn bản để quyết định không? `label` phải là `no` |
| `uncertain_fields` | Tên các cột, ngăn bởi dấu `;` | Ví dụ `sarcasm;irony`; điền khi chưa chắc |
| `decision` | `label`, `uncertain`, `skip` | Đã label đủ / chưa đủ thông tin / bỏ qua |
| `human_rationale` | Văn bản Việt 1–2 câu | Nêu intended và cue, bắt buộc khi sarcasm/mocking=1 |
| `cue_texts` | Chuỗi/cụm trong bình luận, ngăn `;` | Có thể ghi `=))`, cụm so sánh, đối tượng bị chế giễu; không bịa thêm |
| `annotator_id` | Mã người được cấp | A và B phải là hai người khác nhau |
| `started_at`, `submitted_at` | ISO 8601 | `submitted_at` bắt buộc khi nộp; không dùng thời điểm máy phát phiếu làm thời điểm người làm |
| `notes` | Văn bản ngắn | Bắt buộc với uncertain/skip; ghi lỗi/privacy/context ở đây |

Không sửa năm cột đầu. Không dùng nhãn cũ của source để điền nhãn mới. Các cờ độc lập: sarcasm không tự động kéo implicit, irony hay mocking thành 1. Một câu có thể đồng thời nhận nhiều cờ; không chọn duy nhất một hiện tượng.
