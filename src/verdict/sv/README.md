# sv/ — thí nghiệm streetview của paper VERDICT

Code dùng chung cho các thí nghiệm trong [experiments/verdict/PLAN.md](../../../experiments/verdict/PLAN.md).

| File | Việc |
| --- | --- |
| `vlm_window.py` | Thí nghiệm "VLM đơn": VLM xem drive theo cửa sổ. Biến thể không ontology: VLM tự quyết vùng. Biến thể có ontology: VLM chỉ báo sự kiện, ASP (`asp/zone.lp` + `asp/relations.lp`) suy vùng |

**Import:** `ontology`, `reasoning` (qua runner). **Dùng bởi:** `experiments/verdict/run_*.py`. **Test:** `tests/test_sv_vlm_window.py`.
