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

## T3. Ablation (test, từ câu trả lời đã lưu của `hub_enc_rb2_test`)

| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| Đầy đủ | 0.836 | 0.460 | 0.436 | 1/25 | 0.963 |
| Không ASP / ontology | 0.836 | 0.477 | 0.455 | 1/25 | 0.963 |
| Bắt đầu từ lúc thấy biển | 0.636 | 0.283 | 0.291 | 1/25 | 0.944 |
| Không abstain | 0.836 | 0.460 | 0.436 | 1/25 | 0.963 |
| Không quy tắc quan hệ | không đổi vùng trên dữ liệu này (0 ca bác bỏ) | | | | |

## T4. Độ nhạy theo cổng ghép (test, Zone IoU đầu–cuối)

| Run | cổng 5 s | cổng 15 s |
| --- | --- | --- |
| vlm_alone_onto_q4b_test | 0.059 | 0.059 |
| vlm_alone_onto_q27b_test | 0.093 | 0.106 |
| perc_rules_cls_test | 0.515 | 0.512 |
| hub_enc_rb2_test | 0.460 | 0.435 |
| hub_text_rb2_test | 0.495 | 0.479 |
