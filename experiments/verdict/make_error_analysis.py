"""Error analysis of the main system (and Perception + rules for contrast) on test, plus per-code / per-end-type results.

    python experiments/verdict/make_error_analysis.py      # -> experiments/verdict/ERROR_ANALYSIS.md + error_analysis.json

For every gold zone (55, test) one outcome, in this order:
  missed: no perception sign   no prediction of any code within the 5 s gate (detector / tracking missed the sign)
  missed: taken by neighbour   a prediction of the same family is within the gate but the one-to-one matching gave it to
                               another gold (several gold signs on one pole / within 5 s)
  missed: wrong code family    predictions exist within the gate but only of other families (code error)
  no zone: applies no / unsure the matched prediction says the sign does not govern ego's road / is unsure
  no zone: ASP abstained       the matched prediction has an ASP abstention (reason given)
  zone: end correct (±3 s) / end early (>3 s before: a false intersection) / end late or open (a missed junction)
  plus, independently, start error > 3 s (pass point)
Matching = the evaluation's family matching (make_tables.evaluate: gate 5 s, ignored golds handled the same way).
"""
from __future__ import annotations

import collections
import json
import os
import statistics
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import make_tables as T  # noqa: E402
import score as SC  # noqa: E402
from verdict.eval import verdict_metrics as vm  # noqa: E402
from verdict.eval.metrics import zone_iou  # noqa: E402

RUNS = [("VERDICT (hệ chính)", "vlm_perc_text_q4b_test_v3"), ("Perception + luật", "perc_rules_cls_test")]
TOL, GATE = 3.0, 5.0


def outcomes(run):
    zone, nozone, ignore, applies, (lo, hi) = SC.golds_for("test")
    allp = [p for p in T.load(run) if p.get("start_s") is not None and lo - GATE <= p["start_s"] <= hi + GATE]
    preds = SC.drop_ignored([p for p in allp if p.get("sign") in SC.SCOPE], ignore, keep=zone + nozone)
    zp = [p for p in preds if p.get("sign") != "P.102"]
    res = vm.match_family(zone, zp, GATE)
    out = []
    for m in res.matches:
        g = m.gold
        o = {"key": g["key"], "code": g.get("code") or g["sign"], "end_reason": g.get("end_reason") or "unknown",
             "open_gold": g["zone"][1] is None, "iou": 0.0, "start_err": None}
        if m.pred is None:
            near = [p for p in allp if p["clip_id"] == g["clip_id"] and abs(p["start_s"] - g["start_s"]) <= GATE]
            same = [p for p in near if vm.family(p.get("sign")) == vm.family(o["code"])]
            o["outcome"] = ("missed: prediction taken by a neighbouring gold" if same else
                            "missed: wrong code family" if near else "missed: no perception sign")
            o["detail"] = ",".join(sorted({p.get("sign") or "?" for p in near}))
        else:
            p = m.pred
            o["start_err"] = round(p["start_s"] - g["start_s"], 1)
            if m.status != "decided" or not p.get("zone"):
                if p.get("applies") in ("no", "unsure", None) and not p.get("abstain"):
                    o["outcome"] = f"no zone: applies {p.get('applies')}"
                else:
                    o["outcome"] = "no zone: ASP abstained"
                    o["detail"] = ",".join(p.get("abstain") or [])
            else:
                z = p["zone"]
                o["iou"] = zone_iou((z[0], z[1]), (g["zone"][0], g["zone"][1]), g["clip_end"])
                if g["zone"][1] is None:
                    o["outcome"] = "zone: gold open, predicted " + ("open" if z[1] is None else "closed")
                elif z[1] is None:
                    o["outcome"] = "zone: end late or open"
                else:
                    e = z[1] - g["zone"][1]
                    o["outcome"] = "zone: end correct (±3 s)" if abs(e) <= TOL else ("zone: end early" if e < 0 else "zone: end late or open")
                    o["end_err"] = round(e, 1)
        out.append(o)
    return out


def main():
    res, md = {}, ["# Phân tích lỗi (sinh tự động bởi `experiments/verdict/make_error_analysis.py`)", "",
                   "Test, 55 vùng vàng. Mỗi vùng một kết cục (định nghĩa trong docstring của script); ghép như khi chấm (cổng 5 s, theo họ biển).", ""]
    order = ["zone: end correct (±3 s)", "zone: end early", "zone: end late or open", "zone: gold open, predicted open",
             "zone: gold open, predicted closed", "no zone: applies no", "no zone: applies unsure", "no zone: applies None",
             "no zone: ASP abstained", "missed: prediction taken by a neighbouring gold", "missed: wrong code family",
             "missed: no perception sign"]
    per = {}
    for name, run in RUNS:
        per[run] = outcomes(run)
    md += ["## 1. Kết cục của từng vùng vàng", "", "| Kết cục | " + " | ".join(n for n, _ in RUNS) + " |",
           "| --- | " + " | ".join("---" for _ in RUNS) + " |"]
    for oc in order:
        cnt = [sum(o["outcome"] == oc for o in per[r]) for _, r in RUNS]
        if any(cnt):
            md.append(f"| {oc} | " + " | ".join(str(c) for c in cnt) + " |")
    md.append("| điểm bắt đầu lệch > 3 s (trên vùng được ghép) | " + " | ".join(
        f"{sum(abs(o['start_err']) > TOL for o in per[r] if o['start_err'] is not None)} / {sum(o['start_err'] is not None for o in per[r])}"
        for _, r in RUNS) + " |")
    md += ["", "## 2. Theo mã biển (Zone IoU đầu–cuối trung bình)", "", "| Mã | Số vùng | " + " | ".join(n for n, _ in RUNS) + " |",
           "| --- | --- | " + " | ".join("---" for _ in RUNS) + " |"]
    for code in sorted({o["code"] for o in per[RUNS[0][1]]}):
        n = sum(o["code"] == code for o in per[RUNS[0][1]])
        vals = [statistics.mean([o["iou"] for o in per[r] if o["code"] == code]) for _, r in RUNS]
        md.append(f"| {code} | {n} | " + " | ".join(f"{v:.3f}" for v in vals) + " |")
    md += ["", "## 3. Theo loại điểm kết thúc của vùng vàng", "", "| Lý do kết thúc (nhãn) | Số vùng | " + " | ".join(n for n, _ in RUNS) + " |",
           "| --- | --- | " + " | ".join("---" for _ in RUNS) + " |"]
    for er in sorted({o["end_reason"] for o in per[RUNS[0][1]]}):
        n = sum(o["end_reason"] == er for o in per[RUNS[0][1]])
        vals = [statistics.mean([o["iou"] for o in per[r] if o["end_reason"] == er]) for _, r in RUNS]
        md.append(f"| {er} | {n} | " + " | ".join(f"{v:.3f}" for v in vals) + " |")
    ex = collections.defaultdict(list)
    for o in per[RUNS[0][1]]:
        if not o["outcome"].startswith("zone: end correct"):
            ex[o["outcome"]].append(o["key"] + (f" ({o.get('detail')})" if o.get("detail") else "") +
                                    (f", lệch kết thúc {o['end_err']:+.1f} s" if "end_err" in o else ""))
    md += ["", "## 4. Ví dụ lỗi của hệ chính (để xem video / viết phần phân tích)", ""]
    for oc in order:
        if ex.get(oc):
            md.append(f"- **{oc}** ({len(ex[oc])}): " + "; ".join(ex[oc][:8]))
    res = {r: per[r] for _, r in RUNS}
    json.dump(res, open(os.path.join(ROOT, "experiments/verdict/error_analysis.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, "experiments/verdict/ERROR_ANALYSIS.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
