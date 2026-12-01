# ViPragSent: báo cáo dữ liệu, gán nhãn và kế hoạch triển khai

Ngày kiểm tra: **01/12/2026**. Thư mục được kiểm tra: `D:\final_paper\08_vipragsent_emnlp`.

## 1. Kết luận để quyết định trước

**Gói hiện tại là bản thảo và artifact mô phỏng; chưa có đủ dữ liệu, nhãn người thật và code để thực hiện các thí nghiệm được mô tả.** Có thể dùng làm thiết kế nghiên cứu ban đầu, nhưng các điểm F1, agreement, thời gian GPU và chi phí đang có chưa phải bằng chứng thực nghiệm.

Công việc lớn nhất là xây dựng corpus dụng học tiếng Việt và quy trình gán nhãn, sau đó mới triển khai huấn luyện đa nhiệm và kiểm chứng giả thuyết. Với **một GPU có 24 GB VRAM**, có thể triển khai PhoBERT, XLM-R-large và thử 7B bằng QLoRA; cần đo thực tế trước khi khóa batch và lịch chạy.

Ước lượng lập kế hoạch của báo cáo này:

| Mốc hoàn thành | Thời gian dự kiến từ hiện trạng | Điều kiện chính |
|---|---|---|
| Pilot có nhãn người thật và so sánh mô hình đầu tiên | **3–5 tuần** | Khoảng 2.000 mẫu, 2 người gán nhãn + người phân xử, 1 kỹ sư nghiên cứu |
| Bản lõi có thể đánh giá hướng nghiên cứu | **6–10 tuần** | Thu hẹp số backbone/thí nghiệm; không tương đương toàn bộ bài hiện nay |
| Toàn bộ dự án ở mức tương đương phạm vi bài | **10–16 tuần, nên dự trù 3–4 tháng** | 2 người gán nhãn khoảng 30 giờ/người/tuần, dữ liệu được tiếp cận sớm; kỹ thuật và gán nhãn chạy chồng lịch |
| Nhân sự gán nhãn bán thời gian hoặc mẫu cần 2–3 phút/lượt | **4–7 tháng hoặc lâu hơn** | Nguồn dữ liệu, giấy phép và lịch người phân xử có thể kéo dài thêm |

Đây là **ước lượng**, không phải benchmark đã đo hoặc bảo đảm về mức tăng F1. Chi tiết giờ GPU và phép tính ở mục 11. Tên **“A6000 Blackwell 24GB” cần xác nhận lại**; xem mục 7.1.

## 2. Phạm vi và bằng chứng đã kiểm tra

### Material Passport

| Trường | Giá trị |
|---|---|
| Nhiệm vụ | Đọc toàn văn, kiểm tra artifact và lập kế hoạch triển khai/dataset |
| Tài liệu chính | `main.pdf`, **14/14 trang**, gồm References và Appendix A–B |
| Nhận diện bản PDF | SHA256 `852b3a3803f1fe4768bd7ecacb9b6a8903392328a057c6a7d2060c627061e0ef` |
| Kiểm tra kèm theo | `main.tex`, các section/phụ lục liên quan, `configs/`, `data/`, `results/`, `scripts/make_artifacts.py`, `PLAN.md`, `PLAN-VI.md` |
| Trạng thái xác minh | Đã đọc PDF, xem bản render, kiểm tra nguồn tạo số liệu và tính nhất quán; **chưa chạy huấn luyện/tái lập thực nghiệm** |
| Dữ liệu bên ngoài | Tra nguồn công khai để xác minh đường lấy dữ liệu, tiền xử lý và cấu hình phần mềm/GPU; chưa tải corpus để đếm hoặc xác thực quyền sử dụng |

Các kết luận trong báo cáo chỉ áp dụng cho gói ở đường dẫn trên. Không suy ra rằng một checkout ViPragSent khác cũng chưa có dữ liệu. `PLAN.md` và `PLAN-VI.md` là tài liệu tham khảo trong gói, không phải bằng chứng rằng công việc đã hoàn tất. Chúng dẫn tới `notes/source_note.md`, `notes/completion_note.md`, `notes/visual_plan.md`, nhưng **ba file này không có trong gói hiện tại**.

### Bằng chứng về hiện trạng

| Kiểm tra trực tiếp | Kết quả và hệ quả |
|---|---|
| `scripts/make_artifacts.py:1–5` | Docstring nói rõ số được sinh bởi simulator seed cố định |
| Cùng script, dòng 97, 107, 132 | `BASE_PHEN`, `SYS_DELTA`, `sample_score()` tạo điểm bằng hằng số và lấy mẫu Gaussian; không tính F1 từ dự đoán |
| Cùng script, dòng 242, 257, 296 | Ma trận nhầm lẫn, reliability và chi phí được dựng sẵn/mô phỏng |
| Cùng script, dòng 328, 353 | Manifest và hai ví dụ định tính được viết trực tiếp từ đối tượng trong code |
| `data/` | Chỉ thấy manifest/schema/README và 2 ví dụ định tính; chưa có corpus train/dev/test hoặc phiếu nhãn người thật |
| `data/audit/` | Thư mục có nhưng rỗng tại thời điểm kiểm tra |
| `configs/models.yaml`, `datasets.yaml`, `training.yaml` | Backbone `TBD`, dataset `pending_manifest`, GPU-hours `pending`; seeds `[1, 2, 3]` |
| Code thực nghiệm | Chưa có `scripts/train.py`, `scripts/eval.py`, requirements/lockfile trong gói |
| `results/` | Có JSON, nhưng JSON tổng hợp không thay thế logits, prediction từng mẫu, checkpoint và log huấn luyện |

Không chạy `make_artifacts.py` trong lần kiểm tra này vì nó có tác dụng ghi đè manifest, kết quả và hình. Chưa có bằng chứng trong gói để xác nhận các tuyên bố thu thập năm 2025, trả công, consent, ethics review, agreement hoặc API spend đã thực sự diễn ra.

## 3. Bài này thực chất cần làm gì?

Mục tiêu là phát hiện **6 hiện tượng dụng học**, đồng thời giữ được khả năng nhận biết polarity và emotion:

1. Implicit sentiment: có thái độ/cảm xúc được suy ra nhưng không thể hiện bằng từ cảm xúc trực tiếp.
2. Sarcasm: theo rubric hiện tại của bài, polarity bề mặt đối nghịch với polarity người nói muốn thể hiện.
3. Irony: sự bất tương xứng giữa kỳ vọng và thực tế, có thể không đảo polarity.
4. Idiom/figurative: thành ngữ hoặc cách diễn đạt phi nghĩa đen.
5. Code-switching: trộn tiếng Anh theo tiêu chí được chốt trong rubric.
6. Mocking: chế giễu người, nhóm hoặc hành vi; có thể cùng xuất hiện với sarcasm.

Mỗi bình luận có thể mang nhiều cờ đồng thời. Đây là **multi-label**, không phải bài toán chọn 1 trong 6 hiện tượng. Polarity có 3 lớp `negative/neutral/positive`; emotion dùng 7 lớp tương thích UIT-VSMEC. Phụ lục B gọi là 9 trường: **6 cờ + polarity + emotion + rationale**, trong đó rationale là văn bản, không phải lớp nhãn thứ 9.

Phương pháp đề xuất trong PDF, trang 3–4 và 13:

- Encoder PhoBERT hoặc XLM-R; 7B Vistral/Sailor là biến thể cần thử riêng.
- 6 đầu binary, 1 đầu polarity, 1 đầu emotion: **8 đầu phân loại**; thêm 1 decoder rationale khi huấn luyện.
- Decoder rationale 2 lớp, hidden 128, 4 attention heads, dropout 0,1; loss rationale có trọng số β=0,3.
- Loss các nhiệm vụ phân loại có uncertainty weighting; rationale được sinh từ mô hình giáo viên sau khi có gold train.
- Khi suy luận mặc định, bỏ decoder rationale; chỉ trả nhãn/xác suất.

Cần kiểm chứng bằng dữ liệu thật bốn câu hỏi của bài: hiệu quả pragmatic và retention; đóng góp từng auxiliary; khả năng học với ít nhãn sarcasm; calibration và cấu trúc lỗi. **Không dùng các mức tăng đang có làm tiêu chuẩn bắt buộc mô hình phải đạt.**

## 4. Dataset cần những gì và lấy từ đâu?

### 4.1. Bốn nhóm dữ liệu cốt lõi

| Nhóm | Vai trò | Đường lấy và trạng thái xác minh | Việc cần làm |
|---|---|---|---|
| **UIT-VSFC** | Polarity 3 lớp; có thể gán bổ sung pragmatic | [Trang chính thức UIT NLP](https://sites.google.com/uit.edu.vn/uit-nlp/datasets), mục UIT-VSFC, có link tải của tác giả; [folder nguồn](https://drive.google.com/drive/folders/1xclbjHHK58zk2X6iqbvMPS2rcy9y9E0X) | Lấy bản gốc, đọc terms, giữ ID/split/nhãn gốc, xác nhận số dòng sau dedup; số bài ghi 11.426/1.583/3.166 chưa được kiểm bằng tải dữ liệu trong lần này |
| **UIT-VSMEC** | Emotion, không phải benchmark polarity 3 lớp | [Trang chính thức UIT NLP](https://sites.google.com/uit.edu.vn/uit-nlp/datasets), mục UIT-VSMEC; [folder nguồn](https://drive.google.com/drive/folders/1HooABJyrddVGzll7fgkJ6VzkG_XuWfRu) | Tác giả mô tả 6.927 câu; kiểm tra nhãn `other` và đúng bản 7 lớp. Bài ghi 5.548/686/693; cần kiểm lại file thực và mapping |
| **AIVIVN 2019** | Auxiliary/evaluation polarity | Trang cuộc thi `https://www.aivivn.com/contests/1` không truy xuất được lúc kiểm tra; [code đội dự thi](https://github.com/petrpan26/Aivivn_1) là nguồn kỹ thuật trực tiếp còn truy cập được | **Chưa xác minh được gói dữ liệu chính thức và gold test.** Chốt dataset/version, terms, nhãn và split trước khi triển khai |
| **ViPragSent mới** | Corpus chính cho 6 hiện tượng + polarity + emotion | Chưa có file corpus trong gói; phải thu thập hoặc tiếp nhận dữ liệu có provenance và quyền dùng | Xây pool ứng viên, lọc PII, dedup, gán nhãn kép, phân xử, chia nhóm, đóng băng release |

Trang nguồn UIT cung cấp link download; vì thế không nên mặc định rằng mọi bộ đều bắt buộc xin qua email mới tải được như kế hoạch cũ nói. Tuy nhiên, **tải được không chứng minh quyền tái phân phối**. Lưu terms đi kèm bản tải; hỏi chủ dữ liệu khi quyền gán nhãn bổ sung/công bố derived labels chưa rõ. Không áp CC-BY-NC-4.0 chung cho toàn bộ phần văn bản tái sử dụng khi chưa có quyền.

**Vấn đề AIVIVN cần sửa ở cấp thiết kế:** code của đội dự thi dùng [đầu sigmoid 1 chiều và binary cross-entropy](https://github.com/petrpan26/Aivivn_1/blob/master/scripts/cnn.py), còn [hàm đọc dữ liệu](https://github.com/petrpan26/Aivivn_1/blob/master/scripts/util.py) phân biệt train có label với test không có label. Điều này không phù hợp với việc bản thảo tự mô tả AIVIVN là 3 lớp và có thể tính macro-F1 trên test ngay. Không tự tạo lớp neutral, không dùng submission/pseudo-label làm gold. Nếu không có gold test chính thức, chọn một holdout nội bộ từ phần có nhãn, công bố ID/quy tắc chia và đổi mô tả bài. Không cộng thêm dev 1.788 vào train 16.087 mà không chỉ rõ nó được tách từ đâu.

### 4.2. Corpus mới: số lượng và nguồn phải chốt lại

PDF trang 4–5 ghi **12.622 mẫu = 8.412 train + 2.104 dev + 2.106 test**, gồm 3.209 mẫu tái sử dụng và 9.413 mẫu mới. Abstract/conclusion lại viết “8.4k comments”; hợp lý nhất là viết rõ 8.412 là train, nhưng đó vẫn là quyết định cần thống nhất với dữ liệu thật.

Nguồn mới theo thiết kế: Facebook/TikTok/YouTube; chọn bình luận tiếng Việt về tin tức, giải trí, đời sống, có cả mẫu thường và mẫu pragmatic. Cần các trường `platform`, `post/thread_id`, `comment_id`, `comment_timestamp`, `collected_at`, chủ đề, phương thức tiếp cận và điều kiện sử dụng. Không tự đặt platform của UIT-VSFC thành Facebook: đây là phản hồi sinh viên, cần một miền nguồn riêng.

Tỷ lệ 46%/31%/23% trong PDF chưa nói rõ tính trên corpus mới hay toàn bộ corpus. Nếu **chỉ áp dụng lên 9.413 mẫu mới**, một phân bổ làm tròn minh họa là 4.330 Facebook / 2.918 TikTok / 2.165 YouTube. Đây là gợi ý phân bổ, không phải thống kê đã thu thập. Cần thu pool lớn hơn mục tiêu, khoảng 15k–20k ứng viên hoặc hơn tùy tỷ lệ bị loại; pilot sẽ xác định tỷ lệ giữ lại.

Tháng 1–11/2025 trong PDF là tuyên bố chưa có log chứng minh. Nếu bây giờ mới làm, phải phân biệt **ngày nội dung được đăng** với **ngày thực tế thu thập**. Dùng archive có provenance hoặc sửa khoảng thời gian trong bài theo hoạt động thật.

Ưu tiên API/export/nguồn do đối tác cung cấp theo quyền truy cập của họ. Với YouTube, có thể đánh giá đường [YouTube Data API commentThreads.list](https://developers.google.com/youtube/v3/docs/commentThreads/list); cần xử lý pagination và replies riêng nếu lấy cả luồng. Facebook/TikTok cần chốt đường truy cập được cấp, không hứa trước rằng API sẽ trả mọi bình luận công khai.

### 4.3. Những tài nguyên phụ trợ không thay thế gold pragmatic

- [VnCoreNLP](https://github.com/vncorenlp/VnCoreNLP): word segmentation, đặc biệt cho nhánh PhoBERT.
- [ViSoLex của tác giả](https://github.com/HaDung2002/visolex): chuẩn hóa từ mạng xã hội; cần khóa phiên bản/quy tắc. Không cần mặc định huấn luyện lại cả normalizer để làm bài này.
- ViHSD/ViHOS: có thể hỗ trợ kiểm tra nội dung độc hại, nhưng không tự coi chúng là danh sách từ khóa hoàn chỉnh hoặc gold sarcasm/mocking. Cần đánh giá việc lọc có làm mất mẫu mocking quan trọng không.
- `configs/datasets.yaml` đang đề cập ViISA-style, ViGoEmotions, ViSoBERT-era benchmarks, khác với corpus mô tả trong PDF. Chỉ thêm các nguồn đó nếu có mục tiêu auxiliary rõ, mapping nhãn và kiểm tra overlap; không tự động đưa vào scope.

### 4.4. Split sạch và chống leakage

**Mâu thuẫn phải giải quyết:** nếu cả 3.209 mẫu lấy từ test UIT-VSFC/VSMEC đều phải giữ vai trò test, chúng không thể cùng nằm trong test ViPragSent chỉ có 2.106 mẫu. Đây là mâu thuẫn số lượng/thiết kế, chưa phải bằng chứng đã có leakage vì chưa có corpus thật để kiểm.

Đề xuất dễ kiểm chứng nhất:

1. Dùng **corpus mới** cho main pragmatic benchmark; giữ test công khai làm evaluation-only riêng.
2. Nếu cần giữ tổng 12.622 và có mẫu public trong benchmark chính, ưu tiên lấy public **train** cho train; các public test được gán lại chỉ thuộc bộ external evaluation, không trở thành auxiliary train hoặc nguồn rationale train.
3. Nếu vẫn muốn gộp 3.209 public test vào corpus chính, phải thay đổi dung lượng/sơ đồ split và mô tả bảng 1; không ép giữ các số cũ.

Chốt split theo `post/thread` và cụm duplicate/near-duplicate; khi có author ID được phép giữ riêng, cân nhắc nhóm theo tác giả. Chỉ hash nguyên văn chưa đủ chống các bản copy khác một vài ký tự. Kiểm tra overlap **giữa tất cả nguồn và tất cả nhiệm vụ**, kể cả normalizer, rationale, few-shot demonstrations và public evaluation. Lưu `duplicate_cluster_id`, `group_id`, báo cáo giao ID/hash và kiểm tra near-duplicate giữa các split.

Việc giữ mocking ≥5% trong test trong khi bài nói prevalence corpus 4% tạo một test được làm giàu. Có thể làm, nhưng phải ghi cách lấy mẫu và báo cáo thêm natural-distribution test hoặc trọng số phù hợp; không gọi mọi metric của test đó là hiệu năng theo tỷ lệ tự nhiên.

## 5. Chuẩn hóa dữ liệu và schema đích

### 5.1. Pipeline chuẩn hóa cần triển khai

| Bước | Quy tắc đề xuất | Output/kiểm tra |
|---|---|---|
| Tiếp nhận | Giữ bản raw bất biến, source/version/terms/download time/checksum | `data/raw/` và source manifest; không sửa nhãn gốc |
| Mã hóa | UTF-8, Unicode NFC; chuẩn hóa newline/space, xử lý HTML artifacts có log | Đếm dòng rỗng, ký tự lỗi; giữ map raw → processed |
| Dữ liệu cá nhân | Ẩn handles/tên/URL nhận dạng; rà phone/email/address theo chính sách đã chốt | Văn bản an toàn cho label, log số bị ẩn/loại; ID gốc và bảng nối để riêng |
| Giữ tín hiệu dụng học | Giữ emoji, `=))`, `:))`, dấu lặp, viết hoa, phủ định, slang và English tokens | Không xóa dấu tiếng Việt, không dịch tiếng Anh sang Việt, không xóa mọi dấu câu |
| Dedup/nhóm | Exact + near-duplicate; gom thread/post và kiểm tra chéo nguồn | Cluster/group ID, thống kê bị loại; bảo toàn provenance của bản giữ |
| Lexical normalization | Tạo thêm view ViSoLex nếu phù hợp; giữ nguyên view chưa normalization | `text_original_safe`, `text_normalized`, version; audit xem có xóa cue/đổi code-switch không |
| Tokenization | PhoBERT dùng văn bản đã word-segment; XLM-R/7B theo tokenizer của chính checkpoint | Cache theo dataset hash + tokenizer revision + preprocessing version |
| Label mapping | Mapping tường minh theo tài liệu từng nguồn; nhãn thiếu dùng null + mask | Không đổi unknown/missing thành 0, neutral hoặc other |
| Split/export | Split nhóm đã khóa; export train/dev/test và manifests có checksum | Thống kê theo platform, từng nhãn, tổ hợp nhãn, độ dài và tỷ lệ truncate |

[Tài liệu PhoBERT của VinAI](https://github.com/VinAIResearch/PhoBERT) yêu cầu lưu ý bước word segmentation. Không áp một pipeline xóa slang/emoji của sentiment thông thường lên mọi model vì bài này cần chính những tín hiệu đó. Annotator xem cùng một view văn bản có cue được giữ lại; thí nghiệm raw-vs-normalized là so sánh có kiểm soát riêng.

`max_length=128` trong bài cần đo tỷ lệ truncation thật. Nếu comment hoặc context dài hơn, quyết định truncate hoặc tăng length trên dev, rồi áp nhất quán. Chính sách thêm context phải thống nhất: nếu người gán nhãn cần post/parent comment để hiểu nhưng model chỉ nhận câu đơn, lưu `requires_context`; quyết định đưa context cho mọi model hoặc tách các mẫu không thể đánh giá chỉ bằng text.

### 5.2. Schema record tối thiểu cần tạo

Đây là **schema đề xuất**, chưa phải record dữ liệu thật:

```json
{
  "example_id": "vps_000001",
  "source_dataset": "fresh_social",
  "source_record_id": "private_reference",
  "original_split": null,
  "platform": "youtube",
  "domain": "entertainment",
  "group_id": "thread_group_001",
  "duplicate_cluster_id": "dup_001",
  "text_original_safe": "<văn bản đã khử thông tin nhận dạng>",
  "text_normalized": null,
  "context_safe": null,
  "requires_context": false,
  "language_variety": "code_mix",
  "split": "unassigned",
  "labels": {
    "implicit": null, "sarcasm": null, "irony": null,
    "idiom": null, "code_switch": null, "mocking": null,
    "polarity_intended": null, "emotion": null
  },
  "original_labels": {},
  "annotation_status": "pending",
  "rubric_version": "v1-draft",
  "license_id": "pending",
  "preprocessing_version": "v1-draft"
}
```

Các metadata nhạy cảm và URL nhận dạng nằm ở kho riêng, không cần xuất cho annotator. Bản manifest thực cần thêm đường file, source URL, thời điểm truy cập, license/terms bằng chứng, SHA256, số mẫu, lịch sử lọc và version split. `data/manifest/schema.jsonl` hiện chỉ là một dòng mô tả trường, chưa phải manifest thực hoặc validator.

Với dữ liệu auxiliary chỉ có polarity hoặc emotion, dùng loss mask cho các trường chưa gán. Với corpus chính, mục tiêu là có đủ 6 cờ + intended polarity + emotion sau phân xử. Emotion `other` là một lớp nội dung hợp lệ, khác với không biết/không có nhãn.

## 6. Gán nhãn: ai làm gì, cần file nào?

**Hiện chưa có file dữ liệu đủ điều kiện gửi người gán nhãn ngay.** `data/generated/qualitative.jsonl` chỉ có hai ví dụ do script dựng, không phải batch annotation. `data/generated_or_annotations/schema.jsonl` chỉ là schema chung; cần tạo bộ giao việc dưới đây sau khi có pool thật. Những đường dẫn bên dưới là **đề xuất cần tạo**, không phải file đã tồn tại hoặc đã được điền.

### 6.1. Bộ file giao cho người

| File cần tạo | Người nhận | Nội dung và việc người đó thực hiện |
|---|---|---|
| `annotation/README_VI.md` | Tất cả người tham gia | Hướng dẫn nộp, mã batch, xử lý thiếu context/skip, thời hạn và cách hỏi rubric |
| `annotation/rubric_v1.md` | Hai annotator + adjudicator | Định nghĩa nhãn, boundary cases, ví dụ dương/âm, cây quyết định; bài nói có 4 trang/36 ví dụ nhưng bản đầy đủ chưa có |
| `annotation/pilot/annotator_A.csv` | Annotator A | Khoảng 200–300 mẫu calibration ban đầu, rồi pilot mở rộng đến khoảng 2.000; điền nhãn độc lập |
| `annotation/pilot/annotator_B.csv` | Annotator B | Cùng ID/nội dung với A, thứ tự xáo trộn độc lập; không thấy câu trả lời của A |
| `annotation/batches/batch_001_A.csv`, `batch_001_B.csv`, ... | A và B riêng biệt | 300–500 mẫu/batch; mỗi mẫu chính phải có 2 lượt nhãn độc lập |
| `annotation/adjudication/batch_001_disagreements.csv`, ... | Người phân xử | Hai bộ nhãn sau khi khóa; quyết định từng trường bất đồng, ghi lý do và trường hợp vẫn chưa đủ context |
| `annotation/qa/repeat_checks.csv` | Điều phối viên | Danh sách mẫu lặp kiểm tra độ ổn định, kiểm tra file, thời lượng và lỗi nhập; không công khai đáp án cho annotator |
| `annotation/rationale_audit/train_sample.csv` | Người audit rationale | Text, gold đã khóa, rationale sinh bởi teacher; điền faithfulness, cue support, hallucination và accept/reject/rewrite |
| `annotation/error_analysis/test_errors.csv` | Người phân tích lỗi | Khoảng 400 mẫu lỗi sau evaluation; ghi loại lỗi, model nào sai, bằng chứng; không dùng để điều chỉnh model rồi tiếp tục coi test là sạch |
| `annotation/qualitative/candidates.csv` | Tác giả/người kiểm tra | Xác minh các ví dụ test thật, gold, output model, giải thích/gloss và điều kiện công bố |
| `annotation/decisions/rubric_changes.csv` | Điều phối viên + người chịu trách nhiệm khoa học | Ghi thay đổi rubric/version, phạm vi phải gán lại và lý do quyết định |

Consent, thông tin thanh toán, danh tính annotator và mapping ID cần lưu ở hồ sơ riêng của điều phối viên. Không đưa chúng vào dataset phát hành. Có thể dùng giao diện label thay CSV, nhưng phải export ra cùng schema, lưu history và quyền xem tương đương.

### 6.2. Cột cần có trong phiếu A/B

```text
example_id, batch_id, rubric_version, text_original_safe, context_safe,
implicit, sarcasm, irony, idiom, code_switch, mocking,
polarity_intended, emotion, surface_polarity,
requires_context, uncertain_fields, skip_reason,
human_rationale, cue_spans, annotator_id, submitted_at
```

`surface_polarity` và `cue_spans` là metadata bổ sung được đề xuất để kiểm tra quyết định đảo polarity/giải thích, chưa phải yêu cầu đã có trong mọi record của bài. Cần chốt có thu hay không vì chúng tăng thời gian label. `human_rationale` ưu tiên khi sarcasm/mocking hoặc khi có bất định; không yêu cầu người viết rationale dài cho mọi mẫu nếu ngân sách không cho phép.

Cờ pragmatic nhận `0/1`; trạng thái chưa quyết định để trống/null theo hướng dẫn. Polarity và emotion có danh sách giá trị cố định. `uncertain`/`skip` là trạng thái quy trình, không được tự chuyển thành nhãn âm. Annotator không thấy nhãn cũ, model prediction, rationale teacher hoặc nhãn của người khác trong lượt đầu; các metadata nguồn không cần thiết nên ẩn để giảm định kiến.

### 6.3. Những ranh giới rubric phải có ví dụ

| Ranh giới | Cách cần chốt và kiểm tra |
|---|---|
| Implicit vs sarcasm | Một câu có lời khen rõ nhưng mang ý chê có mặc định implicit hay không? Hai nhãn không nên bị suy ra tự động từ nhau |
| Sarcasm vs irony | Rubric Appendix B định nghĩa irony rộng hơn polarity flip, nhưng flowchart lại gắn cả hai với flip; sửa thành định nghĩa nhất quán |
| Mocking | Phải xác định đối tượng/hành vi bị chế giễu; lời đùa thân mật hoặc tự trào xử lý thế nào? |
| Idiom vs figurative | Một cờ gộp hay hai tiểu loại lưu metadata; ví dụ thành ngữ dùng nghĩa đen là negative case |
| Code-switching | Chốt từ vay mượn, tên riêng, chữ viết tắt, `GG`, `OK`, `Internet`, `vibe`; token tiếng Anh không đồng nghĩa mọi trường hợp đều là code-switch |
| Emotion vs polarity | Không suy polarity từ tên emotion; nếu nhiều emotion, chốt dominant label hoặc đổi task và viết lại bài |
| Context/emoji | `=))` là cue, không phải quy tắc đủ để tự gán sarcasm; thiếu ngữ cảnh được phép abstain |

### 6.4. Quy trình gán nhãn và nghiệm thu

1. Điều phối viên kiểm tra nguồn/PII/dedup, tạo rubric v1 và 36 ví dụ minh họa thật hoặc ví dụ huấn luyện ghi rõ xuất xứ.
2. Hai người làm độc lập 200–300 mẫu calibration. Tính agreement **trước phân xử**, xem confusion theo từng nhãn; họp chỉnh rubric rồi gán lại phần bị ảnh hưởng.
3. Mở rộng pilot đến khoảng 2.000 mẫu để đo prevalence, tốc độ, tỷ lệ skip và bất đồng. Có thể ưu tiên phân tích sarcasm/implicit, nhưng nếu muốn dùng pilot vào corpus 6 nhãn thì nên gán đủ bộ ngay từ đầu.
4. Chạy batch 300–500 mẫu; A/B khóa file trước khi phân xử. Tính Krippendorff α từng trường, support/positive rate và uncertainty; dùng cùng tập ID và cùng quy tắc missing.
5. Phân xử mọi bất đồng nhãn bắt buộc. Giữ nguyên A/B, quyết định cuối, lý do và rubric version; không ghi đè phiếu gốc. Mẫu không đủ thông tin có thể loại hoặc chuyển bucket riêng.
6. PDF đề xuất gán lại batch có α<0,55. Đây có thể là ngưỡng cảnh báo quy trình, **không phải cơ chế ép agreement đạt 0,71**. Chốt tiêu chí trước; nhãn hiếm phải xem support và bảng đồng thuận, không chỉ một hệ số.
7. Freeze gold, kiểm tra không có unresolved ở tập phát hành bắt buộc; lưu manifest/hash, split và bảng provenance. Nếu chỉnh gold sau freeze phải tăng version và có changelog.
8. Chỉ sau đó sinh rationale train; audit mẫu và lưu reject decisions. Chạy model trên split cố định.

Không gán nhãn bằng LLM rồi gọi đó là hai lượt người độc lập. Nếu dùng model để hỗ trợ tìm ứng viên, ghi `candidate_selection=model_assisted`; gold vẫn do người quyết định theo protocol đã công bố.

### 6.5. Khối lượng người thật cần dự trù

Với phương án 12.622 mẫu: **25.244 lượt gán nhãn** từ hai annotator. Nếu mỗi lượt mất 60–90 giây, riêng lượt đầu là khoảng **421–631 giờ-người**. Nếu mỗi lượt cần 2–3 phút, con số tăng thành **841–1.262 giờ-người**.

Dùng 14% bất đồng trong bài chỉ để minh họa kế hoạch: khoảng 1.767 mẫu phân xử. Mỗi mẫu 2–4 phút tương ứng 59–118 giờ người phân xử. Tỷ lệ thực phải lấy từ pilot. Với 8.412 train, audit rationale 5% là **421 mẫu**, mất khoảng 7–14 giờ nếu 1–2 phút/mẫu. Thêm calibration/training/QA khoảng 30–60 giờ-người, tổng kịch bản nhanh khoảng **517–823 giờ-người**, chưa tính phân tích lỗi và các lần label lại lớn.

Với mức $15/giờ mà bài tự nêu, kịch bản nhanh tương ứng khoảng **$7.800–12.400** cho các hạng mục trên; đây là phép tính theo giả định tốc độ, chưa phải báo giá hay quyết định mức trả. Con số $1.860 trong PDF chỉ tương đương 124 giờ-người, tức dưới 18 giây cho mỗi lượt trong 25.244 lượt **trước khi tính phân xử/QA**, nên chưa phải dự toán đáng tin cho schema này. Cần đo pilot và lập ngân sách lại.

### 6.6. Rationale: dữ liệu sinh thêm sau gold

Rationale teacher chỉ sinh cho **train**. Lưu `example_id`, teacher model/version, prompt/template hash, decoding parameters, input/output token usage, thời điểm, kết quả review và nội dung cuối. Không gửi thông tin định danh chưa xử lý cho API. Lựa chọn dịch vụ/mô hình và quyền gửi dữ liệu cần người phụ trách chốt trước khi triển khai.

Audit 5% chỉ cho phép ước lượng lỗi trên sample. Nếu 8,7% rationale trong sample bị reject, không được tuyên bố đã tìm và loại 8,7% của toàn bộ 8.412 mẫu nếu chưa review/kiểm soát phần còn lại. Cần chốt: chỉ bỏ mẫu audit bị lỗi; mở rộng review các nhóm lỗi; hay kiểm toàn bộ. Báo cáo rõ denominator và quy tắc giữ/drop.

Prompt rationale hiện yêu cầu **không xuất nhãn**, nhưng CoT-only lại cần parse nhãn từ rationale. Phải thiết kế output có cấu trúc hoặc chế độ generation riêng trước khi chạy thí nghiệm đó. Prompt 8-shot cũng chưa liệt kê đủ 8 demonstration ID và mẫu JSON output; đóng băng demonstrations từ train, không chọn bằng kết quả test.

## 7. Setup kỹ thuật cho một GPU 24 GB

### 7.1. Xác nhận cấu hình GPU

Theo [thông số NVIDIA RTX A6000](https://www.nvidia.com/en-in/products/workstations/rtx-a6000/), RTX A6000 dùng **Ampere, 48 GB**. [RTX PRO 4000 Blackwell](https://www.nvidia.com/en-gb/products/workstations/professional-desktop-gpus/rtx-pro-4000/) có **24 GB**. Vì vậy tên người dùng cung cấp đang ghép các đặc điểm khác nhau; cũng có thể môi trường chỉ cấp một phần VRAM. Báo cáo tạm lập lịch theo **1 GPU sử dụng được 24 GB**, chưa biết thông lượng/giới hạn điện/chia sẻ.

Khi setup máy chạy, ghi output:

```bash
nvidia-smi --query-gpu=name,memory.total,driver_version,power.limit --format=csv
```

Không dùng TOPS quảng cáo hoặc tỷ lệ VRAM để suy ra trực tiếp tốc độ fine-tune. Không quy đổi 470 A100-hours trong bản mô phỏng sang GPU này bằng một hệ số đoán.

### 7.2. Môi trường và dependency

Đề xuất Linux/WSL2, Python 3.11 trong môi trường riêng; CPU 8–16 cores, RAM 32 GB tối thiểu và 64 GB thuận tiện hơn; SSD trống 100–200 GB tùy số checkpoint lưu. Đây là cấu hình hoạch định, cần đo footprint thực khi giữ adapter, checkpoint encoder và cache.

Nhóm package cần khóa phiên bản sau smoke test: `torch`, `transformers`, `datasets`, `accelerate`, `peft`, `bitsandbytes`, `sentencepiece`, `safetensors`, `numpy`, `pandas`, `scikit-learn`, `scipy`, `pyyaml`, `matplotlib`, package/Java runtime phù hợp VnCoreNLP; SDK API nếu chọn teacher ngoài. Kiểm tra terms của model/checkpoint và pin revision, không ghi chung “Sailor-7B”.

[PyTorch có hướng dẫn hỗ trợ Blackwell từ bản 2.7/CUDA 12.8](https://pytorch.org/blog/pytorch-2-7/), nhưng [release note 2.12](https://pytorch.org/blog/pytorch-2-12-release-blog/) đã chuyển hướng build mới cho GPU đời mới sang CUDA 13.x. Khi triển khai, chọn **bộ PyTorch–CUDA–driver tương thích theo tài liệu hiện hành**, tránh copy một lệnh cài CUDA cũ cho mọi card. Kiểm tra thêm [ma trận hỗ trợ bitsandbytes](https://huggingface.co/docs/bitsandbytes/installation) cho đúng OS/architecture; lỗi quantization kernel cần được phát hiện ở smoke test.

Sau khi cài PyTorch bằng lệnh phù hợp với driver, các lệnh khởi tạo còn lại có thể là:

```bash
python -m venv .venv
source .venv/bin/activate
# Cài PyTorch trong môi trường này theo ma trận driver/CUDA đã chọn.
python -m pip install transformers datasets accelerate peft bitsandbytes sentencepiece safetensors numpy pandas scikit-learn scipy pyyaml matplotlib
python -c "import torch; print(torch.__version__, torch.version.cuda); print(torch.cuda.get_device_name(0)); print(torch.cuda.get_device_capability(0)); print(torch.cuda.get_arch_list())"
python -m pip freeze > requirements.lock.txt
```

Đây là **hướng dẫn cần thực hiện**, chưa phải môi trường đã cài và kiểm chứng trong lần tạo báo cáo. VnCoreNLP cần được cài riêng theo tài liệu dự án. Không dùng `trust_remote_code` cho dataset chỉ vì một mirror cũ yêu cầu; ưu tiên file dữ liệu và loader kiểm soát được.

### 7.3. Model, batch và loss

| Thành phần | Thiết lập xuất phát từ PDF | Cách thử trên 24 GB |
|---|---|---|
| PhoBERT-base | AdamW, lr 2e-5, effective batch 32, tối đa 10 epochs, length 128, clip 1,0 | Thử microbatch 16/32; dùng accumulation nếu cần; early stopping trên dev |
| XLM-R-large | Cùng recipe encoder | Thử microbatch 4/8, accumulation để effective batch 32; đo peak VRAM |
| Vistral/Sailor 7B | QLoRA NF4, r=16, alpha=32, dropout 0,05; q/k/v/o; lr 1e-4; effective batch 16; 3 epochs | Khởi đầu microbatch 1/2, accumulation 16/8, gradient checkpointing; mixed precision theo khả năng thực tế |
| Rationale decoder | 2 lớp, hidden 128, 4 heads, β=0,3 | Chốt tokenizer, max rationale tokens, projection encoder→128, BOS/EOS/pad, masking và teacher forcing |
| Task uncertainty | Learn log-variance từ 0 | Viết tham số `s_t=log(sigma_t^2)` rõ ràng; dùng biểu thức tương ứng `0.5*exp(-s_t)*L_t+0.5*s_t`, kiểm tra scaling/masking |

Các microbatch trên chỉ là điểm bắt đầu, không bảo đảm fit. 7B full fine-tune không phải phương án mặc định cho 24 GB. Thay đổi fp16/bf16 hoặc recipe phải ghi trong config và áp nhất quán cho so sánh phù hợp.

Đặt decoder trên representation có gradient về encoder; nếu detach representation thì mất cơ chế auxiliary mà bài muốn kiểm chứng. Phải có kiểm tra gradient từ explanation loss, loss masking nhãn thiếu và cấu trúc pooling. Với 7B, SFT sinh chuỗi nhãn và backbone + đầu classification là hai recipe khác nhau: định nghĩa rõ mỗi hàng baseline đang dùng recipe nào.

### 7.4. Các config/code còn phải viết

| File hiện tại/cần tạo | Nội dung cần có |
|---|---|
| `configs/datasets.yaml` | Đường train/dev/test từng nguồn, schema/mapping, split hash, masks, sampling policy, revision |
| `configs/models.yaml` | Model ID + revision + license; backbone headline và baseline, tokenizer, pooling, decoder |
| `configs/training.yaml` | 5 seeds cụ thể nếu giữ thiết kế bài, precision, microbatch/accumulation, optimizer, early stop, β, sampling giữa task |
| `configs/eval.yaml` | Định nghĩa metric, threshold chọn từ dev, bootstrap, ECE, handling missing/absent classes, đơn vị percent vs fraction |
| `scripts/prepare_data.py`, `split_data.py`, `validate_data.py` | ETL, nhóm split, overlap checks, schema validation và báo cáo số lượng |
| `src/` và `scripts/train.py` | Data loaders có masks, encoder/heads/decoder, training/checkpoint/resume và logging |
| `scripts/eval.py`, `aggregate_results.py` | Dự đoán từng ID, probabilities, seed summary, metric/CI, cost accounting |
| `scripts/generate_rationales.py`, `export_annotation_batches.py` | Sinh rationale train có provenance và export phiếu độc lập; không auto-fill gold |
| `scripts/make_tables.py` | Tạo bảng LaTeX từ result đã kiểm tra |
| `scripts/make_artifacts.py` | Tách simulator khỏi đường phát hành; đường chính chỉ **đọc kết quả thật và vẽ**, không tự ghi lại manifest/gold |

Run directory tối thiểu: `runs/<run_id>/config.yaml`, `environment.txt`, `dataset_hashes.json`, `train_log.jsonl`, `dev_predictions.jsonl`, `test_predictions.jsonl`, `metrics.json`, `cost.json`, script/commit hash và checkpoint/adapter. Ghi seed/version thật; không lấy mẫu Gaussian để thay nhiều lần huấn luyện.

## 8. Những thí nghiệm phải làm để thay các bảng/hình

| Gói việc | Nội dung cần thực hiện | Artifact đích | Bảng/hình |
|---|---|---|---|
| E0 | Dataset thật, nhãn kép, IAA, split và provenance | Corpus + manifest + annotation report | Table 1 và các số ở ethics/annotation |
| E1 | Baseline 6 PhoBERT single-task; PhoBERT multilabel; XLM-R; Sailor/Vistral; GPT zero/8-shot; ViPragSent và ablations theo định nghĩa đã khóa | `results/main_pragmatic.json` + per-ID predictions | Table 2, Figure 2 |
| E2 | Retention trên nguồn public bằng đúng task và split sạch | `results/ordinary_sentiment.json` | Table 3 |
| E3 | Full, bỏ emotion, bỏ polarity auxiliary, bỏ rationale, bỏ multi-task, bỏ uncertainty, inference rationale, hard-label distillation; so cùng backbone/budget | `results/multitask_ablation.json` | Table 4; Figure 3 nên dùng comparison cùng backbone |
| E4 | Low-resource sarcasm, train lại theo ngân sách đã chốt, giữ dev/test cố định | `results/low_resource_sarcasm.json` + subset ID/masks | Figure 4 |
| E5 | Confusion từ prediction thật, phân tích khoảng 400 mẫu lỗi | `results/error_confusion.json` + human error-analysis labels | Figure 5 và Section 6 |
| E6 | Log dev score theo epoch từ các run liên quan | **Cần thêm** `results/learning_curves.json` | Figure 6; đổi biểu đồ theo epoch thành dev để tránh chọn model bằng test |
| E7 | ECE/reliability/Brier tính từ xác suất thật; calibration fit trên dev nếu có | `results/calibration.json` | Figure 7 |
| E8 | Wall-time, GPU-time, memory, tokens/API usage, giờ-người | `results/cost_breakdown.json` và log gốc | Table 5 |
| E9 | Chọn ví dụ test và predictions thật sau khi freeze evaluation | `data/generated/qualitative.jsonl` | Figure 8 |

Figure 1 là sơ đồ kiến trúc, chỉ cần vẽ khớp pipeline cuối. PDF trang 6 hiện có hộp cuối bên phải bị cắt và ghi output “+ rationale”, mâu thuẫn với inference mặc định bỏ rationale; sửa khi chỉnh bản thảo.

Định nghĩa metric cần khóa:

- Mỗi phenomenon: macro-F1 trên cả lớp 0 và 1; báo thêm positive-class F1, precision/recall/support để tránh che giấu lớp hiếm.
- Macro-pragmatic: trung bình 6 phenomenon-macro-F1; quy tắc absent class phải cố định.
- UIT-VSFC: polarity 3 lớp; UIT-VSMEC: **emotion** 7 lớp; AIVIVN: theo nhãn bản gốc đã xác minh, không ép thành 3 lớp.
- Threshold, checkpoint, calibration chỉ chọn trên dev. Năm seed được huấn luyện thật; báo biến thiên seed riêng với uncertainty từ resampling dữ liệu.
- Paired bootstrap 1.000 lần với cùng ID giữa hai hệ thống; nếu split theo thread, cân nhắc bootstrap theo group. Viết rõ CI qua seed, qua mẫu hay hierarchical; báo CI của chênh lệch chính.
- ECE: chốt top-label multiclass hay định nghĩa khác trên polarity head, 10 bins, cùng denominator; không hardcode target ECE rồi dựng bin theo target.
- GPT decoding deterministic không có 5 training seeds theo nghĩa encoder; công bố cách đo prompt/run variance và không coi lặp cùng output thành 5 thí nghiệm độc lập.

## 9. Những điểm chưa resolve trong PDF và artifact

Các số trong bảng sau là **giá trị đang có để chỉ ra lỗi nhất quán**, không phải kết quả đã xác nhận của mô hình thật.

| Mức | Vị trí/bằng chứng | Vấn đề | Cách cần giải quyết |
|---|---|---|---|
| P0 | Script dòng 1–5, 97–145; PDF trang 5 | Kết quả thực nghiệm đang được sinh bằng mô phỏng, nhưng PDF trình bày như đã chạy và phát hành | Thực hiện E0–E9, thay số/hình, nối tới log/dự đoán thật; giữ dấu vết nguồn mô phỏng, không chỉ xóa nhãn simulator |
| P0 | Abstract/conclusion vs Table 1 | 8,4k vs 12.622 chưa phân biệt train/tổng | Chốt số thực sau lọc và viết đồng nhất |
| P0 | PDF trang 4, Table 1 | 3.209 public-test tái sử dụng không vừa main test 2.106 nếu giữ vai trò test | Thiết kế lại theo mục 4.4, kiểm tra overlap xuyên nhiệm vụ |
| P0 | Table 1, manifest | AIVIVN 3 lớp/đủ test gold chưa có cơ sở; split train/dev chưa giải thích | Xác minh bản gốc hoặc đổi protocol/evaluation và sửa mọi mapping/bảng |
| P0 | PDF trang 10–14 | Thu thập, consent, ethics review, trả công, release/takedown được kể như đã hoàn tất | Chỉ mô tả điều có hồ sơ; việc tương lai dùng kế hoạch và ngày thực |
| P0 | Appendix B | Rubric đầy đủ, file A/B, phân xử và audit không có | Tạo bộ annotation thật; tính agreement từ raw decisions, không đặt mục tiêu ra số có sẵn |
| P1 | PDF trang 3 vs Figure 5 | 6 cờ binary + polarity 3 lớp, nhưng confusion lại là 6 lớp loại trừ nhau (`positive`, `negative`, `neutral`, `ironic-pos`, `sarcastic-neg`, `mocking`) | Dùng polarity confusion 3×3 và binary confusion từng phenomenon; nếu muốn 6 composite classes phải định nghĩa mapping/priority và task riêng |
| P1 | `error_confusion.json` | Tổng count **3.068**, không phải test 2.106; bins calibration tổng **2.100** mỗi hệ thống | Xuất lại từ danh sách ID test thật; nếu subset hoặc count theo label thì giải thích denominator |
| P1 | PDF trang 7–10 và Figure 4 | Prevalence sarcasm 9% và train 1.024 positives chưa được giải thích bằng sampling; curve lại lên 2.048 positives | Chốt trục x là tổng label hay positive label; chỉ chạy budget ≤ số gold train có sẵn, không duplicate để giả tăng mẫu |
| P1 | Abstract vs Table 4 | Bỏ rationale nói −1,5 ở abstract, nhưng Table 4 là 66,1→63,1 = **−3,0** | Tính lại từ run cùng backbone/split; −1,5 trong bảng đang tương ứng bỏ emotion |
| P1 | Table 4 vs Table 2 | Full 66,1 ở dev/backbone khác so với 61,5 ở test; backbone Table 4 chưa nêu chính xác | Ghi model ID/split/run IDs cho từng bảng, không giải thích khác biệt bằng một chú thích chưa có bằng chứng |
| P1 | Table 2 và Figure 3 | So single-task PhoBERT với full Vistral trộn hiệu ứng multi-task và backbone | Thêm so sánh cùng backbone, hoặc đổi claim thành so hệ thống tổng thể |
| P1 | Table 2 vs `main_pragmatic.json` | Các ô PDF dùng ±0,5 đồng loạt; ví dụ ours implicit JSON mean 64,35, CI 0,32, PDF 64,4±0,5 | Tạo bảng tự động; CI từ predictions/seed thật, không dùng normal samples simulator |
| P1 | Abstract/analysis vs Table 3 | AIVIVN 90,8−90,2 = **+0,6**, văn bản ghi +0,5; full không hơn mọi baseline mạnh hơn | Viết lại theo số thật, nêu baseline của từng delta và hạn chế claim “best” |
| P1 | Appendix B prompt | Rationale không chứa nhãn nhưng CoT-only cần deterministic parser | Output schema/parser và protocol riêng, version hóa, kiểm tra parse failure |
| P1 | Section 4 | CoT-only và explanation-only được mô tả rất gần nhau; “no aux” chưa rõ bỏ rationale hay chỉ polarity/emotion | Viết ma trận bật/tắt losses/heads/inference cho từng run |
| P1 | Section 3 | Nói inference có “7 heads” trong khi 6+1+1 = **8 classification heads** | Sửa mô tả và code cho khớp |
| P1 | Loss trang 4 | Gọi σ là log-variance nhưng biểu thức dùng σ² như variance | Chốt tham số hóa như mục 7.3; kiểm masking và chuẩn hóa loss theo số nhãn quan sát |
| P1 | `configs/training.yaml` | 3 seeds, bài 5 seeds; chưa có sampler giữa nguồn/task | Chốt config và budget rồi mới chạy |
| P1 | Section 6, Appendix B | Các số 400 lỗi, 61%→19%, margin 74%, α/κ, 14% phân xử, toxic/skip chưa có raw evidence | Thu dữ liệu thực; định nghĩa denominator và file truy vết cho từng claim |
| P1 | Appendix B | “Adjudicator agrees with majority of two annotators” chưa rõ nghĩa khi hai người bất đồng | Định nghĩa thống kê từng trường, agreement với A/B, override-both; tránh gọi hai người hòa là majority |
| P1 | Rationale audit trang 4/10 | Audit 5% nhưng khẳng định loại 8,7% toàn bộ chưa rõ denominator | Ghi rõ quy tắc audit/drop và sample/full corpus |
| P1 | Table 5/Appendix A | GPU-hours và $ là simulator; phạm vi per-seed/per-system/total chưa đối chiếu đủ | Lập run inventory, log thời gian thật; chốt tổng có tính 6 ST models và low-resource runs không |
| P1 | `claim_ledger.csv` | `fig:mtl` trỏ ablation dù script đọc main; `fig:expcurve` trỏ main dù curve hardcode; thiếu Table 1 và nhiều claim prose | Tạo learning-curves JSON, bổ sung ledger tới metric key/run/ID, kiểm tồn tại và số liệu |
| P2 | License/schema trong `data/manifest/` | Chưa có source/checksum/terms thực, “released” chỉ là chuỗi hardcode | Tạo manifest theo bản dữ liệu thật; tách license text và license derived annotation |
| P2 | References trang 11–13 | Nhiều entry thiếu DOI/URL; ví dụ attribution nguồn/venue cần kiểm, “and 1 others” là placeholder thư mục | Audit bibliography với nguồn tác giả/venue; phạm vi lần này chưa xác minh toàn bộ reference |
| P2 | Existing PLAN files | Dẫn tới các file `notes/` không tồn tại; một số dự toán lấy lại số simulator | Chuyển thành checklist theo bằng chứng hiện tại; không coi chúng là trạng thái đã làm |

## 10. Những quyết định cần người phụ trách chốt

Đây là danh sách quyết định cho lần kiểm tra báo cáo này. Các khuyến nghị là phương án đề xuất, **chưa phải lựa chọn đã được duyệt**.

| Quyết định | Khuyến nghị để bắt đầu | Tác động nếu chọn khác |
|---|---|---|
| D1. Phạm vi đóng góp | Dataset pragmatic + bằng chứng multi-task/rationale; PhoBERT làm backbone lõi | Giữ mọi model/claim hiện nay tăng code, GPU và thời gian kiểm tra |
| D2. Nguồn và dung lượng corpus | Pilot 2k trước; mục tiêu 10k–15k hoặc số sau lọc; sửa bài theo số thật | Cố giữ 12.622 vẫn làm được nhưng cần lý do sampling, không điền đủ bằng mẫu kém chất lượng |
| D3. Public test tái sử dụng | Evaluation-only riêng, không đi vào train/rationale | Gộp benchmark phải đổi split và kiểm soát overlap sâu hơn |
| D4. AIVIVN | Xác minh bản binary có nhãn; nếu thiếu test gold, internal holdout công khai protocol | Chọn nguồn khác thì phải đổi retention experiment và references |
| D5. Định nghĩa 6 nhãn | Chốt rubric và boundary qua pilot, giữ quyết định mẫu khó | Tách/gộp sarcasm–irony hoặc idiom–figurative làm thay đổi task và schema |
| D6. Context | Chốt text-only hay text+parent/post; người và mọi baseline thấy thông tin tương đương | Text-only cần cơ chế xử lý mẫu không thể suy ra ý định |
| D7. Sampling lớp hiếm | Giữ test tự nhiên và thêm challenge slice nếu cần | Enriched test phải công bố prevalence/weights và không khái quát quá mức |
| D8. Nhân sự và trả công | 2 annotator độc lập + 1 adjudicator, đo tốc độ/tải công việc ở pilot | Ít người/ít giờ thì lịch dài; không tự xưng trình độ/tuổi đã mô tả trong PDF khi chưa tuyển đúng |
| D9. Teacher/API | Chọn model/version/điều kiện dữ liệu và ngân sách; chỉ dùng train | Teacher local giảm phụ thuộc API nhưng là thay đổi protocol cần báo cáo |
| D10. Rationale review | Quy tắc xử lý unfaithful rõ; 5% là audit tối thiểu cần đánh giá lại | Full review tăng giờ người nhưng kiểm soát chất lượng tốt hơn |
| D11. GPU thực tế | Lấy tên/VRAM/driver từ `nvidia-smi`, chốt số giờ độc quyền mỗi ngày | GPU share/power limit làm thay đổi throughput và lịch |
| D12. Scope 5 seeds/low-resource | 5 seed cho main; chỉ budget sarcasm khả thi; tái dùng run tương đương có hồ sơ | Mọi backbone × mọi budget × 5 seed làm GPU tăng mạnh |
| D13. Quyền tiếp cận/phát hành | Chủ dự án chốt nguồn được dùng, terms và hồ sơ ethics thực tế trước thu thập/label | Có thể phải phát hành ID+nhãn hoặc access-controlled text, không cùng một license cho tất cả |
| D14. Thành công pilot | Chốt chỉ số/CI/mức tăng có ý nghĩa trước khi xem test; báo cáo được cả kết quả âm | Không giữ các mức +5,5/+7,4 của simulator làm mục tiêu viết bài |
| D15. Quy tắc inference explanation | Default direct labels; các biến thể có generation được định nghĩa riêng | Giữ CoT-only/explanation-only trùng nhau làm tăng chạy nhưng không tăng bằng chứng |

## 11. Ước lượng thời gian trên một GPU 24 GB

### 11.1. Cách tính và giới hạn

**Chưa benchmark trên GPU được người dùng nhắc tới.** Khoảng dưới đây phục vụ dự trù một GPU sử dụng được 24 GB, length 128, rationale ngắn khoảng tối đa 64–96 tokens, khoảng 8,4k pragmatic train cùng auxiliary public train được lấy mẫu có giới hạn, code đã đúng và batching hợp lý. Nếu mỗi epoch quét mọi nguồn nhiều lần, tăng sequence/context hoặc sinh rationale tại runtime cho mọi mẫu, thời gian tăng theo lượng xử lý và overhead.

Khoảng dự trù mỗi checkpoint hoàn tất: PhoBERT **0,4–1,5 GPU-giờ**, XLM-R-large **0,8–3 giờ**, 7B QLoRA **2–6 giờ**. Đây là **giả định kỹ thuật chưa đo**, không phải thông số GPU của NVIDIA hay kết quả trong PDF. Rationale decoder/auxiliary sampling có thể đẩy một run vượt khoảng này.

Sau khi pipeline chạy được, benchmark 100–200 training steps sau warmup, kèm dev evaluation và peak VRAM cho từng họ model. Dùng:

```text
steps_per_epoch = ceil(effective_training_examples / effective_batch)
T_run ≈ steps_per_epoch × epochs × measured_seconds_per_step
        + validation + checkpoint + preprocessing overhead
T_total = sum(T_run của từng run duy nhất) + inference/analysis + dự phòng
GPU calendar days = GPU_hours / số giờ GPU thực sự được cấp mỗi ngày
```

Với dữ liệu pha nhiều task, dùng **số batch thật của sampler** thay vì mặc định chỉ 8.412 mẫu. Ghi giờ GPU và giờ lịch riêng nếu máy bị chia sẻ/chờ I/O. Benchmark một ngày đầu giúp thay các giả định bằng đo lường.

### 11.2. Inventory chạy đầy đủ minh họa

Một inventory tương đương phạm vi chính, sau khi sửa thiết kế, có thể là:

| Nhóm run | Số checkpoint giả định | GPU-giờ dự trù |
|---|---:|---:|
| Main: 6 PhoBERT ST + PhoBERT multilabel + full PhoBERT, mỗi loại 5 seed | 40 encoder nhỏ | 16–60 |
| Main: XLM-R-large 5 seed | 5 | 4–15 |
| Main: Sailor SFT + Vistral SFT + full Vistral, mỗi loại 5 seed | 15 QLoRA | 30–90 |
| Ablation: khoảng 6 cấu hình huấn luyện mới × 5 seed trên PhoBERT; full dùng lại, inference-only dùng lại checkpoint khi đúng protocol | 30 | 12–45 |
| Low-resource: 4 hệ thống học × 5 mức ngân sách khả thi × 5 seed; GPT chỉ evaluation | 100: 25 PhoBERT, 25 XLM-R, 50 QLoRA | 130–413 |
| Inference, evaluation, bootstrap, latency, parser checks và phân tích phụ | Dùng checkpoint có sẵn | 25–70 |
| **Tổng cơ sở** | **Khoảng 190 checkpoint trước dedup thêm** | **Khoảng 217–793 giờ** |

Cộng khoảng 25–35% dự phòng cho thử cấu hình/khôi phục run và khác biệt hiệu năng, ngân sách tròn nên giữ **300–1.100 GPU-giờ**. Tương đương khoảng **13–46 ngày chạy 24/24**, hoặc **15–55 ngày nếu có 20 giờ GPU/ngày**. Ở 8 giờ/ngày là khoảng 38–138 ngày GPU lịch. Đây là khoảng rộng có chủ đích vì chưa có benchmark/card chính xác.

Các mức low-resource phải ≤ số positives thật. Inventory trên giả định có đủ 5 mức; có thể dùng 64/128/256/512 và một mức tối đa có thật, không hứa 2.048 positives. Nếu chỉ có 3 mức, số run giảm đáng kể. Nếu ablation chuyển sang 7B hoặc phải huấn luyện thêm các chế độ generation khác nhau, tăng inventory và dự toán. Không đếm riêng một evaluation thành một checkpoint huấn luyện mới.

Để có kết quả hướng đi sớm, pilot tập trung PhoBERT direct/MTL/MTL+rationale và một baseline phù hợp; 3 seeds thăm dò, sau đó 5 seeds xác nhận cho main. Ngân sách GPU pilot khoảng **10–30 giờ** gồm kiểm tra chạy; bản lõi thu hẹp khoảng **40–120 giờ** tùy run matrix. Các con số này chưa gồm lịch xây dữ liệu và code.

### 11.3. Lịch triển khai có nhân lực

| Giai đoạn | Thời lượng lịch đề xuất | Sản phẩm nghiệm thu |
|---|---|---|
| Tuần 1 | Chốt nguồn/rubric/split sơ bộ/GPU, tạo phiếu, setup và schema | Decision log, protocol v1, annotation pilot, môi trường smoke-test |
| Tuần 2–4/5 | Pilot mở rộng 2k, baseline và MTL đầu tiên; đo throughput/IAA | Dataset pilot gold, run thực, quyết định có mở rộng hay sửa hướng |
| Tuần 3–10/12 | Thu/gán nhãn corpus chính và phân xử theo batch; kỹ sư hoàn thiện 7B/metrics/logs song song | Corpus chính, audit trail và pipeline khóa |
| Tuần 7–13/14 | Main, ablation, low-resource chạy dần trên dữ liệu đã freeze theo protocol; test chỉ dùng ở giai đoạn đã định | Predictions/checkpoints/results thật, latency/cost logs |
| Tuần 13–16 | Error analysis, đồng bộ bài/bảng/hình/ledger, kiểm tra reproducibility và release | Bản thảo và gói thực nghiệm nhất quán |

Hai annotator cùng khoảng 30 giờ/người/tuần, 60–90 giây/mẫu/người, cần khoảng 7–10,5 tuần cho lượt đầu toàn bộ 12.622 mẫu; calibration/skip/QA làm lịch thực khoảng 8–12 tuần. Người phân xử cần có lịch riêng 59–118 giờ theo giả định ở mục 6.5. Kỹ sư và GPU có thể làm song song nhiều phần, nên không cộng mọi thời lượng thành chuỗi nối tiếp. Nếu nguồn/terms phải chờ dài, lịch 10–16 tuần chưa bao gồm khoảng chờ không xác định đó.

Không dùng lại $11,3 API trong PDF làm ngân sách chắc chắn. Dự toán API cần tính từ số request × input/output tokens đo ở pilot × đơn giá của model/version được chọn, cộng retry và các baseline zero/8-shot. Báo cáo này chưa xác minh giá API để đưa ra một tổng tiền mới.

## 12. Checklist để bắt đầu và để coi là hoàn thành

### Bắt đầu ngay sau khi chốt báo cáo

- [ ] D1–D7: chốt nhiệm vụ, nguồn, public test, AIVIVN, rubric, context và sampling.
- [ ] D8–D13: chốt nhân lực, ngân sách, teacher, GPU, run scope và điều kiện dữ liệu.
- [ ] Tạo corpus ứng viên thật có source manifest; lọc PII và overlap trước khi giao label.
- [ ] Tạo rubric và hai phiếu pilot độc lập; đo 200–300 mẫu đầu trước khi phát toàn bộ corpus.
- [ ] Hoàn thiện schema/validator/splitter và training baseline PhoBERT có log per-ID.
- [ ] Đo GPU throughput và giờ gán nhãn để thay dự toán bằng lịch có số đo.

### Nghiệm thu dataset

- [ ] Số dòng/ID/split và license/source/checksum khớp manifest.
- [ ] Có raw annotations A/B, agreement trước phân xử, adjudication và change history.
- [ ] Gold đầy đủ ở tập yêu cầu; không có unresolved bị âm thầm chuyển thành 0.
- [ ] Không giao duplicate/thread/public-test giữa train và evaluation; có báo cáo kiểm tra chéo auxiliary.
- [ ] Có chính sách context, normalization, skip, code-switch và rare-class sampling được khóa.
- [ ] Rationale train có provenance và audit; không sinh rationale từ test gold để huấn luyện.

### Nghiệm thu nghiên cứu/bài báo

- [ ] Từng kết quả có checkpoint/config/dataset hash/seed/predictions/log tương ứng.
- [ ] Main comparison cùng backbone; phân biệt tác động backbone với multi-task/rationale.
- [ ] Metrics, bootstrap, ECE và cost tính lại được từ file gốc, không dựa vào hằng số mô phỏng.
- [ ] Table 1–5 và Figure 1–8 khớp output thật; bổ sung learning curves và sửa claim ledger.
- [ ] Mọi số trong abstract, prose, limitations, ethics và Appendix A–B có nguồn kiểm chứng.
- [ ] Sửa các tuyên bố collection/consent/payment/release theo hoạt động thực và quyền thực.
- [ ] Compile lại PDF, xem render hình/bảng, kiểm refs, glossary/tiếng Việt và các link phát hành.

**Thứ tự ưu tiên:** chốt thiết kế dữ liệu → pilot nhãn người thật → baseline/pilot MTL → corpus chính và pipeline hoàn chỉnh → main/ablation/low-resource → audit và viết lại bài theo kết quả. Điểm cần người quyết định sớm nhất là nguồn corpus và split sạch, không phải tối ưu GPU.
