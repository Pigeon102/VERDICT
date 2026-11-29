# Kết quả (sinh tự động bởi `experiments/verdict/make_tables.py`)

## T1. VLM đơn (test)

| Model | Ontology | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Áp cho đường mình BA (coverage) | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | không | 0.382 | 0.012 [0.000, 0.031] | 0.000 | 0.705 (0.39) | vlm_alone_noonto_q4b_test |
| Qwen3.5-4B | có | 0.273 | 0.059 [0.006, 0.126] | 0.073 | 0.969 (0.31) | vlm_alone_onto_q4b_test |
| Qwen3.5-9B | không | 0.182 | 0.032 [0.005, 0.070] | 0.036 | 0.682 (0.30) | vlm_alone_noonto_q9b_test |
| Qwen3.5-9B | có | 0.291 | 0.074 [0.021, 0.122] | 0.091 | 0.971 (0.40) | vlm_alone_onto_q9b_test |
| Qwen3.8-27B (NVFP4) | không | 0.291 | 0.032 [0.009, 0.070] | 0.018 | 0.765 (0.34) | vlm_alone_noonto_q27b_test |
| Qwen3.8-27B (NVFP4) | có | 0.218 | 0.093 [0.036, 0.157] | 0.127 | 0.885 (0.29) | vlm_alone_onto_q27b_test |
| Gemma-4-E4B | không | 0.073 | 0.000 [0.000, 0.000] | 0.000 | 0.400 (0.07) | vlm_alone_noonto_gemma4e4b_test |
| Gemma-4-E4B | có | 0.073 | 0.000 [0.000, 0.001] | 0.000 | 0.686 (0.15) | vlm_alone_onto_gemma4e4b_test |
| Idefics3-8B | không | 0.255 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.35) | vlm_alone_noonto_idefics3_test |
| Idefics3-8B | có | 0.036 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.04) | vlm_alone_onto_idefics3_test |
| LLaVA-OneVision-7B | không | 0.127 | 0.036 [0.000, 0.086] | 0.018 | 0.500 (0.11) | vlm_alone_noonto_llavaov7b_test |
| LLaVA-OneVision-7B | có | 0.491 | 0.029 [0.006, 0.058] | 0.000 | 0.500 (0.49) | vlm_alone_onto_llavaov7b_test |
| InternVL3.5-8B | không | 0.018 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.04) | vlm_alone_noonto_internvl35_8b_test |
| InternVL3.5-8B | có | 0.000 | 0.000 [0.000, 0.000] | 0.000 | – (0.01) | vlm_alone_onto_internvl35_8b_test |

## T2. So sánh chính (test; ngưỡng P(nút giao) khớp tỉ lệ nền của train, không dùng nhãn)

| Phương pháp | Recall | Zone IoU đầu–cuối (mean ± sd; CI seed 0) | Đúng @IoU0,5 | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA | AUROC nút giao (mean ± sd) | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Perception + luật (không VLM) | 0.836 | 0.515 ± 0.000; [0.387, 0.640] | 0.527 | 0.619 | 0.286 | 1/25 | 0.500 | – | 1 run |
| VLM + perception, zero-shot (văn bản) | 0.836 | 0.449 ± 0.000; [0.349, 0.556] | 0.418 | 0.535 | 0.023 | 1/25 | 0.942 | 0.833 ± 0.000 | 1 run |
| LoRA, kênh văn bản | 0.836 | 0.455 ± 0.034; [0.360, 0.611] | 0.449 | 0.459 | 0.163 | 1/25 | 0.963 | 0.786 ± 0.011 | 3 run |
| LoRA, perception viết thành chữ (khớp thông tin) | 0.836 | 0.473 ± 0.010; [0.354, 0.581] | 0.461 | 0.541 | 0.089 | 1/25 | 0.963 | 0.790 ± 0.008 | 3 run |
| Latent v2, MLP | 0.836 | 0.496 ± 0.033; [0.407, 0.634] | 0.497 | 0.533 | 0.170 | 1/25 | 0.963 | 0.775 ± 0.013 | 3 run |
| Latent v2, encoder | 0.836 | 0.446 ± 0.015; [0.351, 0.555] | 0.418 | 0.467 | 0.119 | 1/25 | 0.963 | 0.783 ± 0.004 | 3 run |
| Latent v3b, adapter nút giao + chèn giữa tầng | 0.836 | 0.469 ± 0.048; [0.296, 0.526] | 0.455 | 0.518 | 0.096 | 1/25 | 0.963 | 0.790 ± 0.009 | 3 run |
| Latent v3b + chưng cất từ text | 0.836 | 0.492 ± 0.000; [0.364, 0.609] | 0.491 | 0.578 | 0.089 | 1/25 | 0.963 | 0.793 ± 0.000 | 1 run |

### T2b. Latent so với văn bản (paired clip bootstrap, ghép theo seed; hiệu A − B [CI95] p)

| A | B | Δ Zone IoU | Δ AUROC nút giao |
| --- | --- | --- | --- |
| Latent v2, MLP | LoRA, perception viết thành chữ (khớp thông tin) | +0.024 [-0.014, +0.073] p=0.362 | -0.015 [-0.036, -0.000] p=0.049 |
| Latent v2, MLP | LoRA, kênh văn bản | +0.041 [+0.021, +0.060] p=0.0 | -0.011 [-0.025, +0.008] p=0.248 |
| Latent v2, encoder | LoRA, perception viết thành chữ (khớp thông tin) | -0.027 [-0.068, +0.009] p=0.209 | -0.007 [-0.032, +0.011] p=0.401 |
| Latent v2, encoder | LoRA, kênh văn bản | -0.010 [-0.042, +0.025] p=0.568 | -0.002 [-0.018, +0.015] p=0.881 |
| Latent v3b, adapter nút giao + chèn giữa tầng | LoRA, perception viết thành chữ (khớp thông tin) | -0.004 [-0.035, +0.029] p=0.802 | +0.001 [-0.016, +0.013] p=0.892 |
| Latent v3b, adapter nút giao + chèn giữa tầng | LoRA, kênh văn bản | +0.014 [-0.016, +0.045] p=0.363 | +0.005 [-0.016, +0.030] p=0.6 |
| Latent v3b + chưng cất từ text | LoRA, perception viết thành chữ (khớp thông tin) | +0.016 [-0.026, +0.073] p=0.586 | -0.009 [-0.035, +0.012] p=0.426 |
| Latent v3b + chưng cất từ text | LoRA, kênh văn bản | -0.003 [-0.029, +0.029] p=0.84 | +0.001 [-0.018, +0.027] p=0.844 |

## T5. Kiểm tra kênh latent có được dùng không (test; cùng model, thay token lúc suy luận)

| Model | Zone IoU bình thường / rỗng / xáo | AUROC bình thường / rỗng / xáo | Δ AUROC bình thường − rỗng |
| --- | --- | --- | --- |
| hub_enc_rb2 | 0.460 / 0.465 / 0.460 | 0.783 / 0.781 / 0.786 | +0.002 [-0.010, +0.012] p=0.815 |
| hub_enc_rb2_s1 | 0.424 / 0.418 / 0.449 | 0.779 / 0.774 / 0.779 | +0.005 [-0.007, +0.017] p=0.424 |
| hub_enc_rb2_s2 | 0.453 / 0.440 / 0.424 | 0.787 / 0.773 / 0.776 | +0.014 [-0.003, +0.046] p=0.147 |
| hub_v3b_rb2 | 0.411 / 0.448 / 0.382 | 0.778 / 0.784 / 0.778 | -0.006 [-0.013, -0.001] p=0.032 |

## T6. Kiểm định cho các claim (test, paired clip bootstrap, hiệu A − B [CI95] p)

| Claim | A | B | Δ Zone IoU | Δ kết thúc sớm (thấp hơn là tốt) | Δ tỉ lệ biển vàng trả lời đúng "áp cho đường mình" |
| --- | --- | --- | --- | --- | --- |
| ontology giúp VLM đơn (4B) | vlm_alone_onto_q4b_test | vlm_alone_noonto_q4b_test | +0.047 [-0.011, +0.117] p=0.14 | +0.545 [+0.300, +0.889] p=0.002 | +0.075 [-0.045, +0.176] p=0.229 |
| ontology giúp VLM đơn (9B) | vlm_alone_onto_q9b_test | vlm_alone_noonto_q9b_test | +0.042 [-0.027, +0.099] p=0.235 | +0.150 [-0.524, +0.667] p=0.573 | +0.175 [+0.093, +0.260] p=0.0 |
| ontology giúp VLM đơn (27B) | vlm_alone_onto_q27b_test | vlm_alone_noonto_q27b_test | +0.061 [+0.007, +0.118] p=0.02 | +0.444 [+0.143, +0.750] p=0.019 | +0.013 [-0.059, +0.072] p=0.897 |
| perception giúp VLM 4B (thí nghiệm 2) | vlm_perc_text_q4b_test_v3 | vlm_alone_onto_q4b_test | +0.390 [+0.303, +0.492] p=0.0 | -0.522 [-0.844, -0.286] p=0.002 | +0.475 [+0.377, +0.594] p=0.0 |
| 4B + perception hơn VLM đơn 27B | vlm_perc_text_q4b_test_v3 | vlm_alone_onto_q27b_test | +0.355 [+0.250, +0.462] p=0.0 | -0.421 [-0.750, -0.100] p=0.02 | +0.525 [+0.441, +0.597] p=0.0 |
| VLM thêm gì so với perception + luật | vlm_perc_text_q4b_test_v3 | perc_rules_cls_test | -0.066 [-0.183, +0.073] p=0.322 | -0.263 [-0.438, -0.130] p=0.0 | +0.188 [+0.059, +0.308] p=0.005 |

"Áp cho đường mình" ở T6: tỉ lệ biển vàng (có nhãn yes / no) được trả lời đúng; không trả lời = sai (khác BA ở T1 / T2, vốn chỉ tính trên biển đã trả lời).

## T9. Thí nghiệm 2 theo model: VLM đơn (có ontology) so với VLM + perception (test, zero-shot)

| Model | VLM đơn: Zone IoU | VLM + perception: Zone IoU [CI] | Δ [CI95] p | Kết thúc sớm | Áp cho đường mình BA | AUROC nút giao | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | 0.059 | 0.449 [0.349, 0.556] | +0.390 [+0.303, +0.492] p=0.0 | 0.023 | 0.942 | 0.833 | vlm_perc_text_q4b_test_v3 |
| Qwen3.5-9B | 0.074 | 0.449 [0.327, 0.569] | +0.376 [+0.258, +0.504] p=0.0 | 0.067 | 0.963 | 0.798 | vlm_perc_text_q9b_test |
| Qwen3.8-27B (NVFP4) | 0.093 | 0.424 [0.298, 0.543] | +0.331 [+0.208, +0.435] p=0.0 | 0.067 | 0.979 | 0.775 | vlm_perc_text_q27b_test |
| Gemma-4-E4B | 0.000 | 0.498 [0.404, 0.599] | +0.498 [+0.404, +0.598] p=0.0 | 0.089 | 0.752 | 0.802 | vlm_perc_text_gemma4e4b_test |
| Idefics3-8B | 0.000 | 0.015 [0.000, 0.053] | +0.015 [+0.000, +0.053] p=0.71 | 1.000 | 0.524 | 0.707 | vlm_perc_text_idefics3_test |
| LLaVA-OneVision-7B | 0.029 | 0.458 [0.366, 0.537] | +0.429 [+0.335, +0.511] p=0.0 | 0.067 | 0.884 | 0.783 | vlm_perc_text_llavaov7b_test |
| InternVL3.5-8B | 0.000 | 0.394 [0.292, 0.509] | +0.394 [+0.292, +0.508] p=0.0 | 0.133 | 0.952 | 0.743 | vlm_perc_text_internvl35_8b_test |

## T10. Ablation: điểm kết thúc được quyết định thế nào (test; cùng perception, cùng câu trả lời VLM)

| Cách quyết điểm kết thúc | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp BA | Δ IoU so với VERDICT | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Không suy luận phạm vi: độ dài hằng số W = trung vị train (17,9 s) | 0.412 [0.320, 0.494] | 0.114 | 0.386 | 1/25 | 0.942 | -0.036 [-0.152, +0.061] p=0.494 | const_extent_test |
| VLM tự quyết điểm kết thúc theo luật truy xuất từ ontology (không ASP) | 0.018 [0.010, 0.031] | 0.000 | 0.023 | 1/25 | 0.942 | -0.430 [-0.532, -0.333] p=0.0 | llm_end_q4b_test |
| Không ASP: nút giao xác nhận đầu tiên, không kiểm nhất quán (T3) | 0.465 [0.366, 0.569] | 0.545 | 0.023 | 1/25 | 0.942 | +0.017 [-0.001, +0.058] p=0.666 | (T3, no_asp) |
| VERDICT: ASP chọn sự kiện kết thúc hợp lệ sớm nhất, có kiểm và abstain | 0.449 [0.349, 0.556] | 0.535 | 0.023 | 1/25 | 0.942 | – | vlm_perc_text_q4b_test_v3 |

## T11. Ablation đầu vào của VLM trong hệ chính (test, Qwen3.5-4B, cùng perception)

| Biến thể | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Áp BA | AUROC nút giao | Δ IoU so với VERDICT | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bỏ luật sinh từ ontology khỏi prompt (ASP vẫn dùng ontology) | 0.217 [0.129, 0.328] | 0.391 | 0.087 | 0.587 | 0.802 | -0.232 [-0.324, -0.141] p=0.0 | abl_norules_test |
| Bỏ ảnh: VLM chỉ đọc gói perception dạng văn bản | 0.427 [0.301, 0.542] | 0.289 | 0.222 | 0.963 | 0.678 | -0.021 [-0.128, +0.063] p=0.674 | abl_noimages_test |
| Idefics3-8B + perception, ảnh 728 px (kiểm cấu hình 364 px) | 0.000 [0.000, 0.000] | – | – | 0.500 | 0.751 | -0.449 [-0.555, -0.349] p=0.0 | vlm_perc_text_idefics3_hr_test |
| VERDICT (đầy đủ) | 0.449 [0.349, 0.556] | 0.535 | 0.023 | 0.942 | 0.833 | – | vlm_perc_text_q4b_test_v3 |

## T8. Metric từng bước còn lại của METRICS.md (test)

| Phương pháp | Quan hệ đúng (cặp vàng có cả hai biển được ghép) | Quan hệ đúng khi cả hai mã đúng | Phủ quan hệ | Loại biển phụ đúng, đầu–cuối (biển phụ đã duyệt, biển chính được ghép) | AURC (thấp hơn là tốt) | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Perception + luật | 1/10 = 0.1 | 1/4 | 10/17 | – (không hỏi biển phụ) | 0.237 | perc_rules_cls_test |
| VLM + perception zero-shot | 5/10 = 0.5 | 2/4 | 10/17 | 6/27 = 0.222 | 0.277 | vlm_perc_text_q4b_test_v3 |
| VLM + perception zero-shot + P5 v3 | 5/10 = 0.5 | 2/4 | 10/17 | 5/27 = 0.185 | 0.359 | abl_plates3_test |
| LoRA văn bản | 5/10 = 0.5 | 2/4 | 10/17 | – (không hỏi biển phụ) | 0.222 | hub_text_rb2_test |
| LoRA serial2 | 5/10 = 0.5 | 2/4 | 10/17 | – (không hỏi biển phụ) | 0.257 | hub_serial2_rb2_test |
| Latent v2 MLP | 2/10 = 0.2 | 1/4 | 10/17 | – (không hỏi biển phụ) | 0.187 | hub_mlp_rb2_test |
| Latent v2 encoder | 5/10 = 0.5 | 2/4 | 10/17 | – (không hỏi biển phụ) | 0.349 | hub_enc_rb2_test |
| Latent v3b | 5/10 = 0.5 | 2/4 | 10/17 | – (không hỏi biển phụ) | 0.395 | hub_v3b_rb2_test |
| VLM đơn 27B có ontology | – (không có ASP quan hệ) | – | 0/17 | – (không hỏi biển phụ) | 0.231 | vlm_alone_onto_q27b_test |

Lỗi quan hệ đến từ đầu vào của ASP, không từ ASP: nhầm mã P.130 ↔ P.131a (chồng lấp thành bổ sung), thứ tự điểm đi ngang bị đảo, hoặc hai biển có cùng điểm đi ngang. Cột "khi cả hai mã đúng" tách phần này ra.

Quan hệ vàng của test chỉ có chồng lấp và bổ sung (0 bác bỏ). Biển phụ: nhãn đã duyệt ánh xạ về từ vựng của form (S.508 → time, S.505a → vehicle, S.509 / khác → text, S.501 / S.503 → other).

## T7. Độ nhạy theo biên 1 s giữa điểm đi ngang và điểm kết thúc (test; **làm sau khi đã thấy test**, AUDIT B8)

Biên 1 s là giá trị của mọi run đã báo; 0 s làm bộ chọn điểm kết thúc khớp với `zone.lp` (mọi sự kiện sau điểm bắt đầu đều hợp lệ). Lắp ráp lại từ câu trả lời đã lưu, cùng ngưỡng; Perception + luật chạy lại với `--end_margin 0`.

| Run | Zone IoU biên 1 s (đã báo) | Zone IoU biên 0 s | Abstain "bỏ qua sự kiện sớm hơn" 1 s → 0 s |
| --- | --- | --- | --- |
| vlm_perc_text_q4b_test_v3 | 0.449 | 0.449 | 1 → 0 |
| hub_text_rb2_test | 0.495 | 0.496 | 1 → 0 |
| hub_text_rb2_s1_test | 0.412 | 0.412 | 2 → 0 |
| hub_text_rb2_s2_test | 0.459 | 0.459 | 1 → 0 |
| hub_serial2_rb2_test | 0.477 | 0.477 | 1 → 0 |
| hub_serial2_rb2_s1_test | 0.459 | 0.459 | 1 → 0 |
| hub_serial2_rb2_s2_test | 0.483 | 0.483 | 1 → 0 |
| hub_mlp_rb2_test | 0.531 | 0.532 | 2 → 0 |
| hub_mlp_rb2_s1_test | 0.505 | 0.506 | 1 → 0 |
| hub_mlp_rb2_s2_test | 0.453 | 0.453 | 1 → 0 |
| hub_enc_rb2_test | 0.460 | 0.461 | 1 → 0 |
| hub_enc_rb2_s1_test | 0.424 | 0.425 | 1 → 0 |
| hub_enc_rb2_s2_test | 0.453 | 0.453 | 2 → 0 |
| hub_v3b_rb2_test | 0.411 | 0.411 | 1 → 0 |
| hub_v3b_rb2_s1_test | 0.530 | 0.530 | 2 → 0 |
| hub_v3b_rb2_s2_test | 0.466 | 0.467 | 1 → 0 |
| perc_rules_cls_test | 0.515 | 0.525 | 8 → 0 |

## T3. Ablation (test, từ câu trả lời đã lưu của `vlm_perc_text_q4b_test_v3`)

| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Đầy đủ | 0.836 | 0.449 | 0.418 | 1/25 | 0.942 |
| Không ASP / ontology | 0.836 | 0.465 | 0.436 | 1/25 | 0.942 |
| Bắt đầu từ lúc thấy biển | 0.636 | 0.290 | 0.291 | 1/25 | 0.931 |
| Không abstain | 0.836 | 0.449 | 0.418 | 1/25 | 0.942 |
| Không quy tắc quan hệ | không đổi vùng trên dữ liệu này (0 ca bác bỏ) | | | | |

## T4. Độ nhạy theo cổng ghép (test, Zone IoU đầu–cuối)

| Run | cổng 5 s | cổng 15 s |
| --- | --- | --- |
| vlm_alone_onto_q4b_test | 0.059 | 0.059 |
| vlm_alone_onto_q27b_test | 0.093 | 0.106 |
| perc_rules_cls_test | 0.515 | 0.512 |
| hub_enc_rb2_test | 0.460 | 0.435 |
| hub_text_rb2_test | 0.495 | 0.479 |
