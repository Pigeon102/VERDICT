"""Apply the round-4 needs_human review (labels/streetview_v3/inventory_decisions.csv) to the label JSON files.
Idempotent; every change keeps the previous value and the source of the decision.

    python scripts/streetview_apply_review_decisions.py [--dry]

Decisions (status ok; source = human or claude-visual, user decision 30/11: apply both, source recorded):
  keep        unchanged; review_round4 records the confirmation
  alt / other sign := code_final (previous code kept in review_round4.code_before)
  not_sign    review.decision := "not_a_sign"  (excluded from scoring, like every non-keep review decision)
  duplicate   review.decision := "duplicate"
  unresolved  unchanged, review_round4.status = "unresolved" (still scored as labelled; listed in the summary)
"""
import argparse
import collections
import csv
import json
import os

A = "labels/streetview_v3/annotations"
DEC = "labels/streetview_v3/inventory_decisions.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(DEC, encoding="utf-8-sig")))
    by_clip = collections.defaultdict(list)
    for r in rows:
        by_clip[r["item"].split("|")[0]].append(r)
    n = collections.Counter()
    for clip, rs in sorted(by_clip.items()):
        p = os.path.join(A, clip + ".json")
        raw = open(p, "rb").read().decode("utf-8")
        eol = "\r\n" if "\r\n" in raw else "\n"
        d = json.loads(raw)
        regs = {r["id"]: r for r in d["regulations"]}
        for x in rs:
            rid = x["item"].split("|")[1]
            r = regs.get(rid)
            if r is None:
                n["item not found"] += 1
                continue
            rec = r.get("review_round4") or {}
            if x["status"] != "ok":
                rec.update({"status": "unresolved", "source": "inventory_decisions.csv"})
                r["review_round4"] = rec
                n["unresolved"] += 1
                continue
            dec, src = x["decision"], x["source"]
            rec.update({"status": "ok", "decision": dec, "source": src, "note": x.get("note", "")})
            if dec in ("alt", "other") and x["code_final"]:
                rec.setdefault("code_before", r["sign"])
                r["sign"] = x["code_final"]
            elif dec in ("not_sign", "duplicate"):
                rv = r.get("review") or {}
                if rv.get("decision", "keep") == "keep":
                    r["review"] = {**rv, "decision": "not_a_sign" if dec == "not_sign" else "duplicate",
                                   "reason": f"round-4 review ({src})", "by": src}
            r["review_round4"] = rec
            n[f"{dec} ({src})"] += 1
        if not a.dry:
            out = json.dumps(d, ensure_ascii=False, indent=1)
            end = eol if raw.endswith("\n") else ""            # keep the file's own ending (most have none)
            open(p, "wb").write((out.replace("\n", eol) + end).encode("utf-8"))
    for k, v in sorted(n.items()):
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
