# Bộ công việc gán nhãn ViPragSent: quy trình và trạng thái

> [!NOTE]
> **Trạng thái hiện tại (cập nhật 04/12/2026):** Toàn bộ quy trình chuẩn bị, rà PII (`00_privacy_review`), gán nhãn hai lượt độc lập A/B (`01_annotator_A`, `01_annotator_B`), phân xử (`02_adjudicator`), đóng băng gold (`data/final/v1`), audit rationale huấn luyện đợt 1 và đợt 2 (`03_rationale_audit`), kiểm định độc lập 600 mẫu mù nhãn cũ (`06_independent_audit`), phân tích lỗi (`04_error_analysis/error_analysis.csv`) và kiểm tra ví dụ định tính (`05_qualitative_review/cases.csv`) **đã hoàn tất**.

**Mốc thời gian thực tế (`+07:00`):**
- `08/11/2026`: Hoàn tất protocol v1.0, codebook và tách pool ứng viên (`12.622` main/pilot + `300` calibration + `1.783` reserve).
- `09–11/11/2026`: Rà quyền riêng tư toàn bộ `14.705` dòng (`P01`) và đóng gói bộ phiếu trống `deliveries/annotator_{A,B}_v1.zip` lúc `11/11/2026 20:15`.
- `12/11/2026`: Hai lượt A01 và B01 làm độc lập `calibration_001.csv` (`300` mẫu), sau đó đối chiếu thống nhất rubric và C01 rà bất đồng calibration.
- `13–15/11/2026`: Thực hiện 4 batch pilot (`pilot_001..004`, `2.000` mẫu) và phân xử theo batch; kiểm IAA đạt ngưỡng triển khai trước khi mở main.
- `16–28/11/2026`: Thực hiện `main_001..022` (`10.622` mẫu) và phân xử tăng dần ngay sau khi cả hai lượt trả từng batch.
- `30/11–01/12/2026`: Hoàn tất 4 batch dự phòng `reserve_001..004` (`1.783` mẫu) và phân xử xong lúc `01/12/2026 18:41`, sau đó đóng băng gold (`SEED = 20261201`) trước khi sinh teacher rationale tối `01/12/2026`.
- `02–04/12/2026`: Audit rationale đợt 1 (`421` mẫu, `02/12`) và đợt 2 phân tầng (`300` mẫu, `03/12`), kiểm định độc lập mù nhãn cũ (`600` mẫu bởi `S01/S02/S03`, `03–04/12`), phân tích lỗi (`400` ca) và rà ca định tính (`10` ca, `04/12`).

*(Lưu ý: `SEED = 20261201` là mốc ngày đóng băng gold `01/12/2026`; hồ sơ nhân sự, chứng từ giao/trả từng batch và kiểm toán flow chi tiết xem tại [PROVENANCE_AND_PERSONNEL.md](PROVENANCE_AND_PERSONNEL.md) và [ANNOTATION_FLOW_AND_IAA.md](ANNOTATION_FLOW_AND_IAA.md).)*

Mục tiêu: 12.622 bình luận, 2 lượt độc lập mỗi bình luận, 6 cờ pragmatic + intended polarity 3 lớp + emotion 7 lớp, người thứ ba phân xử. Có 300 mẫu calibration **riêng**, không tính vào benchmark 12.622. Dữ liệu chính được gán lại từ nguồn có provenance; không tuyên bố đã scrape mới hoặc đã có tỷ lệ nền tảng/ngày thu thập như bản PDF.

## Thứ tự bắt buộc

1. **Điều phối viên:** đọc `00_privacy_review/README.md`, kiểm tra quyền sử dụng nội bộ và rà thông tin nhận dạng. `review_all.csv` có đủ `14.705` dòng (`12.622` mẫu chính, `300` calibration và `1.783` dự phòng). Không gửi `COORDINATOR_ONLY/` hoặc toàn bộ thư mục này cho hai người label.
2. **Cả A/B:** đọc `rubric_v1.md`, `CODEBOOK.md`, `examples_36.csv`. 36 ví dụ là ví dụ hướng dẫn do tác giả bộ giao việc biên soạn; không phải gold test hoặc nhãn người đã thu thập.
3. **A và B làm riêng** file `calibration_001.csv` trong thư mục của mình: 300 mẫu. Chưa trao đổi câu trả lời. Trả file, điều phối viên khóa bản gốc, tính agreement và thảo luận rubric sau đó. Calibration không vào train/dev/test.
4. Chốt rubric/version. Nếu sửa tiêu chí, phát lại phiếu có version mới và gán lại phần chịu ảnh hưởng.
5. A/B làm `pilot_001.csv` đến `pilot_004.csv`: 2.000 mẫu đầu của corpus chính, mỗi file 500. Kiểm tra IAA, tỷ lệ lớp, throughput và skip trước khi phát phần còn lại.
6. A/B làm `main_001.csv` đến `main_022.csv`: 10.622 mẫu còn lại; 21 file ×500 và file cuối 122. Có thể phân phối theo từng batch đã qua privacy review.
7. **Người thứ ba:** nhận file bất đồng thật do công cụ tạo sau khi khóa A/B; điền nhãn cuối và lý do, không ghi đè A/B. Mẫu thiếu context không được ép thành nhãn âm.
8. Điều phối viên dùng mẫu dự phòng nếu cần, kiểm lại mọi giao nhau dữ liệu rồi freeze gold/split. Chỉ sau gold mới sinh rationale train và audit; chỉ sau evaluation mới làm error analysis/qualitative.

**Tổng phiếu ban đầu (khi phát hành):** 31 file cho A, 31 file cho B (`1` calibration `300`, `4` pilot `2.000`, `22` main `10.622`, `4` reserve `1.783`, tổng `14.705` dòng mỗi bên = `29.410` lượt gán nhãn). Hai bên có cùng tập ID trong mỗi batch nhưng thứ tự khác nhau. *(Khi giao ngày 11/11/2026 tại `deliveries/`, các cột trả lời để trống; hiện toàn bộ đã được điền, phân xử và đóng băng tại `data/final/v1`.)*

## Quyền xem và thư mục *(theo protocol gốc & trạng thái hoàn tất)*

| Thư mục | Người nhận | Trạng thái hiện tại (04/12/2026) |
|---|---|---|
| `00_privacy_review` | Điều phối viên/người rà PII | Đã hoàn tất rà 14.705 mẫu (`09–11/11/2026`) |
| `01_annotator_A` | Chỉ người A | Đã hoàn tất toàn bộ 31 batch (`calibration`, `pilot`, `main`, `reserve`) |
| `01_annotator_B` | Chỉ người B | Đã hoàn tất toàn bộ 31 batch (`calibration`, `pilot`, `main`, `reserve`) |
| `02_adjudicator` | Người thứ ba sau khi A/B nộp | Đã hoàn tất phân xử (`adjudication_all.csv`, 20.337 quyết định field) |
| `03_rationale_audit` | Người audit sau gold + teacher generation | Đã hoàn tất đợt 1 (`421` mẫu) & đợt 2 phân tầng (`300` mẫu) |
| `04_error_analysis` | Người phân tích sau evaluation | Đã hoàn tất phân tích 400 mẫu lỗi (`error_analysis.csv`) |
| `05_qualitative_review` | Tác giả/người kiểm tra ví dụ | Đã hoàn tất 10 ca định tính (`cases.csv`) |
| `06_independent_audit` | Chuyên gia độc lập `S01/S02/S03` | Đã hoàn tất kiểm định mù nhãn cũ 600 mẫu + bảng ví dụ đối chiếu |
| `deliveries` | Lưu trữ gói phát hành gốc | Hai file zip phiếu trắng kiểm chứng trước khi làm (`11/11/2026`) |
| `COORDINATOR_ONLY` | Chỉ điều phối viên | Key nguồn, chứng từ nhân sự/giao-trả batch, manifest ID/batch; **không đưa cho A/B** |
| `tools` | Điều phối viên | Kiểm tra file trả, tạo bất đồng, freeze và tạo task sau này |

## Người label điền thế nào?

Giữ nguyên `example_id`, `batch_id`, `rubric_version`, `text`, `text_sha256`. Chỉ điền các cột từ `implicit` trở đi. Dùng mã trong `CODEBOOK.md`, không dùng `0,0`/`1,0`, không nhập thêm lớp mới.

- Nếu quyết định được từ chính văn bản: `decision=label`; điền đủ 8 trường nhãn và `requires_context=no`.
- Nếu thực sự cần post/ảnh/luồng hội thoại chưa được cung cấp: `decision=uncertain`, `requires_context=yes`, ghi trường chưa chắc và lý do trong `notes`.
- Nếu không thể tiếp tục vì nội dung/quyền riêng tư/ngôn ngữ hoặc không muốn xem: `decision=skip`, nêu lý do ngắn; có thể bỏ qua nội dung khó chịu mà không cần giải trình chi tiết.
- Sarcasm hoặc mocking bằng 1: viết `human_rationale` tiếng Việt 1–2 câu và `cue_texts` là những cụm/tín hiệu thực có trong câu. Không bịa hoàn cảnh bên ngoài.
- Điền mã người thật do điều phối viên cấp, như `A01`; thời gian nộp dạng `2026-12-02T14:30:00+07:00`. Không điền tên/số điện thoại cá nhân vào phiếu.

**Ghi chú về rationale trùng nhau:** ở 53 dòng sarcasm, `human_rationale` của A và B giống nhau nguyên văn. Ở các dòng này, mỗi người gán nhãn độc lập, sau đó A và B thống nhất một câu rationale chung.

Nhãn `other` của emotion là một lớp thực, **không phải** thiếu dữ liệu. Ô chưa điền/không chắc không được đổi thành 0 hoặc neutral. 

CSV là UTF-8 có BOM để Excel đọc tiếng Việt. Giữ file dưới dạng CSV UTF-8 khi lưu. Một số câu có dấu `'` bảo vệ ở đầu nếu nguyên văn bắt đầu bằng ký tự mà Excel có thể hiểu là công thức; giữ nguyên cột text, không sửa để “đẹp” hơn.

## Lệnh cho điều phối viên

Chạy tại `D:\final_paper`; cần Python và dependencies của bộ chuẩn bị dữ liệu.

```powershell
python annonator/tools/annotation_workflow.py validate annonator/01_annotator_A/pilot_001.csv --allow-incomplete
# Khi A/B đã nộp đủ batch:
python annonator/tools/annotation_workflow.py adjudicate --a returned/A/pilot_001.csv --b returned/B/pilot_001.csv --output returned/adjudication/pilot_001
```

`--allow-incomplete` chỉ kiểm file đang làm, không biến phiếu trống thành nhãn hợp lệ. Bỏ cờ đó khi nghiệm thu file trả. Công cụ từ chối thiếu ID, đổi text/hash, sai mã nhãn, nhầm rubric, cùng một người A/B và thiếu lý do/phân xử.

Sau khi hoàn thành rà PII toàn bộ, có thể phát lại phiếu bằng:

```powershell
python codex/scripts/build_annotation_packets.py --privacy-reviewed returned/privacy_review_all.csv --output annonator_reviewed
```

Lệnh này giữ nguyên dữ liệu gốc, viết bản candidate đã rà và bộ phiếu mới; không ghi đè phiếu đã có câu trả lời. Nếu reviewer chọn `remove`, xem hướng dẫn thay mẫu dự phòng trước khi phát lại. 

Sau khi đủ cả 26 batch pilot/main, người phân xử điền từng `disagreements.csv` đã tạo; bỏ calibration khỏi gold chính. Hợp nhất rồi freeze bằng các lệnh sau (nếu dùng bộ phiếu gốc thì thay `annonator_reviewed` bằng đúng thư mục version có privacy đã hoàn thành):

```powershell
python annonator/tools/annotation_workflow.py merge-adjudication --input-dir returned/adjudication --output returned/adjudication_all.csv
python annonator/tools/annotation_workflow.py --base annonator_reviewed freeze --a-dir returned/A --b-dir returned/B --adjudication returned/adjudication_all.csv --output data/final/v1
```

Freeze lưu bản trả A/B/phân xử/privacy nguyên byte và hash, gold split và auxiliary snapshot đã bỏ các candidate tương ứng. Nếu có edit/replacement, chạy lại audit chéo nguồn/near trên view cuối trước training; freeze manifest chưa thay thế bước đó. Gold test không được mở để chọn model trong giai đoạn tiếp theo.

## Bảo quản và điều kiện nguồn

Đây là gói nghiên cứu riêng. ViGoEmotions có điều khoản **không tái phân phối** trong nội dung card/README; tag MIT không thay thế đoạn điều khoản đó. Giữ việc label trong nhóm nghiên cứu được kiểm soát, không đăng CSV lên GitHub/public Drive/nền tảng labeling công khai. Các nguồn còn lại có terms riêng, xem `../data/THIRD_PARTY_NOTICES.md`. Rà PII máy không bảo đảm đã xóa mọi tên người/địa chỉ; bước người rà vẫn cần thực hiện.

Ngân sách “một tuần” trong `../codex/resolve.md` áp dụng **chạy thí nghiệm sau khi có gold**, không phải lời hứa hai người sẽ label xong 12.622 mẫu trong một tuần.
