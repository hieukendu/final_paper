# ViPragSent: quyết định dữ liệu, annotation và thí nghiệm trong một tuần

Chốt thiết kế ngày **01/12/2026** theo ủy quyền của người dùng. Đối chiếu `../08_vipragsent_emnlp/main.pdf`, đủ 14 trang, và artifact hiện tại. Đây là quyết định triển khai; **chưa phải kết quả huấn luyện**, chưa sửa các số mô phỏng trong PDF.

## Material Passport

| Trường | Trạng thái |
|---|---|
| Mode | Experiment/data planning; chuẩn bị dữ liệu đã thực thi |
| Tài liệu gốc | PDF14 trang; SHA256 `852b3a3803f1fe4768bd7ecacb9b6a8903392328a057c6a7d2060c627061e0ef` |
| Dữ liệu | Raw/revision/hash và QC thực ở `data/`; nhãn người mới và training results chưa có |
| Mức xác minh | Tải/chuẩn hóa, cross-source audit và công cụ annotation được kiểm; tốc độ GPU/IAA/F1 chưa được đo |

## 1. Những gì đã thực hiện và giới hạn của lần chốt này

- Đã tải 8 corpus chuẩn: UIT-VSFC, UIT-VSMEC, AIVIVN-2019, ViGoEmotions, ViHSD, ViHOS, ViLexNorm, ViISA; thêm ViSoLex dictionary/dữ liệu normalization/unlabeled và các mirror để kiểm tra nguồn.
- Đã chuẩn hóa **126.059 bản ghi** từ 8 corpus chuẩn, giữ raw bất biến, schema/label masks, và tạo `data/clean` sau kiểm tra trùng/holdout. Các bản mirror không đáng tin nằm riêng, không làm gold chuẩn.
- Đã dùng **VnCoreNLP thật** để tạo view word segmentation; không xóa slang/emoji/dấu câu để “làm sạch”. Có source revision và SHA256 cho raw, model segmentation và các file cần truy vết.
- UIT-VSMEC canonical lấy từ **ba XLSX tác giả**, đã kiểm đủ 6.927 dòng text/emotion với mirror HF; không chỉ tin tên một mirror.
- Đã chọn **12.622 mẫu chính +300 calibration +2.281 dự phòng** từ nguồn thật, nhãn mới để trống. Có 54 phiếu A/B và instruction/rubric/36 ví dụ riêng để giao việc.
- Có validator, công cụ tạo bất đồng, freeze gold và task rationale/error-analysis sau này. Những task cần model output hiện chỉ là template, không điền kết quả giả.

**Một tuần = tối đa 168 giờ lịch trên một GPU sử dụng được 24 GB, tính cho giai đoạn thí nghiệm sau khi gold nhãn người đã sẵn sàng.** Không tính rằng hai người có thể gán đủ 25.244 lượt chính trong một tuần. Teacher generation/audit và API evaluation được bố trí cùng cửa sổ khi điều kiện source/API/reviewer đã sẵn sàng; nếu chưa sẵn sàng, chưa được mở đồng hồ tuần thí nghiệm rồi tự bỏ phần đó khỏi báo cáo.

Mục tiêu khoa học là kiểm tra liệu kiến trúc ViPragSent có vượt baseline mạnh trong điều kiện công bằng. **Không chốt trước thứ hạng, không làm baseline yếu đi, không thay gold/test hoặc chọn seed để đạt mục tiêu thắng.** Tối ưu ViPragSent bằng tín hiệu train/dev và so với các control cùng dữ liệu/backbone.

## 2. Quyết định dữ liệu, đối chiếu từng điểm với paper

| Quyết định đã chốt | Paper ở đâu/nói gì? | Giữ hoặc thay đổi, và lý do |
|---|---|---|
| Corpus chính mục tiêu 12.622; split sau gold 8.412/2.104/2.106 | Trang 4–5, Table 1 | **Giữ quy mô.** 8,4k trong abstract phải sửa thành số train, không phải tổng |
| Không scrape mới trong đợt này; gán lại public research comments có provenance | Trang 4 nói 9.413 mới, 3.209 public test; trang 10 kể quá trình thu thập 2025 | **Thay nguồn đầu vào** để có dữ liệu thật ngay. Không có log thu mới thì không giữ các tuyên bố ngày/platform/consent đã diễn ra |
| Candidate lấy từ train ViGoEmotions/UIT-VSMEC, sau lọc toàn cục | Trang 1/4 nêu Vietnamese social media, Section 4 và config còn mâu thuẫn nguồn | **Giữ miền social text**, thêm nguồn ViGoEmotions đã có trong config kế hoạch; công bố là reannotation của corpus có sẵn |
| Thành phần candidate hiện tại: 8.983 ViGoEmotions +3.639 UIT-VSMEC | Không có số này trong PDF | **Số mới đo từ dữ liệu**, không giả thành tỷ lệ 46/31/23. Không có metadata nền tảng từng dòng thì ghi unknown |
| Không đưa 3.209 public-test vào train/corpus mới như mô tả cũ | Trang 4 nói giữ split gốc nhưng test chính chỉ 2.106 | **Sửa mâu thuẫn số học và leakage.** Public dev/test được bảo vệ riêng, không vào candidate/train/rationale train |
| Giữ UIT-VSFC 3 lớp, UIT-VSMEC 7 emotion; AIVIVN binary | Table 1 mô tả AIVIVN 3 lớp | **Sửa theo dữ liệu thật**, không thêm neutral. AIVIVN raw có 16.087 train có nhãn và 10.981 official-test không nhãn |
| AIVIVN internal split xác định từ text hash, cùng duplicate giữ một split | Table 1 ghi dev 1.788 và test 5.454 chưa có gold truy vết | **Thay protocol evaluation**: dùng phần có nhãn, giữ official-test ở bucket unlabeled; không dùng nhãn mirror làm gold |
| Toàn bộ candidate, calibration bị embargo khỏi auxiliary train | Section 3–4 dùng dữ liệu chung nhiều nhiệm vụ | **Bổ sung chống leakage xuyên task**, kể cả mẫu sau này thuộc dev/test chính |
| Dùng cơ bản NFC/HTML/space/PII masking, giữ cue; segment riêng cho PhoBERT | Trang 4 nói VnCoreNLP và ViSoLex | **Giữ VnCoreNLP; điều chỉnh lexical normalization**: primary dùng view bảo toàn cue, không chạy lại ViSoLex học từ test. Dictionary/rule view để riêng, chưa là nhân tố primary |
| Không dùng toxic/hate làm quy tắc xóa tất cả mẫu khó | Trang 4/10 nói lọc ViHSD/ViHOS | **Giữ cảnh báo/skip/welfare**, thay lọc tự động đại trà bằng rà an toàn; xóa hết mocking/toxic có thể làm lệch task cần nghiên cứu |
| Dữ liệu nghiên cứu riêng, giữ terms từng nguồn | Table 1/ethics gán CC-BY-NC-4.0 khá rộng | **Sửa theo source**: ViGoEmotions cấm redistribution trong body. Không phát hành toàn corpus chung một license |

`data/DATA_SUMMARY.md`, `data/audit/data_quality.json` là số lượng sau xử lý hiện tại. Giữ official/raw evaluation view ở `data/normalized`; view `clean` có thể ít dòng hơn vì decontamination. Trong bài phải nêu đúng view, số mẫu, hash và denominator; không gọi kết quả trên clean subset là nguyên vẹn official benchmark.

ViISA tác giả hiện chỉ tải được **302** câu Positive/Negative. Mirror HF có 9.098 câu, gồm Neutral và toàn bộ implicit=true, nên bị cách ly. Không khẳng định đã tải được một bản tác giả lớn hơn 302 nếu chưa có nguồn. Các dataset tiếng Anh chỉ được dẫn ở Related Work không thuộc phạm vi tải cho bài tiếng Việt này.

## 3. Nhãn và quy trình người, đã chốt

| Hạng mục | Quyết định | Đối chiếu paper |
|---|---|---|
| Task chính | 6 cờ binary độc lập: implicit, sarcasm, irony, idiom, code_switch, mocking | Giữ trang 3/Appendix B |
| Hai task phụ | Intended polarity 3 lớp; một emotion trội trong VSMEC-7 | Giữ; không ép 27 emotion thành 7 bằng mapping máy |
| Schema 9 trường | 6 cờ +polarity +emotion +rationale; rationale không phải lớp nhãn thứ 9 | Làm rõ mô tả Appendix B |
| Hai lượt | A/B độc lập trên cùng view; không thấy source labels, model predictions, rationale teacher hay câu trả lời nhau | Giữ hai L1 annotators; không tự khai đã có nhân sự/trình độ/chi trả như PDF |
| Người thứ ba | Phân xử bất đồng từng trường; lưu A/B và quyết định/lý do/time | Giữ, sửa cách nói “majority của hai người” |
| Calibration | 300 mẫu ngoài benchmark, rồi pilot 2.000 mẫu trong main | Bổ sung vận hành; không dùng calibration đã thảo luận làm IAA độc lập của corpus chính |
| Rubric | `annonator/rubric_v1.md` +36 ví dụ minh họa | Giữ cấu trúc 36 ví dụ; không gọi ví dụ biên soạn là gold test |
| Sarcasm/irony | Sarcasm theo polarity flip chặt; irony có thể không flip; không tự suy các cờ từ nhau | Bám định nghĩa Appendix B, sửa flowchart mâu thuẫn |
| Rationale người | Bắt buộc 1–2 câu +cue khi sarcasm/mocking=1; các mẫu khác tùy cần | Bám Appendix B |
| Missing/context | Trạng thái uncertain/skip, không đổi thành 0/neutral/other. Text-only: mẫu cần context ngoài chưa có không được ép thành gold | Giữ phạm vi text-only, làm rõ khả năng abstain |
| IAA | α nominal từng cờ và κ, trước phân xử; report support, confusion, missing; batch α<0,55 phải rà rubric/label lại phần ảnh hưởng | Giữ ngưỡng QA nêu ở trang 4; không ép đạt số 0,71 có sẵn |
| PII | Người rà trước A/B; edit view thì phát cùng version cho cả hai; kiểm leakage lại sau edit | Giữ mục tiêu ethics, không tuyên bố regex đã xóa mọi tên/địa chỉ |

**Thứ tự giao việc đã chốt:** privacy → đọc rubric → calibration A/B → khóa version → pilot A/B → main A/B → phân xử → thay mẫu bị loại bằng reserve có cùng hai lượt → freeze/split → sinh và audit rationale train → thí nghiệm → error analysis → qualitative.

Chi tiết mã cột, thứ tự file và lệnh ở `../annonator/README.md`. Không cần người dùng chọn lại những quy tắc trên để bắt đầu gán nhãn; chỉ cần thực hiện các task người thật mà máy không thể thay thế.

Split sau gold dùng iterative multilabel stratification trên 6 cờ, polarity, emotion và nguồn; nếu thuật toán phân bổ lệch vài dòng thì repair deterministic theo sai lệch label counts để đúng8412/2104/2106. Mỗi candidate là một leakage group riêng, không tách group; quy tắc/seed được khóa trước khi có prediction/test scores. Lưu thuật toán và counts thật trong freeze manifest.

Các quyết định về consent, người tham gia, giờ làm và trả công phải có hồ sơ thực tế. Template/hướng dẫn chưa phải chứng cứ đã consent hay đã được cơ quan ethics duyệt; không được ghi lại các tuyên bố đó trong paper ở thì hoàn thành trước khi có hồ sơ.

## 4. Chống leakage đã áp dụng và gate trước training

1. Giữ source record ID/original split/checksum; canonical ID ổn định. Tất cả 8 corpus được xét chung.
2. Exact grouping dùng NFC/case/space; lexical-template grouping dùng cho chia nhóm, không thay text đưa model. Near grouping dùng character-5 MinHash và verify similarity ≥0,97, gom cả biến thể khác cue để tránh bản sao biến đổi rơi hai split; không đồng nhất gold của các biến thể.
3. Bất kỳ thành viên cluster nào thuộc protected dev/test hoặc official-test-unlabeled thì các thành viên train của cluster đó không được vào train/candidate. Dev sạch cũng loại các cụm chạm test.
4. Source-label conflict được cách ly khỏi auxiliary supervised clean view; main người vẫn có thể gán lại những mẫu khó mà không thấy nhãn source.
5. Main 12.622, calibration 300, reserve là các cluster khác nhau. Toàn bộ main/calibration bị loại khỏi auxiliary train ngay từ đầu để không chờ biết mẫu nào sẽ thành test.
6. Audit độc lập recompute text/template, kiểm SHA raw và kiểm A/B IDs/text/blank labels. Near audit dùng **seed khác**, đã bắt được 2 cặp AIVIVN gần trùng còn sót; chúng được ghi ở `data/audit/confirmed_additional_near_pairs.jsonl`, đưa vào decontamination và phải audit lại.
7. Sau gold/privacy edit/replacement, chạy lại cross-source checks. Freeze không được tạo train/dev/test nếu ID thiếu, text bị đổi không truy vết, nhãn thiếu, phân xử chưa xong hoặc privacy chưa rà.
8. Threshold, checkpoint, prompt, demos chỉ chọn bằng train/dev. Không vẽ test-curve theo epoch rồi dùng để chọn model. Test evaluation sau khóa chỉ sinh artifact, không quay lại chọn hyperparameter.

Không có thread/author metadata thì không tự dựng ID luồng/tác giả. Những kiểm tra này chứng minh **không có giao nhau phát hiện được trong phạm vi ID/text/template/group/near retrieval đã công bố**, không chứng minh tuyệt đối mọi paraphrase hoặc cùng ngữ cảnh đều độc lập. Đọc `data/audit/validation.json` để biết lượt chạy thực tế và phạm vi PASS.

## 5. Kiến trúc và recipe kỹ thuật đã chốt

**Primary scientific comparison:** ViPragSent-PhoBERT với PhoBERT multilabel và PhoBERT MTL-no-rationale trên cùng dataset/split/tokenization/seed. **Headline 7B comparison**, nếu budget gate cho phép: ViPragSent-Vistral với Vistral SFT. Không dùng chênh PhoBERT→Vistral để gọi toàn bộ đó là hiệu ứng multi-task.

Model ID/revision đã khóa trong `model_registry.json` (chỉ metadata, chưa tải weights):

- `vinai/phobert-base`.
- `FacebookAI/xlm-roberta-large`.
- `sail/Sailor-7B-Chat`.
- `Viet-Mistral/Vistral-7B-Chat`.

Giữ backbone của bản thảo; không lén đổi sang model mới mạnh hơn cho riêng ViPragSent. License/model card theo revision, dependency runtime phải được kiểm trên server trước chạy. Tên “A6000 Blackwell 24GB” vẫn chưa xác nhận: ngân sách dựa trên **một GPU usable 24 GB**, đo tên/driver/power/throughput thực tế khi lên server, không lấy TOPS hay số 470 A100-hours mô phỏng làm benchmark.

| Thành phần | Cấu hình chốt | So với PDF |
|---|---|---|
| Encoder | AdamW lr 2e-5, batch hiệu dụng 32, length 128, tối đa 10 epochs, clip 1,0 | Giữ trang 5/13 |
| Early stopping | Patience 2; dev macro-pragmatic F1; min delta 0; tie chọn epoch sớm hơn | Làm rõ chi tiết còn thiếu, không nhìn test |
| Encoder phụ | Weight decay 0,01, warmup 6%, không grid-search riêng ưu ái phương pháp | Bổ sung thông số còn thiếu, áp cùng recipe cho baseline phù hợp |
| QLoRA | NF4, r16/alpha32/dropout0,05 trên q/k/v/o; lr1e-4; effective batch16; 3 epochs | Giữ trang 5/13; microbatch1 +accum16/checkpointing để vừa 24GB |
| Precision | fp16 mặc định; bf16 chỉ khi hardware hỗ trợ và áp đồng đều cho so sánh matched | Bám fp16, cho phép thay runtime có log |
| Pooling | CLS cho PhoBERT/XLM-R; masked mean last layer cho 7B | Giữ trang 3 |
| Heads | 6 binary +polarity3 +emotion7 = **8 classification heads** | Sửa lỗi bài đếm 7 heads |
| Explanation | Decoder 2×128, 4 attention heads, dropout0,1, teacher forcing, β0,3, max96 tokens | Giữ kiến trúc trang 3/13, bổ sung giới hạn token |
| Loss | Per-task BCE/CE masked và mean theo số nhãn quan sát; learned `s=log(sigma²)`, `0.5*exp(-s)*L+0.5*s`; rationale CE riêng | Sửa notation log-variance mâu thuẫn, không cho missing thành negative |
| Inference mặc định | Bỏ decoder, chỉ classification logits/probabilities | Giữ đóng góp chính của paper |
| Seeds | **17, 29, 43 — 3 seeds thật cho mọi phương pháp huấn luyện trong so sánh** | Giảm từ 5 để đáp ứng 1 tuần; phải sửa paper, không lấy mẫu Gaussian để có 5 |

Batch pha task: một batch pragmatic chính xen kẽ một batch auxiliary, auxiliary luân phiên polarity và emotion; mỗi epoch được định nghĩa bằng một lượt main-train, auxiliary lấy mẫu xác định có log/seed. Auxiliary lấy từ `data/clean/uit_vsfc/train`, `aivivn/train`, `uit_vsmec/train`, sau embargo. Không dùng ViGoEmotions-27 làm emotion-7, không fine-tune normalizer trên test. Target-only baseline và auxiliary-matched MTL control phải được báo rõ lượng nhãn/compute; không gán cho target-only baseline quyền dùng dữ liệu mà code thực tế không cho dùng.

Khi freeze sau privacy edit/replacement, dùng snapshot `data/final/v1/auxiliary_train/` mà công cụ xuất và kiểm lại cross-source/near trước training; không tiếp tục dùng một snapshot auxiliary cũ đã hết tương thích với candidate mới.

Trong nhóm auxiliary-matched, baseline MTL-no-rationale và ViPragSent cùng số batch, data loader, label exposure và optimizer schedule; chỉ khác loss/decoder được ablate. Baseline 7B SFT phải được cấp cùng pool train/auxiliary hợp lệ và mask/target schema của task; không chỉ huấn luyện baseline bằng ít dữ liệu hơn mà giấu trong mô tả.

**Retention không được dùng head chưa train:** Table 3 mới gồm PhoBERT-MTL-no-rationale, XLM-R auxiliary-matched (8 heads, fixed task weights, không rationale), Sailor/Vistral SFT có target polarity/emotion, GPT0/8-shot và các full model tương ứng. PhoBERT target-only 6 heads và sáu ST models vẫn ở main pragmatic table nhưng không tự có emotion/polarity retention score; không thêm các fine-tune riêng ngoài inventory rồi giấu compute. Đây là điều chỉnh rõ so với hàng baseline chưa đủ protocol của Table 3 cũ. Với AIVIVN, chỉ cho phép positive/negative: các model có head3 dùng hai logits signed rồi renormalize để binary evaluation; áp cùng quy tắc cho mọi model, không bỏ mẫu bị dự đoán neutral để nâng điểm.

## 6. Rationale/teacher và các regime mơ hồ trong bản cũ

Chọn teacher **`gpt-4o-mini-2024-07-18`**, temperature0/top_p1, output tối đa160 tokens; input train text đã privacy-review +gold pragmatic/polarity đã khóa. Snapshot có trong [catalog model chính thức](https://platform.openai.com/docs/models/gpt-4o-mini); quyền tài khoản/server phải xác nhận trước khi khởi động experiment window. Chưa gọi API, chưa gửi corpus ra dịch vụ ngoài, chưa chi API trong lần này.

Prompt yêu cầu 1–2 câu Việt, cue có trong input, không bịa context, không lặp nguyên văn, không xuất nhãn. Lưu model ID, full prompt/template hash, decoding, token usage, output và review. Cùng một bộ rationale train được dùng lại giữa seed để không sinh thêm một nguồn biến thiên không kiểm soát.

Audit 421 mẫu khi train=8.412, sampling hash cố định. Reject mẫu đã biết sai và mask explanation loss ở mẫu đó; nếu tỷ lệ lỗi audit >5%, sửa generator và audit lại trước dùng hoặc kiểm toàn bộ. Không suy tỷ lệ rejected toàn bộ từ sample; không thay classification gold bởi rationale. Quy tắc chi tiết tại `annonator/03_rationale_audit/README.md`.

**Chốt bỏ hai hàng `CoT-only` và `explanation-only` mơ hồ khỏi core main comparison trong bản chạy một tuần.** Appendix B yêu cầu rationale không chứa nhãn, còn Section 3–4 cần deterministic parser đọc nhãn từ rationale; hai regime còn gần như trùng. Không chế parser kém để tạo baseline thua, và không âm thầm chèn gold-label prefix vào decoder rồi gán gain đó cho “rationale”. Giữ đóng góp chính training-only rationale, ablation bỏ rationale và control hard-label distillation. Nếu muốn nghiên cứu generation-at-inference về sau, phải version hóa task/output/parser và ngân sách riêng trước test.

Điều kiện source/API không cho dùng teacher ngoài thì **không tự đổi teacher** để vẫn giữ nguyên claim trong paper. Có thể chạy nhóm baseline classification trong thời gian chuẩn bị, nhưng full-rationale experiment phải chờ một protocol teacher hợp lệ; đây là dependency thực, không được điền kết quả giả.

## 7. Run matrix và giới hạn 168 giờ

`one_week_protocol.json` là bản máy đọc được. Không chạy grid rộng, không chạy 5 seeds và không quét low-resource cho cả 7B như kế hoạch cũ.

| Nhóm | Số checkpoint | Vai trò |
|---|---:|---|
| PhoBERT single-task: 6 phenomenon ×3 seeds | 18 | Baseline single-task của paper; ghi đúng tổng compute của 6 model |
| PhoBERT multilabel ×3 | 3 | Baseline encoder trực tiếp |
| ViPragSent-PhoBERT full ×3 | 3 | Phương pháp chính, so cùng backbone |
| XLM-R-large multilabel ×3 | 3 | Baseline multilingual |
| 6 cấu hình ablation PhoBERT mới ×3 | 18 | Bỏ emotion, bỏ polarity, bỏ rationale, bỏ uncertainty, no-aux pragmatic-only giữ uncertainty, hard-label distillation |
| Low-resource: 2 model ×2 budget mới ×3 | 12 | PhoBERT multilabel/full; full-budget checkpoints dùng lại main |
| Sailor SFT, Vistral SFT, ViPragSent-Vistral ×3 | 9 | Nhóm 7B được giữ hoặc hoãn **cả nhóm**, không chỉ bỏ baseline khó thắng |
| GPT-4o-mini zero/8-shot | Không phải checkpoint GPU | API evaluation cùng test; deterministic không được gọi là 3 training seeds |
| **Tổng tối đa thiết kế** | **66** | 54 PhoBERT +3 XLM-R +9 QLoRA |

`-multi-task` dùng baseline single-task đúng recipe nếu tương đương; không tự thêm một run trùng để tăng thống kê. Hình 6 chỉ vẽ dev curves của full và no-rationale, bỏ curve CoT-only không có định nghĩa thực thi hợp lệ. Figure 3 dùng cùng PhoBERT, không ghép Vistral với PhoBERT để gọi là ablation.

### Budget gate trước test

Chốt tối đa **144 giờ planned +24 giờ reserve =168 giờ**. Trong planned đã dành 6 giờ setup/benchmark và 18 giờ cho API/teacher audit/evaluation/logs, tận dụng chạy chồng lịch với GPU khi được. Đây là ngân sách, không phải thời gian đo trên GPU hiện tại.

Trên server: warmup rồi đo 100–200 optimizer steps trên train/dev cho từng family, đúng sampler/length/microbatch và decoder nặng nhất; ngoại suy full-run theo số step thật, cộng validation/checkpoint. Điền `benchmark_TEMPLATE.json` thành file đo thật, không điền F1 giả. Sau đó:

```bash
python codex/scripts/budget_gate.py --benchmark measured_benchmark.json --output locked_schedule.json
```

Gate chọn cố định trước test:

1. Nếu `54*t_PhoBERT +3*t_XLMR +9*t_7B +24h <=144h`, chạy đủ full scope 3 seeds.
2. Nếu vượt 144h, hoãn đồng loạt Sailor SFT/Vistral SFT/full Vistral; chạy core encoder, giữ baseline XLM-R và cả GPT prompts, đầy đủ ablation/low-resource đã chốt. Paper lúc đó chỉ claim phạm vi đã chạy, không nói thắng 7B chưa đo.
3. Nếu ngay core cũng vượt 144h, gate từ chối mở experiment window. Phải tối ưu pipeline/throughput hoặc version một run scope nhỏ hơn **trước test**; không hứa hoàn thành sai sự thật. Không giảm riêng epoch/seed của baseline để dành GPU cho ViPragSent.

Ví dụ **chỉ để tính budget**, không phải benchmark: nếu một run PhoBERT=1,2h, XLM-R=2h, 7B=4h thì planned=130,8h, còn 37,2h đến hạn168h. Nếu PhoBERT=1,5h, XLM-R=3h, 7B=6h thì planned full=168h vượt ngưỡng144h nên gate chọn core=114h. Không dùng những con số ví dụ này làm Table 5.

Orchestrator trên server phải ghi thời điểm bắt đầu/deadline UTC, không mở run nếu dự kiến không xong trước deadline và dừng ở 168h; checkpoint dang dở được đánh failed/incomplete, không báo như run đã hoàn tất. Nếu tốc độ thực chệch đáng kể so với benchmark, báo compute-limited và công bố nhóm run thiếu; không chọn nhóm bỏ dựa trên test score.

### Lịch một tuần

| Ngày | Công việc |
|---|---|
| Trước ngày 1 | Gold nhãn người hoàn tất, privacy/source terms hợp lệ, model/tokenizer revisions và API access sẵn, không còn unresolved dataset |
| 1 | Setup/throughput, khóa schedule trước test; sinh teacher/audit theo kế hoạch, chạy baseline encoder song song khi phù hợp |
| 2–3 | Main PhoBERT/XLM-R và ablation có kiểm soát; chọn checkpoint/threshold bằng dev |
| 3–5 | Nhóm 7B nếu được gate giữ; low-resource PhoBERT chạy theo ưu tiên đã khóa |
| 6 | Khóa toàn bộ artifacts; test/API evaluation, bootstrap/ECE/cost; không tuning tiếp bằng test |
| 7 | Phân tích lỗi/qualitative, đồng bộ số/bảng/hình/ledger, kiểm tra reproducibility; không vượt168h |

Giờ người cần cho gold annotation vẫn là công việc riêng có thật. Nếu muốn cả gán nhãn +nghiên cứu +viết bài xong trong 7 ngày thì scope 12.622 mẫu này không đáp ứng với chỉ hai người; không ghi lại “14 tuần đã thực hiện” từ PDF như bằng chứng đã có.

## 8. Low-resource, metric và fairness đã chốt

- Budget sarcasm-positive: **64, 256 và toàn bộ positives train có thật**, nested subset cùng IDs giữa model/seed; bỏ mức không khả thi hoặc trùng. Không có 2.048 positives thì không vẽ 2.048.
- Giữ dev/test cố định. Với positives không thuộc budget, mask toàn bộ pragmatic labels **và rationale/teacher-hard-label/derived pragmatic supervision** của chúng ở mọi model; không chuyển thành sarcasm=0 và không cho explanation hoặc head pragmatic khác tiết lộ nhãn còn bị giấu. Giữ cùng tập negatives và auxiliary bên ngoài ở mỗi cặp so sánh. Công bố đây là target-label scarcity với auxiliary có sẵn, không phải mọi annotation đều có cùng chi phí.
- Primary: macro-F1 hai lớp cho từng phenomenon, rồi mean 6 phenomenon. Báo positive-class P/R/F1/support để không che rare-class failure.
- Threshold mỗi head chỉ chọn trên dev, cùng grid `[.2,.3,.4,.5,.6,.7,.8]` cho mọi binary classifier. Tie chọn threshold gần0,5; nếu còn tie chọn giá trị nhỏ hơn. GPT output hard labels được báo đúng chế độ, không tuning threshold giả.
- 1.000 paired bootstrap, paired IDs giữa hai model; báo CI của chênh lệch. Báo riêng SD/giá trị 3 seeds và cách resampling; không giả 3 seed là 5.
- Chốt bootstrap paired-hierarchical: cùng ID resampling và cùng seed-index resampling giữa các model huấn luyện; GPT deterministic là một output set cố định, không tạo ba seed giả. Comparison kiến trúc chính là full-PhoBERT vs MTL-no-rationale. Các phép so macro-pragmatic full với toàn bộ baseline đã đăng ký dùng Holm correction trong cùng family; per-phenomenon là phân tích phụ có support/CI rõ, không chọn riêng ô thuận lợi để tuyên bố thắng toàn bộ.
- ECE top-label confidence trên polarity3, 10 equal-width bins; N từ đúng prediction list. Confusion polarity **3×3**, mỗi phenomenon có binary confusion riêng; bỏ 6 composite classes chưa định nghĩa trong Figure 5.
- GPT 8-shot: đúng 8 train demonstrations do quy tắc cố định từ gold train, coverage phenomenon và controls nếu có; version prompt/demos trước test. Không dùng test examples hoặc rationale test có gold. Nếu dữ liệu không có đủ loại để cover, ghi rõ thay vì tạo ví dụ giả rồi gọi là train gold.
- Report cùng split/text view/hashes và available labels cho mọi baseline. Không dùng original full public test cho một model và cleaned subset cho model khác.
- Chỉ kết luận ViPragSent tốt hơn ở comparison có điểm/CI thật. Nếu baseline mạnh hơn ở một phenomenon hoặc nguồn public, ghi nguyên kết quả; không loại seed, sample hay baseline đó.

## 9. Những sửa đổi bản thảo phải làm sau khi có thực nghiệm thật

| Phần | Sửa đã chốt |
|---|---|
| Abstract/intro/conclusion | Tổng12.622 vs8.412 train; nguồn reannotation thật; 3 seeds; mọi delta/ECE viết từ kết quả thật |
| Data/Table1/ethics | Thay fresh scrape2025/platform quotas bằng provenance thực; AIVIVN binary/internal holdout; terms từng nguồn, số sau lọc và human protocol thực |
| Method | 8 classification heads, log-variance đúng; inference bỏ rationale; decoder target rationale-only |
| Baselines/Table2 | Giữ nhóm baseline hợp lệ theo locked schedule; bỏ hai regime CoT-only/explanation-only chưa nhất quán; không claim model được hoãn |
| Table3 | Tách ordinary polarity khỏi emotion; ghi view clean/internal đúng phạm vi, không ép AIVIVN3 |
| Table4/Figure3 | Cùng backbone và split; delta từ ablation thật; no-aux không đồng thời bỏ uncertainty trừ khi ghi là biến thể riêng |
| Figure4 | Hai model PhoBERT, ba mức budget khả thi, IDs/nested masks được lưu |
| Figure5–7 | Confusion đúng task/denominator; dev curves thay test curves; ECE từ probabilities, không từ target hardcode |
| Figure8/analysis | Case thật hoặc minh họa được ghi đúng nguồn và quyền; phân tích cả lỗi bất lợi cho ViPragSent |
| Appendix/ledger/cost | 3 seed logs thật; script/hash/checkpoint/data manifests; ledger trỏ đúng key/run; bỏ số compute/annotation/IAA giả |

Không sửa bản PDF/LaTeX trong lần chuẩn bị dataset này. `report.md` trước đó giữ như hồ sơ audit; `resolve.md` này là quyết định mới có ưu tiên khi khác kế hoạch cũ.

## 10. Điều kiện chuyển sang server

- [ ] Đọc `data/audit/validation.json` và xác nhận lượt kiểm mới nhất PASS trong đúng scope.
- [ ] Hoàn thành privacy review, nhãn A/B, phân xử và replacements theo version; freeze đủ12.622 gold, split8412/2104/2106.
- [ ] Rerun decontamination sau mọi edit/replacement, không dùng auxiliary train cũ nếu candidate đổi.
- [ ] Xác nhận model/card revisions, driver/CUDA và throughput trên GPU thực; dùng budget gate trước test.
- [ ] Có teacher/API route hợp lệ và người audit; HF_TOKEN chỉ dùng HF, không thay API key khác.
- [ ] Train/eval code được triển khai trên server đúng protocol; hiện gói này chuẩn bị dữ liệu và công cụ annotation, chưa có kết quả mô hình mới.

Các thông số khoa học, nhãn, scope và quy tắc xử lý thiếu đã được chốt ở trên. Những ô còn chờ là **kết quả công việc người thật hoặc phép đo chưa chạy**, không phải lý do để tự điền số hay khẳng định ViPragSent đã đứng đầu.
