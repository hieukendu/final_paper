# Kế hoạch hoàn thiện ViPragSent (`final_paper`)

Cập nhật: 01/12/2026. Tài liệu này tổng hợp hiện trạng đã hoàn thành và chia rõ các đầu việc còn lại dựa trên `codex/resolve.md`, `codex/one_week_protocol.json`, `data/audit/` và hiện trạng `annonator/`.

---

## Hiện trạng đã hoàn thành trên `annonator/`

1. **Rà soát PII (`annonator/00_privacy_review/review_all.csv`, `reviewer_id=PR01`)**:
   - Đã rà đủ **12.922** dòng: `keep=11.026`, `edit=1.893` (ẩn tên cá nhân thành `[PER]`, giữ nguyên emoji/slang/thái độ), `remove=3` (chỉ gồm tên cá nhân, mất nghĩa khi ẩn).
2. **Gán nhãn độc lập 2 lượt (`01_annotator_A` = `A01`, `01_annotator_B` = `B01`)**:
   - Đã hoàn tất **54 / 54 file CSV** (**25.844** lượt gán nhãn: `calibration_001` 300 mẫu + `pilot_001..004` 2.000 mẫu + `main_001..022` 10.622 mẫu).
   - **IAA trước phân xử** trên 10.839 cặp cùng `decision=label` (12.622 corpus chính):
     - Trung bình 6 cờ pragmatic: **Krippendorff's $\alpha = 0.7758$** (vượt mốc `0.71` của paper và ngưỡng `0.55` ở mọi cờ).
     - Chi tiết $\alpha$: `implicit=0.6378`, `sarcasm=0.7322`, `irony=0.7087`, `idiom=0.8179`, `code_switch=0.9331`, `mocking=0.8253`, `polarity_intended=0.8965`, `emotion=0.8520`.
3. **Phân xử bất đồng (`annonator/02_adjudicator/disagreements_all.csv`, `adjudicator_id=ADJ01`)**:
   - Đã phân xử **19.795** dòng trên **4.578** ID có bất đồng hoặc `uncertain`.
   - `record_status`: `include=380`, `exclude=1.403` (các câu thiếu ngữ cảnh bài đăng/ảnh).

---

## Phần 1: Thí nghiệm, Dữ liệu, Gán nhãn bổ sung & Lấy số liệu (Hiếu đảm nhiệm)

### 1.1. Bù mẫu dự phòng & Freeze `data/final/v1`
- [ ] Lấy **1.406** cluster từ `data/candidates/reserve.jsonl` (hiện có 2.281 mẫu) để bù cho `1.403` mẫu `exclude` + `3` mẫu `remove`.
- [ ] Rà PII, gán nhãn 2 lượt (A/B) và phân xử 1.406 mẫu bù này; xuất lại packet với `privacy_review_state=completed`.
- [ ] Chạy `python annonator/tools/annotation_workflow.py ... freeze` để tạo `data/final/v1` với split chuẩn **8.412 / 2.104 / 2.106** và `auxiliary_train/`.
- [ ] Chạy lại kiểm tra cross-source và near-duplicate trên `data/final/v1` (bao gồm kiểm tra lại 2 cặp trong `data/audit/confirmed_additional_near_pairs.jsonl`).

### 1.2. Sinh & Audit Rationale huấn luyện (`03_rationale_audit`)
- [ ] Kiểm tra quyền truy cập API `gpt-4o-mini-2024-07-18` (hoặc chốt version protocol khác nếu không khả dụng).
- [ ] Sinh rationale cho **8.412** mẫu `train` (tuyệt đối không sinh từ `dev`/`test`).
- [ ] Audit ngẫu nhiên **5%** tập train (**421** mẫu), kiểm tra `faithful`, `supported_cues`, `hallucination`; đảm bảo tỷ lệ lỗi $\le 5\%$.

### 1.3. Setup GPU ($\le 24\text{GB}$) & Budget Gate
- [ ] Cài đặt môi trường PyTorch/CUDA và xác nhận quyền truy cập 4 model trong `codex/model_registry.json`: `vinai/phobert-base`, `FacebookAI/xlm-roberta-large`, `sail/Sailor-7B-Chat`, `Viet-Mistral/Vistral-7B-Chat`.
- [ ] Chạy `codex/scripts/budget_gate.py` đo throughput thực tế trên `train`/`dev` (không dùng số giả định `470 A100-hours`).
- [ ] Chốt có chạy nhóm `heavy_matched_group` (7B QLoRA) hay hoãn đối xứng cả 3 cấu hình 7B nếu vượt trần **144 giờ** (trong tổng cửa sổ 168h).

### 1.4. Triển khai code & Chạy thực nghiệm (`3 seeds: 17, 29, 43`)
- [ ] Viết pipeline train/eval khớp `codex/one_week_protocol.json`:
  - `phobert_six_single_task` (18 ckpt)
  - `phobert_multilabel` (3 ckpt)
  - `vipragsent_phobert_full` (3 ckpt)
  - `xlmr_large_multilabel_auxiliary_matched` (3 ckpt)
  - `phobert_six_new_ablation_configs` (18 ckpt)
  - `phobert_low_resource` (`64`, `256`, `all` positives — 12 ckpt)
  - Nhóm 7B QLoRA (`sailor_7b_sft`, `vistral_7b_sft`, `vipragsent_vistral_full` — 9 ckpt, nếu qua budget gate)
  - Baseline `GPT-4o-mini` 0-shot và 8-shot
- [ ] Chọn threshold per-head trên `dev` theo lưới `[0.2..0.8]`.
- [ ] Đánh giá **1 lần duy nhất** trên `test`: macro-F1 từng cờ + trung bình 6 cờ, ECE (10 bins trên polarity 3 lớp), paired bootstrap 1000 resamples, retention trên `UIT-VSFC`, `UIT-VSMEC`, `AIVIVN` (2 logits signed cho AIVIVN), xuất `paired_test_predictions.jsonl`.

### 1.5. Phân tích sau evaluation & Hồ sơ thực tế
- [ ] Chạy `review --kind errors` cho `04_error_analysis` (tối đa 400 mẫu lỗi từ `test`).
- [ ] Chọn ví dụ định tính thực tế cho `05_qualitative_review` (tuân thủ điều khoản không tái phân phối nguyên văn của `ViGoEmotions`).
- [ ] Lưu hồ sơ thực tế về nhân sự tham gia, consent và giờ làm (nếu giữ các mục này trong paper).

---

## Phần 2: Nội dung bài báo (`08_vipragsent_emnlp/*.tex`) — Các issue từ review cần Hiếu sửa

### 2.1. Nguồn dữ liệu, số liệu corpus & license (`01_introduction.tex`, `04_experimental_setup.tex`, `08_ethics.tex`)
- [ ] Sửa `8,4k` ở abstract thành số mẫu `train` (`8.412`), tổng corpus `12.622`.
- [ ] Bỏ tuyên bố scrape mới `9.413` mẫu năm 2025, tỷ lệ `46% / 31% / 23%` và việc gộp `3.209` mẫu public-test vào corpus mới; sửa thành tái gán nhãn từ `ViGoEmotions` (`8.983`) + `UIT-VSMEC` (`3.639`) đã lọc leakage.
- [ ] Sửa mô tả `AIVIVN-2019` trong Table 1 thành binary (`pos`/`neg`, không có `neutral`) trên internal split từ tập train có nhãn.
- [ ] Sửa thông tin license: không gán `CC-BY-NC-4.0` chung cho toàn bộ corpus vì `ViGoEmotions` cấm tái phân phối.

### 2.2. Kiến trúc, loss & cấu hình huấn luyện (`03_method.tex`, `04_experimental_setup.tex`)
- [ ] Sửa số lượng classification heads từ `7` thành **8** (6 cờ binary + polarity 3 lớp + emotion 7 lớp).
- [ ] Thống nhất ký hiệu log-variance loss: `0.5 * exp(-s) * L + 0.5 * s`.
- [ ] Sửa số seeds từ `5` thành **3** (`17, 29, 43`).

### 2.3. Protocol phân xử, IAA & Appendix B (`04_experimental_setup.tex`, `07_limitations.tex`, `appendix/b_annotation_and_prompts.tex`)
- [ ] Bỏ cụm `"92% theo majority của hai người"` (thay bằng tỷ lệ đồng thuận A / B / override-both).
- [ ] Cập nhật IAA và tỷ lệ lớp thực tế sau khi bù đủ 12.622 mẫu và freeze (lưu ý `sarcasm` theo rubric chặt đang ở mức ~`1,1%`, khác mức `~9%` trong bản thảo cũ).
- [ ] Đồng bộ định nghĩa `sarcasm` vs `irony` trong Appendix B (bỏ flowchart cũ gắn cả hai với polarity flip).

### 2.4. Cập nhật bảng kết quả & phân tích thật (`05_results.tex`, `06_analysis.tex`, `09_conclusion.tex`)
- [ ] Thay toàn bộ số liệu mô phỏng bằng kết quả chạy thật: main pragmatic table, ablation, low-resource, retention (Table 3 chỉ tính trên head đã được train), error analysis, compute thực tế (thay cho `470 A100-hours`), và ví dụ định tính hợp lệ.
