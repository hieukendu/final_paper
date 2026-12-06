# Kế hoạch hoàn thiện ViPragSent (cập nhật 06/12/2026)

Mục tiêu: nâng điểm chấm thử từ 2/5 lên 3/5. Việc còn lại chia hai luồng: chạy thí nghiệm, và
viết lại bài cùng làm sạch dữ liệu.

## Tình trạng hiện tại

- **Bản thảo:** PDF 15 trang, thân bài kết thúc đúng trang 8 nên đã kín giới hạn. Kết quả mới
  phải thay chỗ nội dung cũ hoặc đưa vào phụ lục.
- **Chấm thử:** ba reviewer (D, M, U) cùng cho 2/5 và cùng nêu ba lý do.
  - **H1, hồ sơ gán nhãn.** Đã có:
    - flow mẫu;
    - κ (nhóm đã xác minh);
    - audit 600 mẫu, có ghi rõ là không mù;
    - audit rationale hai đợt;
    - bảng ví dụ tương phản.

    Còn thiếu thông tin người gán nhãn.
  - **H3, đường tiếp cận dữ liệu.** Đã có index không chứa văn bản, evaluator và tài liệu tiếng
    Anh; `verify_public_safety.py` PASS. Một người ngoài nhóm đã làm theo README và ra đúng
    kết quả; quyền UIT-VSMEC đã có. Chỉ còn link ẩn danh, làm cuối cùng trước khi nộp.
  - **H4, bằng chứng ngoài hỗn hợp nguồn.** Slice theo nguồn mới có seed 17; chưa có thí
    nghiệm held-out-source.
- **Đã xong:**
  - W1 đến W5, W7, W8, W10, W11, W12;
  - bảng precision/recall;
  - sửa lỗi thứ tự lớp emotion;
  - ẩn danh hostname;
  - docker và kiểm thử bản phát hành bởi người ngoài nhóm;
  - quyền dùng UIT-VSMEC.

## Luồng 1: Chạy thí nghiệm

### 1a. Phân tích không cần GPU (người giữ `result/`)

| Việc | Vì sao |
|---|---|
| Slice theo nguồn và theo overlap cho đủ 3 seed (hiện chỉ có seed 17) | H4; cả D, M, U đều hỏi |
| NLL và Brier từ xác suất đã lưu, ghi là phân tích hậu kiểm | M hỏi về độ bất định của calibration |
| Xác nhận bộ nhớ GPU: paper ghi 24.448 MiB, trong khi RTX PRO 6000 Blackwell có 96 GB | Câu trong Appendix B phải khớp máy thật |
| Sinh lại mọi bảng bằng `build_evidence.py` và `make_paper_assets.py`, không gõ số tay | Tránh lệch số giữa bảng và bài |

### 1b. Cần GPU (nhóm thí nghiệm), xếp theo mức ảnh hưởng lên điểm

| Ưu tiên | Thí nghiệm | Vì sao | Chỗ sửa trong paper |
|---|---|---|---|
| 1 | G6 source-held-out | H4, D và M nêu thẳng | §6, Limitations |
| 2 | G2 factorial Vistral (rationale × weighting) | So sánh chính trong abstract đang đổi hai thứ cùng lúc | §4.3, §6.3 |
| 3 | G4 tuning parity | M: baseline không có search riêng | §5, Limitations |
| 4 | G3 rationale content controls | M | §6.3 |
| 5 | G1 ViSoBERT | Baseline còn thiếu; §2 đang ghi "not included" | Table 2, §2 |
| Tùy | H6 inference | Thêm bằng chứng ngoài nguồn; dùng gold H6 đóng băng hiện có | Hai bảng riêng: random và challenge |

Định dạng bàn giao cần thống nhất trước: predictions theo `example_id`, thresholds đã freeze,
config và hash. Có đủ như vậy thì script sinh bảng chạy thẳng được.

## Luồng 2: Viết lại bài và làm sạch dữ liệu

### 2a. Paper

| Việc | Ai làm |
|---|---|
| Gỡ comment `% GATE` ở Phụ lục A, vì nhóm đã xác minh κ | Nhóm viết |
| Gỡ `% TODO` ở Ethics, vì tái dựng đã chạy thật; câu về supplement chờ có link | Nhóm viết |
| Thêm vào §3.2 và Ethics thông tin người gán nhãn: tuyển ai, trình độ tiếng Việt, thù lao, đồng ý tham gia, có dùng công cụ AI không. Checklist ACL bắt buộc mục này | **Hiếu** cung cấp, nhóm viết ghi vào |
| Chừa chỗ rồi ghép kết quả G1 đến G6, giữ thân bài trong 8 trang | Sau luồng 1 |
| Cuối cùng: build lại PDF, chạy `check_manuscript.py`, rehash PDF, chấm lại với cùng panel D/M/U | Nhóm viết |

### 2b. Dữ liệu và supplement

| Việc | Ai làm |
|---|---|
| Thêm một dòng mô tả cách viết rationale vào README của phiếu A/B | Nhóm xác nhận, nhóm viết ghi vào |
| Hồ sơ nhân sự (`annonator/PROVENANCE_AND_PERSONNEL.md`, `AUD01_VERIFICATION_PROTOCOL.md`): (1) điền ô "Dùng AI hỗ trợ?" của C01; (2) điền ô "Thành phần tự động / AI" của dòng "Gán nhãn chính (A/B) & phân xử (C)"; (3) tìm người ngoài nhóm ký mục 2 của AUD01, hoặc báo để paper không nói hồ sơ đã được kiểm toán độc lập | **Hiếu** |
| Sửa dòng H6 trong BENCHMARK_GAP cho khớp NONSERVER_FIXES (phiếu và gold H6 hiện đã theo NONSERVER_FIXES); không gấp, chỉ cần trước khi dùng H6 | Nhóm viết |
| Tạo link ẩn danh cho supplement (OpenReview hoặc repo ẩn danh), làm cuối cùng trước khi nộp, rồi điền vào Data availability | Nhóm |
| Cân nhắc chuyển repo này sang private trước khi nộp, để giữ ẩn danh khi review | Chủ repo |

## Điều kiện để lên 3/5

1. **H1:** bổ sung thông tin người gán nhãn (Hiếu cung cấp).
2. **H3:** chỉ còn link ẩn danh, làm cuối cùng.
3. **H4:** có slice 3 seed và G6.

Đủ cả ba thì 3/5 là khả thi nhưng không bảo đảm, vì cần ít nhất hai reviewer đổi điểm. Trong
luồng thí nghiệm, G6 và slice 3 seed là hai việc có tác động lớn nhất.
