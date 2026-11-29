# Kết quả (sinh tự động bởi `experiments/verdict/make_tables.py`)

## T1. VLM đơn (test)

| Model | Ontology | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Áp cho đường mình BA (coverage) | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | không | 0.364 | 0.012 [0.000, 0.032] | 0.000 | 0.714 (0.38) | vlm_alone_noonto_q4b_test |
| Qwen3.5-4B | có | 0.273 | 0.058 [0.006, 0.125] | 0.073 | 0.919 (0.33) | vlm_alone_onto_q4b_test |
| Qwen3.5-9B | không | 0.182 | 0.032 [0.000, 0.075] | 0.036 | 0.646 (0.32) | vlm_alone_noonto_q9b_test |
| Qwen3.5-9B | có | 0.309 | 0.058 [0.021, 0.092] | 0.073 | 0.941 (0.43) | vlm_alone_onto_q9b_test |
| Qwen3.8-27B (NVFP4) | không | 0.309 | 0.036 [0.013, 0.076] | 0.018 | 0.750 (0.34) | vlm_alone_noonto_q27b_test |
| Qwen3.8-27B (NVFP4) | có | 0.236 | 0.093 [0.036, 0.157] | 0.127 | 0.893 (0.30) | vlm_alone_onto_q27b_test |
| Gemma-4-E4B | không | 0.073 | 0.000 [0.000, 0.000] | 0.000 | 0.400 (0.08) | vlm_alone_noonto_gemma4e4b_test |
| Gemma-4-E4B | có | 0.054 | 0.000 [0.000, 0.001] | 0.000 | 0.661 (0.14) | vlm_alone_onto_gemma4e4b_test |
| Idefics3-8B | không | 0.291 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.39) | vlm_alone_noonto_idefics3_test |
| Idefics3-8B | có | 0.018 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.03) | vlm_alone_onto_idefics3_test |
| LLaVA-OneVision-7B | không | 0.127 | 0.036 [0.000, 0.087] | 0.018 | 0.500 (0.11) | vlm_alone_noonto_llavaov7b_test |
| LLaVA-OneVision-7B | có | 0.527 | 0.029 [0.006, 0.058] | 0.000 | 0.500 (0.51) | vlm_alone_onto_llavaov7b_test |
| InternVL3.5-8B | không | 0.018 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.04) | vlm_alone_noonto_internvl35_8b_test |
| InternVL3.5-8B | có | 0.000 | 0.000 [0.000, 0.000] | 0.000 | – (0.01) | vlm_alone_onto_internvl35_8b_test |

## T2. So sánh chính (test; ngưỡng P(nút giao) khớp tỉ lệ nền của train, không dùng nhãn)

| Phương pháp | Recall | Zone IoU đầu–cuối (mean ± sd; CI seed 0) | Đúng @IoU0,5 | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA | AUROC nút giao (mean ± sd) | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Perception + luật (không VLM) | 0.891 | 0.560 ± 0.000; [0.449, 0.672] | 0.545 | 0.600 | 0.289 | 2/24 | 0.500 | – | 1 run |
| VLM + perception, zero-shot (văn bản) | 0.891 | 0.496 ± 0.000; [0.399, 0.604] | 0.473 | 0.556 | 0.022 | 2/24 | 0.910 | 0.844 ± 0.000 | 1 run |
| LoRA, kênh văn bản | 0.891 | 0.511 ± 0.038; [0.442, 0.646] | 0.521 | 0.458 | 0.160 | 2/24 | 0.940 | 0.793 ± 0.012 | 3 run |
| LoRA, perception viết thành chữ (khớp thông tin) | 0.891 | 0.531 ± 0.010; [0.432, 0.613] | 0.533 | 0.549 | 0.083 | 2/24 | 0.940 | 0.797 ± 0.009 | 3 run |
| Latent v2, MLP | 0.891 | 0.550 ± 0.028; [0.489, 0.660] | 0.564 | 0.535 | 0.167 | 2/24 | 0.940 | 0.782 ± 0.014 | 3 run |
| Latent v2, encoder | 0.891 | 0.504 ± 0.016; [0.427, 0.595] | 0.491 | 0.479 | 0.111 | 2/24 | 0.940 | 0.791 ± 0.004 | 3 run |
| Latent v3b, adapter nút giao + chèn giữa tầng | 0.891 | 0.520 ± 0.046; [0.357, 0.566] | 0.515 | 0.521 | 0.097 | 2/24 | 0.940 | 0.798 ± 0.010 | 3 run |
| Latent v3b + chưng cất từ text | 0.891 | 0.554 ± 0.000; [0.444, 0.649] | 0.564 | 0.583 | 0.104 | 2/24 | 0.940 | 0.801 ± 0.000 | 1 run |

### T2b. Latent so với văn bản (paired clip bootstrap, ghép theo seed; hiệu A − B [CI95] p)

| A | B | Δ Zone IoU | Δ AUROC nút giao |
| --- | --- | --- | --- |
| Latent v2, MLP | LoRA, perception viết thành chữ (khớp thông tin) | +0.019 [-0.021, +0.072] p=0.472 | -0.015 [-0.037, +0.000] p=0.051 |
| Latent v2, MLP | LoRA, kênh văn bản | +0.039 [+0.021, +0.059] p=0.0 | -0.011 [-0.025, +0.007] p=0.254 |
| Latent v2, encoder | LoRA, perception viết thành chữ (khớp thông tin) | -0.027 [-0.068, +0.009] p=0.205 | -0.007 [-0.033, +0.011] p=0.398 |
| Latent v2, encoder | LoRA, kênh văn bản | -0.008 [-0.040, +0.028] p=0.662 | -0.002 [-0.018, +0.015] p=0.907 |
| Latent v3b, adapter nút giao + chèn giữa tầng | LoRA, perception viết thành chữ (khớp thông tin) | -0.011 [-0.047, +0.024] p=0.552 | +0.001 [-0.015, +0.014] p=0.929 |
| Latent v3b, adapter nút giao + chèn giữa tầng | LoRA, kênh văn bản | +0.008 [-0.022, +0.042] p=0.62 | +0.006 [-0.016, +0.030] p=0.569 |
| Latent v3b + chưng cất từ text | LoRA, perception viết thành chữ (khớp thông tin) | +0.019 [-0.019, +0.074] p=0.499 | -0.009 [-0.037, +0.012] p=0.401 |
| Latent v3b + chưng cất từ text | LoRA, kênh văn bản | +0.000 [-0.024, +0.031] p=0.978 | +0.001 [-0.018, +0.027] p=0.82 |

## T5. Kiểm tra kênh latent có được dùng không (test; cùng model, thay token lúc suy luận)

| Model | Zone IoU bình thường / rỗng / xáo | AUROC bình thường / rỗng / xáo | Δ AUROC bình thường − rỗng |
| --- | --- | --- | --- |
| hub_enc_rb2 | 0.518 / 0.523 / 0.518 | 0.791 / 0.788 / 0.793 | +0.002 [-0.009, +0.012] p=0.772 |
| hub_enc_rb2_s1 | 0.482 / 0.476 / 0.507 | 0.786 / 0.781 / 0.786 | +0.005 [-0.007, +0.018] p=0.388 |
| hub_enc_rb2_s2 | 0.511 / 0.497 / 0.483 | 0.795 / 0.780 / 0.783 | +0.014 [-0.003, +0.046] p=0.139 |
| hub_v3b_rb2 | 0.462 / 0.499 / 0.440 | 0.786 / 0.792 / 0.785 | -0.006 [-0.013, -0.000] p=0.04 |

## T6. Kiểm định cho các claim (test, paired clip bootstrap, hiệu A − B [CI95] p)

| Claim | A | B | Δ Zone IoU | Δ kết thúc sớm (thấp hơn là tốt) | Δ tỉ lệ biển vàng trả lời đúng "áp cho đường mình" |
| --- | --- | --- | --- | --- | --- |
| ontology giúp VLM đơn (4B) | vlm_alone_onto_q4b_test | vlm_alone_noonto_q4b_test | +0.047 [-0.011, +0.116] p=0.14 | +0.545 [+0.300, +0.875] p=0.003 | +0.076 [-0.048, +0.176] p=0.229 |
| ontology giúp VLM đơn (9B) | vlm_alone_onto_q9b_test | vlm_alone_noonto_q9b_test | +0.026 [-0.030, +0.068] p=0.348 | +0.194 [-0.778, +0.714] p=0.5798 | +0.190 [+0.107, +0.279] p=0.0 |
| ontology giúp VLM đơn (27B) | vlm_alone_onto_q27b_test | vlm_alone_noonto_q27b_test | +0.057 [+0.001, +0.115] p=0.045 | +0.500 [+0.222, +0.786] p=0.004 | +0.038 [-0.031, +0.093] p=0.331 |
| perception giúp VLM 4B (thí nghiệm 2) | vlm_perc_text_q4b_test_v3 | vlm_alone_onto_q4b_test | +0.438 [+0.344, +0.543] p=0.0 | -0.523 [-0.843, -0.286] p=0.003 | +0.506 [+0.417, +0.619] p=0.0 |
| 4B + perception hơn VLM đơn 27B | vlm_perc_text_q4b_test_v3 | vlm_alone_onto_q27b_test | +0.403 [+0.302, +0.511] p=0.0 | -0.478 [-0.778, -0.167] p=0.004 | +0.544 [+0.468, +0.613] p=0.0 |
| VLM thêm gì so với perception + luật | vlm_perc_text_q4b_test_v3 | perc_rules_cls_test | -0.064 [-0.181, +0.079] p=0.335 | -0.267 [-0.405, -0.138] p=0.0 | +0.177 [+0.036, +0.306] p=0.013 |

"Áp cho đường mình" ở T6: tỉ lệ biển vàng (có nhãn yes / no) được trả lời đúng; không trả lời = sai (khác BA ở T1 / T2, vốn chỉ tính trên biển đã trả lời).

## T9. Thí nghiệm 2 theo model: VLM đơn (có ontology) so với VLM + perception (test, zero-shot)

| Model | VLM đơn: Zone IoU | VLM + perception: Zone IoU [CI] | Δ [CI95] p | Kết thúc sớm | Áp cho đường mình BA | AUROC nút giao | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | 0.058 | 0.496 [0.399, 0.604] | +0.438 [+0.344, +0.543] p=0.0 | 0.022 | 0.910 | 0.844 | vlm_perc_text_q4b_test_v3 |
| Qwen3.5-9B | 0.058 | 0.511 [0.406, 0.618] | +0.453 [+0.356, +0.562] p=0.0 | 0.062 | 0.940 | 0.808 | vlm_perc_text_q9b_test |
| Qwen3.8-27B (NVFP4) | 0.093 | 0.483 [0.371, 0.598] | +0.390 [+0.280, +0.493] p=0.0 | 0.061 | 0.965 | 0.786 | vlm_perc_text_q27b_test |
| Gemma-4-E4B | 0.000 | 0.544 [0.472, 0.632] | +0.544 [+0.472, +0.632] p=0.0 | 0.083 | 0.740 | 0.811 | vlm_perc_text_gemma4e4b_test |
| Idefics3-8B | 0.000 | 0.000 [0.000, 0.000] | +0.000 [+0.000, +0.000] p=1.0 | – | 0.500 | 0.714 | vlm_perc_text_idefics3_test |
| LLaVA-OneVision-7B | 0.029 | 0.515 [0.427, 0.596] | +0.486 [+0.391, +0.571] p=0.0 | 0.062 | 0.865 | 0.791 | vlm_perc_text_llavaov7b_test |
| InternVL3.5-8B | 0.000 | 0.455 [0.370, 0.563] | +0.455 [+0.370, +0.563] p=0.0 | 0.125 | 0.930 | 0.748 | vlm_perc_text_internvl35_8b_test |

## T10. Ablation: điểm kết thúc được quyết định thế nào (test; cùng perception, cùng câu trả lời VLM)

| Cách quyết điểm kết thúc | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp BA | Δ IoU so với VERDICT | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Không suy luận phạm vi: độ dài hằng số W = trung vị train (16,8 s) | 0.439 [0.350, 0.515] | 0.109 | 0.478 | 2/24 | 0.910 | -0.057 [-0.181, +0.041] p=0.288 | const_extent_test |
| VLM tự quyết điểm kết thúc theo luật truy xuất từ ontology (không ASP) | 0.020 [0.011, 0.033] | 0.000 | 0.022 | 2/24 | 0.910 | -0.476 [-0.576, -0.375] p=0.0 | llm_end_q4b_test |
| Không ASP: nút giao xác nhận đầu tiên, không kiểm nhất quán (T3) | 0.513 [0.418, 0.618] | 0.565 | 0.022 | 2/24 | 0.910 | +0.017 [-0.001, +0.059] p=0.607 | (T3, no_asp) |
| VERDICT: ASP chọn sự kiện kết thúc hợp lệ sớm nhất, có kiểm và abstain | 0.496 [0.399, 0.604] | 0.556 | 0.022 | 2/24 | 0.910 | – | vlm_perc_text_q4b_test_v3 |

## T11. Ablation đầu vào của VLM trong hệ chính (test, Qwen3.5-4B, cùng perception)

| Biến thể | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Áp BA | AUROC nút giao | Δ IoU so với bản đầy đủ cùng model | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen 4B: bỏ luật sinh từ ontology khỏi prompt (ASP vẫn dùng ontology) | 0.234 [0.149, 0.345] | 0.435 | 0.087 | 0.555 | 0.811 | -0.262 [-0.364, -0.167] p=0.0 | abl_norules_test |
| Qwen 4B: bỏ ảnh, VLM chỉ đọc gói perception dạng văn bản | 0.454 [0.348, 0.554] | 0.271 | 0.229 | 0.940 | 0.687 | -0.042 [-0.150, +0.041] p=0.342 | abl_noimages_test |
| VERDICT (Qwen 4B, đầy đủ) | 0.496 [0.399, 0.604] | 0.556 | 0.022 | 0.910 | 0.844 | – | vlm_perc_text_q4b_test_v3 |
| Gemma-4-E4B: bỏ luật ontology khỏi prompt | 0.482 [0.361, 0.587] | 0.318 | 0.068 | 0.760 | 0.685 | -0.062 [-0.195, +0.059] p=0.335 | abl_norules_gemma4e4b_test |
| Gemma-4-E4B: bỏ ảnh | 0.419 [0.291, 0.533] | 0.271 | 0.250 | 0.850 | 0.682 | -0.126 [-0.270, +0.005] p=0.06 | abl_noimages_gemma4e4b_test |
| Gemma-4-E4B + perception (đầy đủ) | 0.544 [0.472, 0.632] | 0.542 | 0.083 | 0.740 | 0.811 | – | vlm_perc_text_gemma4e4b_test |
| Idefics3-8B + perception, ảnh 728 px (kiểm cấu hình 364 px) | 0.000 [0.000, 0.000] | – | – | 0.500 | 0.758 | -0.496 [-0.604, -0.399] p=0.0 | vlm_perc_text_idefics3_hr_test |

## T12. VLM đơn: độ phân giải và chế độ suy luận (test, Qwen3.5-4B, có ontology)

| Biến thể | Khung hình | Zone IoU đầu–cuối [CI] | Recall | Trả lời đọc được | Δ IoU so với mặc định | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Mặc định | 32 frame 640 × 360 (2 fps) | 0.058 [0.006, 0.125] | 0.273 | 209/210 | – | vlm_alone_onto_q4b_test |
| Ảnh lớn | 16 frame 1280 × 720 (1 fps) | 0.059 [0.020, 0.105] | 0.327 | 214/214 | +0.001 [-0.073, +0.061] p=0.904 | vlm_alone_onto_q4b_hires_test |
| Bật thinking (tối đa 6.144 token trả lời) | 32 frame 640 × 360 | 0.002 [0.000, 0.006] | 0.018 | 24/210 | -0.057 [-0.125, -0.004] p=0.023 | vlm_alone_onto_q4b_think_test |

## T8. Metric từng bước còn lại của METRICS.md (test)

| Phương pháp | Quan hệ đúng (cặp vàng có cả hai biển được ghép) | Quan hệ đúng khi cả hai mã đúng | Phủ quan hệ | Loại biển phụ đúng, đầu–cuối (biển phụ đã duyệt, biển chính được ghép) | AURC (thấp hơn là tốt) | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Perception + luật | 1/11 = 0.091 | 1/5 | 11/18 | – (không hỏi biển phụ) | 0.261 | perc_rules_cls_test |
| VLM + perception zero-shot | 5/11 = 0.455 | 2/5 | 11/18 | 5/28 = 0.179 | 0.257 | vlm_perc_text_q4b_test_v3 |
| VLM + perception zero-shot + P5 v3 | 5/11 = 0.455 | 2/5 | 11/18 | 4/28 = 0.143 | 0.331 | abl_plates3_test |
| LoRA văn bản | 5/11 = 0.455 | 2/5 | 11/18 | – (không hỏi biển phụ) | 0.203 | hub_text_rb2_test |
| LoRA serial2 | 5/11 = 0.455 | 2/5 | 11/18 | – (không hỏi biển phụ) | 0.236 | hub_serial2_rb2_test |
| Latent v2 MLP | 2/11 = 0.182 | 1/5 | 11/18 | – (không hỏi biển phụ) | 0.179 | hub_mlp_rb2_test |
| Latent v2 encoder | 5/11 = 0.455 | 2/5 | 11/18 | – (không hỏi biển phụ) | 0.325 | hub_enc_rb2_test |
| Latent v3b | 5/11 = 0.455 | 2/5 | 11/18 | – (không hỏi biển phụ) | 0.385 | hub_v3b_rb2_test |
| VLM đơn 27B có ontology | – (không có ASP quan hệ) | – | 0/18 | – (không hỏi biển phụ) | 0.275 | vlm_alone_onto_q27b_test |

Lỗi quan hệ đến từ đầu vào của ASP, không từ ASP: nhầm mã P.130 ↔ P.131a (chồng lấp thành bổ sung), thứ tự điểm đi ngang bị đảo, hoặc hai biển có cùng điểm đi ngang. Cột "khi cả hai mã đúng" tách phần này ra.

Quan hệ vàng của test chỉ có chồng lấp và bổ sung (0 bác bỏ). Biển phụ: nhãn đã duyệt ánh xạ về từ vựng của form (S.508 → time, S.505a → vehicle, S.509 / khác → text, S.501 / S.503 → other).

## T7. Độ nhạy theo biên 1 s giữa điểm đi ngang và điểm kết thúc (test; **làm sau khi đã thấy test**, AUDIT B8)

Biên 1 s là giá trị của mọi run đã báo; 0 s làm bộ chọn điểm kết thúc khớp với `zone.lp` (mọi sự kiện sau điểm bắt đầu đều hợp lệ). Lắp ráp lại từ câu trả lời đã lưu, cùng ngưỡng; Perception + luật chạy lại với `--end_margin 0`.

| Run | Zone IoU biên 1 s (đã báo) | Zone IoU biên 0 s | Abstain "bỏ qua sự kiện sớm hơn" 1 s → 0 s |
| --- | --- | --- | --- |
| vlm_perc_text_q4b_test_v3 | 0.496 | 0.496 | 1 → 0 |
| hub_text_rb2_test | 0.553 | 0.554 | 1 → 0 |
| hub_text_rb2_s1_test | 0.462 | 0.462 | 2 → 0 |
| hub_text_rb2_s2_test | 0.519 | 0.519 | 1 → 0 |
| hub_serial2_rb2_test | 0.535 | 0.535 | 1 → 0 |
| hub_serial2_rb2_s1_test | 0.517 | 0.518 | 1 → 0 |
| hub_serial2_rb2_s2_test | 0.541 | 0.541 | 1 → 0 |
| hub_mlp_rb2_test | 0.577 | 0.577 | 2 → 0 |
| hub_mlp_rb2_s1_test | 0.564 | 0.564 | 1 → 0 |
| hub_mlp_rb2_s2_test | 0.511 | 0.511 | 1 → 0 |
| hub_enc_rb2_test | 0.518 | 0.519 | 1 → 0 |
| hub_enc_rb2_s1_test | 0.482 | 0.482 | 1 → 0 |
| hub_enc_rb2_s2_test | 0.511 | 0.511 | 2 → 0 |
| hub_v3b_rb2_test | 0.462 | 0.462 | 1 → 0 |
| hub_v3b_rb2_s1_test | 0.573 | 0.573 | 2 → 0 |
| hub_v3b_rb2_s2_test | 0.525 | 0.525 | 1 → 0 |
| perc_rules_cls_test | 0.560 | 0.570 | 8 → 0 |

## T3. Ablation (test, từ câu trả lời đã lưu của `vlm_perc_text_q4b_test_v3`)

| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Đầy đủ | 0.891 | 0.496 | 0.473 | 2/24 | 0.910 |
| Không ASP / ontology | 0.891 | 0.513 | 0.491 | 2/24 | 0.910 |
| Bắt đầu từ lúc thấy biển | 0.654 | 0.312 | 0.327 | 2/24 | 0.890 |
| Không abstain | 0.891 | 0.496 | 0.473 | 2/24 | 0.910 |
| Không quy tắc quan hệ | không đổi vùng trên dữ liệu này (0 ca bác bỏ) | | | | |

## T4. Độ nhạy theo cổng ghép (test, Zone IoU đầu–cuối)

| Run | cổng 5 s | cổng 15 s |
| --- | --- | --- |
| vlm_alone_onto_q4b_test | 0.058 | 0.058 |
| vlm_alone_onto_q27b_test | 0.093 | 0.106 |
| perc_rules_cls_test | 0.560 | 0.560 |
| hub_enc_rb2_test | 0.518 | 0.518 |
| hub_text_rb2_test | 0.553 | 0.553 |
