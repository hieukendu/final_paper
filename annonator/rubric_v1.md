# Rubric ViPragSent v1.0

Đối chiếu: `../08_vipragsent_emnlp/main.pdf` trang 3–4, 14. Giữ 6 cờ binary, intended polarity 3 lớp, emotion 7 lớp và rationale ngắn. Đây là quy ước vận hành để hai người thực hiện được thống nhất; mọi sửa đổi sau calibration phải có version và phạm vi gán lại.

## Cách đọc một mẫu

1. Chỉ dùng văn bản cung cấp, dấu câu, emoji và những kiến thức ngôn ngữ chung. Không tra tài khoản, bài đăng, tên người hay model prediction.
2. Xác định chủ thể/đối tượng sentiment và intended polarity. Nếu có hai thái độ trái dấu ngang nhau, không đủ căn cứ chọn dominant thì đánh dấu uncertain; không mặc định neutral để tránh quyết định.
3. Xem cách đọc bề mặt có đảo dấu so với intended không; sau đó xét sarcasm và irony **riêng**.
4. Xét có giễu nhại đối tượng/hành vi không. Sau đó xét thành ngữ/figurative và code-switching độc lập.
5. Xét implicit theo intended, chọn emotion trội, ghi rationale khi cần. Nếu cần ngữ cảnh không có thì uncertain thay vì đoán.

## 1. Implicit sentiment

Gán 1 khi câu thể hiện thái độ dương/âm qua tình huống, kết quả, đối chiếu, câu hỏi tu từ hoặc hàm ý mà không có cách biểu lộ sentiment trực tiếp đủ để xác định intended. Ví dụ đồ mới mua đã phải sửa, hoặc sản phẩm hết trước khi kịp mua vì nhiều người muốn mua (cần câu tự đủ ngữ cảnh).

Gán 0 cho cảm xúc/phán xét trực tiếp như “tôi thích”, “rất tệ”, “vui quá”; câu chỉ hỏi thông tin không có sentiment; hoặc câu khen mỉa mai mà vẫn có từ biểu lộ sentiment trực tiếp trong kết cấu của nó. **Không đặt implicit=1 tự động vì sarcasm=1.** Nếu một phần sentiment khác thực sự chỉ được hàm ý, có thể cùng nhận 1 nhưng rationale phải nói được phần hàm ý đó.

## 2. Sarcasm

Giữ phạm vi của Appendix B: surface-positive/intended-negative hoặc surface-negative/intended-positive. Phải có căn cứ trong chính câu để thấy không dùng lời khen/chê theo nghĩa thường. `surface_polarity` và rationale bắt buộc khi gán 1.

Cập nhật vận hành (v1.1): Cần nhận diện đầy đủ các dạng mỉa mai/nói ngược phổ biến trên mạng xã hội Việt Nam có đảo cực bề mặt–ý định:
- **Khen ngược / giả vờ đồng tình hoặc ngưỡng mộ** (`surface_polarity=positive`, `polarity_intended=negative`): dùng từ ngữ khen ngợi, chúc mừng, tán thưởng, kính trọng giả tạo hoặc khẳng định "chuẩn/hợp lý/tất nhiên/giỏi/ngoan/tuyệt vời" để mỉa mai, **kể cả khi trong câu có kèm theo vế giải thích thực tế trái ngược hoặc chê bai đi kèm** (ví dụ: *"Mạng nhanh ghê, gửi một ảnh hết nửa giờ"*, *"Mở mồm ra nói hay như sách giáo khoa, hành động thì..."*, *"Cháu nó ở nhà ngoan lắm 😂 thế k nghĩ nta mất vc à"*).
- **Nói ngược thân mật / tự trào đảo cực** (`surface_polarity=negative`, `polarity_intended=positive`): dùng từ ngữ chê trách/giả vờ trách móc để khen ngợi hoặc thể hiện sự yêu thích thân mật.

`=))`, viết hoa, dấu chấm than, tiếng lóng hoặc cường điệu **không đủ một mình**. “Thi đậu rồi, vui quá =))” có thể hoàn toàn tích cực.

Không gộp mọi lời châm chọc vào sarcasm: lời chê trực tiếp thuần túy (không có lớp vỏ khen/đồng tình hay đảo cực bề mặt) vẫn là `mocking=1, sarcasm=0`. Đây là quy ước vận hành để hai người thực hiện thống nhất theo định nghĩa polarity-flip của paper.

## 3. Irony

Gán 1 khi có sự bất tương xứng giữa điều được kỳ vọng/phát biểu và kết quả/thực tế, được câu thể hiện đủ rõ. Không bắt buộc có polarity flip. Có thể đồng thời sarcasm=1 nếu còn có lời biểu lộ trái dấu.

Gán 0 cho một biến cố xấu đơn thuần chưa có kỳ vọng trái ngược, một câu hỏi thông tin, hoặc sự ngạc nhiên không có incongruity. Phần flowchart cũ gắn cả sarcasm và irony với polarity flip đã được tách ở đây để phù hợp định nghĩa irony trong Appendix B.

## 4. Idiom/figurative

Gán 1 cho thành ngữ/cụm cố định dùng nghĩa bóng, ẩn dụ, so sánh không thể hiểu đơn thuần theo nghĩa đen. Gán 0 nếu cụm vốn có thể là thành ngữ nhưng trong câu đang thật sự chỉ vật/thao tác theo nghĩa đen.

Không tự gán sarcasm, implicit hoặc mocking từ cờ này. “Bài toán này là một miếng bánh” có hình ảnh phi nghĩa đen; “cắt một miếng bánh” thì không.

## 5. Code-switching

Gán 1 nếu bình luận trộn một English content word/cụm tiếng Anh mang nội dung vào tiếng Việt. Giữ token tiếng Anh khi đọc và gán nhãn, không dịch rồi mới xét.

Quy ước biên cố định của v1: `OK/ok/okay`, `Internet`, các chữ viết tắt kỹ thuật `AI/IT/CPU/GPU/USB/WiFi` và tên riêng/tên sản phẩm/nền tảng tự chúng không đủ tạo code-switch. Các từ nội dung/slang như `vibe`, `crush`, `deadline`, `good game/GG` được tính theo quy ước của nghiên cứu này. Một bình luận hoàn toàn tiếng Anh không phải “trộn” Việt–Anh; ghi notes và uncertain/skip nếu ngoài phạm vi corpus. Không mở rộng ngoại lệ sau khi xem kết quả model test.

## 6. Mocking

Gán 1 khi lời nói chế giễu một người, nhóm, bản thân hoặc hành vi cụ thể; cần nêu được đối tượng trong rationale. Tự trào và đùa thân mật vẫn có thể là mocking nếu có hành vi giễu nhại, nhưng lưu kiểu đó ở notes để phân tích.

Gán 0 cho lời góp ý bình thường, câu kể trung tính, xúc phạm/giận dữ không có căn cứ giễu nhại rõ; toxic/hate không tự động bằng mocking. Cần phân biệt chê trực tiếp với chế giễu, và được phép uncertain khi ranh giới thật sự không đủ rõ.

## Intended polarity

Đánh giá intended đối với đối tượng chính: positive/negative/neutral. Lời khen sarcastic có thể intended negative. Câu “trời ơi” một mình chưa đủ để biết polarity thì uncertain, không phải neutral. Không suy polarity từ emotion một cách máy móc.

## Emotion bảy lớp

- `enjoyment`: vui, thích thú, yêu thích/hài lòng là trạng thái trội.
- `sadness`: buồn, thất vọng, mất mát.
- `anger`: giận, bực, phẫn nộ.
- `fear`: lo, sợ, bất an.
- `disgust`: ghê tởm, phản cảm, khinh ghét là trạng thái trội.
- `surprise`: bất ngờ/ngạc nhiên là trạng thái trội.
- `other`: không thể hiện rõ một trong sáu loại trên, gồm câu thông tin không có emotion trội.

Chỉ chọn một emotion trội theo task paper. Nếu hai loại ngang nhau và không đủ căn cứ chọn, dùng uncertain; không đổi sang multi-label 27 emotion hoặc ép `other`. Không đọc nhãn ViGoEmotions nguồn để suy sang 7 lớp.

## Rationale và xử lý mẫu khó

Viết 1–2 câu Việt, nêu intended, đối tượng nếu mocking, và cue cụ thể. Không kết luận “vì có =)) nên mỉa mai” khi không có đối lập ý nghĩa. Không mô tả post/video/âm điệu người nói mà phiếu không cung cấp. Nếu cần ảnh hoặc câu trước để xác định thì `requires_context=yes`, `decision=uncertain`.

Nếu thấy thông tin cá nhân chưa được che, chọn skip, ghi “PII cần rà” ở notes; không tự ý sửa cột text. Điều phối viên sửa view rồi phát phiên bản mới cho cả hai người.

## Calibration, bất đồng và chất lượng

Hai người làm độc lập, sau đó mới trao đổi trên calibration. Bất đồng thật ở pilot/main do người thứ ba phân xử, lưu cả A/B và quyết định cuối. Agreement tính **trước phân xử**, theo từng cờ; không tính sau khi hai bên đã thống nhất để gọi đó là IAA độc lập.

Batch có α nominal của một cờ dưới 0,55 là tín hiệu phải kiểm rubric/tập mẫu/tốc độ trước khi phát tiếp. Đó không phải mục tiêu ép nhãn. Với cờ rất hiếm hoặc không có biến thiên, hệ số có thể không ước lượng được; báo support và bảng đồng thuận, không thay bằng 1,0.
