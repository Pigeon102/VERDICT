"""Paper figures built from real dashcam frames (MOVI1585, test split) and the stored outputs of each method.

    py experiments/verdict/make_paper_figures.py      # -> docs/paper/verdict_ieee/figures/{fig_teaser,fig_qual,p_*}.png

Inputs: results/verdict/paper_scenes/MOVI1585/ (frames, Mask2Former class maps and detections from
make_paper_scenes.py), the gold annotation, and the stored predictions of the runs. No model is called here.
The road surface is painted where a regulation is in force at that frame (road classes of the P0 class map), so a zone
is shown on the video itself rather than on a timeline.
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SC = os.path.join(ROOT, "results/verdict/paper_scenes/MOVI1585")
OUT = os.path.join(ROOT, "docs/paper/verdict_ieee/figures")
CLIP, KEY_GOLD = "MOVI1585", ("r2", "s2")
ROAD = {"Road", "Lane Marking - General", "Lane Marking - Crosswalk", "Crosswalk - Plain", "Service Lane", "Bike Lane"}
XWALK = {"Lane Marking - Crosswalk", "Crosswalk - Plain"}
BLUE, ORANGE, GREEN, YELLOW, RED = (214, 120, 42), (52, 104, 235), (122, 175, 27), (0, 200, 255), (40, 40, 220)  # BGR


def scene():
    s = json.load(open(os.path.join(SC, "scene.json")))
    s["labels"] = {int(k): v for k, v in s["labels"].items()}
    return s


def frame(f):
    return cv2.imread(os.path.join(SC, f"frame_{f}.jpg"))


def mask(s, f, names):
    sem = cv2.imread(os.path.join(SC, f"sem_{f}.png"), 0)
    ids = [k for k, v in s["labels"].items() if v in names]
    m = np.isin(sem, ids).astype(np.uint8)
    return cv2.resize(m, (1280, 720), interpolation=cv2.INTER_NEAREST).astype(bool)


def paint(img, m, color, alpha=0.45):
    out = img.copy()
    out[m] = (out[m] * (1 - alpha) + np.array(color) * alpha).astype(np.uint8)
    return out


def outline(img, m, color, th=3):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cs = [c for c in cs if cv2.contourArea(c) > 400]
    cv2.drawContours(img, cs, -1, color, th)
    return img


def box(img, xyxy, color, th=3):
    x0, y0, x1, y1 = (int(v) for v in xyxy)
    cv2.rectangle(img, (x0 - 4, y0 - 4), (x1 + 4, y1 + 4), color, th)
    return img


def frames_of_zones(s):
    """Zone [start, end] in clip frames for gold and each method (chain time -> frame via the gold pass frame)."""
    sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "scripts"), os.path.dirname(__file__)]
    import score as SCO
    import make_tables as T
    fps = s["fps"]
    ann = json.load(open(os.path.join(ROOT, f"labels/streetview_v3/annotations/{CLIP}.json"), encoding="utf-8"))
    reg = {r["id"]: r for r in ann["regulations"]}
    zone, *_ = SCO.golds_for("test")
    g = next(z for z in zone if z["key"] == f"{CLIP}|r2")
    t0 = g["zone"][0] - reg["r2"]["frame_start"] / fps            # chain time of frame 0 of this clip
    to_f = lambda t: int(round((t - t0) * fps))
    res = {"gold": (reg["r2"]["frame_start"], reg["r2"]["end"]["frame"]), "t0": t0}
    for name, run in (("VERDICT", "vlm_perc_text_q4b_test_v3"), ("Perception + rules", "perc_rules_cls_test"),
                      ("VLM alone (27B)", "vlm_alone_onto_q27b_test"), ("VLM alone (4B)", "vlm_alone_onto_q4b_test")):
        zs = [p["zone"] for p in T.load(run) if p.get("zone") and p.get("sign") in ("P.130", "P.131a")
              and g["zone"][0] - 6 <= p["start_s"] <= g["zone"][0] + 6]
        res[name] = (to_f(min(z[0] for z in zs)), to_f(max(z[1] for z in zs))) if zs else None
    return res


def active(z, f):
    return z is not None and z[0] <= f < z[1]


def save(img, name, w=None):
    if w:
        img = cv2.resize(img, (w, int(img.shape[0] * w / img.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(OUT, name), img, [cv2.IMWRITE_JPEG_QUALITY, 90] if name.endswith(".jpg") else [])


def crop_view(img, y0=0, y1=600):
    """Drop the bottom of the frame (dashboard reflection and timestamp)."""
    return img[y0:y1]


def main():
    os.makedirs(OUT, exist_ok=True)
    s = scene()
    Z = frames_of_zones(s)
    json.dump({k: v for k, v in Z.items()}, open(os.path.join(OUT, "zones_MOVI1585.json"), "w"), indent=1)
    print("zones (clip frames):", Z)
    gold = Z["gold"]

    # ---- teaser: five frames, road painted while the gold zone is in force -------------------------------------
    for f in (672, 747, 1000, 1150, 1255):
        img = frame(f)
        if f == 672:
            for b in s["frames"]["672"]["boxes"]:
                if b["cls"] in ("No Parking", "No Stopping & No Parking") and b["score"] > 0.4:
                    box(img, b["xyxy"], YELLOW)
        if active(gold, f):
            img = paint(img, mask(s, f, ROAD), BLUE)
        if f == 1150:
            outline(img, mask(s, f, XWALK), ORANGE, 4)
        if f == 1255:
            outline(img, mask(s, f, XWALK), GREEN, 5)
        save(crop_view(img, 40, 620), f"t_{f}.jpg", 640)

    # ---- qualitative grid: rows = methods, columns = frames ---------------------------------------------------
    cols = (747, 1000, 1150, 1200, 1280)
    rows = ("gold", "VERDICT", "Perception + rules", "VLM alone (27B)")
    for r in rows:
        for f in cols:
            img = frame(f)
            if active(Z[r], f):
                img = paint(img, mask(s, f, ROAD), GREEN if r == "gold" else BLUE)
            save(crop_view(img, 60, 620), f"q_{r.split()[0].lower()}_{f}.jpg", 480)

    # ---- perception panels: P0 class map, P1 boxes, P2 crops, junction candidates ----------------------------------
    f = 672
    img = frame(f)
    sem = cv2.imread(os.path.join(SC, f"sem_{f}.png"), 0)
    rng = np.random.default_rng(3)
    pal = rng.integers(40, 255, size=(256, 3)).astype(np.uint8)
    col = cv2.resize(pal[sem], (1280, 720), interpolation=cv2.INTER_NEAREST)
    seg = cv2.addWeighted(img, 0.45, col, 0.55, 0)
    outline(seg, mask(s, f, XWALK), ORANGE, 4)
    for b in s["frames"][str(f)]["boxes"]:
        if b["score"] > 0.35:
            box(seg, b["xyxy"], YELLOW, 4)
    save(crop_view(seg, 40, 620), "p_perception.jpg", 640)
    # sign crops used by P2 (largest detection per sign side in the detector range)
    det = s["detections"]
    best = {}
    for d in det:
        if d["p2_code"] not in ("P.130", "P.131a"):
            continue
        side = "left" if d["xyxy"][0] < 640 else "right"
        area = (d["xyxy"][2] - d["xyxy"][0]) * (d["xyxy"][3] - d["xyxy"][1])
        if side not in best or area > best[side][0]:
            best[side] = (area, d)
    info = {}
    for side, (_, d) in best.items():
        c = cv2.imread(os.path.join(SC, d["crop"]))
        c = cv2.resize(c, (160, int(160 * c.shape[0] / c.shape[1])), interpolation=cv2.INTER_CUBIC)
        save(c, f"p_crop_{side}.jpg")
        info[side] = {k: d[k] for k in ("frame", "det_cls", "det_score", "p2_code", "p2_conf")}
    for f, color in ((1150, ORANGE), (1280, GREEN)):
        img = frame(f)
        outline(img, mask(s, f, XWALK), color, 5)
        save(crop_view(img, 40, 620), f"p_junction_{f}.jpg", 480)
    json.dump(info, open(os.path.join(OUT, "p_crops.json"), "w"), indent=1)
    print("crops:", info)

    # ---- one panel per perception module, each highlighting only its own task ---------------------------------
    # P0: only the classes the pipeline uses (road, crosswalk, sidewalk and curb), on the intersection frame
    f = 1280
    img = frame(f)
    img = paint(img, mask(s, f, {"Road", "Lane Marking - General", "Service Lane", "Bike Lane"}), (200, 170, 120), 0.35)
    img = paint(img, mask(s, f, {"Sidewalk", "Curb", "Curb Cut"}), (170, 80, 170), 0.55)
    img = paint(img, mask(s, f, XWALK), ORANGE, 0.75)
    save(crop_view(img, 140, 620), "m_p0.jpg", 560)
    # P1: detector boxes with their raw class and score, on the frame where both signs are visible
    f = 672
    img = frame(f)
    for b in s["frames"][str(f)]["boxes"]:
        if b["cls"] in ("No Parking", "No Stopping & No Parking") and b["score"] > 0.39:
            box(img, b["xyxy"], YELLOW, 5)
    save(crop_view(img, 60, 420), "m_p1.jpg", 560)
    # P3: the right sign's track grows until it leaves the view; pass time = last frame + learned offset
    right = [d for d in det if d["xyxy"][0] >= 640 and d["p2_code"] == "P.131a"]
    by_frame = {}
    for d in right:  # one crop per frame: the most confident P2 read
        if d["frame"] not in by_frame or d["p2_conf"] > by_frame[d["frame"]]["p2_conf"]:
            by_frame[d["frame"]] = d
    picks = [by_frame[f] for f in (654, 666, 680, 692, 702) if f in by_frame]
    tiles = []
    for d in picks:
        c = cv2.imread(os.path.join(SC, d["crop"]))
        c = cv2.resize(c, (96, 96), interpolation=cv2.INTER_CUBIC)
        tiles.append(cv2.copyMakeBorder(c, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
    save(np.hstack(tiles), "m_p3.jpg")
    json.dump({"p3_frames": [d["frame"] for d in picks], "last_seen": max(d["frame"] for d in right)},
              open(os.path.join(OUT, "m_p3.json"), "w"))
    # stacked input frames (video)
    for f in (600, 672, 747):
        save(crop_view(frame(f), 40, 620), f"v_{f}.jpg", 320)


if __name__ == "__main__":
    main()
