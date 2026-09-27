# reasoning/ — IR → ASP → zone (X6)

| File | Việc |
| --- | --- |
| `facts.py` | `to_facts(ir, packet, s_scale)`: sinh fact cho `asp/zone.lp` — `regulation/1`, `reg_sign/2`, `start_s/2`, `event/3`, `event_conf/2`, và một trong `chosen_end/2`, `chosen_open/1`, `chosen_unknown/1`. s nhân `s_scale` (mặc định 10 → decimét), conf ra phần trăm. Chọn sự kiện `video_end` = `open` |
| `asp_runner.py` | `solve(programs, facts)` qua clingo Python API (lazy import); `interpret(symbols)` → `ZoneResult(zone, end_event, abstain)`; `run(facts, zone_lp, ontology_facts)` |

Rule nằm ở [`asp/zone.lp`](../../../asp/README.md); fact luật `ends_at/2` lấy từ `ontology/build/facts.lp`. ASP bác lựa chọn của MLLM khi: kiểu sự kiện không thuộc `ends_at`, bỏ qua một sự kiện hợp lệ chắc chắn (conf ≥ 70%) nằm sớm hơn, chọn `open` trong khi đã thấy sự kiện kết thúc hợp lệ, hoặc `unknown`.

Cài clingo: `pip install clingo` (extra `asp`). Không có clingo thì `tests/test_asp_zone.py` tự skip.

**Import:** `schemas` (+ clingo trong hàm). **Dùng bởi:** `pipeline`, `eval`. **Người:** A (rule) + B (code). **Test:** `tests/test_reasoning.py`, `tests/test_asp_zone.py`.
