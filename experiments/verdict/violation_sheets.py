"""Contact sheets for labelling vehicle violations (PLAN §13.2; user decision 29/11: the agent proposes, Nhan reviews).

    python experiments/verdict/violation_sheets.py      # -> results/verdict/violations/sheets/*.jpg + zones.json

For every gold zone of val and test (P.130 / P.131a, applies = yes): one frame every STEP_S seconds from the pass point to
the zone end (or 90 s if open), 6 frames per sheet (3 x 2, 480 x 270 each), the chain time printed on each frame. The
zone record gives the sign code, its side of the road (from the annotation) and the time span, so the labeller lists the
vehicles that are stopped or parked at the kerb on the sign's side inside the zone.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

STEP_S, PER_SHEET, OPEN_S = 3.0, 6, 90.0
OUT = "results/verdict/violations"


def main():
    import glob
    import cv2
    import numpy as np
    import run_vlm_perception as RV
    import score as SC
    import sv_bench as B
    from verdict.eval.streetview import load_config
    cfg = load_config("configs/datasets/streetview.yaml")
    _, (idx, _) = B._index()
    vid = RV.Video(cfg)
    side = {}
    for f in glob.glob("labels/streetview_v3/annotations/*.json"):
        d = json.load(open(f, encoding="utf-8"))
        clip = os.path.basename(f)[:-5]
        for r in d["regulations"]:
            side[f"{clip}|{r['id']}"] = r.get("side")
    os.makedirs(os.path.join(OUT, "sheets"), exist_ok=True)
    zones = []
    for split in ("val", "test"):
        zone, *_ = SC.golds_for(split)
        for g in zone:
            if g["sign"] not in ("P.130", "P.131a"):
                continue
            t0, t1 = g["zone"][0], g["zone"][1] if g["zone"][1] is not None else g["zone"][0] + OPEN_S
            ts = list(np.arange(t0, t1 + 1e-6, STEP_S))
            frames = []
            for t in ts:
                clip = next((c for c, p in idx.items() if p.chain == g["clip_id"] and p.t0 <= t < p.t0 + p.duration), None)
                if clip is None:
                    continue
                im = vid.frame(clip, int((t - idx[clip].t0) * idx[clip].fps))
                if im is None:
                    continue
                im = cv2.resize(im, (480, 270))
                cv2.putText(im, f"t={t:.1f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                frames.append(im)
            zid = g["key"].replace("|", "_")
            sheets = []
            for k in range(0, len(frames), PER_SHEET):
                chunk = frames[k:k + PER_SHEET] + [np.zeros_like(frames[0])] * (PER_SHEET - len(frames[k:k + PER_SHEET]))
                sheet = np.vstack([np.hstack(chunk[0:3]), np.hstack(chunk[3:6])])
                name = f"{zid}_{k // PER_SHEET:02d}.jpg"
                cv2.imwrite(os.path.join(OUT, "sheets", name), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
                sheets.append(name)
            zones.append({"zone": g["key"], "split": split, "sign": g["sign"], "side": side.get(g["key"]),
                          "t0": round(t0, 1), "t1": round(t1, 1), "open": g["zone"][1] is None, "sheets": sheets})
    json.dump(zones, open(os.path.join(OUT, "zones.json"), "w"), indent=1)
    print(len(zones), "zones,", sum(len(z["sheets"]) for z in zones), "sheets")


if __name__ == "__main__":
    main()
