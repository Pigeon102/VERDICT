"""Apply Nhân's review (labels/streetview_v3/REVIEW_NHAN.md) to the label JSON files. Idempotent.

- frame_start := pass_human from pass_frames_review.csv (status ok); other zone regulations: frame_start := old + 28
  (median offset between 'sign leaves the image' and 'ego passes the pole' measured on the 64 confirmed items).
  The original value is kept in pass_frame_leave_image; pass_source says where frame_start comes from.
- checklist.csv decisions: duplicates merged, Q4 negatives confirmed / downgraded, disputed ends flagged.
"""
import csv, json, os

A = "labels/streetview_v3/annotations"
OFFSET = 28
BY = "human-review-nhan (2026-11-27)"


def load(c):
    return json.load(open(f"{A}/{c}.json", encoding="utf-8"))


def save(c, d):
    json.dump(d, open(f"{A}/{c}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def reg(d, rid):
    return next(r for r in d["regulations"] if r["id"] == rid)


passes = {r["item"]: r for r in csv.DictReader(open("labels/streetview_v3/pass_frames_review.csv", encoding="utf-8-sig"))}
check = {r["item"]: r for r in csv.DictReader(open("labels/streetview_v3/checklist.csv", encoding="utf-8-sig"))}

# label-level decisions from the review (item -> function)
def applies(value, why):
    def f(r):
        a = r.get("applies_to_ego_road") or {}
        r.setdefault("applies_to_ego_road_model", dict(a))
        r["applies_to_ego_road"] = {"value": value, "confidence": "medium", "evidence": why, "source": BY}
    return f

def merged_into(other):
    def f(r):
        r["review"] = {"by": BY, "decision": "merged", "reason": "duplicate of the previous sign (checklist note)", "into": other}
    return f

def excluded(why):
    def f(r):
        r["review"] = {"by": BY, "decision": "exclude", "reason": why}
    return f

def end_disputed(note):
    def f(r):
        r["end_disputed"] = {"by": BY, "note": note}
    return f

DECISIONS = {
    "MOVI1555|n2": [merged_into("n1")],
    "MOVI1548|r1": [applies("no", "sign governs another lane than the ego lane (pass review)")],
    "MOVI1548|r2": [applies("no", "sign governs another lane than the ego lane (pass review)")],
    "MOVI1558|r3": [applies("no", "sign governs another lane than the ego lane (pass review)")],
    "MOVI1595|r3": [applies("no", "sign governs another lane than the ego lane (pass review)")],
    "MOVI1585|m4": [applies("unsure", "reviewer disagrees with 'no' (checklist applies_ok = n)")],
    "MOVI1588|m2": [applies("unsure", "sign for the straight lane, ego turns right; reviewer marked applies_ok = n")],
    "MOVI1583|r2": [applies("unsure", "reviewer could not see the sign (checklist)")],
    "MOVI1566|r4": [excluded("degenerate: the sign stands at the junction; the human pass frame is after the end")],
    "MOVI1581|m1": [excluded("degenerate: the human-corrected pass frame is after the end (very short zone)")],
    "MOVI1544|r1": [end_disputed("lane-specific gantry (3 panels over 2 lanes?); end marked n")],
    "MOVI1544|r3": [end_disputed("end marked n")],
    "MOVI1567|r1": [end_disputed("end marked n, no correction given")],
    "MOVI1555|n3": [end_disputed("end marked n (ramp-merge rule?)")],
}

stats = {"pass_human": 0, "pass_offset": 0, "decisions": 0}
for f in sorted(os.listdir(A)):
    c = f[:-5]
    d = load(c)
    for r in d["regulations"]:
        key = f"{c}|{r['id']}"
        # pass frames (zone regulations only; P.102 and 'no' signs keep the leave-image frame)
        if "pass_frame_leave_image" not in r:
            r["pass_frame_leave_image"] = r.get("frame_start")
        p = passes.get(key)
        if p and p["status"] == "ok" and p["pass_human"]:
            r["frame_start"] = int(p["pass_human"]); r["pass_source"] = "human"; stats["pass_human"] += 1
        elif r.get("sign") != "P.102" and r["pass_frame_leave_image"] is not None:
            r["frame_start"] = int(r["pass_frame_leave_image"]) + OFFSET; r["pass_source"] = f"leave_image+{OFFSET}"; stats["pass_offset"] += 1
        else:
            r["pass_source"] = "leave_image"
        for fn in DECISIONS.get(key, []):
            fn(r); stats["decisions"] += 1
        ch = check.get(key)
        if ch:
            r["human_check"] = {k: ch[k] for k in ("code_ok", "pass_ok", "end_ok", "applies_ok", "fix_note")}
    save(c, d)
print(stats)
