"""Apply Nhân's last label review (30/11) to the label JSON files. Idempotent; every change keeps the previous value
and its source in the regulation's `review_checks` list.

    python scripts/streetview_apply_checks.py [--dry]

Sources
  labels/streetview_v3/checks_review.csv                 missing signs (L5-L21), 3 pass / applies disputes, 4 zone ends
  labels/streetview_v3/review_28/inventory_review_human.csv  review_28: only rows with status ok (duplicate / other code)

Rules
  missing sign   if a label of the same code exists in the clip with a pass frame within MATCH_FRAMES of the reviewed
                 one, the sign is that label (no duplicate is created; missing fields such as the side are filled in).
                 Otherwise a regulation is added (id c<n>, label_source human-nhan-checks).
  pass           new pass frame (frame_start) and / or applies value.
  end            "intersection" with CLIP:frame -> end := that intersection.
                 "keep" / "skip" with the note "still open" for the three zones that ended at a next sign of the same
                 family: the clips continue, so the zone is not censored. By the ontology (QCVN 26.8; the later sign
                 overlaps the earlier one) the zone ends at the first intersection after the later sign, which is the
                 labelled end of that later sign (DERIVED_END below). Nhân confirmed no intersection before the later sign.
  review_28      duplicate -> review.decision = duplicate; other -> sign := code_final. skip / unsure rows unchanged.
  relations      a pair marked wrong because the two labels are the same sign -> the second label is a duplicate.
"""
import argparse
import collections
import csv
import json
import os

A = "labels/streetview_v3/annotations"
CHECKS = "labels/streetview_v3/checks_review.csv"
R28 = "labels/streetview_v3/review_28/inventory_review_human.csv"
RELCHK = "experiments/verdict/relations_check.csv"
MATCH_FRAMES = 60
SRC = "human-nhan (checks 30/11)"

# reviewed missing signs: task -> (clip, code, sign_frame seen by the agent, pass frame if Nhân gave none)
MISSING = {"L5": ("MOVI1582", "P.102", 400, None), "L9": ("MOVI1584", "P.102", 4376, 4430),
           "L14": ("MOVI1586", "P.131a", 900, None), "L21": ("MOVI1587", "P.102", 2820, None),
           "L15/16": ("MOVI1586", "P.102", 2700, None), "L19": ("MOVI1587", "P.131a", 199, None),
           "L20": ("MOVI1587", "P.123a", 1600, None)}
# "applies" left empty in the CSV but stated in the note
NOTE_APPLIES = {"L9": "no"}     # "P102 thật, nhưng k áp dụng cho đường mình mà là đường song song"
# zones that ended at the next sign of the same family -> the labelled end of that later sign
DERIVED_END = {"MOVI1572|m3": ("MOVI1573|r2", "MOVI1573 r2 / s2 (P.130 / P.131a, pass f2651)"),
               "MOVI1572|s14": ("MOVI1573|s2", "MOVI1573 r2 / s2 (P.130 / P.131a, pass f2651)"),
               "MOVI1592|m1": ("MOVI1593|r3", "MOVI1593 r3 (P.131a, pass f1800)")}


class Labels:
    def __init__(self):
        self.files, self.raw = {}, {}

    def clip(self, c):
        if c not in self.files:
            p = os.path.join(A, c + ".json")
            raw = open(p, "rb").read().decode("utf-8")
            self.raw[c] = raw
            self.files[c] = json.loads(raw)
        return self.files[c]

    def reg(self, key):
        c, rid = key.split("|")
        return next((r for r in self.clip(c)["regulations"] if r["id"] == rid), None)

    def save(self, dry):
        for c, d in self.files.items():
            raw = self.raw[c]
            eol = "\r\n" if "\r\n" in raw else "\n"
            out = json.dumps(d, ensure_ascii=False, indent=1).replace("\n", eol) + (eol if raw.endswith("\n") else "")
            if out != raw and not dry:
                open(os.path.join(A, c + ".json"), "wb").write(out.encode("utf-8"))


def note(r, what, before, after, why=""):
    log = r.setdefault("review_checks", [])
    entry = {"change": what, "before": before, "after": after, "source": SRC, "note": why}
    if entry not in log:
        log.append(entry)


def setv(r, field, value, why, n, tag):
    before = r.get(field)
    if before != value:
        note(r, field, before, value, why)
        r[field] = value
        n[tag] += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    L, n, report = Labels(), collections.Counter(), []

    for x in csv.DictReader(open(CHECKS, encoding="utf-8-sig")):
        task, kind = x["task"], x["kind"]
        if kind == "missing" and x["decision"] == "real":
            clip, code, seen, pass_est = MISSING[task.split()[0]]
            pf = int(x["pass_frame"]) if x["pass_frame"] else pass_est
            applies = x["applies"] or NOTE_APPLIES.get(task.split()[0])
            same = [r for r in L.clip(clip)["regulations"] if r["sign"] == code and pf is not None
                    and r.get("frame_start") is not None and abs(r["frame_start"] - pf) <= MATCH_FRAMES]
            if same:
                r = min(same, key=lambda r: abs((r.get("sign_frame") or 0) - seen))   # the pole the agent pointed at
                if x["side"] and not r.get("side"):
                    setv(r, "side", x["side"], f"{task}: side from the review", n, "filled side")
                note(r, "confirmed", None, f"{task} = this label", x["note"])
                report.append(f"{task}: already labelled as {clip}|{r['id']} ({code}, pass {r['frame_start']} vs {pf})")
                n["missing: already labelled"] += 1
                continue
            ids = {r["id"] for r in L.clip(clip)["regulations"]}
            k = 1
            while f"c{k}" in ids:
                k += 1
            if any(r.get("checks_task") == task for r in L.clip(clip)["regulations"]):
                continue                                                  # added by an earlier run
            new = {"id": f"c{k}", "sign": code, "sign_frame": seen, "frame_start": pf,
                   "pass_source": "human-nhan" if x["pass_frame"] else "agent estimate (no pass frame in the review)",
                   "side": x["side"] or None,
                   "applies_to_ego_road": {"value": applies or "unsure", "evidence": x["note"] or "", "source": SRC},
                   "end": None, "label_source": "human-nhan-checks", "checks_task": task}
            if code in ("P.130", "P.131a", "P.127") and applies == "yes":
                new["applies_to_ego_road"]["value"] = "unsure"            # a zone sign needs an end before it is scored
                new["note"] = "zone sign without a reviewed end: kept unsure until the end is labelled"
            L.clip(clip)["regulations"].append(new)
            report.append(f"{task}: added {clip}|c{k} {code} pass {pf} applies {new['applies_to_ego_road']['value']}")
            n["missing: added"] += 1
        elif kind == "pass" and x["status"] == "ok":
            clip, rid = task.split()
            r = L.reg(f"{clip}|{rid}")
            if x["pass_frame"]:
                setv(r, "frame_start", int(x["pass_frame"]), x["note"], n, "pass frame")
            if x["applies"]:
                cur = r.get("applies_to_ego_road") or {}
                if (cur.get("value") if isinstance(cur, dict) else cur) != x["applies"]:
                    note(r, "applies_to_ego_road", cur, x["applies"], x["note"])
                    r["applies_to_ego_road"] = {"value": x["applies"], "evidence": x["note"], "source": SRC}
                    n["applies"] += 1
        elif kind == "end":
            clip, rid, _ = task.split()
            key = f"{clip}|{rid}"
            r = L.reg(key)
            if x["decision"] == "intersection" and x["pass_frame"]:
                ec, ef = x["pass_frame"].split(":")
                new_end = {"clip": ec, "frame": int(ef), "reason": "intersection", "source": SRC}
            elif key in DERIVED_END:
                later, desc = DERIVED_END[key]
                le = L.reg(later)["end"]
                new_end = {"clip": le["clip"], "frame": le["frame"], "reason": "intersection", "source": SRC,
                           "evidence": f"Nhân: no intersection before the next sign of the same family ({x['note']}). "
                                       f"The later sign {desc} overlaps this zone, so both end at its first intersection "
                                       f"(QCVN 26.8)."}
            else:
                continue
            old = r.get("end") or {}
            if (old.get("clip"), old.get("frame"), old.get("reason")) != (new_end["clip"], new_end["frame"], "intersection"):
                note(r, "end", old, new_end, x["note"])
                r["end"] = new_end
                n["end"] += 1
                report.append(f"{key}: end {old.get('clip')}:{old.get('frame')} ({old.get('reason')}) -> "
                              f"{new_end['clip']}:{new_end['frame']} (intersection)")

    for x in csv.DictReader(open(R28, encoding="utf-8-sig")):
        if x["status"] != "ok":
            continue
        r = L.reg(x["item"])
        if r is None:
            n["review_28: item not found"] += 1
            continue
        if x["decision"] == "other" and x["code_final"] and r["sign"] != x["code_final"]:
            note(r, "sign", r["sign"], x["code_final"], x["note"])
            r["sign"] = x["code_final"]
            n["review_28: code"] += 1
        elif x["decision"] == "duplicate":
            rv = r.get("review") or {}
            if rv.get("decision", "keep") == "keep":
                note(r, "review.decision", rv.get("decision", "keep"), "duplicate", x["note"])
                r["review"] = {**rv, "decision": "duplicate", "reason": "review_28 (human)", "by": SRC}
                n["review_28: duplicate"] += 1

    # relations_check: a pair marked wrong because both labels are the same physical sign -> the second is a duplicate
    for x in csv.DictReader(open(RELCHK, encoding="utf-8-sig")):
        if x["human_ok"] == "n" and "trùng" in x["note"]:
            r = L.reg(x["second"])
            rv = r.get("review") or {}
            if rv.get("decision", "keep") == "keep":
                note(r, "review.decision", rv.get("decision", "keep"), "duplicate", f"same sign as {x['first']}: {x['note']}")
                r["review"] = {**rv, "decision": "duplicate", "reason": f"same physical sign as {x['first']} (relations check)",
                               "by": SRC}
                n["relations check: duplicate"] += 1
                report.append(f"{x['second']}: duplicate of {x['first']} (relations check)")

    L.save(a.dry)
    for line in report:
        print(line)
    for k, v in sorted(n.items()):
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
