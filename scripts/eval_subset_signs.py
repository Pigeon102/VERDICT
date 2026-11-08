"""Clip-level sign-code check of the E1 detector on a labelled subset (verdict-annotations/2 files).

    python scripts/eval_subset_signs.py data/subset_for_test --out results/subset_for_test
    python scripts/eval_subset_signs.py data/subset_for_test --stride 2 --device cpu --limit 3

For every <clip_id>.json in the folder, runs YOLO on <folder>/videos/<clip_id>/video.mp4, keeps a
detector class when it fires on at least --min-frames sampled frames, maps it to a QCVN code with
the ontology (detector_classes, params_by_class) and compares the codes with the labelled ones.
Only the human-confirmed sign codes are scored; zone ends are not (they are unverified in the subset).

Writes <out>/detections.jsonl (one row per clip) and <out>/report.md:
    per code   TP / FN / recall over labelled regulations, and in-scope codes detected but not labelled
    per reg.   first frame the code was detected vs the labelled sign_frame, speed value from the class
Needs ultralytics (CPU works: ~1-2 s per sampled frame at imgsz 640).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.ontology.loader import load_ontology  # noqa: E402
from verdict.utils.config import load_yaml, project_paths  # noqa: E402

SCOPE = ["P.127", "DP.134", "P.125", "DP.133", "DP.135", "P.101", "P.102", "P.130", "P.131a"]


def detect_clip(model, video: Path, stride: int, imgsz: int, conf: float, device: str) -> Dict[str, Any]:
    """Detector class -> {frames: [...], max_conf} over the sampled frames of one video."""
    per_cls: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"frames": [], "max_conf": 0.0})
    n = 0
    for i, r in enumerate(model.predict(source=str(video), stream=True, imgsz=imgsz, conf=conf, vid_stride=stride,
                                        device=device, verbose=False)):
        n += 1
        frame = i * stride
        seen = {}
        for c, p in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist()):
            name = r.names[int(c)]
            seen[name] = max(seen.get(name, 0.0), float(p))
        for name, p in seen.items():
            per_cls[name]["frames"].append(frame)
            per_cls[name]["max_conf"] = max(per_cls[name]["max_conf"], round(p, 4))
    return {"sampled_frames": n, "classes": dict(per_cls)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subset", help="folder with <clip_id>.json and videos/<clip_id>/video.mp4")
    ap.add_argument("--out", default=str(ROOT / "results" / "subset_for_test"))
    ap.add_argument("--weights", default=None, help="default: detect_track.weights in configs/pipeline.yaml")
    ap.add_argument("--stride", type=int, default=2, help="run on every N-th frame")
    ap.add_argument("--imgsz", type=int, default=None)
    ap.add_argument("--conf", type=float, default=None)
    ap.add_argument("--min-frames", type=int, default=2, help="a class counts when seen on >= this many sampled frames")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    from ultralytics import YOLO

    cfg = load_yaml(ROOT / "configs" / "pipeline.yaml")["detect_track"]
    weights = args.weights or str(ROOT / cfg["weights"])
    imgsz, conf = args.imgsz or cfg["imgsz"], args.conf or cfg["conf"]
    onto = load_ontology(project_paths()["ontology"])
    cmap = onto.class_map()
    model = YOLO(weights)

    subset = Path(args.subset)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in subset.glob("*.json") if p.name != "manifest.json")[: args.limit]

    rows: List[Dict[str, Any]] = []
    t0 = time.time()
    for k, f in enumerate(files, 1):
        doc = json.loads(f.read_text(encoding="utf-8"))
        video = subset / "videos" / f.stem / "video.mp4"
        det = detect_clip(model, video, args.stride, imgsz, conf, args.device)
        codes: Dict[str, Dict[str, Any]] = {}
        for name, d in det["classes"].items():
            code = cmap.get(name)
            if code is None or len(d["frames"]) < args.min_frames:
                continue
            c = codes.setdefault(code, {"first_frame": min(d["frames"]), "max_conf": 0.0, "classes": []})
            c["first_frame"] = min(c["first_frame"], min(d["frames"]))
            c["max_conf"] = max(c["max_conf"], d["max_conf"])
            c["classes"].append({"name": name, "n_frames": len(d["frames"]), "max_conf": d["max_conf"],
                                 "params": onto.params_for_class(name)})
        gold = [{"id": r["id"], "sign": r["sign"], "sign_frame": r.get("sign_frame"),
                 "end_open": r.get("end_open"), "frame_end": r.get("frame_end")} for r in doc.get("regulations") or []]
        rows.append({"clip_id": f.stem, "num_frames": (doc.get("video") or {}).get("num_frames"),
                     "sampled_frames": det["sampled_frames"], "gold": gold, "codes": codes, "raw": det["classes"]})
        print(f"[{k}/{len(files)}] {f.stem}: gold {[g['sign'] for g in gold]} det {sorted(codes)} "
              f"({time.time() - t0:.0f}s)", flush=True)

    with (out / "detections.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out / "report.md").write_text(report(rows, args, weights, imgsz, conf), encoding="utf-8")
    print("->", out / "report.md")


def report(rows: List[Dict[str, Any]], args, weights: str, imgsz: int, conf: float) -> str:
    tp, fn, extra = defaultdict(int), defaultdict(int), defaultdict(int)
    reg_lines = []
    for r in rows:
        gold_codes = {g["sign"] for g in r["gold"]}
        for g in r["gold"]:
            d = r["codes"].get(g["sign"])
            if d:
                tp[g["sign"]] += 1
                speeds = sorted({str(c["params"].get("speed_kmh")) for c in d["classes"] if c["params"].get("speed_kmh")})
                lag = d["first_frame"] - g["sign_frame"] if g["sign_frame"] is not None else None
                reg_lines.append(f"| {r['clip_id']} | {g['id']} | {g['sign']} | yes | {g['sign_frame']} | {d['first_frame']} | "
                                 f"{lag} | {d['max_conf']:.2f} | {', '.join(speeds) or '-'} |")
            else:
                fn[g["sign"]] += 1
                top = sorted(r["raw"].items(), key=lambda kv: -len(kv[1]["frames"]))[:3]
                seen = ", ".join(f"{n} ({len(v['frames'])})" for n, v in top) or "nothing"
                reg_lines.append(f"| {r['clip_id']} | {g['id']} | {g['sign']} | **no** (saw: {seen}) | {g['sign_frame']} | - | - | - | - |")
        for code in r["codes"]:
            if code in SCOPE and code not in gold_codes:
                extra[code] += 1

    codes = sorted(set(tp) | set(fn) | set(extra))
    n_tp, n_fn = sum(tp.values()), sum(fn.values())
    md = ["# Sign codes on the labelled subset (E1 detector)", "",
          f"Weights `{Path(weights).name}`, imgsz {imgsz}, conf {conf}, every {args.stride}th frame, "
          f"a class counts when seen on >= {args.min_frames} sampled frames. {len(rows)} clips, {n_tp + n_fn} labelled regulations.", "",
          f"**Recall over labelled regulations: {n_tp}/{n_tp + n_fn} = {n_tp / max(1, n_tp + n_fn):.2f}.** "
          "Only sign codes are scored: they are confirmed by a person and Gemini; zone ends in the subset are not verified.", "",
          "| Code | Labelled | Detected (TP) | Missed (FN) | Recall | In-scope, detected but not labelled |",
          "| --- | --- | --- | --- | --- | --- |"]
    for c in codes:
        n = tp[c] + fn[c]
        md.append(f"| {c} | {n} | {tp[c]} | {fn[c]} | {tp[c] / n:.2f} | {extra[c]} |" if n else
                  f"| {c} | 0 | 0 | 0 | - | {extra[c]} |")
    md += ["", "'Detected but not labelled' is not automatically a false positive: the subset keeps only codes that "
           "both the person and Gemini agreed on, so some real signs may be unlabelled. Check these clips by eye.", "",
           "## Per regulation", "",
           "Lag = first detected frame - labelled sign_frame (negative: detected before the labelled frame).", "",
           "| Clip | Reg | Code | Detected | Label frame | First det. frame | Lag | Max conf | Speed from class |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"] + reg_lines
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    main()
