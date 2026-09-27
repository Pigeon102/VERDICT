# mllm/ — gói bằng chứng → Regulatory IR (X3)

MLLM chỉ làm một việc: đọc gói bằng chứng và điền **một** Regulatory IR. Nó không viết ASP, không xuất toạ độ, và phải chọn `termination.event` là id trong timeline, hoặc `"open"` / `"unknown"`.

| File | Việc |
| --- | --- |
| `prompts.py` | `messages(packet)`: system prompt tiếng Việt + JSON gói (bỏ đường dẫn crop khỏi text) + danh sách ảnh theo thứ tự cố định |
| `client.py` | `chat(...)` gọi server OpenAI-compatible (vLLM) bằng urllib; ảnh base64; `guided_json` = `ontology/build/output_schema.json` khi gói có `constrained_output` |
| `parse.py` | `parse_ir(text)`: chịu được code fence và chữ thừa quanh JSON; lỗi → `IRFormatError` |
| `confidence.py` | Độ tin cậy = tỉ lệ mẫu (N lần, temperature 0.7) đồng ý với IR greedy trên các field quyết định (sign, end event, condition) |

Chạy server trên GPU: `vllm serve <model> --port 8000` trong môi trường `verdict-mllm` (xem [roadmap Người B](../../../docs/VERDICT_roadmap_nguoi_B.md)). Model chọn ở tuần 2; M1 dùng zero/few-shot, LoRA chỉ khi còn thời gian.

**Import:** `schemas`. **Dùng bởi:** `pipeline`. **Người:** B. **Test:** `tests/test_mllm.py` (không gọi server).
