# Kết quả (sinh tự động bởi `experiments/verdict/make_tables.py`)

## T1. VLM đơn (test)

| Model | Ontology | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Áp cho đường mình BA (coverage) | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | không | 0.377 | 0.012 [0.000, 0.033] | 0.000 | 0.714 (0.38) | vlm_alone_noonto_q4b_test |
| Qwen3.5-4B | có | 0.283 | 0.061 [0.006, 0.126] | 0.075 | 0.923 (0.34) | vlm_alone_onto_q4b_test |
| Qwen3.5-9B | không | 0.189 | 0.034 [0.000, 0.078] | 0.038 | 0.651 (0.34) | vlm_alone_noonto_q9b_test |
| Qwen3.5-9B | có | 0.321 | 0.060 [0.021, 0.097] | 0.075 | 0.943 (0.44) | vlm_alone_onto_q9b_test |
| Qwen3.8-27B (NVFP4) | không | 0.321 | 0.038 [0.013, 0.078] | 0.019 | 0.750 (0.34) | vlm_alone_noonto_q27b_test |
| Qwen3.8-27B (NVFP4) | có | 0.245 | 0.097 [0.037, 0.162] | 0.132 | 0.893 (0.32) | vlm_alone_onto_q27b_test |
| Gemma-4-E4B | không | 0.094 | 0.000 [0.000, 0.000] | 0.000 | – (0.08) | vlm_alone_noonto_gemma4e4b_test |
| Gemma-4-E4B | có | 0.057 | 0.000 [0.000, 0.001] | 0.000 | 0.661 (0.14) | vlm_alone_onto_gemma4e4b_test |
| Idefics3-8B | không | 0.321 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.42) | vlm_alone_noonto_idefics3_test |
| Idefics3-8B | có | 0.019 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.04) | vlm_alone_onto_idefics3_test |
| LLaVA-OneVision-7B | không | 0.132 | 0.037 [0.000, 0.090] | 0.019 | 0.500 (0.11) | vlm_alone_noonto_llavaov7b_test |
| LLaVA-OneVision-7B | có | 0.528 | 0.030 [0.007, 0.061] | 0.000 | 0.500 (0.52) | vlm_alone_onto_llavaov7b_test |
| InternVL3.5-8B | không | 0.019 | 0.000 [0.000, 0.000] | 0.000 | 0.500 (0.04) | vlm_alone_noonto_internvl35_8b_test |
| InternVL3.5-8B | có | 0.000 | 0.000 [0.000, 0.000] | 0.000 | – (0.01) | vlm_alone_onto_internvl35_8b_test |

## T2. So sánh chính (test; ngưỡng P(nút giao) khớp tỉ lệ nền của train, không dùng nhãn)

| Phương pháp | Recall | Zone IoU đầu–cuối (mean ± sd; CI seed 0) | Đúng @IoU0,5 | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA | AUROC nút giao (mean ± sd) | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Perception + luật (không VLM) | 0.943 | 0.590 ± 0.000; [0.468, 0.715] | 0.585 | 0.609 | 0.304 | 1/26 | 0.500 | – | 1 run |
| VLM + perception, zero-shot (văn bản) | 0.943 | 0.524 ± 0.000; [0.426, 0.617] | 0.509 | 0.543 | 0.065 | 1/26 | 0.934 | 0.846 ± 0.000 | 1 run |
| LoRA, kênh văn bản | 0.943 | 0.545 ± 0.047; [0.473, 0.708] | 0.566 | 0.456 | 0.191 | 1/26 | 0.964 | 0.804 ± 0.012 | 3 run |
| LoRA, perception viết thành chữ (khớp thông tin) | 0.943 | 0.560 ± 0.010; [0.453, 0.649] | 0.572 | 0.544 | 0.116 | 1/26 | 0.964 | 0.806 ± 0.009 | 3 run |
| Latent v2, MLP | 0.943 | 0.580 ± 0.029; [0.508, 0.701] | 0.604 | 0.537 | 0.190 | 1/26 | 0.964 | 0.791 ± 0.015 | 3 run |
| Latent v2, encoder | 0.943 | 0.532 ± 0.016; [0.444, 0.631] | 0.528 | 0.483 | 0.136 | 1/26 | 0.964 | 0.802 ± 0.002 | 3 run |
| Latent v3b, adapter nút giao + chèn giữa tầng | 0.943 | 0.550 ± 0.048; [0.377, 0.590] | 0.553 | 0.531 | 0.129 | 1/26 | 0.964 | 0.816 ± 0.013 | 3 run |
| Latent v3b + chưng cất từ text | 0.943 | 0.583 ± 0.000; [0.463, 0.697] | 0.604 | 0.571 | 0.143 | 1/26 | 0.964 | 0.812 ± 0.000 | 1 run |

### T2b. Latent so với văn bản (paired clip bootstrap, ghép theo seed; hiệu A − B [CI95] p)

| A | B | Δ Zone IoU | Δ AUROC nút giao |
| --- | --- | --- | --- |
| Latent v2, MLP | LoRA, perception viết thành chữ (khớp thông tin) | +0.020 [-0.022, +0.077] p=0.472 | -0.015 [-0.039, +0.004] p=0.12 |
| Latent v2, MLP | LoRA, kênh văn bản | +0.035 [+0.012, +0.060] p=0.006 | -0.013 [-0.029, +0.007] p=0.253 |
| Latent v2, encoder | LoRA, perception viết thành chữ (khớp thông tin) | -0.028 [-0.069, +0.010] p=0.205 | -0.004 [-0.029, +0.014] p=0.56 |
| Latent v2, encoder | LoRA, kênh văn bản | -0.013 [-0.048, +0.026] p=0.496 | -0.002 [-0.019, +0.016] p=0.973 |
| Latent v3b, adapter nút giao + chèn giữa tầng | LoRA, perception viết thành chữ (khớp thông tin) | -0.010 [-0.048, +0.026] p=0.605 | +0.011 [-0.006, +0.022] p=0.238 |
| Latent v3b, adapter nút giao + chèn giữa tầng | LoRA, kênh văn bản | +0.005 [-0.024, +0.037] p=0.732 | +0.013 [-0.009, +0.037] p=0.239 |
| Latent v3b + chưng cất từ text | LoRA, perception viết thành chữ (khớp thông tin) | +0.020 [-0.019, +0.079] p=0.499 | -0.005 [-0.034, +0.016] p=0.697 |
| Latent v3b + chưng cất từ text | LoRA, kênh văn bản | -0.017 [-0.072, +0.031] p=0.64 | +0.001 [-0.017, +0.031] p=0.792 |

## T5. Kiểm tra kênh latent có được dùng không (test; cùng model, thay token lúc suy luận)

| Model | Zone IoU bình thường / rỗng / xáo | AUROC bình thường / rỗng / xáo | Δ AUROC bình thường − rỗng | Δ Zone IoU bình thường − rỗng |
| --- | --- | --- | --- | --- |
| hub_mlp_rb2 | 0.607 / 0.565 / 0.565 | 0.788 / 0.785 / 0.793 | +0.004 [-0.021, +0.027] p=0.816 | +0.043 [-0.033, +0.119] p=0.236 |
| hub_mlp_rb2_s1 | 0.594 / 0.551 / 0.551 | 0.810 / 0.806 / 0.795 | +0.004 [-0.011, +0.023] p=0.689 | +0.043 [-0.052, +0.142] p=0.353 |
| hub_mlp_rb2_s2 | 0.539 / 0.538 / 0.538 | 0.774 / 0.766 / 0.767 | +0.008 [-0.003, +0.028] p=0.194 | +0.001 [-0.093, +0.111] p=0.968 |
| hub_enc_rb2 | 0.547 / 0.552 / 0.547 | 0.804 / 0.801 / 0.808 | +0.003 [-0.009, +0.013] p=0.706 | -0.005 [-0.020, +0.007] p=0.767 |
| hub_enc_rb2_s1 | 0.509 / 0.503 / 0.535 | 0.799 / 0.795 / 0.800 | +0.004 [-0.007, +0.017] p=0.576 | +0.006 [+0.000, +0.017] p=0.23 |
| hub_enc_rb2_s2 | 0.539 / 0.525 / 0.510 | 0.803 / 0.791 / 0.790 | +0.012 [-0.004, +0.042] p=0.185 | +0.014 [-0.012, +0.044] p=0.335 |
| hub_v3b_rb2 | 0.488 / 0.527 / 0.465 | 0.797 / 0.803 / 0.794 | -0.005 [-0.015, +0.002] p=0.167 | -0.038 [-0.102, +0.000] p=0.233 |

## T6. Kiểm định cho các claim (test, paired clip bootstrap, hiệu A − B [CI95] p)

| Claim | A | B | Δ Zone IoU | Δ kết thúc sớm (thấp hơn là tốt) | Δ tỉ lệ biển vàng trả lời đúng "áp cho đường mình" |
| --- | --- | --- | --- | --- | --- |
| ontology giúp VLM đơn (4B) | vlm_alone_onto_q4b_test | vlm_alone_noonto_q4b_test | +0.048 [-0.011, +0.118] p=0.14 | +0.545 [+0.300, +0.875] p=0.003 | +0.089 [-0.028, +0.187] p=0.14 |
| ontology giúp VLM đơn (9B) | vlm_alone_onto_q9b_test | vlm_alone_noonto_q9b_test | +0.027 [-0.031, +0.071] p=0.348 | +0.194 [-0.778, +0.714] p=0.5798 | +0.177 [+0.090, +0.279] p=0.0 |
| ontology giúp VLM đơn (27B) | vlm_alone_onto_q27b_test | vlm_alone_noonto_q27b_test | +0.059 [+0.001, +0.119] p=0.045 | +0.500 [+0.222, +0.786] p=0.004 | +0.051 [-0.029, +0.114] p=0.24 |
| perception giúp VLM 4B (thí nghiệm 2) | vlm_perc_text_q4b_test_v3 | vlm_alone_onto_q4b_test | +0.463 [+0.363, +0.571] p=0.0 | -0.480 [-0.821, -0.230] p=0.003 | +0.506 [+0.420, +0.623] p=0.0 |
| 4B + perception hơn VLM đơn 27B | vlm_perc_text_q4b_test_v3 | vlm_alone_onto_q27b_test | +0.427 [+0.327, +0.532] p=0.0 | -0.435 [-0.750, -0.107] p=0.006 | +0.544 [+0.452, +0.636] p=0.0 |
| VLM thêm gì so với perception + luật | vlm_perc_text_q4b_test_v3 | perc_rules_cls_test | -0.066 [-0.194, +0.079] p=0.332 | -0.239 [-0.373, -0.113] p=0.0 | +0.177 [+0.036, +0.308] p=0.013 |

"Áp cho đường mình" ở T6: tỉ lệ biển vàng (có nhãn yes / no) được trả lời đúng; không trả lời = sai (khác BA ở T1 / T2, vốn chỉ tính trên biển đã trả lời).

## T9. Thí nghiệm 2 theo model: VLM đơn (có ontology) so với VLM + perception (test, zero-shot)

| Model | VLM đơn: Zone IoU | VLM + perception: Zone IoU [CI] | Δ [CI95] p | Kết thúc sớm | Áp cho đường mình BA | AUROC nút giao | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | 0.061 | 0.524 [0.426, 0.617] | +0.463 [+0.363, +0.571] p=0.0 | 0.065 | 0.934 | 0.846 | vlm_perc_text_q4b_test_v3 |
| Qwen3.5-9B | 0.060 | 0.539 [0.425, 0.654] | +0.479 [+0.373, +0.593] p=0.0 | 0.082 | 0.964 | 0.817 | vlm_perc_text_q9b_test |
| Qwen3.8-27B (NVFP4) | 0.097 | 0.509 [0.385, 0.633] | +0.413 [+0.289, +0.531] p=0.0 | 0.082 | 0.954 | 0.788 | vlm_perc_text_q27b_test |
| Gemma-4-E4B | 0.000 | 0.575 [0.510, 0.653] | +0.575 [+0.510, +0.652] p=0.0 | 0.122 | 0.753 | 0.822 | vlm_perc_text_gemma4e4b_test |
| Idefics3-8B | 0.000 | 0.000 [0.000, 0.000] | +0.000 [+0.000, +0.000] p=1.0 | – | 0.500 | 0.739 | vlm_perc_text_idefics3_test |
| LLaVA-OneVision-7B | 0.030 | 0.543 [0.437, 0.639] | +0.513 [+0.407, +0.608] p=0.0 | 0.102 | 0.885 | 0.793 | vlm_perc_text_llavaov7b_test |
| InternVL3.5-8B | 0.000 | 0.481 [0.382, 0.598] | +0.481 [+0.382, +0.598] p=0.0 | 0.143 | 0.954 | 0.760 | vlm_perc_text_internvl35_8b_test |

## T10. Ablation: điểm kết thúc được quyết định thế nào (test; cùng perception, cùng câu trả lời VLM)

| Cách quyết điểm kết thúc | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp BA | Δ IoU so với VERDICT | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Không suy luận phạm vi: độ dài hằng số W = trung vị train (17,9 s) | 0.451 [0.360, 0.522] | 0.085 | 0.468 | 1/26 | 0.934 | -0.073 [-0.185, +0.017] p=0.126 | const_extent_test |
| VLM tự quyết điểm kết thúc theo luật truy xuất từ ontology (không ASP) | 0.021 [0.011, 0.035] | 0.000 | 0.021 | 1/26 | 0.934 | -0.502 [-0.587, -0.406] p=0.0 | llm_end_q4b_test |
| Không ASP: nút giao xác nhận đầu tiên, không kiểm nhất quán (T3) | 0.541 [0.444, 0.634] | 0.553 | 0.064 | 1/26 | 0.934 | +0.017 [-0.001, +0.061] p=0.608 | (T3, no_asp) |
| VERDICT: ASP chọn sự kiện kết thúc hợp lệ sớm nhất, có kiểm và abstain | 0.524 [0.426, 0.617] | 0.543 | 0.065 | 1/26 | 0.934 | – | vlm_perc_text_q4b_test_v3 |

## T11. Ablation đầu vào của VLM trong hệ chính (test, Qwen3.5-4B, cùng perception)

| Biến thể | Zone IoU đầu–cuối [CI] | Trong ±3 s | Kết thúc sớm | Áp BA | AUROC nút giao | Δ IoU so với bản đầy đủ cùng model | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen 4B: bỏ luật sinh từ ontology khỏi prompt (ASP vẫn dùng ontology) | 0.253 [0.171, 0.359] | 0.435 | 0.130 | 0.541 | 0.810 | -0.271 [-0.375, -0.169] p=0.0 | abl_norules_test |
| Qwen 4B: bỏ ảnh, VLM chỉ đọc gói perception dạng văn bản | 0.472 [0.359, 0.576] | 0.245 | 0.265 | 0.964 | 0.684 | -0.051 [-0.160, +0.037] p=0.264 | abl_noimages_test |
| VERDICT (Qwen 4B, đầy đủ) | 0.524 [0.426, 0.617] | 0.543 | 0.065 | 0.934 | 0.846 | – | vlm_perc_text_q4b_test_v3 |
| Gemma-4-E4B: bỏ luật ontology khỏi prompt | 0.513 [0.386, 0.627] | 0.341 | 0.068 | 0.741 | 0.680 | -0.062 [-0.196, +0.063] p=0.344 | abl_norules_gemma4e4b_test |
| Gemma-4-E4B: bỏ ảnh | 0.454 [0.310, 0.582] | 0.265 | 0.265 | 0.868 | 0.699 | -0.122 [-0.277, +0.018] p=0.083 | abl_noimages_gemma4e4b_test |
| Gemma-4-E4B + perception (đầy đủ) | 0.575 [0.510, 0.653] | 0.551 | 0.122 | 0.753 | 0.822 | – | vlm_perc_text_gemma4e4b_test |
| Idefics3-8B + perception, ảnh 728 px (kiểm cấu hình 364 px) | 0.000 [0.000, 0.000] | – | – | 0.500 | 0.768 | -0.524 [-0.617, -0.426] p=0.0 | vlm_perc_text_idefics3_hr_test |

## T12. VLM đơn: độ phân giải và chế độ suy luận (test, Qwen3.5-4B, có ontology)

| Biến thể | Khung hình | Zone IoU đầu–cuối [CI] | Recall | Trả lời đọc được | Δ IoU so với mặc định | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Mặc định | 32 frame 640 × 360 (2 fps) | 0.061 [0.006, 0.126] | 0.283 | 209/210 | – | vlm_alone_onto_q4b_test |
| Ảnh lớn | 16 frame 1280 × 720 (1 fps) | 0.061 [0.021, 0.110] | 0.340 | 214/214 | +0.001 [-0.073, +0.064] p=0.904 | vlm_alone_onto_q4b_hires_test |
| Bật thinking (tối đa 6.144 token trả lời) | 32 frame 640 × 360 | 0.002 [0.000, 0.006] | 0.019 | 24/210 | -0.059 [-0.126, -0.004] p=0.023 | vlm_alone_onto_q4b_think_test |

### T2c. Kênh latent so với văn bản ở model khác (test, LoRA; mean ± sd theo seed; hiệu ghép theo seed)

| Model | Kênh | Seed | Zone IoU | AUROC nút giao | Δ IoU so với gói văn bản | Δ IoU so với văn bản khớp thông tin |
| --- | --- | --- | --- | --- | --- | --- |
| Gemma-4-E4B | Gói văn bản VERDICT | 3 | 0.503 ± 0.023 | 0.787 | – | – |
| Gemma-4-E4B | Văn bản khớp thông tin | 3 | 0.491 ± 0.031 | 0.779 | – | – |
| Gemma-4-E4B | MLP latent | 3 | 0.484 ± 0.056 | 0.767 | -0.019 [-0.034, -0.002] p=0.031 | -0.008 [-0.018, +0.006] p=0.288 |
| Gemma-4-E4B, latent với PLE của token pad | Gói văn bản VERDICT | 3 | 0.503 ± 0.023 | 0.787 | – | – |
| Gemma-4-E4B, latent với PLE của token pad | Văn bản khớp thông tin | 3 | 0.491 ± 0.031 | 0.779 | – | – |
| Gemma-4-E4B, latent với PLE của token pad | MLP latent | 3 | 0.556 ± 0.059 | 0.775 | +0.054 [+0.022, +0.087] p=0.001 | +0.065 [+0.029, +0.106] p=0.0 |
| Qwen3.5-9B | Gói văn bản VERDICT | 2 | 0.519 ± 0.026 | 0.795 | – | – |
| Qwen3.5-9B | Văn bản khớp thông tin | 2 | 0.504 ± 0.024 | 0.809 | – | – |
| Qwen3.5-9B | MLP latent | 2 | 0.529 ± 0.011 | 0.791 | +0.010 [-0.023, +0.039] p=0.494 | +0.025 [-0.014, +0.066] p=0.186 |

### T12b. Thinking cho mọi model có chế độ thinking (test, tối đa 6.144 token trả lời)

| Model | Ontology | Trả lời thẳng: Zone IoU | Thinking: Zone IoU [CI] | Thinking: recall | Trả lời đọc được | Δ thinking − thẳng [CI95] p | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qwen3.5-4B | không | 0.012 | 0.000 [0.000, 0.000] | 0.000 | 47/210 | -0.012 [-0.033, -0.000] p=0.022 | vlm_alone_noonto_q4b_think_test |
| Qwen3.5-4B | có | 0.061 | 0.002 [0.000, 0.006] | 0.019 | 24/210 | -0.059 [-0.126, -0.004] p=0.023 | vlm_alone_onto_q4b_think_test |
| Qwen3.5-9B | không | 0.034 | 0.000 [0.000, 0.001] | 0.019 | 24/210 | -0.033 [-0.078, +0.000] p=0.065 | vlm_alone_noonto_q9b_think_test |
| Qwen3.5-9B | có | 0.060 | 0.000 [0.000, 0.000] | 0.019 | 15/210 | -0.060 [-0.097, -0.021] p=0.0 | vlm_alone_onto_q9b_think_test |
| Qwen3.8-27B (NVFP4) | không | 0.038 | 0.002 [0.000, 0.005] | 0.132 | 65/210 | -0.036 [-0.076, -0.011] p=0.0 | vlm_alone_noonto_q27b_think_test |
| Qwen3.8-27B (NVFP4) | có | 0.097 | 0.017 [0.000, 0.052] | 0.038 | 58/210 | -0.080 [-0.137, -0.032] p=0.0 | vlm_alone_onto_q27b_think_test |
| Gemma-4-E4B | không | 0.000 | 0.000 [0.000, 0.000] | 0.189 | 208/210 | +0.000 [+0.000, +0.000] p=1.0 | vlm_alone_noonto_gemma4e4b_think_test |
| Gemma-4-E4B | có | 0.000 | 0.011 [0.000, 0.034] | 0.113 | 185/210 | +0.010 [-0.000, +0.034] p=0.112 | vlm_alone_onto_gemma4e4b_think_test |

## T8. Metric từng bước còn lại của METRICS.md (test)

| Phương pháp | Quan hệ đúng (cặp vàng có cả hai biển được ghép) | Quan hệ đúng khi cả hai mã đúng | Phủ quan hệ | Loại biển phụ đúng, đầu–cuối (biển phụ đã duyệt, biển chính được ghép) | AURC (thấp hơn là tốt) | Run |
| --- | --- | --- | --- | --- | --- | --- |
| Perception + luật | 2/14 = 0.143 | 2/8 | 14/20 | – (không hỏi biển phụ) | 0.250 | perc_rules_cls_test |
| VLM + perception zero-shot | 6/14 = 0.429 | 3/8 | 14/20 | 5/28 = 0.179 | 0.246 | vlm_perc_text_q4b_test_v3 |
| VLM + perception zero-shot + P5 v3 | 6/14 = 0.429 | 3/8 | 14/20 | 4/28 = 0.143 | 0.320 | abl_plates3_test |
| LoRA văn bản | 7/14 = 0.5 | 4/8 | 14/20 | – (không hỏi biển phụ) | 0.192 | hub_text_rb2_test |
| LoRA serial2 | 6/14 = 0.429 | 3/8 | 14/20 | – (không hỏi biển phụ) | 0.226 | hub_serial2_rb2_test |
| Latent v2 MLP | 3/14 = 0.214 | 2/8 | 14/20 | – (không hỏi biển phụ) | 0.168 | hub_mlp_rb2_test |
| Latent v2 encoder | 6/14 = 0.429 | 3/8 | 14/20 | – (không hỏi biển phụ) | 0.314 | hub_enc_rb2_test |
| Latent v3b | 6/14 = 0.429 | 3/8 | 14/20 | – (không hỏi biển phụ) | 0.375 | hub_v3b_rb2_test |
| VLM đơn 27B có ontology | – (không có ASP quan hệ) | – | 0/20 | – (không hỏi biển phụ) | 0.275 | vlm_alone_onto_q27b_test |

Lỗi quan hệ đến từ đầu vào của ASP, không từ ASP: nhầm mã P.130 ↔ P.131a (chồng lấp thành bổ sung), thứ tự điểm đi ngang bị đảo, hoặc hai biển có cùng điểm đi ngang. Cột "khi cả hai mã đúng" tách phần này ra.

Quan hệ vàng của test chỉ có chồng lấp và bổ sung (0 bác bỏ). Biển phụ: nhãn đã duyệt ánh xạ về từ vựng của form (S.508 → time, S.505a → vehicle, S.509 / khác → text, S.501 / S.503 → other).

## T7. Độ nhạy theo biên 1 s giữa điểm đi ngang và điểm kết thúc (test; **làm sau khi đã thấy test**, AUDIT B8)

Biên 1 s là giá trị của mọi run đã báo; 0 s làm bộ chọn điểm kết thúc khớp với `zone.lp` (mọi sự kiện sau điểm bắt đầu đều hợp lệ). Lắp ráp lại từ câu trả lời đã lưu, cùng ngưỡng; Perception + luật chạy lại với `--end_margin 0`.

| Run | Zone IoU biên 1 s (đã báo) | Zone IoU biên 0 s | Abstain "bỏ qua sự kiện sớm hơn" 1 s → 0 s |
| --- | --- | --- | --- |
| vlm_perc_text_q4b_test_v3 | 0.524 | 0.524 | 1 → 0 |
| hub_text_rb2_test | 0.601 | 0.601 | 1 → 0 |
| hub_text_rb2_s1_test | 0.486 | 0.486 | 2 → 0 |
| hub_text_rb2_s2_test | 0.547 | 0.548 | 1 → 0 |
| hub_serial2_rb2_test | 0.564 | 0.564 | 1 → 0 |
| hub_serial2_rb2_s1_test | 0.546 | 0.546 | 1 → 0 |
| hub_serial2_rb2_s2_test | 0.570 | 0.571 | 1 → 0 |
| hub_mlp_rb2_test | 0.607 | 0.608 | 2 → 0 |
| hub_mlp_rb2_s1_test | 0.594 | 0.594 | 1 → 0 |
| hub_mlp_rb2_s2_test | 0.539 | 0.540 | 1 → 0 |
| hub_enc_rb2_test | 0.547 | 0.548 | 1 → 0 |
| hub_enc_rb2_s1_test | 0.509 | 0.510 | 1 → 0 |
| hub_enc_rb2_s2_test | 0.539 | 0.539 | 2 → 0 |
| hub_v3b_rb2_test | 0.488 | 0.488 | 1 → 0 |
| hub_v3b_rb2_s1_test | 0.605 | 0.605 | 2 → 0 |
| hub_v3b_rb2_s2_test | 0.556 | 0.557 | 1 → 0 |
| perc_rules_cls_test | 0.590 | 0.600 | 8 → 0 |

## T3. Ablation (test, từ câu trả lời đã lưu của `vlm_perc_text_q4b_test_v3`)

| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Đầy đủ | 0.943 | 0.524 | 0.509 | 1/26 | 0.934 |
| Không ASP / ontology | 0.943 | 0.541 | 0.528 | 1/26 | 0.934 |
| Bắt đầu từ lúc thấy biển | 0.698 | 0.333 | 0.358 | 1/26 | 0.928 |
| Không abstain | 0.943 | 0.524 | 0.509 | 1/26 | 0.934 |
| Không quy tắc quan hệ | không đổi vùng trên dữ liệu này (0 ca bác bỏ) | | | | |

## T4. Độ nhạy theo cổng ghép (test, Zone IoU đầu–cuối)

| Run | cổng 5 s | cổng 15 s |
| --- | --- | --- |
| vlm_alone_onto_q4b_test | 0.061 | 0.061 |
| vlm_alone_onto_q27b_test | 0.097 | 0.110 |
| perc_rules_cls_test | 0.590 | 0.590 |
| hub_enc_rb2_test | 0.547 | 0.547 |
| hub_text_rb2_test | 0.601 | 0.601 |
