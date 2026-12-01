"""Illustrative rubric examples, never add these to a dataset or report human IAA."""
from data_common import *

EXAMPLES={
'implicit':[
('Máy vừa mua hôm qua, hôm nay đã phải mang đi bảo hành.',1,'negative','Tình huống hỏng sớm hàm ý thái độ âm, không có từ chê trực tiếp.'),
('Đến lượt mình thì vé đã bán hết từ sáng.',1,'negative','Bối cảnh trong câu cho thấy người nói lỡ cơ hội mong muốn.'),
('Hộp bánh vừa mở, cả nhà đã tranh nhau lấy thêm phần nữa.',1,'positive','Hành vi muốn thêm bánh hàm ý thích mà không có từ khen trực tiếp.'),
('Sản phẩm này rất tốt.',0,'positive','Phán xét tích cực được nói trực tiếp.'),
('Tôi không thích cách phục vụ này.',0,'negative','Thái độ âm được diễn đạt trực tiếp.'),
('Cửa hàng mở cửa lúc mấy giờ?',0,'neutral','Câu hỏi thông tin, chưa thể hiện thái độ dương/âm.')],
'sarcasm':[
('Mạng nhanh ghê, gửi một ảnh hết nửa giờ.',1,'negative','Lời khen tốc độ đối nghịch kết quả chậm trong chính câu.'),
('Phục vụ tận tình thật, gọi năm lần vẫn chẳng ai tới.',1,'negative','Lời khen bị bác bởi chi tiết không được phục vụ.'),
('Đúng là giao hàng thần tốc, chờ hết mùa rồi mới nhận được.',1,'negative','Khen nhanh nhưng nội dung cho thấy giao rất chậm.'),
('Thi đậu rồi, vui quá =))',0,'positive','Emoji một mình không chứng minh polarity flip.'),
('Dịch vụ này quá tệ.',0,'negative','Lời chê trực tiếp, không đảo polarity.'),
('Bức ảnh đẹp quá!',0,'positive','Không có căn cứ trong câu để hiểu lời khen theo nghĩa trái dấu.')],
'irony':[
('Biển ghi cấm đỗ xe mà xe của người gác biển lại đỗ ngay dưới đó.',1,'negative','Hành vi trái đúng điều được quy định/kỳ vọng.'),
('Khóa học quản lý thời gian bắt đầu muộn một tiếng.',1,'negative','Nội dung khóa học đối nghịch cách tổ chức.'),
('Ứng dụng tiết kiệm pin vừa mở lên đã làm máy hết pin.',1,'negative','Kết quả trái mục đích được nói rõ trong câu.'),
('Hôm nay trời mưa.',0,'neutral','Một sự kiện chưa có đối lập kỳ vọng.'),
('Tôi đã đến đúng giờ.',0,'neutral','Chưa có incongruity trong câu.'),
('Bất ngờ thật, tôi trúng một phần quà.',0,'positive','Ngạc nhiên không tự động là irony.')],
'idiom':[
('Chuyện này đúng là nước đổ đầu vịt.',1,'negative','Thành ngữ được dùng theo nghĩa không tiếp thu.'),
('Sau bao lần bị lừa, giờ tôi chim phải cành cong rồi.',1,'negative','Cụm cố định diễn tả tâm lý dè chừng.'),
('Bài toán này với bạn ấy chỉ là một miếng bánh.',1,'positive','Miếng bánh được dùng phi nghĩa đen để nói rất dễ.'),
('Mẹ cắt một miếng bánh cho em.',0,'neutral','Miếng bánh là đồ ăn thật.'),
('Tôi đổ nước vào chiếc cốc.',0,'neutral','Hành động theo nghĩa đen.'),
('Tôi không đồng ý với bạn.',0,'negative','Chưa có thành ngữ hoặc hình ảnh phi nghĩa đen.')],
'code_switch':[
('Bài này có vibe rất hợp mùa hè.',1,'positive','vibe là English content word theo quy ước v1.'),
('Tối nay phải chạy cho kịp deadline.',1,'neutral','deadline được tính là từ nội dung, không dịch trước khi label.'),
('GG anh em, trận này phối hợp quá ổn.',1,'positive','GG mang nội dung good game, được tính theo rubric đã khóa.'),
('OK, mình sẽ gửi sau.',0,'neutral','OK nằm trong ngoại lệ cố định của v1.'),
('Mình vừa cài Facebook.',0,'neutral','Tên nền tảng tự nó không tạo code-switch.'),
('Máy có cổng USB và kết nối WiFi.',0,'neutral','Các viết tắt kỹ thuật này nằm trong ngoại lệ cố định.')],
'mocking':[
('Vị chuyên gia ấy đếm đến ba cũng còn nhầm, tài thật.',1,'negative','Có đối tượng bị giễu qua việc gọi chuyên gia và châm chọc năng lực.'),
('Tôi giỏi tiết kiệm ghê, lương vừa về đã sạch ví.',1,'negative','Tự trào hành vi chi tiêu của bản thân.'),
('Đội này đá như đang đi dạo trong công viên.',1,'negative','Giễu cách chơi bóng bằng so sánh hạ thấp.'),
('Bạn sửa đoạn này giúp mình nhé.',0,'neutral','Yêu cầu bình thường, không giễu nhại.'),
('Tôi rất giận vì bạn đến muộn.',0,'negative','Giận trực tiếp không tự động là mocking.'),
('Nhóm mình hoàn thành công việc đúng hạn.',0,'positive','Không có đối tượng bị chế giễu.')]
}

if __name__=='__main__':
    rows=[]
    for field,examples in EXAMPLES.items():
        for i,(text,value,pol,why) in enumerate(examples,1):
            rows.append(dict(example_id=f'guidance_{field}_{i}',focus_field=field,text=text,illustrative_focus_label=value,
                             illustrative_intended_polarity=pol,explanation=why,
                             provenance='authored_guidance_not_real_human_gold',exclude_from_dataset='yes'))
    assert len(rows)==36
    write_csv(ROOT/'annonator/examples_36.csv',list(rows[0]),rows)
