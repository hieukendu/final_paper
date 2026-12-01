# Số liệu dữ liệu thực tế đã chuẩn bị

Ngày kiểm tra: 01/12/2026. Nguồn số: `audit/data_quality.json`, `manifests/downloads.json`, không phải số trong PDF.

| Dataset / split | Normalized (giữ source) | Clean sau QC / embargo |
|---|---:|---:|
| aivivn/dev | 1,534 | 1,501 |
| aivivn/official_test_unlabeled | 10,981 | 10,796 |
| aivivn/test | 1,639 | 1,629 |
| aivivn/train | 12,914 | 12,504 |
| uit_vsfc/dev | 1,583 | 1,572 |
| uit_vsfc/test | 3,166 | 3,160 |
| uit_vsfc/train | 11,426 | 11,255 |
| uit_vsmec/dev | 686 | 617 |
| uit_vsmec/test | 693 | 691 |
| uit_vsmec/train | 5,548 | 688 |
| vigoemotions/dev | 2,066 | 1,987 |
| vigoemotions/test | 2,067 | 2,064 |
| vigoemotions/train | 16,531 | 2,281 |
| vihos/dev | 1,106 | 947 |
| vihos/test | 1,106 | 1,100 |
| vihos/train | 8,844 | 7,177 |
| vihsd/dev | 2,672 | 2,466 |
| vihsd/test | 6,680 | 6,513 |
| vihsd/train | 24,048 | 19,221 |
| viisa/test | 302 | 297 |
| vilexnorm/dev | 1,050 | 1,050 |
| vilexnorm/test | 1,045 | 1,045 |
| vilexnorm/train | 8,372 | 8,363 |

**Tổng corpus chuẩn:** 126,059 bản ghi trước dedup/quarantine; 98,924 ở clean views, gồm train/dev/test/unlabeled khác nhau. Không cộng clean rows để gọi đó là số main gold.

## Corpus giao nhãn

- Main: 12,622; calibration riêng: 300; reserve: 2,281.
- Source main: vigoemotions=8,983, uit_vsmec=3,639.
- Mọi nhãn pragmatic mới và intended/emotion của main đều null; chưa có người trả phiếu, chưa có main train/dev/test gold.

## Dữ liệu khác đã normalize nhưng không vào gold chuẩn

| Nguồn / split | Bản ghi |
|---|---:|
| viisa_hf_unverified/train | 6,368 |
| viisa_hf_unverified/dev | 1,366 |
| viisa_hf_unverified/test | 1,364 |
| aivivn_hf_unverified/train | 14,877 |
| aivivn_hf_unverified/test | 10,094 |
| visolex_resources/train | 8,369 |
| visolex_resources/dev | 1,050 |
| visolex_resources/test | 1,042 |
| visolex_resources/unlabeled | 121,087 |

## Trạng thái nguồn tải

| Nguồn | Trạng thái | File dữ liệu/metadata đã lấy |
|---|---|---:|
| uit_vsfc | downloaded | 2 |
| uit_vsfc_parquet | downloaded | 3 |
| uit_vsmec | downloaded | 4 |
| uit_vsmec_crosscheck | downloaded | 2 |
| vigoemotions | incomplete | 1 |
| vihsd_hf | incomplete | 1 |
| vihos | downloaded | 11 |
| vilexnorm_hf | downloaded | 2 |
| viisa_hf | downloaded | 3 |
| aivivn_hf | downloaded | 3 |
| vigoemotions_github | downloaded | 10 |
| aivivn | downloaded | 7 |
| viisa | downloaded | 3 |
| vihsd | downloaded | 3 |
| vilexnorm | downloaded | 4 |
| visolex_dictionary | downloaded | 3 |
| visolex_resources | downloaded | 29 |
| uit_vsmec_author_drive | downloaded | 3 |

Hai nguồn HF tác giả còn gated được thay bằng bản GitHub công khai của chính tác giả; xem THIRD_PARTY_NOTICES. Trạng thái cached_pinned_snapshot_verified nghĩa là metadata refresh bị giới hạn nhưng byte đã tải được kiểm lại checksum, không phải dữ liệu giả.

## Kiểm tra

- `audit/validation.json`: raw SHA, ID/mask/text, blinding phiếu và cross-source exact/template/group/near kiểm độc lập.
- `audit/duplicate_edges.jsonl`: cạnh trùng và gần trùng; `confirmed_additional_near_pairs.jsonl`: cặp được phát hiện bổ sung.
- `audit/mirror_comparison.json`: khác biệt text mirror; không dùng mirror có provenance sai làm gold.
- `audit/segmentation.json`: số text/view đã word-segment thật.
- `audit/workflow_smoke_test.json`: kiểm công cụ bằng fixture trong thư mục tạm; **không phải human annotation hay model results**.
