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

## T2. So sánh chính (test)

| Phương pháp | Recall | Zone IoU đầu–cuối (mean ± sd; CI seed 0) | Đúng @IoU0,5 | Trong ±3 s | Kết thúc sớm | Vùng sai | Áp cho đường mình BA | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Perception + luật (không VLM) | 0.836 | 0.515 ± 0.000; [0.387, 0.640] | 0.527 | 0.619 | 0.286 | 1/25 | 0.500 | 1 run |
| VLM + perception, zero-shot (văn bản) | missing | | | | | | | vlm_perc_text_q4b_test_v3 |
| LoRA, kênh văn bản | missing | | | | | | | hub_text_rb2_test, hub_text_rb2_s1_test, hub_text_rb2_s2_test |
| LoRA, perception viết thành chữ | missing | | | | | | | hub_serial_rb2_test, hub_serial_rb2_s1_test, hub_serial_rb2_s2_test |
| Latent hub MLP | missing | | | | | | | hub_mlp_rb2_test, hub_mlp_rb2_s1_test, hub_mlp_rb2_s2_test |
| Latent hub encoder (VERDICT) | missing | | | | | | | hub_enc_rb2_test, hub_enc_rb2_s1_test, hub_enc_rb2_s2_test |

## T3. Ablation (test, từ câu trả lời đã lưu của `hub_enc_rb2_test`)

| Biến thể | Recall | Zone IoU đầu–cuối | Đúng @IoU0,5 | Vùng sai | Áp cho đường mình BA |
| --- | --- | --- | --- | --- | --- |
| missing (`hub_enc_rb2_test/thr.json`) | | | | | |

## T4. Độ nhạy theo cổng ghép (test, Zone IoU đầu–cuối)

| Run | cổng 5 s | cổng 15 s |
| --- | --- | --- |
| vlm_alone_onto_q4b_test | 0.059 | 0.059 |
| vlm_alone_onto_q27b_test | 0.093 | 0.106 |
| perc_rules_cls_test | 0.515 | 0.512 |
