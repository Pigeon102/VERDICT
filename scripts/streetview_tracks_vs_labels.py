"""Raw detections (scripts/streetview_detect.py) -> sign tracks -> compare with streetview labels.

Tracks are built offline: detections in consecutive processed frames are linked when their boxes (expanded by
`grow`) overlap, within a class group. P.102 / P.130 / P.131a are one group (red-ring disks, confused with each other
on this drive); all speed limits are one group. A track's code is the in-scope code with the largest summed confidence;
its score is its largest single confidence.

For every labelled regulation kept by the review: is there a track of the same code between first sighting and pass,
and how far is the track's last frame (sign leaves the image, pass estimate P0) from the labelled pass frame?
Tracks of in-scope codes that match no regulation are candidates (missed signs, or signs that do not govern the ego road
-> negatives for Q4 once the frames are checked); with --sheets a contact sheet per candidate is written.

    python scripts/streetview_tracks_vs_labels.py [--sheets]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from verdict.ontology.loader import load_ontology  # noqa: E402

IN_SCOPE = ("P.102", "P.127", "P.130", "P.131a")
DISK = ("P.102", "P.130", "P.131a")


def code_of(cls, cmap):
    c = cmap.get(cls)
    if c is None and cls.lower().startswith("speed limit"):
        c = "P.127"
    return c


def group_of(cls, cmap):
    c = code_of(cls, cmap)
    if c in DISK:
        return "disk"
    if c == "P.127":
        return "speed"
    return "cls:" + cls


def _grown(b, g):
    w, h = b[2] - b[0], b[3] - b[1]
    return (b[0] - g * w, b[1] - g * h, b[2] + g * w, b[3] + g * h)


def _overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def build_tracks(det_file, cmap, min_conf=0.05, max_gap=3, grow=0.6):
    """Greedy linking per class group. max_gap: processed frames a track may miss."""
    rows = [json.loads(l) for l in open(det_file, encoding="utf-8")]
    step = rows[1]["f"] - rows[0]["f"] if len(rows) > 1 else 1
    done, active = [], []
    for row in rows:
        f = row["f"]
        for t in [t for t in active if f - t["frames"][-1] > max_gap * step]:
            active.remove(t)
            done.append(t)
        dets = sorted((d for d in row["d"] if d[1] >= min_conf), key=lambda d: -d[1])
        taken = set()
        for d in dets:
            g, box = group_of(d[0], cmap), d[2:6]
            best = None
            for t in active:
                if t["group"] == g and id(t) not in taken and t["frames"][-1] < f \
                        and _overlap(_grown(t["boxes"][-1], grow), _grown(box, grow)):
                    best = t
                    break
            if best is None:
                best = {"group": g, "frames": [], "boxes": [], "dets": []}
                active.append(best)
            taken.add(id(best))
            best["frames"].append(f)
            best["boxes"].append(box)
            best["dets"].append((d[0], d[1]))
    done += active
    out = []
    for i, t in enumerate(sorted(done, key=lambda t: t["frames"][0])):
        votes = defaultdict(float)
        for cls, c in t["dets"]:
            votes[code_of(cls, cmap) or cls] += c
        code = max(votes, key=votes.get)
        out.append({"track_id": i, "code": code, "votes": {k: round(v, 2) for k, v in votes.items()},
                    "score": round(max(c for _, c in t["dets"]), 3), "first": t["frames"][0],
                    "last": t["frames"][-1], "n": len(t["frames"]),
                    "boxes": {str(f): [round(v) for v in b] for f, b in zip(t["frames"], t["boxes"])}})
    return out


def sheet(video, t, path):
    import cv2
    import numpy as np
    fr = sorted({t["first"], t["frames_mid"], t["last"]})
    cap = cv2.VideoCapture(video)
    tiles = []
    for f in fr:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, im = cap.read()
        if not ok:
            continue
        b = t["boxes"].get(str(f))
        if b:
            cv2.rectangle(im, (b[0], b[1]), (b[2], b[3]), (0, 255, 255), 3)
        cv2.putText(im, f"f{f} {t['code']} {t['score']}", (10, 40), 0, 1.2, (0, 255, 255), 3)
        tiles.append(cv2.resize(im, (640, 360)))
    if tiles:
        cv2.imwrite(path, np.hstack(tiles))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dets", default="results/streetview/dets")
    ap.add_argument("--labels", default="data/streetview_labels_v3_proposal/annotations")
    ap.add_argument("--out", default="results/streetview/tracks_vs_labels.json")
    ap.add_argument("--min_conf", type=float, default=0.05)
    ap.add_argument("--slack", type=int, default=50, help="frames of slack around [first sighting, pass]")
    ap.add_argument("--cand_score", type=float, default=0.25, help="min track score for an unmatched candidate")
    ap.add_argument("--cand_n", type=int, default=2)
    ap.add_argument("--sheets", action="store_true")
    a = ap.parse_args()
    cmap = load_ontology("ontology").class_map()

    rows, cands = [], []
    for df in sorted(glob.glob(os.path.join(a.dets, "MOVI*.jsonl"))):
        clip = os.path.basename(df)[:-6]
        tracks = [t for t in build_tracks(df, cmap, a.min_conf) if t["code"] in IN_SCOPE]
        used = set()
        lf = os.path.join(a.labels, clip + ".json")
        regs = json.load(open(lf, encoding="utf-8"))["regulations"] if os.path.exists(lf) else []
        for r in regs:
            if (r.get("review") or {}).get("decision", "keep") != "keep":
                continue
            pass_f = r.get("frame_start", r["sign_frame"])
            lo = min(x for x in (r.get("sign_frame_first_det"), r["sign_frame"]) if x is not None) - a.slack
            hits = [t for t in tracks if t["last"] >= lo and t["first"] <= pass_f + a.slack]
            same = [t for t in hits if t["code"] == r["sign"]]
            best = max(same, key=lambda t: t["score"], default=None)
            used.update(t["track_id"] for t in same)
            ap_ = r.get("applies_to_ego_road")
            rows.append({"key": f"{clip}|{r['id']}", "sign": r["sign"], "pass": pass_f,
                         "found": best is not None, "score": best["score"] if best else None,
                         "other_codes": sorted({t["code"] for t in hits} - {r["sign"]}),
                         "p0": best["last"] if best else None,
                         "err": best["last"] - pass_f if best else None,
                         "applies": ap_.get("value") if isinstance(ap_, dict) else ap_})
        for t in tracks:
            if t["track_id"] not in used and t["score"] >= a.cand_score and t["n"] >= a.cand_n:
                fs = sorted(int(k) for k in t["boxes"])
                cands.append({"clip": clip, "frames_mid": fs[len(fs) // 2], **t})

    summary = {"labels": len(rows), "found": sum(r["found"] for r in rows)}
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        by[r["sign"]][1] += 1
        by[r["sign"]][0] += r["found"]
    summary["recall_by_code"] = {k: f"{v[0]}/{v[1]}" for k, v in sorted(by.items())}
    for th in (0.1, 0.25, 0.5):
        summary[f"recall_at_score_{th}"] = sum(r["found"] and r["score"] >= th for r in rows)
    errs = [r["err"] for r in rows if r["err"] is not None]
    summary["pass_err_frames"] = {"n": len(errs), "median_abs": statistics.median(map(abs, errs)) if errs else None,
                                  "abs_le_25": sum(abs(e) <= 25 for e in errs),
                                  "abs_le_50": sum(abs(e) <= 50 for e in errs)}
    summary["candidates_by_code"] = {c: sum(t["code"] == c for t in cands) for c in IN_SCOPE}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"args": vars(a), "summary": summary, "rows": rows, "candidates": cands}, f,
                  ensure_ascii=False, indent=1)
    if a.sheets:
        from verdict.eval.streetview import load_config
        cfg = load_config("configs/datasets/streetview.yaml")
        sd = os.path.join(os.path.dirname(a.out), "candidates")
        os.makedirs(sd, exist_ok=True)
        for t in cands:
            vid = next(p for d in cfg["video_dirs"] for p in [os.path.join(d, t["clip"] + ".mp4")] if os.path.exists(p))
            sheet(vid, t, os.path.join(sd, f"{t['clip']}_t{t['track_id']}_{t['code']}.jpg"))
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
