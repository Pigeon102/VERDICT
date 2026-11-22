<!-- Sinh tự động từ docs/final/VERDICT_tong_the.html (tab 7). Sửa ở file HTML rồi chạy lại scripts/docs_final_tabs.py. -->

<div id="code" class="section tab" hidden="">

## Cấu trúc code

Mọi phần đang nằm trong script hoặc notebook được đưa về thành stage trong package, có test. Mỗi stage đọc / ghi file trong thư mục làm việc của clip, kèm phiên bản schema và mã băm config.

### 7.1 Thứ tự stage

<div class="eq">

decode → geometry(P5) → lanes(P6) → signs(P1) → placement(P7) → ocr(P3) → panels(P2) → supp(P4) → vehicles(P9) → openings(P8) → context(P10) → store → facts(D,H) → questions(Q1–Q7) → hub_tokens → vlm → validate → asp(zone.lp + verdict.lp) → outputs + trace

</div>

### 7.2 Cây thư mục

    src/verdict/
      store/        entity.py (schema + phiên bản), io.py, ids.py
      geometry/     moge.py, seg.py, vo.py (thang đo từ depth), ground.py, along.py,
                    lanes.py (P6), placement.py (P7), openings.py (P8)
      perception/   signs.py (P1 + tap anchor), panels.py (P2), ocr_v6.py, ocr_vietocr.py,
                    ocr_grammar.py (P3), supp.py (P4), context.py (P10)
      vehicles/     detector.py, rider.py, tracker_world.py, reid.py, stationary.py (P9)
      latent/       taps.py, encoders.py, mixer.py, decoders.py, hub.py, bridge.py,
                    inject.py, episodes.py, counterfactual.py,
                    train_s0.py, train_s1.py, train_s2.py, certify.py
      vlm/          questions.py (schema Q1–Q7), serialize_text.py, prompts.py,
                    run_hf.py (latent), run_vllm.py (chữ)
      validator/    (có) + kiểm Q1–Q7
      reasoning/    facts.py (kho → fact ASP), asp_runner.py
      eval/         zones.py, lanes.py, mot.py, violations.py, latent.py, stats.py
    asp/            zone.lp (có), priority.lp (có), verdict.lp (viết mới)
    tests/          một thư mục cho mỗi package; tests/fixtures/ có cảnh tổng hợp

### 7.3 Hợp đồng giữa các stage

<div class="tbl">

| Stage | Đọc | Ghi |
|----|----|----|
| geometry | video | `geo/{frames,K,points_ds,normal_ds,sem}.npz`, `pose.npz`, `ego_s.csv` |
| lanes | geo, pose | `lanes.jsonl` (theo đoạn s), `lanes_feat.npz` |
| signs | video, pose, geo | `tracks.jsonl` (S\*), `feat/sign_*.npz` |
| placement | tracks, geo, pose | `placement.jsonl` (s_r⁰, ℓ, chiều cao, kiểu đặt, hướng) |
| ocr / panels / supp | tracks, crops | `ocr.jsonl`, `panels.jsonl`, `supp.jsonl`, feat |
| vehicles | video, geo, pose, lanes | `vehicles.jsonl` (V\*), `feat/veh_*.npz` |
| openings | geo, pose, signs | `events.jsonl` (E\*) |
| store | tất cả ở trên | `entities.jsonl` (schema 3.5) |
| facts | entities | `facts_dh.lp` |
| questions → vlm → validate | entities, hub | `answers.jsonl`, `facts_i.lp` |
| asp | facts_dh, facts_i, ontology | `zones.jsonl`, `verdicts.jsonl`, `trace.json` |

</div>

### 7.4 Tracker hệ thế giới (lõi)

    class WorldTracker:
        def step(self, t, dets, pose, geo):
            g, Sg = ground_points(dets, geo.points[t], pose[t])          # (N,2), (N,2,2)
            for tr in self.active + self.lost: tr.predict(dt=1/fps)       # CV trong W
            hi, lo = split_by_conf(dets)
            m1 = hungarian(cost(self.active, hi, g, Sg, w_app), gate=9.21)
            m2 = hungarian(cost_motion(unmatched_tracks(m1), lo), gate=9.21)
            m3 = hungarian(cost(self.lost_within(T_lost), unmatched_dets(m1),
                                inflate=True, app_thresh=strict), gate=9.21)
            self.update(m1, m2, m3); self.spawn(unmatched_hi); self.age_out(T_lost)

### 7.5 Chạy thí nghiệm

- Mỗi lần chạy có config YAML trong `configs/experiments/`. Mã băm config, commit, phiên bản model đều được ghi vào `run.json`.
- Kết quả bảng được sinh bằng script từ `run.json`. Không gõ số bằng tay.

</div>
