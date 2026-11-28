"""Decisions on the round-4 agents' corrections to existing labels (labels/streetview_v3/inventory/corrections.json).

Task D1 in experiments/verdict/PLAN.md. Rules used:
  - a field a human set (pass_source "human", or a decision from Nhan's review) is never overwritten by an agent;
    disagreements go to inventory/questions_for_human.md;
  - sign_frame (clearest view; not scored) is taken from the agent when it says the old frame is a first sighting;
  - a repeated sign of the same code before the next intersection is an overlap (zone rule of 28/11), so it does not
    cut the earlier zone;
  - low-confidence code changes are not applied.
Writes inventory/corrections_decisions.json. Idempotent.

    python scripts/streetview_apply_corrections.py
"""
from __future__ import annotations

import json
import os

ANN = "labels/streetview_v3/annotations"
INV = "labels/streetview_v3/inventory"

# index in corrections.json -> (decision, reason, edits {field: value} applied to the regulation)
DECISIONS = {
    0: ("keep_human", "pass frame set by Nhan; agent thinks it belongs to the P.130 pole next to the gantry -> asked", {}),
    1: ("keep_human", "pass frame set by Nhan; agent thinks it belongs to pole n4, not the gantry -> asked", {}),
    2: ("apply", "clearest view; old frame is when the sign leaves the image", {"sign_frame": 1552}),
    3: ("apply", "pole not visible at the old frame", {"sign_frame": 2448}),
    4: ("no_change", "applies is already 'no' (not scored); ego turns right right after the pole", {}),
    5: ("apply", "old frame is a far first sighting", {"sign_frame": 2430}),
    6: ("keep_human", "pass frame set by Nhan", {}),
    7: ("apply", "clearest view", {"sign_frame": 3346}),
    8: ("keep_human", "pass frame set by Nhan", {}),
    9: ("apply", "clearest view", {"sign_frame": 730}),
    10: ("no_change", "low-confidence code change; left for the human pass (needs_human)", {}),
    11: ("no_change", "note only; the second pole is the new regulation s2", {}),
    12: ("no_change", "regulation excluded (airport scope)", {}),
    13: ("apply", "end was missing; next cross street (applies is 'unsure', not scored)",
         {"end": {"clip": "MOVI1585", "frame": 3965, "reason": "intersection", "confidence": "medium",
                  "evidence": "inventory E3: cross street at f3930-3965"}}),
    14: ("no_change", "applies already 'unsure' (ego turns), not scored", {}),
    15: ("no_change", "agent confirms the label", {}),
    16: ("reject", "repeated P.131a before the intersection is an overlap (rule of 28/11), it does not end the zone", {}),
    17: ("keep_human", "applies 'no' is Nhan's decision (lane) -> asked", {}),
    18: ("apply", "old frame is the first sighting", {"sign_frame": 848}),
    19: ("apply", "P.102 pass frame was 'leave image' only 4 frames after sign_frame; pole base gone by f1350",
         {"frame_start": 1340, "pass_source": "model"}),
    20: ("apply", "clearest view", {"sign_frame": 1280}),
}

QUESTIONS = """# Câu hỏi cho người duyệt (sinh bởi scripts/streetview_apply_corrections.py)

Agent kiểm kê lượt 4 không đồng ý với các nhãn Nhân đã duyệt. Nhãn của Nhân vẫn được giữ; nhờ xem lại:

1. **MOVI1544 r1 (P.127, giàn biển ở f504):** frame đi ngang hiện là f629. Agent cho rằng f629 là lúc cột P.130 + P.104 bên cạnh đi qua; giàn biển ra khỏi mép trên khoảng f525–530. Với giàn biển treo trên cao, frame đi ngang nên lấy theo chân giàn hay lúc giàn ra khỏi mép trên?
2. **MOVI1555 n3 (P.127 trên giàn):** frame đi ngang hiện là f3565. Agent nói giàn ra khỏi mép trên khoảng f3515; f3565 khớp với cột n4.
3. **MOVI1595 r3 (P.131a):** đang ghi "không áp" (theo làn). Agent thấy biển quay mặt về xe, đặt trên cột ở lề phải (f500–700), nên nghĩ là "có áp".
"""


def main():
    corr = json.load(open(os.path.join(INV, "corrections.json"), encoding="utf-8"))
    assert len(corr) == len(DECISIONS), f"{len(corr)} corrections, {len(DECISIONS)} decisions: review the new ones"
    out = []
    for i, c in enumerate(corr):
        dec, why, edits = DECISIONS[i]
        out.append({**c, "decision": dec, "reason": why, "edits": edits})
        if not edits:
            continue
        f = os.path.join(ANN, c["clip"] + ".json")
        raw = open(f, "rb").read()
        nl = "\r\n" if b"\r\n" in raw[:4096] else "\n"
        ann = json.loads(raw.decode("utf-8"))
        r = next(x for x in ann["regulations"] if x["id"] == c["id"])
        hist = r.setdefault("corrections_applied", [])
        for k, v in edits.items():
            if r.get(k) != v:
                hist.append({"field": k, "old": r.get(k), "new": v, "source": f"inventory {c['agent']}", "why": why})
                r[k] = v
        json.dump(ann, open(f, "w", encoding="utf-8", newline=nl), ensure_ascii=False, indent=1)
    json.dump(out, open(os.path.join(INV, "corrections_decisions.json"), "w", encoding="utf-8"), ensure_ascii=False,
              indent=1)
    open(os.path.join(INV, "questions_for_human.md"), "w", encoding="utf-8").write(QUESTIONS)
    print({d: sum(o["decision"] == d for o in out) for d in {o["decision"] for o in out}})


if __name__ == "__main__":
    main()
